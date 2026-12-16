from __future__ import annotations

import re
from datetime import date
from decimal import Decimal, InvalidOperation
from typing import Any

import pandas as pd

from apps.master_toko.services.bulk_csv_updater import _excel_col_to_idx

PROFILE_INHERITABLE_COLS = [
    "branch_name", "dc", "store_name", "store_format", "class", "subclass",
    "domain", "subdomain", "socioclass", "store_type", "modis", "cooler",
    "spdrab", "spdrab_dry", "spdrab_coffee", "spdrab_noncoffee",
    "tglbuka", "tglpkm", "tgltutup", "tokobaru", "tokotutup",
    "mutasiin", "mutasiout", "bentuk_bangunan", "area_digunakan",
    "daya_listrik_watt", "jumlah_lantai",
    "lebar_tanah_m", "panjang_tanah_m", "luas_tanah_m2",
    "lebar_bangunan_m", "panjang_bangunan_m", "luas_bangunan_m2",
    "lebar_sales_area_m", "panjang_sales_area_m", "luas_sales_area_m2",
    "luas_gudang_m2", "luas_parkir_m2",
]

INT_PROFILE_COLS = {"modis", "cooler", "daya_listrik_watt", "jumlah_lantai"}
DECIMAL_PROFILE_COLS = {
    "spdrab", "spdrab_dry", "spdrab_coffee", "spdrab_noncoffee",
    "lebar_tanah_m", "panjang_tanah_m", "luas_tanah_m2",
    "lebar_bangunan_m", "panjang_bangunan_m", "luas_bangunan_m2",
    "lebar_sales_area_m", "panjang_sales_area_m", "luas_sales_area_m2",
    "luas_gudang_m2", "luas_parkir_m2",
}
DATE_PROFILE_COLS = {"tglbuka", "tglpkm", "tgltutup", "tokobaru", "tokotutup", "mutasiin", "mutasiout"}


def extract_csv_dataframe(uploaded_file) -> pd.DataFrame:
    uploaded_file.seek(0)
    raw_bytes = uploaded_file.read()
    text = raw_bytes.decode("utf-8-sig", errors="replace")
    first_line = text.splitlines()[0] if text.splitlines() else ""
    sep = ";" if first_line.count(";") > first_line.count(",") else ","

    uploaded_file.seek(0)
    df = pd.read_csv(
        uploaded_file,
        sep=sep,
        dtype=str,
        keep_default_na=False,
        encoding="utf-8-sig",
        encoding_errors="replace",
    )
    df["_csv_row"] = range(2, len(df) + 2)
    return df


def clean_str(val: Any, uppercase: bool = False) -> str | None:
    if val is None:
        return None
    s = str(val).strip()
    if not s or s.lower() in {"nan", "none", "null", "na", "n/a", "-"}:
        return None
    return s.upper() if uppercase else s


def clean_int(val: Any) -> int | None:
    s = clean_str(val)
    if s is None:
        return None
    cleaned = re.sub(r"[^\d\-]", "", s.split(".")[0].split(",")[0])
    if not cleaned or cleaned == "-":
        return None
    try:
        return int(cleaned)
    except ValueError:
        return None


def clean_decimal(val: Any) -> Decimal | None:
    s = clean_str(val)
    if s is None:
        return None
    # Normalisasi karakter minus Unicode ke ASCII '-'
    s = (
        s.replace("\u2212", "-")
        .replace("\u2013", "-")
        .replace("\u2014", "-")
    )
    s = re.sub(r"(?i)rp\.?\s*", "", s).replace(" ", "")
    if s.startswith("(") and s.endswith(")"):
        s = "-" + s[1:-1].strip()

    if "," in s and "." in s:
        if s.rfind(",") > s.rfind("."):
            # Format Indonesia: 12.500.000,50
            s = s.replace(".", "").replace(",", ".")
        else:
            # Format US/Excel: 12,500,000.50
            s = s.replace(",", "")
    elif "," in s:
        # Jika koma lebih dari 1 (12,500,000) atau tepat 3 digit di belakang koma tunggal (12,500) -> pemisah ribuan
        if s.count(",") > 1 or re.match(r"^-?\d{1,3}(,\d{3})+$", s):
            s = s.replace(",", "")
        else:
            s = s.replace(",", ".")
    elif "." in s:
        # Jika titik lebih dari 1 (12.500.000) -> pemisah ribuan
        if s.count(".") > 1:
            s = s.replace(".", "")

    s = re.sub(r"[^0-9.\-]", "", s)
    if not s or s in {"-", "."}:
        return None
    try:
        return Decimal(s)
    except InvalidOperation:
        return None


