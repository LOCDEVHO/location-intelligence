"""
Automated One-Way Mirroring: Google Sheets (GM, Bank ULOK, EBT) -> Supabase 2 (master_buka_toko_db).
Prinsip:
- Read-only ke Google Sheets (tidak pernah menulis balik ke spreadsheet).
- Mendukung target parsial: --target all | gm | bank_ulok | ebt
- Bank ULOK bersifat opsional selama SPREADSHEET_BANK_ULOK_ID belum dikonfigurasi.
- Mencatat ringkasan eksekusi & baris yang dilewati ke tabel public.sync_batch_log.
"""
from __future__ import annotations

import argparse
import json
import os
import pathlib
from urllib.parse import quote_plus, urlparse
from dotenv import load_dotenv
import re
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal, InvalidOperation
from typing import Any

import gspread
import pandas as pd
import psycopg2
from google.oauth2.service_account import Credentials
from psycopg2.extras import execute_values

SCOPES = [
    "https://www.googleapis.com/auth/spreadsheets.readonly",
]

DEFAULT_GM_SHEET_ID = "1KHbowtM36sqtaWmmFlSA_fB6pqfoV3s0Wb_qozDbGyQ"
DEFAULT_GM_TAB = "GRAND MAP"

DEFAULT_EBT_SHEET_ID = "1j4BGym4f1Ai3JNKCe183zLkWeATBB06MbiCOHBXMOlw"
DEFAULT_EBT_TAB = "ALL EBT 2027"

DEFAULT_ULOK_TAB = "BANK ULOK"

ID_MONTH_MAP = {
    "jan": "01", "januari": "01",
    "feb": "02", "februari": "02",
    "mar": "03", "maret": "03",
    "apr": "04", "april": "04",
    "mei": "05", "may": "05",
    "jun": "06", "juni": "06",
    "jul": "07", "juli": "07",
    "agu": "08", "agustus": "08", "aug": "08",
    "sep": "09", "september": "09",
    "okt": "10", "oktober": "10", "oct": "10",
    "nov": "11", "november": "11",
    "des": "12", "desember": "12", "dec": "12",
}

INVALID_KODE_TOKO = {"T", "F", "TXXX", "FXXX", "T***", "F***", "T/F", "-"}


def normalize_col(col_name: Any) -> str:
    s = str(col_name or "").replace("\n", " ").strip().lower()
    return re.sub(r"[^a-z0-9]+", "_", s).strip("_")


def clean_str(val: Any, uppercase: bool = False) -> str | None:
    if val is None or (isinstance(val, float) and pd.isna(val)):
        return None
    s = str(val).strip()
    if not s or s.lower() in {"nan", "none", "null", "na", "n/a", "#n/a", "#ref!", "#value!", "-"}:
        return None
    return s.upper() if uppercase else s


def clean_kode_toko(val: Any) -> str | None:
    s = clean_str(val, uppercase=True)
    if not s or s in INVALID_KODE_TOKO:
        return None
    if not re.match(r"^[A-Z0-9]{4}$", s):
        return None
    return s


def clean_decimal(val: Any) -> Decimal | None:
    s = clean_str(val)
    if not s:
        return None
    s = s.replace("Rp", "").replace("rp", "").replace("%", "").replace(" ", "")
    if "," in s and "." in s:
        if s.rfind(",") > s.rfind("."):
            s = s.replace(".", "").replace(",", ".")
        else:
            s = s.replace(",", "")
    elif "," in s:
        s = s.replace(",", ".")
    s = re.sub(r"[^0-9.\-]", "", s)
    if not s or s in {"-", "."}:
        return None
    try:
        return Decimal(s)
    except InvalidOperation:
        return None


def clean_int(val: Any) -> int | None:
    dec = clean_decimal(val)
    if dec is None:
        return None
    try:
        return int(round(dec))
    except (ValueError, OverflowError):
        return None


