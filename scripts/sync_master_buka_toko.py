import os
import json
from datetime import datetime, timezone, timedelta
import psycopg2
from psycopg2.extras import execute_values
import pandas as pd
import gspread
from google.oauth2.service_account import Credentials
from googleapiclient.discovery import build

SCOPES = [
    "https://www.googleapis.com/auth/spreadsheets.readonly",
    "https://www.googleapis.com/auth/drive.readonly",
]

VALID_TAHAP = {"notaris", "pembangunan", "go"}


def get_google_clients():
    sa_info = json.loads(os.environ["GOOGLE_SERVICE_ACCOUNT_JSON"])
    creds = Credentials.from_service_account_info(sa_info, scopes=SCOPES)
    gc = gspread.authorize(creds)
    drive_service = build("drive", "v3", credentials=creds)
    return gc, drive_service


def list_spreadsheets_in_folder(drive_service, folder_id: str) -> list[dict]:
    files = []
    page_token = None
    query = (
        f"'{folder_id}' in parents "
        "and mimeType = 'application/vnd.google-apps.spreadsheet' "
        "and trashed = false"
    )
    while True:
        resp = drive_service.files().list(
            q=query,
            fields="nextPageToken, files(id, name)",
            pageSize=100,
            pageToken=page_token,
        ).execute()
        files.extend(resp.get("files", []))
        page_token = resp.get("nextPageToken")
        if not page_token:
            break
    return files


def read_folder_sheets_to_df(gc, drive_service, folder_id: str) -> pd.DataFrame:
    files = list_spreadsheets_in_folder(drive_service, folder_id)
    frames = []
    for f in files:
        sh = gc.open_by_key(f["id"])
        ws = sh.get_worksheet(0)
        rows = ws.get_all_values()
        if not rows or len(rows) < 2:
            continue
        headers = [str(h).strip().lower().replace(" ", "_") for h in rows[0]]
        df = pd.DataFrame(rows[1:], columns=headers)
        df["_source_id"] = f["id"]
        df["_source_title"] = f["name"]
        frames.append(df)
    if not frames:
        return pd.DataFrame()
    return pd.concat(frames, ignore_index=True)


def clean_date(val):
    s = str(val).strip() if val is not None else ""
    if s == "" or s.lower() in {"none", "null", "nan", "-"}:
        return None
    ts = pd.to_datetime(s, errors="coerce")
    return None if pd.isna(ts) else ts.date()


def clean_str(val):
    if val is None:
        return None
    s = str(val).strip()
    return None if s == "" or s.lower() in {"none", "null", "nan"} else s


def detect_schedule_mode() -> str:
    wib = timezone(timedelta(hours=7))
    now_wib = datetime.now(wib)
    return "5m" if 6 <= now_wib.hour <= 20 else "1h"


