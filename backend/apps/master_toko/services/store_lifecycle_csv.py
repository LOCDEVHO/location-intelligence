"""
ETL Service bulk upload CSV untuk siklus hidup master toko pada master_toko_db:
- Tahap 1 (Extract)  : Baca CSV (auto delimiter) & buang baris kosong ekor Excel.
- Tahap 2 (Validate) : Validasi kolom wajib & pemisahan baris invalid vs duplikat eksisting.
- Tahap 3 (Transform): Coerce tipe data (int, decimal, date, lat/lon), resolve branch_id, & generate loc_id.
- Tahap 4 (Load)     : Transaksi atomik ke store_location & store_profile.
"""
from __future__ import annotations

import csv
import re
from datetime import date
from decimal import Decimal, InvalidOperation
from typing import Any

import pandas as pd
from django.db import connections, transaction

from apps.accounts.models import User
from apps.master_toko.services.bulk_csv_updater import _excel_col_to_idx

PROFILE_INHERITABLE_COLS = [
    "branch_name",
    "dc",
    "store_name",
    "store_format",
    "class",
    "subclass",
    "domain",
    "subdomain",
    "socioclass",
    "store_type",
    "modis",
    "cooler",
    "spdrab",
    "spdrab_dry",
    "spdrab_coffee",
    "spdrab_noncoffee",
    "tglbuka",
    "tglpkm",
    "tgltutup",
    "tokobaru",
    "tokotutup",
    "mutasiin",
    "mutasiout",
    "bentuk_bangunan",
    "area_digunakan",
    "daya_listrik_watt",
    "jumlah_lantai",
    "lebar_tanah_m",
    "panjang_tanah_m",
    "luas_tanah_m2",
    "lebar_bangunan_m",
    "panjang_bangunan_m",
    "luas_bangunan_m2",
    "lebar_sales_area_m",
    "panjang_sales_area_m",
    "luas_sales_area_m2",
    "luas_gudang_m2",
    "luas_parkir_m2",
]

INT_PROFILE_COLS = {"modis", "cooler", "daya_listrik_watt", "jumlah_lantai"}
DECIMAL_PROFILE_COLS = {
    "spdrab",
    "spdrab_dry",
    "spdrab_coffee",
    "spdrab_noncoffee",
    "lebar_tanah_m",
    "panjang_tanah_m",
    "luas_tanah_m2",
    "lebar_bangunan_m",
    "panjang_bangunan_m",
    "luas_bangunan_m2",
    "lebar_sales_area_m",
    "panjang_sales_area_m",
    "luas_sales_area_m2",
    "luas_gudang_m2",
    "luas_parkir_m2",
}
DATE_PROFILE_COLS = {"tglbuka", "tglpkm", "tgltutup", "tokobaru", "tokotutup", "mutasiin", "mutasiout"}
NULL_TOKENS = {"", "nan", "none", "null", "na", "n/a", "-", "–", "—"}


# ==============================================================================
# TAHAP 1: EXTRACT (Baca CSV & Buang Baris Kosong Ekor Excel)
# ==============================================================================
def _extract_csv_dataframe(uploaded_file) -> pd.DataFrame:
    uploaded_file.seek(0)
    raw_bytes = uploaded_file.read()
    try:
        text = raw_bytes.decode("utf-8-sig")
    except UnicodeDecodeError:
        text = raw_bytes.decode("latin-1")

    sample = "\n".join(text.splitlines()[:5])
    sep = ","
    try:
        dialect = csv.Sniffer().sniff(sample, delimiters=";,\t|")
        sep = dialect.delimiter
    except csv.Error:
        first_line = text.splitlines()[0] if text.splitlines() else ""
        if first_line.count(";") > first_line.count(","):
            sep = ";"
        elif first_line.count("\t") > first_line.count(","):
            sep = "\t"

    uploaded_file.seek(0)
    df = pd.read_csv(
        uploaded_file,
        sep=sep,
        dtype=str,
        keep_default_na=False,
        encoding="utf-8-sig",
        encoding_errors="replace",
    )
    if df.empty:
        return df

    # Simpan nomor baris asli di file CSV (baris 1 = header, data mulai baris 2)
    df["_csv_row"] = range(2, len(df) + 2)

    # Buang baris yang seluruh kolomnya kosong (ekor kosong hasil export Excel)
    data_cols = [c for c in df.columns if c != "_csv_row"]
    non_empty_mask = df[data_cols].apply(
        lambda row: any(str(v).strip().lower() not in NULL_TOKENS for v in row),
        axis=1,
    )
    return df[non_empty_mask].reset_index(drop=True)