def clean_date(val: Any) -> date | None:
    s = clean_str(val)
    if not s:
        return None
    # Ganti nama bulan Bahasa Indonesia (mis. '4-Okt-25', '12-Mei-26', '8-Juni-26')
    def _replace_id_month(match: re.Match) -> str:
        token = match.group(0).lower()
        return ID_MONTH_MAP.get(token, token)

    s_norm = re.sub(r"[A-Za-z]+", _replace_id_month, s)
    parsed = pd.to_datetime(s_norm, errors="coerce", dayfirst=True)
    if pd.isna(parsed):
        parsed = pd.to_datetime(s_norm, errors="coerce")
    if pd.isna(parsed):
        return None
    d = parsed.date()
    # Abaikan tanggal sentinel spreadsheet lama (1899/1900)
    if d.year < 2000:
        return None
    return d


def detect_schedule_mode() -> str:
    wib = timezone(timedelta(hours=7))
    now_wib = datetime.now(wib)
    return "5m" if 6 <= now_wib.hour <= 20 else "1h"


def resolve_runtime_credentials() -> tuple[str, str]:
    """Ambil kredensial dari env (CI/CD) atau fallback ke .env & service-account.json lokal."""
    for env_file in (pathlib.Path(".env"), pathlib.Path("backend/.env")):
        if env_file.exists():
            load_dotenv(env_file, override=False)

    sa_json = os.getenv("GOOGLE_SERVICE_ACCOUNT_JSON", "").strip()
    if not sa_json and pathlib.Path("service-account.json").exists():
        sa_json = pathlib.Path("service-account.json").read_text(encoding="utf-8")
    if not sa_json:
        raise RuntimeError("GOOGLE_SERVICE_ACCOUNT_JSON kosong dan service-account.json tidak ditemukan.")

    db_uri = os.getenv("SUPABASE_BUKA_TOKO_URI", "").strip()
    if not db_uri:
        user = os.getenv("BUKA_TOKO_DB_USER", "").strip()
        pw = os.getenv("BUKA_TOKO_DB_PASS", "").strip()
        host = os.getenv("BUKA_TOKO_DB_HOST", "").strip()
        port = os.getenv("BUKA_TOKO_DB_PORT", "6543").strip()
        name = os.getenv("BUKA_TOKO_DB_NAME", "postgres").strip()
        if not all([user, pw, host]):
            raise RuntimeError("SUPABASE_BUKA_TOKO_URI atau BUKA_TOKO_DB_USER/PASS/HOST belum diisi.")
        db_uri = f"postgresql://{user}:{quote_plus(pw)}@{host}:{port}/{name}?sslmode=require"

    parsed = urlparse(db_uri)
    if parsed.hostname and "pooler.supabase.com" in parsed.hostname and parsed.username == "postgres":
        raise ValueError(
            f"Format user pooler salah ('postgres' tanpa project_ref) untuk host {parsed.hostname}. "
            "Gunakan format 'postgres.<project_ref>' (contoh: postgres.riarfkiktpadmownwpld)."
        )

    return sa_json, db_uri


def get_gspread_client(sa_json: str) -> gspread.Client:
    raw_json = sa_json.strip()
    if not raw_json:
        raise RuntimeError("Environment variable GOOGLE_SERVICE_ACCOUNT_JSON belum diset.")
    sa_info = json.loads(raw_json)
    creds = Credentials.from_service_account_info(sa_info, scopes=SCOPES)
    return gspread.authorize(creds)