def run_sync():
    db_uri = os.environ["SUPABASE_BUKA_TOKO_URI"]
    folder_gm_id = os.environ["FOLDER_GM_ID"]
    folder_ulok_id = os.environ["FOLDER_BANK_ULOK_ID"]
    folder_ebt_id = os.environ["FOLDER_EBT_ID"]
    schedule_mode = os.getenv("SCHEDULE_MODE") or detect_schedule_mode()

    gc, drive_service = get_google_clients()

    df_gm_raw = read_folder_sheets_to_df(gc, drive_service, folder_gm_id)
    df_ulok_raw = read_folder_sheets_to_df(gc, drive_service, folder_ulok_id)
    df_ebt_raw = read_folder_sheets_to_df(gc, drive_service, folder_ebt_id)

    rejected_rows = []
    gm_upserted = gm_skipped = 0
    ulok_upserted = ulok_skipped = 0
    ebt_upserted = ebt_skipped = 0

    conn = psycopg2.connect(db_uri)
    cur = conn.cursor()

    try:
        # 1. GM
        valid_gm_ok = set()
        gm_records = []
        for idx, r in df_gm_raw.iterrows():
            kode_gm = clean_str(r.get("kode_gm"))
            nama_gm = clean_str(r.get("nama_gm"))
            status = (clean_str(r.get("status")) or "").upper()

            if not kode_gm or not nama_gm or status not in {"OK", "NOK"}:
                gm_skipped += 1
                rejected_rows.append({
                    "table": "gm", "source": r.get("_source_title"),
                    "row": int(idx) + 2, "key": kode_gm,
                    "reason": "Data GM tidak lengkap atau status bukan OK/NOK",
                })
                continue

            gm_records.append((kode_gm, nama_gm, status))
            if status == "OK":
                valid_gm_ok.add(kode_gm)
            else:
                rejected_rows.append({
                    "table": "gm", "source": r.get("_source_title"),
                    "row": int(idx) + 2, "key": kode_gm,
                    "reason": "Gatekeeper GM berstatus NOK (tidak diproses lanjut)",
                })

        if gm_records:
            execute_values(
                cur,
                """
                INSERT INTO public.gm (kode_gm, nama_gm, status, updated_at)
                VALUES %s
                ON CONFLICT (kode_gm) DO UPDATE SET
                    nama_gm = EXCLUDED.nama_gm,
                    status = EXCLUDED.status,
                    updated_at = NOW();
                """,
                gm_records,
                template="(%s, %s, %s, NOW())",
            )
            gm_upserted = len(gm_records)

        cur.execute("SELECT kode_gm FROM public.gm WHERE status = 'OK';")
        db_gm_ok = {row[0] for row in cur.fetchall()} | valid_gm_ok

        # 2. BANK_ULOK
        valid_ulok_ok = set()
        ulok_records = []
        for idx, r in df_ulok_raw.iterrows():
            kode_gm = clean_str(r.get("kode_gm"))
            kode_ulok = clean_str(r.get("kode_ulok"))
            nama_ulok = clean_str(r.get("nama_ulok"))
            status = (clean_str(r.get("status")) or "").upper()

            if not kode_ulok or not kode_gm or not nama_ulok or status not in {"OK", "NOK"}:
                ulok_skipped += 1
                rejected_rows.append({
                    "table": "bank_ulok", "source": r.get("_source_title"),
                    "row": int(idx) + 2, "key": kode_ulok,
                    "reason": "Data BANK_ULOK tidak lengkap atau status tidak valid",
                })
                continue

            if kode_gm not in db_gm_ok:
                ulok_skipped += 1
                rejected_rows.append({
                    "table": "bank_ulok", "source": r.get("_source_title"),
                    "row": int(idx) + 2, "key": kode_ulok,
                    "reason": f"Induk kode_gm '{kode_gm}' tidak OK atau tidak ditemukan",
                })
                continue

            if status == "NOK":
                ulok_skipped += 1
                rejected_rows.append({
                    "table": "bank_ulok", "source": r.get("_source_title"),
                    "row": int(idx) + 2, "key": kode_ulok,
                    "reason": "Gatekeeper BANK_ULOK berstatus NOK (tidak lanjut ke EBT)",
                })
                continue

            ulok_records.append((kode_ulok, kode_gm, nama_ulok, status))
            valid_ulok_ok.add(kode_ulok)

        if ulok_records:
            execute_values(
                cur,
                """
                INSERT INTO public.bank_ulok (kode_ulok, kode_gm, nama_ulok, status, updated_at)
                VALUES %s
                ON CONFLICT (kode_ulok) DO UPDATE SET
                    kode_gm = EXCLUDED.kode_gm,
                    nama_ulok = EXCLUDED.nama_ulok,
                    status = EXCLUDED.status,
                    updated_at = NOW();
                """,
                ulok_records,
                template="(%s, %s, %s, %s, NOW())",
            )
            ulok_upserted = len(ulok_records)

        cur.execute("""
            SELECT u.kode_ulok
            FROM public.bank_ulok u
            JOIN public.gm g ON u.kode_gm = g.kode_gm
            WHERE u.status = 'OK' AND g.status = 'OK';
        """)
        db_ulok_ok = {row[0] for row in cur.fetchall()} | valid_ulok_ok

        # 3. EBT
        ebt_records = []
        for idx, r in df_ebt_raw.iterrows():
            kode_ulok = clean_str(r.get("kode_ulok"))
            kode_toko = clean_str(r.get("kode_toko"))
            nama_toko = clean_str(r.get("nama_toko"))
            tahap = (clean_str(r.get("tahap")) or "").lower()

            if not kode_ulok or not nama_toko or tahap not in VALID_TAHAP:
                ebt_skipped += 1
                rejected_rows.append({
                    "table": "ebt", "source": r.get("_source_title"),
                    "row": int(idx) + 2, "key": kode_ulok,
                    "reason": "Data EBT tidak lengkap atau tahap tidak valid",
                })
                continue

            if kode_ulok not in db_ulok_ok:
                ebt_skipped += 1
                rejected_rows.append({
                    "table": "ebt", "source": r.get("_source_title"),
                    "row": int(idx) + 2, "key": kode_ulok,
                    "reason": f"kode_ulok '{kode_ulok}' tidak OK atau belum lolos di BANK_ULOK",
                })
                continue

            ebt_records.append((
                kode_ulok,
                kode_toko,
                nama_toko,
                clean_date(r.get("tanggal_mulai")),
                clean_date(r.get("tanggal_notaris")),
                clean_date(r.get("tanggal_pembangunan")),
                clean_date(r.get("tanggal_go")),
                tahap,
            ))

        if ebt_records:
            execute_values(
                cur,
                """
                INSERT INTO public.ebt (
                    kode_ulok, kode_toko, nama_toko,
                    tanggal_mulai, tanggal_notaris, tanggal_pembangunan, tanggal_go,
                    tahap, updated_at
                )
                VALUES %s
                ON CONFLICT (kode_ulok) DO UPDATE SET
                    kode_toko = COALESCE(EXCLUDED.kode_toko, public.ebt.kode_toko),
                    nama_toko = EXCLUDED.nama_toko,
                    tanggal_mulai = EXCLUDED.tanggal_mulai,
                    tanggal_notaris = EXCLUDED.tanggal_notaris,
                    tanggal_pembangunan = EXCLUDED.tanggal_pembangunan,
                    tanggal_go = EXCLUDED.tanggal_go,
                    tahap = EXCLUDED.tahap,
                    updated_at = NOW();
                """,
                ebt_records,
                template="(%s, %s, %s, %s, %s, %s, %s, %s, NOW())",
            )
            ebt_upserted = len(ebt_records)

        # 4. Log Batch
        batch_status = "partial" if rejected_rows else "success"
        cur.execute(
            """
            INSERT INTO public.sync_batch_log (
                schedule_mode, status,
                gm_upserted, gm_skipped_or_failed,
                ulok_upserted, ulok_skipped_or_failed,
                ebt_upserted, ebt_skipped_or_failed,
                rejected_rows, notes
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s::jsonb, %s);
            """,
            (
                schedule_mode, batch_status,
                gm_upserted, gm_skipped,
                ulok_upserted, ulok_skipped,
                ebt_upserted, ebt_skipped,
                json.dumps(rejected_rows),
                "Automated scheduled mirroring Google Drive Folders -> Supabase",
            ),
        )
        conn.commit()
        print(f"Sync OK [{schedule_mode}] -> GM:{gm_upserted}, ULOK:{ulok_upserted}, EBT:{ebt_upserted}")

    except Exception as e:
        conn.rollback()
        raise
    finally:
        cur.close()
        conn.close()


if __name__ == "__main__":
    run_sync()
