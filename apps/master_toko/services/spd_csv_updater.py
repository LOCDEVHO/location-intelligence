import csv
import io
from datetime import date
import pandas as pd
from django.db import connections


def clean_numeric(series: pd.Series) -> pd.Series:
    """
    Membersihkan kolom numeric (SPD, STD, APC, GM, dll.) dari format:
    1234 | 1,234 | 1234.56 | 1.234,56 | - | kosong | N/A
    """
    s = series.astype(str).str.strip()
    s = s.replace(
        {
            "": None,
            "-": None,
            "–": None,
            "—": None,
            "N/A": None,
            "NA": None,
            "null": None,
            "None": None,
            "nan": None,
            "NaN": None,
        }
    )

    # Format Indonesia: 1.234,56 -> 1234.56
    mask_indonesia = s.str.contains(r"\.", regex=True, na=False) & s.str.contains(
        ",", regex=False, na=False
    )
    s.loc[mask_indonesia] = (
        s.loc[mask_indonesia]
        .str.replace(".", "", regex=False)
        .str.replace(",", ".", regex=False)
    )

    # Format ribuan koma: 1,234 -> 1234
    s = s.str.replace(",", "", regex=False)
    return pd.to_numeric(s, errors="coerce").astype(float)


def _excel_col_to_idx(col_ref: str) -> int:
    """
    Konversi huruf kolom Excel ('E' -> 4, 'S' -> 18) atau angka index 0-based ('4' -> 4).
    """
    ref = str(col_ref).strip().upper()
    if ref.isdigit():
        return int(ref)
    idx = 0
    for ch in ref:
        if not ("A" <= ch <= "Z"):
            raise ValueError(f"Referensi kolom tidak valid: '{col_ref}'")
        idx = idx * 26 + (ord(ch) - ord("A") + 1)
    return idx - 1