# ==============================================================================
# TAHAP 2 & 3: CLEAN & TRANSFORM HELPERS
# ==============================================================================
def _clean_str(val: Any, uppercase: bool = False) -> str | None:
    if val is None:
        return None
    s = str(val).strip()
    if s.lower() in NULL_TOKENS:
        return None
    return s.upper() if uppercase else s


def _clean_int(val: Any) -> int | None:
    s = _clean_str(val)
    if s is None:
        return None
    cleaned = re.sub(r"[^\d\-]", "", s.split(".")[0].split(",")[0])
    if not cleaned or cleaned == "-":
        return None
    try:
        return int(cleaned)
    except ValueError:
        return None


def _clean_decimal(val: Any) -> Decimal | None:
    s = _clean_str(val)
    if s is None:
        return None
    s = (
        s.replace("\u2212", "-")
        .replace("\u2013", "-")
        .replace("\u2014", "-")
        .replace("Rp", "")
        .replace("rp", "")
        .replace(" ", "")
    )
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


def _clean_date(val: Any) -> date | None:
    s = _clean_str(val)
    if s is None:
        return None
    parsed = pd.to_datetime(s, format="ISO8601", errors="coerce")
    if pd.isna(parsed):
        parsed = pd.to_datetime(s, errors="coerce", dayfirst=True)
    if pd.isna(parsed):
        parsed = pd.to_datetime(s, errors="coerce")
    if pd.isna(parsed):
        return None
    return parsed.date()


def _coerce_profile_field(col_name: str, raw_val: Any) -> Any:
    if col_name in INT_PROFILE_COLS:
        return _clean_int(raw_val)
    if col_name in DECIMAL_PROFILE_COLS:
        return _clean_decimal(raw_val)
    if col_name in DATE_PROFILE_COLS:
        return _clean_date(raw_val)
    uppercase = col_name in {
        "branch_name",
        "dc",
        "store_name",
        "store_format",
        "class",
        "subclass",
        "domain",
        "subdomain",
        "socioclass",
        "store_type",
    }
    return _clean_str(raw_val, uppercase=uppercase)


def _extract_col_series(df: pd.DataFrame, col_letter: str | None) -> list[str | None]:
    data_col_count = len([c for c in df.columns if c != "_csv_row"])
    if not col_letter or not col_letter.strip():
        return [None] * len(df)
    idx = _excel_col_to_idx(col_letter)
    if idx < 0 or idx >= data_col_count:
        raise ValueError(
            f"Huruf kolom '{col_letter.upper()}' (kolom ke-{idx + 1}) melebihi jumlah kolom CSV ({data_col_count} kolom)."
        )
    return df.iloc[:, idx].tolist()


def _parse_lat_lon(lat_raw: Any, lon_raw: Any) -> tuple[float | None, float | None]:
    lat_s = _clean_str(lat_raw)
    lon_s = _clean_str(lon_raw)
    if lat_s and not lon_s and "," in lat_s:
        parts = [p.strip() for p in lat_s.split(",")]
        if len(parts) == 2:
            lat_s, lon_s = parts[0], parts[1]
    if not lat_s or not lon_s:
        return None, None
    try:
        lat = float(lat_s.replace(",", "."))
        lon = float(lon_s.replace(",", "."))
        if -90.0 <= lat <= 90.0 and -180.0 <= lon <= 180.0:
            return lat, lon
    except ValueError:
        pass
    return None, None