def parse_gm_dataframe(gc: gspread.Client, sheet_id: str, tab_name: str) -> pd.DataFrame:
    sh = gc.open_by_key(sheet_id)
    ws = sh.worksheet(tab_name)
    raw = ws.get_all_values()
    if len(raw) < 4:
        return pd.DataFrame()

    # Header bertingkat baris 1 & baris 2, data mulai baris 4 (index 3)
    seen: dict[str, int] = {}
    headers: list[str] = []
    for idx, (h1, h2) in enumerate(zip(raw[0], raw[1])):
        h1_c = str(h1 or "").replace("\n", " ").strip()
        h2_c = str(h2 or "").replace("\n", " ").strip()
        combined = f"{h1_c}_{h2_c}" if (h1_c and h2_c and h1_c.lower() != h2_c.lower()) else (h1_c or h2_c or f"col_{idx+1}")
        col = normalize_col(combined)
        if col in seen:
            seen[col] += 1
            headers.append(f"{col}_{seen[col]}")
        else:
            seen[col] = 1
            headers.append(col)

    return pd.DataFrame(raw[3:], columns=headers)


def parse_bank_ulok_dataframe(gc: gspread.Client, sheet_id: str, tab_name: str) -> pd.DataFrame:
    sh = gc.open_by_key(sheet_id)
    try:
        ws = sh.worksheet(tab_name)
    except gspread.WorksheetNotFound:
        ws = sh.get_worksheet(0)
    raw = ws.get_all_values()
    if len(raw) < 2:
        return pd.DataFrame()

    seen: dict[str, int] = {}
    headers: list[str] = []
    for idx, h1 in enumerate(raw[0]):
        col = normalize_col(h1) or f"col_{idx+1}"
        if col in seen:
            seen[col] += 1
            headers.append(f"{col}_{seen[col]}")
        else:
            seen[col] = 1
            headers.append(col)

    return pd.DataFrame(raw[1:], columns=headers)


def parse_ebt_dataframe(gc: gspread.Client, sheet_id: str, tab_name: str) -> pd.DataFrame:
    sh = gc.open_by_key(sheet_id)
    ws = sh.worksheet(tab_name)
    raw = ws.get_all_values()
    if len(raw) < 3:
        return pd.DataFrame()

    # Baris 1 header utama, Baris 2 nomor kolom, Data mulai baris 3 (index 2)
    seen: dict[str, int] = {}
    headers: list[str] = []
    for idx, h1 in enumerate(raw[0]):
        col = normalize_col(h1) or f"col_{idx+1}"
        if col in seen:
            seen[col] += 1
            headers.append(f"{col}_{seen[col]}")
        else:
            seen[col] = 1
            headers.append(col)

    return pd.DataFrame(raw[2:], columns=headers)