def clean_date(val: Any) -> date | None:
    s = clean_str(val)
    if s is None:
        return None

    # 1. Prioritaskan format ISO YYYY-MM-DD (atau YYYY/MM/DD, dengan/tanpa timestamp)
    iso_match = re.match(r"^(\d{4})[-/](\d{1,2})[-/](\d{1,2})(?:[T\s].*)?$", s)
    if iso_match:
        yr, mo, dy = int(iso_match.group(1)), int(iso_match.group(2)), int(iso_match.group(3))
        try:
            return date(yr, mo, dy)
        except ValueError:
            return None

    # 2. Format lokal Indonesia DD/MM/YYYY atau DD-MM-YYYY
    dmy_match = re.match(r"^(\d{1,2})[-/](\d{1,2})[-/](\d{4})(?:[T\s].*)?$", s)
    if dmy_match:
        dy, mo, yr = int(dmy_match.group(1)), int(dmy_match.group(2)), int(dmy_match.group(3))
        try:
            return date(yr, mo, dy)
        except ValueError:
            return None

    # 3. Fallback umum (mis. 12 Nov 2026) tanpa membalik YYYY-MM-DD
    parsed = pd.to_datetime(s, errors="coerce", dayfirst=False)
    if pd.isna(parsed):
        return None
    return parsed.date()


def coerce_profile_field(col_name: str, raw_val: Any) -> Any:
    if col_name in INT_PROFILE_COLS:
        return clean_int(raw_val)
    if col_name in DECIMAL_PROFILE_COLS:
        return clean_decimal(raw_val)
    if col_name in DATE_PROFILE_COLS:
        return clean_date(raw_val)
    uppercase = col_name in {
        "branch_name", "dc", "store_name", "store_format", "class",
        "subclass", "domain", "subdomain", "socioclass", "store_type",
    }
    return clean_str(raw_val, uppercase=uppercase)


def extract_col_series(df: pd.DataFrame, col_letter: str | None) -> list[str | None]:
    if not col_letter or not col_letter.strip():
        return [None] * len(df)
    idx = _excel_col_to_idx(col_letter)
    if idx < 0 or idx >= df.shape[1]:
        raise ValueError(
            f"Huruf kolom '{col_letter.upper()}' (indeks {idx + 1}) melebihi jumlah kolom CSV ({df.shape[1]} kolom)."
        )
    return df.iloc[:, idx].tolist()


def parse_lat_lon(lat_raw: Any, lon_raw: Any) -> tuple[float | None, float | None]:
    """Mem-parsing koordinat latitude & longitude (termasuk format gabungan 'lat, lon')."""
    lat_s = clean_str(lat_raw)
    lon_s = clean_str(lon_raw)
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


def get_next_loc_id_generator(cursor):
    """Generator sekuensial loc_id baru berdasarkan angka terbesar di store_location."""
    cursor.execute(
        """
        SELECT COALESCE(
            MAX(NULLIF(REGEXP_REPLACE(loc_id, '[^0-9]', '', 'g'), '')::BIGINT),
            0
        )
        FROM store_location
        """
    )
    max_num = cursor.fetchone()[0] or 0

    cursor.execute("SELECT loc_id FROM store_location WHERE loc_id IS NOT NULL LIMIT 1")
    sample = cursor.fetchone()
    sample_id = str(sample[0]).strip() if sample and sample[0] else "LOC_00001"
    match = re.match(r"^([^0-9]*)([0-9]+)$", sample_id)
    if match:
        prefix, digits = match.group(1), match.group(2)
        pad_len = max(len(digits), 5)
    else:
        prefix, pad_len = "LOC_", 5

    counter = int(max_num)

    def next_id() -> str:
        nonlocal counter
        counter += 1
        return f"{prefix}{str(counter).zfill(pad_len)}"

    return next_id