def _get_next_loc_id_generator(cursor):
    cursor.execute(
        """
        SELECT
            COALESCE(MAX(SUBSTRING(TRIM(loc_id) FROM '^LOC_([0-9]+)$')::BIGINT), 0),
            COALESCE(MAX(LENGTH(SUBSTRING(TRIM(loc_id) FROM '^LOC_([0-9]+)$'))), 5)
        FROM store_location
        WHERE TRIM(loc_id) ~ '^LOC_[0-9]+$'
        """
    )
    row = cursor.fetchone()
    max_num = (row[0] if row else 0) or 0
    pad_len = max(int((row[1] if (row and len(row) > 1) else 5) or 5), 5)
    counter = int(max_num)

    def next_id() -> str:
        nonlocal counter
        while True:
            counter += 1
            candidate = f"LOC_{str(counter).zfill(pad_len)}"
            cursor.execute("SELECT 1 FROM store_location WHERE TRIM(loc_id) = %s LIMIT 1", [candidate])
            try:
                exists = cursor.fetchone()
            except StopIteration:
                exists = None
            if exists is None:
                return candidate

    return next_id


def _build_branch_resolver(cursor) -> tuple[dict[str, str], dict[str, str]]:
    cursor.execute("SELECT TRIM(branch_id), TRIM(name) FROM branch")
    resolver: dict[str, str] = {}
    branch_names: dict[str, str] = {}

    for raw_id, raw_name in cursor.fetchall():
        if not raw_id:
            continue
        cid = str(raw_id).strip().upper()
        cname = str(raw_name or cid).strip().upper()
        branch_names[cid] = cname

        resolver[cid] = cid
        resolver[re.sub(r"\s+", "", cid)] = cid
        if cname:
            resolver[cname] = cid
            resolver[re.sub(r"\s+", "", cname)] = cid

    if "BIA" in branch_names:
        resolver.setdefault("BIK", "BIA")
    if "GTO" in branch_names:
        resolver.setdefault("GTS", "GTO")

    return resolver, branch_names