def sync_gm(cur, df_gm: pd.DataFrame, rejected_rows: list[dict]) -> tuple[int, int]:
    skipped = 0
    dedup_map: dict[str, tuple] = {}

    for idx, r in df_gm.iterrows():
        kode_gm = clean_str(r.get("kode_gm"), uppercase=True)
        cab = clean_str(r.get("cab"), uppercase=True)
        nama_gm = clean_str(r.get("nama_grand_map"), uppercase=True)

        # Abaikan baris kosong atau baris template seperti '-45GM2027-0001' dengan cab='-'
        if not kode_gm or kode_gm.startswith("-") or not cab or not nama_gm:
            skipped += 1
            if kode_gm or nama_gm:
                rejected_rows.append({
                    "table": "gm",
                    "row": int(idx) + 4,
                    "key": kode_gm,
                    "reason": "Baris template atau kode_gm/cab/nama_grand_map kosong",
                })
            continue

        dedup_map[kode_gm] = (
            kode_gm,
            clean_str(r.get("locam"), uppercase=True),
            cab,
            nama_gm,
            clean_str(r.get("kota_kab"), uppercase=True),
            clean_str(r.get("kecamatan"), uppercase=True),
            clean_str(r.get("desa_kelurahan"), uppercase=True),
            clean_str(r.get("koordinat")),
            clean_str(r.get("domain"), uppercase=True),
            clean_str(r.get("perijinan"), uppercase=True),
            clean_str(r.get("epipoint"), uppercase=True),
            clean_str(r.get("coding")),
            clean_str(r.get("revisi_coding")),
            clean_str(r.get("evaluasi_am_ho"), uppercase=True),
            clean_str(r.get("keterangan_am_dari_ho")),
            clean_str(r.get("keterangan_am_cabang")),
            clean_str(r.get("on_am_off_am"), uppercase=True),
            clean_str(r.get("progress")),
            clean_str(r.get("on_off_gm"), uppercase=True),
            clean_str(r.get("nama_ulok"), uppercase=True),
            clean_str(r.get("r_f"), uppercase=True),
            clean_str(r.get("bentuk_lahan"), uppercase=True),
            clean_str(r.get("koordinat_2")),
            clean_decimal(r.get("jarak")),
            clean_kode_toko(r.get("kdtk")),
            clean_str(r.get("nama_toko"), uppercase=True),
            clean_str(r.get("manager"), uppercase=True),
            clean_str(r.get("supervisor"), uppercase=True),
            clean_str(r.get("surveyor_finder"), uppercase=True),
            clean_str(r.get("surveyor_finder_2"), uppercase=True),
        )

    records = list(dedup_map.values())
    if records:
        execute_values(
            cur,
            """
            INSERT INTO public.gm (
                kode_gm, locam, cab, nama_grand_map, kota_kab, kecamatan, desa_kelurahan,
                koordinat, domain, perijinan, epipoint, coding, revisi_coding,
                evaluasi_am_ho, keterangan_am_dari_ho, keterangan_am_cabang, on_am_off_am,
                progress, on_off_gm, nama_ulok, r_f, bentuk_lahan, koordinat_ulok,
                jarak_m, kdtk, nama_toko, manager, supervisor, surveyor_finder, surveyor_finder_2,
                updated_at
            )
            VALUES %s
            ON CONFLICT (kode_gm) DO UPDATE SET
                locam = EXCLUDED.locam,
                cab = EXCLUDED.cab,
                nama_grand_map = EXCLUDED.nama_grand_map,
                kota_kab = EXCLUDED.kota_kab,
                kecamatan = EXCLUDED.kecamatan,
                desa_kelurahan = EXCLUDED.desa_kelurahan,
                koordinat = EXCLUDED.koordinat,
                domain = EXCLUDED.domain,
                perijinan = EXCLUDED.perijinan,
                epipoint = EXCLUDED.epipoint,
                coding = EXCLUDED.coding,
                revisi_coding = EXCLUDED.revisi_coding,
                evaluasi_am_ho = EXCLUDED.evaluasi_am_ho,
                keterangan_am_dari_ho = EXCLUDED.keterangan_am_dari_ho,
                keterangan_am_cabang = EXCLUDED.keterangan_am_cabang,
                on_am_off_am = EXCLUDED.on_am_off_am,
                progress = EXCLUDED.progress,
                on_off_gm = EXCLUDED.on_off_gm,
                nama_ulok = EXCLUDED.nama_ulok,
                r_f = EXCLUDED.r_f,
                bentuk_lahan = EXCLUDED.bentuk_lahan,
                koordinat_ulok = EXCLUDED.koordinat_ulok,
                jarak_m = EXCLUDED.jarak_m,
                kdtk = EXCLUDED.kdtk,
                nama_toko = EXCLUDED.nama_toko,
                manager = EXCLUDED.manager,
                supervisor = EXCLUDED.supervisor,
                surveyor_finder = EXCLUDED.surveyor_finder,
                surveyor_finder_2 = EXCLUDED.surveyor_finder_2,
                updated_at = NOW();
            """,
            records,
            template=(
                "(%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, "
                "%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, NOW())"
            ),
            page_size=500,
        )

    return len(records), skipped