def process_spd_csv_upload(
    uploaded_file,
    periode: date,
    col_kdtk: str = "E",
    col_spd: str = "T",
    col_std: str = "V",
    col_apc: str = "S",
    col_spd_dry: str = "",
    col_spd_coffee: str = "",
    col_spd_noncoffee: str = "",
    col_gm: str = "",
) -> dict:
    """
    Membaca file CSV SPD 1 periode, membersihkan data, dan melakukan bulk upsert
    ke tabel `fact_spd_monthly` di `master_toko_db` menggunakan PostgreSQL COPY.
    """
    raw_bytes = uploaded_file.read()
    try:
        text_content = raw_bytes.decode("utf-8-sig")
    except UnicodeDecodeError:
        text_content = raw_bytes.decode("latin-1")

    # Auto-detect delimiter (koma vs titik koma)
    sample_line = text_content.splitlines()[0] if text_content.splitlines() else ""
    delimiter = ";" if sample_line.count(";") > sample_line.count(",") else ","

    df_raw = pd.read_csv(
        io.StringIO(text_content),
        header=None,
        dtype=str,
        sep=delimiter,
        keep_default_na=False,
    )

    if df_raw.empty:
        raise ValueError("File CSV kosong.")

    # Mapping index kolom wajib & opsional
    idx_kdtk = _excel_col_to_idx(col_kdtk)
    idx_spd = _excel_col_to_idx(col_spd)
    idx_std = _excel_col_to_idx(col_std)
    idx_apc = _excel_col_to_idx(col_apc)

    optional_map = {
        "spd_dry": _excel_col_to_idx(col_spd_dry) if col_spd_dry.strip() else None,
        "spd_coffee": _excel_col_to_idx(col_spd_coffee) if col_spd_coffee.strip() else None,
        "spd_noncoffee": _excel_col_to_idx(col_spd_noncoffee) if col_spd_noncoffee.strip() else None,
        "gm": _excel_col_to_idx(col_gm) if col_gm.strip() else None,
    }

    all_indices = [idx_kdtk, idx_spd, idx_std, idx_apc] + [
        v for v in optional_map.values() if v is not None
    ]
    max_idx = max(all_indices)
    if len(df_raw.columns) <= max_idx:
        raise ValueError(
            f"Jumlah kolom CSV hanya {len(df_raw.columns)}, sedangkan index tertinggi yang diminta adalah {max_idx + 1}."
        )

    df = pd.DataFrame()
    df["kdtk"] = df_raw.iloc[:, idx_kdtk].astype(str).str.strip().str.upper()
    df["spd"] = clean_numeric(df_raw.iloc[:, idx_spd])
    df["std"] = clean_numeric(df_raw.iloc[:, idx_std])
    df["apc"] = clean_numeric(df_raw.iloc[:, idx_apc])

    for col_name, col_idx in optional_map.items():
        if col_idx is not None:
            df[col_name] = clean_numeric(df_raw.iloc[:, col_idx])
        else:
            df[col_name] = None

    # Hapus baris kosong & baris header yang mengandung kata 'KDTK'
    df = df[df["kdtk"].notna() & (df["kdtk"] != "") & (df["kdtk"] != "NAN")].copy()
    df = df[~df["kdtk"].str.contains("KDTK", case=False, na=False)].copy()

    # Normalisasi tanggal periode ke awal bulan (YYYY-MM-01)
    periode_norm = date(periode.year, periode.month, 1)
    df["periode"] = periode_norm.isoformat()

    before_dedup = len(df)
    df = df.drop_duplicates(subset=["kdtk", "periode"], keep="last").reset_index(drop=True)
    duplicates_removed = before_dedup - len(df)

    if df.empty:
        raise ValueError("Tidak ada baris valid yang tersisa setelah pembersihan header dan KDTK.")

    # Siapkan buffer TSV/CSV di memori untuk PostgreSQL COPY
    ordered_cols = [
        "kdtk",
        "periode",
        "spd",
        "spd_dry",
        "spd_coffee",
        "spd_noncoffee",
        "std",
        "apc",
        "gm",
    ]
    buf = io.StringIO()
    writer = csv.writer(buf, delimiter="\t", lineterminator="\n")
    for row in df[ordered_cols].itertuples(index=False):
        writer.writerow([r"\N" if pd.isna(val) else val for val in row])
    buf.seek(0)

    # Eksekusi COPY ke Temp Table + UPSERT ke Supabase master_toko_db
    with connections["master_toko_db"].cursor() as cursor:
        cursor.execute(
            """
            CREATE TEMP TABLE tmp_spd_upload (
                kdtk VARCHAR(20),
                periode DATE,
                spd DOUBLE PRECISION,
                spd_dry DOUBLE PRECISION,
                spd_coffee DOUBLE PRECISION,
                spd_noncoffee DOUBLE PRECISION,
                std DOUBLE PRECISION,
                apc DOUBLE PRECISION,
                gm DOUBLE PRECISION
            ) ON COMMIT DROP;
            """
        )
        cursor.copy_from(
            buf,
            "tmp_spd_upload",
            sep="\t",
            null=r"\N",
            columns=ordered_cols,
        )
        cursor.execute(
            """
            INSERT INTO fact_spd_monthly (
                kdtk, periode, spd, spd_dry, spd_coffee, spd_noncoffee, std, apc, gm
            )
            SELECT
                kdtk, periode, spd, spd_dry, spd_coffee, spd_noncoffee, std, apc, gm
            FROM tmp_spd_upload
            ON CONFLICT (kdtk, periode) DO UPDATE SET
                spd = EXCLUDED.spd,
                spd_dry = COALESCE(EXCLUDED.spd_dry, fact_spd_monthly.spd_dry),
                spd_coffee = COALESCE(EXCLUDED.spd_coffee, fact_spd_monthly.spd_coffee),
                spd_noncoffee = COALESCE(EXCLUDED.spd_noncoffee, fact_spd_monthly.spd_noncoffee),
                std = EXCLUDED.std,
                apc = EXCLUDED.apc,
                gm = COALESCE(EXCLUDED.gm, fact_spd_monthly.gm);
            """
        )
        affected_rows = cursor.rowcount

    return {
        "periode": periode_norm,
        "processed_rows": len(df),
        "duplicates_removed": duplicates_removed,
        "affected_rows": affected_rows,
    }