# ==============================================================================
# PIPELINE 1: UPLOAD TOKO BARU (Extract -> Validate -> Transform -> Load)
# ==============================================================================
def process_new_store_csv(
    uploaded_file,
    col_map: dict[str, str | None],
    user: User,
) -> dict:
    # 1. EXTRACT
    df = _extract_csv_dataframe(uploaded_file)
    if df.empty:
        raise ValueError("File CSV kosong (tidak ada baris data terisi di bawah header).")

    csv_rows = df["_csv_row"].tolist()
    kdtk_vals = _extract_col_series(df, col_map.get("col_kdtk"))
    branch_vals = _extract_col_series(df, col_map.get("col_branch_id"))
    store_name_vals = _extract_col_series(df, col_map.get("col_store_name"))

    loc_fields = ["province", "regency", "district", "village"]
    loc_series = {f: _extract_col_series(df, col_map.get(f"col_{f}")) for f in loc_fields}
    lat_series = _extract_col_series(df, col_map.get("col_latitude"))
    lon_series = _extract_col_series(df, col_map.get("col_longitude"))

    prof_series = {
        col: _extract_col_series(df, col_map.get(f"col_{col}"))
        for col in PROFILE_INHERITABLE_COLS
        if col != "store_name"
    }

    inserted_stores: list[dict] = []
    skipped_existing_kdtk: list[str] = []
    skipped_reasons: list[str] = []
    skipped_invalid_rows = 0

    # 2, 3, 4. VALIDATE -> TRANSFORM -> LOAD
    with transaction.atomic(using="master_toko_db"):
        with connections["master_toko_db"].cursor() as cursor:
            cursor.execute("SELECT TRIM(UPPER(kdtk)) FROM store_profile")
            existing_kdtks = {str(r[0]).strip().upper() for r in cursor.fetchall() if r[0]}

            branch_resolver, branch_names = _build_branch_resolver(cursor)
            generate_loc_id = _get_next_loc_id_generator(cursor)

            for i in range(len(df)):
                csv_row_num = csv_rows[i]
                kdtk = _clean_str(kdtk_vals[i], uppercase=True)
                raw_branch = _clean_str(branch_vals[i], uppercase=True)
                store_name = _clean_str(store_name_vals[i], uppercase=True)

                # Skip jika baris merupakan pengulangan header di tengah file
                if kdtk and ("KDTK" in kdtk or kdtk in {"KODE_TOKO", "KODE TOKO"}):
                    continue

                if not kdtk or not raw_branch or not store_name:
                    skipped_invalid_rows += 1
                    if len(skipped_reasons) < 15:
                        skipped_reasons.append(
                            f"Baris {csv_row_num}: KDTK/Cabang/Nama Toko kosong (kdtk={kdtk!r}, cab={raw_branch!r}, nama={store_name!r})."
                        )
                    continue

                if len(kdtk) > 20:
                    raise ValueError(
                        f"Baris {csv_row_num}: nilai KDTK '{kdtk[:30]}...' terlalu panjang (>20 karakter). "
                        f"Periksa pemetaan kolom KDTK."
                    )

                canonical_branch_id = branch_resolver.get(raw_branch) or branch_resolver.get(
                    re.sub(r"\s+", "", raw_branch)
                )
                if not canonical_branch_id:
                    skipped_invalid_rows += 1
                    if len(skipped_reasons) < 15:
                        skipped_reasons.append(
                            f"Baris {csv_row_num} ({kdtk}): kode/nama cabang '{raw_branch}' tidak terdaftar di tabel branch."
                        )
                    continue

                if kdtk in existing_kdtks:
                    skipped_existing_kdtk.append(kdtk)
                    continue

                # TRANSFORM
                loc_id = generate_loc_id()
                province = _clean_str(loc_series["province"][i], uppercase=True)
                regency = _clean_str(loc_series["regency"][i], uppercase=True)
                district = _clean_str(loc_series["district"][i], uppercase=True)
                village = _clean_str(loc_series["village"][i], uppercase=True)
                lat, lon = _parse_lat_lon(lat_series[i], lon_series[i])

                # LOAD store_location
                if lat is not None and lon is not None:
                    cursor.execute(
                        """
                        INSERT INTO store_location (
                            loc_id, branch_id, province, regency, district, village,
                            coordinate, status, created_at, created_by_id, updated_by_id, updated_at
                        ) VALUES (
                            %s, %s, %s, %s, %s, %s,
                            ST_SetSRID(ST_MakePoint(%s, %s), 4326)::geography,
                            'ACTIVE', NOW(), %s, %s, NOW()
                        )
                        """,
                        [
                            loc_id,
                            canonical_branch_id,
                            province,
                            regency,
                            district,
                            village,
                            lon,
                            lat,
                            user.nik,
                            user.nik,
                        ],
                    )
                else:
                    cursor.execute(
                        """
                        INSERT INTO store_location (
                            loc_id, branch_id, province, regency, district, village,
                            coordinate, status, created_at, created_by_id, updated_by_id, updated_at
                        ) VALUES (
                            %s, %s, %s, %s, %s, %s,
                            NULL, 'ACTIVE', NOW(), %s, %s, NOW()
                        )
                        """,
                        [loc_id, canonical_branch_id, province, regency, district, village, user.nik, user.nik],
                    )

                # TRANSFORM & LOAD store_profile
                prof_payload: dict[str, Any] = {
                    "kdtk": kdtk,
                    "loc_id": loc_id,
                    "store_name": store_name,
                    "is_current": True,
                    "predecessor": None,
                    "created_by_id": user.nik,
                    "updated_by_id": user.nik,
                }
                for col, vals in prof_series.items():
                    prof_payload[col] = _coerce_profile_field(col, vals[i])

                if not prof_payload.get("branch_name"):
                    prof_payload["branch_name"] = branch_names.get(canonical_branch_id, canonical_branch_id)

                cols = list(prof_payload.keys()) + ["created_at", "updated_at"]
                placeholders = ["%s"] * len(prof_payload) + ["NOW()", "NOW()"]
                sql_cols = ", ".join(f'"{c}"' for c in cols)
                sql_vals = ", ".join(placeholders)

                cursor.execute(
                    f"INSERT INTO store_profile ({sql_cols}) VALUES ({sql_vals})",
                    list(prof_payload.values()),
                )

                existing_kdtks.add(kdtk)
                inserted_stores.append({"kdtk": kdtk, "loc_id": loc_id, "store_name": store_name})

    # Jika tidak ada toko baru masuk karena ada error validasi (bukan sekadar KDTK sudah ada)
    if not inserted_stores and not skipped_existing_kdtk and skipped_reasons:
        raise ValueError("Tidak ada baris yang valid. Penyebab: " + " | ".join(skipped_reasons[:5]))

    return {
        "rows_in_csv": len(df),
        "inserted_count": len(inserted_stores),
        "skipped_existing_count": len(skipped_existing_kdtk),
        "skipped_existing_kdtk": skipped_existing_kdtk[:30],
        "skipped_invalid_rows": skipped_invalid_rows,
        "skipped_reasons": skipped_reasons,
        "sample_inserted": inserted_stores[:15],
    }