def sync_bank_ulok(cur, df_ulok: pd.DataFrame, rejected_rows: list[dict]) -> tuple[int, int]:
    skipped = 0
    dedup_map: dict[str, tuple] = {}

    for idx, r in df_ulok.iterrows():
        kode_ulok = clean_str(r.get("kode_ulok"), uppercase=True)
        nama_ulok = clean_str(r.get("nama_ulok"), uppercase=True)
        if not kode_ulok or not nama_ulok:
            skipped += 1
            if kode_ulok or nama_ulok:
                rejected_rows.append({
                    "table": "bank_ulok",
                    "row": int(idx) + 2,
                    "key": kode_ulok,
                    "reason": "kode_ulok atau nama_ulok kosong",
                })
            continue

        dedup_map[kode_ulok] = (
            kode_ulok,
            clean_str(r.get("kode_gm") or r.get("kode_grand_map"), uppercase=True),
            clean_str(r.get("cab"), uppercase=True),
            clean_str(r.get("locam"), uppercase=True),
            nama_ulok,
            clean_str(r.get("r_f"), uppercase=True),
            clean_str(r.get("bentuk_lahan"), uppercase=True),
            clean_decimal(r.get("luas_tanah") or r.get("luas_tanah_m2")),
            clean_decimal(r.get("luas_bangunan") or r.get("luas_bangunan_m2")),
            clean_decimal(r.get("lebar_toko") or r.get("lebar_toko_m")),
            clean_str(r.get("koordinat")),
            clean_decimal(r.get("jarak_ke_gm_m") or r.get("jarak_gm_m") or r.get("jarak")),
            clean_str(r.get("status_ulok") or r.get("status"), uppercase=True),
            clean_str(r.get("keterangan")),
        )

    records = list(dedup_map.values())
    if records:
        execute_values(
            cur,
            """
            INSERT INTO public.bank_ulok (
                kode_ulok, kode_gm, cab, locam, nama_ulok, r_f, bentuk_lahan,
                luas_tanah_m2, luas_bangunan_m2, lebar_toko_m, koordinat,
                jarak_gm_m, status_ulok, keterangan, updated_at
            )
            VALUES %s
            ON CONFLICT (kode_ulok) DO UPDATE SET
                kode_gm = EXCLUDED.kode_gm,
                cab = EXCLUDED.cab,
                locam = EXCLUDED.locam,
                nama_ulok = EXCLUDED.nama_ulok,
                r_f = EXCLUDED.r_f,
                bentuk_lahan = EXCLUDED.bentuk_lahan,
                luas_tanah_m2 = EXCLUDED.luas_tanah_m2,
                luas_bangunan_m2 = EXCLUDED.luas_bangunan_m2,
                lebar_toko_m = EXCLUDED.lebar_toko_m,
                koordinat = EXCLUDED.koordinat,
                jarak_gm_m = EXCLUDED.jarak_gm_m,
                status_ulok = EXCLUDED.status_ulok,
                keterangan = EXCLUDED.keterangan,
                updated_at = NOW();
            """,
            records,
            template="(%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, NOW())",
            page_size=500,
        )

    return len(records), skipped