# ==============================================================================
# HELPERS & CONSTANTS: FACT_LEASE (SCD TYPE 2)
# ==============================================================================

VALID_JENIS_BANGUNAN: tuple[str, ...] = (
    "BOT/Tanah kosong",
    "Ruang usaha",
    "Ruko/Rukan",
    "Rumah tinggal",
)

VALID_KEPEMILIKAN: tuple[str, ...] = (
    "Landlord",
    "Indomaret",
)

FACT_LEASE_ALL_COLS: tuple[str, ...] = (
    "kdtk",
    "periode_sewa",
    "estimasi_opsi",
    "estimasi_jatuh_tempo_opsi",
    "ppn",
    "total_investasi_pph",
    "total_investasi_pph_ppn",
    "nilai_sipil",
    "ebitda_investasi",
    "payback",
    "jenis_bangunan",
    "kepemilikan",
    "sewa_per_tahun",
    "sewa_murah",
    "sewa_wajar",
    "sewa_mahal",
    "sipil_murah",
    "sipil_wajar",
    "sipil_mahal",
    "is_current",
)

LEASE_DATE_COLS: set[str] = {
    "periode_sewa",
    "estimasi_opsi",
    "estimasi_jatuh_tempo_opsi",
}

LEASE_FLOAT_COLS: set[str] = {
    "ppn",
    "total_investasi_pph",
    "total_investasi_pph_ppn",
    "nilai_sipil",
    "ebitda_investasi",
    "sewa_per_tahun",
    "sewa_murah",
    "sewa_wajar",
    "sewa_mahal",
    "sipil_murah",
    "sipil_wajar",
    "sipil_mahal",
}


def normalize_jenis_bangunan(raw_val: Any) -> str | None:
    s = clean_str(raw_val)
    if s is None or s in {"-", "0"}:
        return None
    low = s.lower()
    if low in {"bot/tanah kosong", "bot / tanah kosong", "bot"}:
        return "BOT/Tanah kosong"
    if low == "ruang usaha":
        return "Ruang usaha"
    if low in {"ruko/rukan", "ruko/ruang usaha", "ruko/rumah toko", "ruko"}:
        return "Ruko/Rukan"
    if low == "rumah tinggal":
        return "Rumah tinggal"
    if s in VALID_JENIS_BANGUNAN:
        return s
    raise ValueError(f"Nilai jenis_bangunan tidak valid: {s!r}")


def normalize_kepemilikan(raw_val: Any) -> str | None:
    s = clean_str(raw_val)
    if s is None or s in {"-", "0"}:
        return None
    low = s.lower()
    if low in {"sewa", "landlord"}:
        return "Landlord"
    if low in {"milik sendiri", "indomaret"}:
        return "Indomaret"
    if s in VALID_KEPEMILIKAN:
        return s
    raise ValueError(f"Nilai kepemilikan tidak valid: {s!r}")


def clean_float(val: Any) -> float | None:
    dec = clean_decimal(val)
    if dec is None:
        return None
    return float(dec)


def coerce_lease_field(col_name: str, raw_val: Any) -> Any:
    if col_name == "kdtk":
        return clean_str(raw_val, uppercase=True)
    if col_name in LEASE_DATE_COLS:
        return clean_date(raw_val)
    if col_name == "payback":
        dec = clean_decimal(raw_val)
        return round(dec, 2) if dec is not None else None
    if col_name in LEASE_FLOAT_COLS:
        return clean_float(raw_val)
    if col_name == "jenis_bangunan":
        return normalize_jenis_bangunan(raw_val)
    if col_name == "kepemilikan":
        return normalize_kepemilikan(raw_val)
    if col_name == "is_current":
        if raw_val is None or (isinstance(raw_val, float) and pd.isna(raw_val)):
            return True
        if isinstance(raw_val, bool):
            return raw_val
        s = str(raw_val).strip().lower()
        if s in {"true", "1", "yes", "y", "t"}:
            return True
        if s in {"false", "0", "no", "n", "f"}:
            return False
        raise ValueError(f"Nilai is_current tidak valid: {raw_val!r}")
    return clean_str(raw_val)