# ==============================================================================
# PIPELINE 2: UPLOAD TOKO TUTUP PERMANEN (Extract -> Validate -> Transform -> Load)
# ==============================================================================
def process_close_store_csv(
    uploaded_file,
    col_kdtk: str,
    col_tgltutup: str | None,
    col_tokotutup: str | None,
    user: User,
) -> dict:
    df = _extract_csv_dataframe(uploaded_file)
    if df.empty:
        raise ValueError("File CSV kosong (tidak ada baris data terisi di bawah header).")

    csv_rows = df["_csv_row"].tolist()
    kdtk_vals = _extract_col_series(df, col_kdtk)
    tgltutup_vals = _extract_col_series(df, col_tgltutup)
    tokotutup_vals = _extract_col_series(df, col_tokotutup)

    updated_count = 0
    not_found_kdtk: list[str] = []
    skipped_reasons: list[str] = []
    skipped_invalid_rows = 0
    actor_nik = getattr(user, "nik", None)

    with transaction.atomic(using="master_toko_db"):
        with connections["master_toko_db"].cursor() as cursor:
            for i in range(len(df)):
                csv_row_num = csv_rows[i]
                kdtk = _clean_str(kdtk_vals[i], uppercase=True)
                if not kdtk:
                    skipped_invalid_rows += 1
                    continue

                if kdtk in {"KDTK", "KODE_TOKO", "KODE TOKO"}:
                    continue

                if len(kdtk) > 20:
                    raise ValueError(
                        f"Baris {csv_row_num}: nilai KDTK '{kdtk[:30]}...' terlalu panjang (>20 karakter). "
                        f"Periksa huruf kolom KDTK atau pemisah (delimiter) CSV."
                    )

                cursor.execute(
                    "SELECT TRIM(loc_id) FROM store_profile WHERE TRIM(UPPER(kdtk)) = %s LIMIT 1",
                    [kdtk],
                )
                row = cursor.fetchone()
                if not row or not row[0]:
                    not_found_kdtk.append(kdtk)
                    if len(skipped_reasons) < 15:
                        skipped_reasons.append(f"Baris {csv_row_num}: KDTK '{kdtk}' tidak ditemukan di store_profile.")
                    continue

                loc_id = str(row[0]).strip()
                cursor.execute(
                    """
                    UPDATE store_location
                    SET status = 'INACTIVE',
                        updated_by_id = %s,
                        updated_at = NOW()
                    WHERE TRIM(loc_id) = %s
                    """,
                    [actor_nik, loc_id],
                )

                tgltutup = _clean_date(tgltutup_vals[i])
                tokotutup = _clean_date(tokotutup_vals[i])
                if tgltutup or tokotutup:
                    cursor.execute(
                        """
                        UPDATE store_profile
                        SET tgltutup = COALESCE(%s, tgltutup),
                            tokotutup = COALESCE(%s, tokotutup),
                            updated_by_id = %s,
                            updated_at = NOW()
                        WHERE TRIM(UPPER(kdtk)) = %s
                        """,
                        [tgltutup, tokotutup, actor_nik, kdtk],
                    )

                updated_count += 1

    if updated_count == 0 and not_found_kdtk:
        raise ValueError(
            f"Tidak ada toko yang diperbarui karena {len(not_found_kdtk)} KDTK tidak ditemukan di database "
            f"(contoh: {', '.join(not_found_kdtk[:5])})."
        )

    return {
        "rows_in_csv": len(df),
        "updated_count": updated_count,
        "not_found_count": len(not_found_kdtk),
        "not_found_kdtk": not_found_kdtk[:30],
        "skipped_invalid_rows": skipped_invalid_rows,
        "skipped_reasons": skipped_reasons,
    }