def sync_ebt(cur, df_ebt: pd.DataFrame, rejected_rows: list[dict]) -> tuple[int, int]:
    skipped = 0
    keyed_records: dict[str, tuple] = {}
    unkeyed_records: list[tuple] = []

    for idx, r in df_ebt.iterrows():
        kode_ulok = clean_str(r.get("kode_ulok"), uppercase=True)
        kode_gm = clean_str(r.get("kode_grand_map"), uppercase=True)
        nama_toko = clean_str(r.get("nama_proposal_sesuai_di_proposal_online"), uppercase=True)

        if not nama_toko and not kode_ulok and not kode_gm:
            skipped += 1
            continue

        if not nama_toko:
            skipped += 1
            rejected_rows.append({
                "table": "ebt",
                "row": int(idx) + 3,
                "key": kode_ulok or kode_gm,
                "reason": "Nama proposal/toko kosong",
            })
            continue

        row_tuple = (
            kode_ulok,
            kode_gm,
            clean_kode_toko(r.get("kode_toko")),
            nama_toko,
            clean_str(r.get("reg"), uppercase=True),
            clean_str(r.get("loc_sm"), uppercase=True),
            clean_str(r.get("rlm"), uppercase=True),
            clean_str(r.get("locam"), uppercase=True),
            clean_str(r.get("kode_dc"), uppercase=True),
            clean_str(r.get("cab"), uppercase=True),
            clean_str(r.get("r_f"), uppercase=True),
            clean_str(r.get("type_toko"), uppercase=True),
            clean_str(r.get("modul_coffee"), uppercase=True),
            clean_str(r.get("lokasi_corporate"), uppercase=True),
            clean_str(r.get("bentuk_bangunan"), uppercase=True),
            clean_str(r.get("provinsi"), uppercase=True),
            clean_str(r.get("kab_kota"), uppercase=True),
            clean_str(r.get("nama_kota_kab"), uppercase=True),
            clean_str(r.get("kec"), uppercase=True),
            clean_str(r.get("kel"), uppercase=True),
            clean_str(r.get("koordinat_lokasi")),
            clean_str(r.get("domain"), uppercase=True),
            clean_str(r.get("ilc"), uppercase=True),
            clean_decimal(r.get("investasi")),
            clean_decimal(r.get("spd")),
            clean_int(r.get("std")),
            clean_decimal(r.get("apc")),
            clean_decimal(r.get("margin")),
            clean_str(r.get("coding")),
            clean_str(r.get("spl"), uppercase=True),
            clean_str(r.get("legalitas"), uppercase=True),
            clean_str(r.get("pra_proposal"), uppercase=True),
            clean_str(r.get("progres_proposal")),
            clean_str(r.get("tahapan_2"), uppercase=True),
            clean_str(r.get("bulan_go"), uppercase=True),
            clean_int(r.get("tahun")),
            clean_date(r.get("tgl_dapat_ulok")),
            clean_date(r.get("tgl_estimasi_go")),
            clean_date(r.get("tgl_realisasi_go")),
            clean_str(r.get("col_118"), uppercase=True),
            clean_str(r.get("keterangan")),
            clean_str(r.get("nama_svy_finder_1"), uppercase=True),
            clean_str(r.get("nama_spv_finder"), uppercase=True),
            clean_str(r.get("nama_analis_sewa_1"), uppercase=True),
            clean_str(r.get("nama_manager"), uppercase=True),
        )

        if kode_ulok:
            keyed_records[kode_ulok] = row_tuple
        else:
            unkeyed_records.append(row_tuple)

    insert_cols = """
        kode_ulok, kode_gm, kode_toko, nama_toko, reg, loc_sm, rlm, locam,
        kode_dc, cab, r_f, type_toko, modul_coffee, lokasi_corporate, bentuk_bangunan,
        provinsi, kab_kota, nama_kota_kab, kec, kel, koordinat_lokasi, domain, ilc,
        investasi, spd, std, apc, margin, coding, spl, legalitas, pra_proposal,
        progres_proposal, tahapan, bulan_go, tahun, tgl_dapat_ulok, tgl_estimasi_go,
        tgl_realisasi_go, on_off_gm, keterangan, nama_svy_finder_1, nama_spv_finder,
        nama_analis_sewa_1, nama_manager, updated_at
    """
    tpl = "(" + ", ".join(["%s"] * 45) + ", NOW())"

    if keyed_records:
        execute_values(
            cur,
            f"""
            INSERT INTO public.ebt ({insert_cols})
            VALUES %s
            ON CONFLICT (kode_ulok) WHERE kode_ulok IS NOT NULL DO UPDATE SET
                kode_gm = EXCLUDED.kode_gm,
                kode_toko = COALESCE(EXCLUDED.kode_toko, public.ebt.kode_toko),
                nama_toko = EXCLUDED.nama_toko,
                reg = EXCLUDED.reg,
                loc_sm = EXCLUDED.loc_sm,
                rlm = EXCLUDED.rlm,
                locam = EXCLUDED.locam,
                kode_dc = EXCLUDED.kode_dc,
                cab = EXCLUDED.cab,
                r_f = EXCLUDED.r_f,
                type_toko = EXCLUDED.type_toko,
                modul_coffee = EXCLUDED.modul_coffee,
                lokasi_corporate = EXCLUDED.lokasi_corporate,
                bentuk_bangunan = EXCLUDED.bentuk_bangunan,
                provinsi = EXCLUDED.provinsi,
                kab_kota = EXCLUDED.kab_kota,
                nama_kota_kab = EXCLUDED.nama_kota_kab,
                kec = EXCLUDED.kec,
                kel = EXCLUDED.kel,
                koordinat_lokasi = EXCLUDED.koordinat_lokasi,
                domain = EXCLUDED.domain,
                ilc = EXCLUDED.ilc,
                investasi = EXCLUDED.investasi,
                spd = EXCLUDED.spd,
                std = EXCLUDED.std,
                apc = EXCLUDED.apc,
                margin = EXCLUDED.margin,
                coding = EXCLUDED.coding,
                spl = EXCLUDED.spl,
                legalitas = EXCLUDED.legalitas,
                pra_proposal = EXCLUDED.pra_proposal,
                progres_proposal = EXCLUDED.progres_proposal,
                tahapan = EXCLUDED.tahapan,
                bulan_go = EXCLUDED.bulan_go,
                tahun = EXCLUDED.tahun,
                tgl_dapat_ulok = EXCLUDED.tgl_dapat_ulok,
                tgl_estimasi_go = EXCLUDED.tgl_estimasi_go,
                tgl_realisasi_go = EXCLUDED.tgl_realisasi_go,
                on_off_gm = EXCLUDED.on_off_gm,
                keterangan = EXCLUDED.keterangan,
                nama_svy_finder_1 = EXCLUDED.nama_svy_finder_1,
                nama_spv_finder = EXCLUDED.nama_spv_finder,
                nama_analis_sewa_1 = EXCLUDED.nama_analis_sewa_1,
                nama_manager = EXCLUDED.nama_manager,
                updated_at = NOW();
            """,
            list(keyed_records.values()),
            template=tpl,
            page_size=500,
        )

    # Baris EBT yang belum memiliki kode_ulok disegarkan secara idempoten
    cur.execute("DELETE FROM public.ebt WHERE kode_ulok IS NULL;")
    if unkeyed_records:
        execute_values(
            cur,
            f"INSERT INTO public.ebt ({insert_cols}) VALUES %s;",
            unkeyed_records,
            template=tpl,
            page_size=500,
        )

    return len(keyed_records) + len(unkeyed_records), skipped