# ==============================================================================
# PIPELINE 3: UPLOAD MUTASI / PERGANTIAN KDTK (Extract -> Validate -> Transform -> Load)
# ==============================================================================
def process_mutate_store_csv(
    uploaded_file,
    col_map: dict[str, str | None],
    user: User,
) -> dict:
    df = _extract_csv_dataframe(uploaded_file)
    if df.empty:
        raise ValueError("File CSV kosong (tidak ada baris data terisi di bawah header).")

    csv_rows = df["_csv_row"].tolist()
    old_kdtk_vals = _extract_col_series(df, col_map.get("col_kdtk_old"))
    new_kdtk_vals = _extract_col_series(df, col_map.get("col_kdtk_new"))

    prof_series = {
        col: _extract_col_series(df, col_map.get(f"col_{col}"))
        for col in PROFILE_INHERITABLE_COLS
    }

    mutated_items: list[dict] = []
    not_found_old_kdtk: list[str] = []
    skipped_reasons: list[str] = []
    skipped_invalid_rows = 0
    actor_nik = getattr(user, "nik", None)

    select_cols_sql = ", ".join(f'"{c}"' for c in PROFILE_INHERITABLE_COLS)

    with transaction.atomic(using="master_toko_db"):
        with connections["master_toko_db"].cursor() as cursor:
            for i in range(len(df)):
                csv_row_num = csv_rows[i]
                kdtk_old = _clean_str(old_kdtk_vals[i], uppercase=True)
                kdtk_new = _clean_str(new_kdtk_vals[i], uppercase=True)

                if kdtk_old in {"KDTK", "KDTK_OLD", "KDTK LAMA"}:
                    continue

                if not kdtk_old or not kdtk_new or kdtk_old == kdtk_new:
                    skipped_invalid_rows += 1
                    if len(skipped_reasons) < 15:
                        skipped_reasons.append(
                            f"Baris {csv_row_num}: KDTK Lama/Baru kosong atau identik (old={kdtk_old!r}, new={kdtk_new!r})."
                        )
                    continue

                if len(kdtk_old) > 20 or len(kdtk_new) > 20:
                    raise ValueError(
                        f"Baris {csv_row_num}: panjang KDTK melebihi 20 karakter (old='{kdtk_old[:25]}', new='{kdtk_new[:25]}'). "
                        f"Periksa huruf kolom atau pemisah (delimiter) CSV."
                    )

                cursor.execute(
                    f"""
                    SELECT TRIM(loc_id), {select_cols_sql}
                    FROM store_profile
                    WHERE TRIM(UPPER(kdtk)) = %s
                    LIMIT 1
                    """,
                    [kdtk_old],
                )
                old_row = cursor.fetchone()
                if not old_row or not old_row[0]:
                    not_found_old_kdtk.append(kdtk_old)
                    if len(skipped_reasons) < 15:
                        skipped_reasons.append(f"Baris {csv_row_num}: KDTK Lama '{kdtk_old}' tidak ditemukan di store_profile.")
                    continue

                loc_id = str(old_row[0]).strip()
                old_attrs = dict(zip(PROFILE_INHERITABLE_COLS, old_row[1:]))

                mutasiout_csv = _clean_date(prof_series["mutasiout"][i]) if "mutasiout" in prof_series else None
                cursor.execute(
                    """
                    UPDATE store_profile
                    SET is_current = FALSE,
                        mutasiout = COALESCE(%s, mutasiout),
                        updated_by_id = %s,
                        updated_at = NOW()
                    WHERE TRIM(UPPER(kdtk)) = %s
                    """,
                    [mutasiout_csv, actor_nik, kdtk_old],
                )

                new_payload: dict[str, Any] = {
                    "kdtk": kdtk_new,
                    "loc_id": loc_id,
                    "predecessor": kdtk_old,
                    "is_current": True,
                    "created_by_id": actor_nik,
                    "updated_by_id": actor_nik,
                }
                for col in PROFILE_INHERITABLE_COLS:
                    csv_val = _coerce_profile_field(col, prof_series[col][i])
                    new_payload[col] = csv_val if csv_val is not None else old_attrs.get(col)

                cursor.execute(
                    "SELECT 1 FROM store_profile WHERE TRIM(UPPER(kdtk)) = %s LIMIT 1",
                    [kdtk_new],
                )
                already_exists = cursor.fetchone() is not None

                if already_exists:
                    update_cols = [c for c in new_payload.keys() if c not in {"kdtk", "created_by_id"}]
                    set_clause = ", ".join(f'"{c}" = %s' for c in update_cols) + ", updated_at = NOW()"
                    cursor.execute(
                        f'UPDATE store_profile SET {set_clause} WHERE TRIM(UPPER(kdtk)) = %s',
                        [new_payload[c] for c in update_cols] + [kdtk_new],
                    )
                else:
                    cols = list(new_payload.keys()) + ["created_at", "updated_at"]
                    placeholders = ["%s"] * len(new_payload) + ["NOW()", "NOW()"]
                    sql_cols = ", ".join(f'"{c}"' for c in cols)
                    sql_vals = ", ".join(placeholders)
                    cursor.execute(
                        f"INSERT INTO store_profile ({sql_cols}) VALUES ({sql_vals})",
                        list(new_payload.values()),
                    )

                mutated_items.append(
                    {
                        "kdtk_old": kdtk_old,
                        "kdtk_new": kdtk_new,
                        "loc_id": loc_id,
                        "store_name": new_payload.get("store_name"),
                    }
                )

    if not mutated_items and (not_found_old_kdtk or skipped_reasons):
        detail_msg = " | ".join(skipped_reasons[:5])
        raise ValueError(f"Tidak ada baris mutasi yang berhasil diproses. Penyebab: {detail_msg}")

    return {
        "rows_in_csv": len(df),
        "mutated_count": len(mutated_items),
        "not_found_old_count": len(not_found_old_kdtk),
        "not_found_old_kdtk": not_found_old_kdtk[:30],
        "skipped_invalid_rows": skipped_invalid_rows,
        "skipped_reasons": skipped_reasons,
        "sample_mutated": mutated_items[:15],
    }