def run_sync(target: str = "all", triggered_by: str = "scheduler", schedule_mode: str | None = None) -> dict:
    sa_json, db_uri = resolve_runtime_credentials()
    gm_sheet_id = os.getenv("SPREADSHEET_GM_ID", DEFAULT_GM_SHEET_ID).strip()
    gm_tab = os.getenv("SPREADSHEET_GM_TAB", DEFAULT_GM_TAB).strip()

    ulok_sheet_id = os.getenv("SPREADSHEET_BANK_ULOK_ID", "").strip()
    ulok_tab = os.getenv("SPREADSHEET_BANK_ULOK_TAB", DEFAULT_ULOK_TAB).strip()

    ebt_sheet_id = os.getenv("SPREADSHEET_EBT_ID", DEFAULT_EBT_SHEET_ID).strip()
    ebt_tab = os.getenv("SPREADSHEET_EBT_TAB", DEFAULT_EBT_TAB).strip()

    mode = schedule_mode or detect_schedule_mode()
    started_at = datetime.now(timezone.utc)
    rejected_rows: list[dict] = []
    notes_list: list[str] = []

    gm_upserted = gm_skipped = 0
    ulok_upserted = ulok_skipped = 0
    ebt_upserted = ebt_skipped = 0

    gc = get_gspread_client(sa_json)
    conn = psycopg2.connect(db_uri)
    cur = conn.cursor()

    try:
        if target in {"all", "gm"}:
            df_gm = parse_gm_dataframe(gc, gm_sheet_id, gm_tab)
            gm_upserted, gm_skipped = sync_gm(cur, df_gm, rejected_rows)
            notes_list.append(f"GM({gm_tab}): {gm_upserted} upserted")

        if target in {"all", "bank_ulok"}:
            if ulok_sheet_id:
                df_ulok = parse_bank_ulok_dataframe(gc, ulok_sheet_id, ulok_tab)
                ulok_upserted, ulok_skipped = sync_bank_ulok(cur, df_ulok, rejected_rows)
                notes_list.append(f"BANK_ULOK({ulok_tab}): {ulok_upserted} upserted")
            else:
                notes_list.append("BANK_ULOK dilewati (SPREADSHEET_BANK_ULOK_ID belum diset)")

        if target in {"all", "ebt"}:
            df_ebt = parse_ebt_dataframe(gc, ebt_sheet_id, ebt_tab)
            ebt_upserted, ebt_skipped = sync_ebt(cur, df_ebt, rejected_rows)
            notes_list.append(f"EBT({ebt_tab}): {ebt_upserted} upserted")

        finished_at = datetime.now(timezone.utc)
        batch_status = "partial" if rejected_rows else "success"
        notes_str = f"[target={target}] " + " | ".join(notes_list)

        cur.execute(
            """
            INSERT INTO public.sync_batch_log (
                started_at, finished_at, triggered_by, schedule_mode, status,
                gm_upserted, gm_skipped, ulok_upserted, ulok_skipped,
                ebt_upserted, ebt_skipped, rejected_rows, notes
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s::jsonb, %s);
            """,
            (
                started_at,
                finished_at,
                triggered_by,
                mode,
                batch_status,
                gm_upserted,
                gm_skipped,
                ulok_upserted,
                ulok_skipped,
                ebt_upserted,
                ebt_skipped,
                json.dumps(rejected_rows[:100]),
                notes_str,
            ),
        )
        conn.commit()
        summary = {
            "status": batch_status,
            "target": target,
            "gm_upserted": gm_upserted,
            "gm_skipped": gm_skipped,
            "ulok_upserted": ulok_upserted,
            "ulok_skipped": ulok_skipped,
            "ebt_upserted": ebt_upserted,
            "ebt_skipped": ebt_skipped,
            "notes": notes_str,
        }
        print("✅ Mirroring Selesai:", json.dumps(summary))
        return summary

    except Exception as exc:
        conn.rollback()
        try:
            cur.execute(
                """
                INSERT INTO public.sync_batch_log (
                    started_at, finished_at, triggered_by, schedule_mode, status, notes
                )
                VALUES (%s, %s, %s, %s, 'failed', %s);
                """,
                (started_at, datetime.now(timezone.utc), triggered_by, mode, f"[target={target}] ERROR: {exc}"),
            )
            conn.commit()
        except Exception:
            pass
        raise
    finally:
        cur.close()
        conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Mirror Google Sheets Master Buka Toko ke Supabase")
    parser.add_argument("--target", choices=["all", "gm", "bank_ulok", "ebt"], default=os.getenv("SYNC_TARGET", "all"))
    parser.add_argument("--triggered-by", default=os.getenv("TRIGGERED_BY", "scheduler"))
    parser.add_argument("--schedule-mode", default=os.getenv("SCHEDULE_MODE", ""))
    args = parser.parse_args()

    run_sync(
        target=args.target,
        triggered_by=args.triggered_by,
        schedule_mode=args.schedule_mode or None,
    )

