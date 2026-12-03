import csv
import io
from datetime import date
import pandas as pd
from django.db import connections, transaction


def clean_numeric(series: pd.Series) -> pd.Series:
    """
    Membersihkan kolom numeric dari format:
    1234 | 1,234 | -11,075,179 | −11,075,179 | 1234.56 | 1.234,56 | (1,234) | - | kosong | N/A
    """
    s = series.astype(str).str.strip()

    # Normalisasi karakter minus Unicode (minus sign U+2212, en-dash U+2013, em-dash U+2014) ke ASCII '-'
    s = (
        s.str.replace("\u2212", "-", regex=False)
        .str.replace("\u2013", "-", regex=False)
        .str.replace("\u2014", "-", regex=False)
    )

    s = s.replace(
        {
            "": None,
            "-": None,
            "--": None,
            "N/A": None,
            "NA": None,
            "null": None,
            "None": None,
            "nan": None,
            "NaN": None,
        }
    )

    # Hapus prefix/suffix mata uang & spasi berlebih setelah tanda minus (mis. "- 11,075,179" -> "-11,075,179")
    s = s.str.replace(r"(?i)rp\.?\s*", "", regex=True)
    s = s.str.replace(r"^-\s+", "-", regex=True)

    # Format kurung akuntansi: (11,075,179) -> -11,075,179
    mask_parens = s.str.match(r"^\(.*\)$", na=False)
    s.loc[mask_parens] = "-" + s.loc[mask_parens].str.slice(1, -1).str.strip()

    # Format Indonesia: 1.234,56 atau -1.234,56 -> -1234.56
    mask_indonesia = s.str.contains(r"\.", regex=True, na=False) & s.str.contains(
        ",", regex=False, na=False
    )
    s.loc[mask_indonesia] = (
        s.loc[mask_indonesia]
        .str.replace(".", "", regex=False)
        .str.replace(",", ".", regex=False)
    )

    # Format ribuan koma: 1,234 atau -11,075,179 -> -11075179
    s = s.str.replace(",", "", regex=False)
    return pd.to_numeric(s, errors="coerce").astype(float)


def _excel_col_to_idx(col_ref: str) -> int:
    """
    Konversi huruf kolom Excel ('E' -> 4, 'S' -> 18) atau angka index 0-based ('4' -> 4).
    """
    ref = str(col_ref).strip().upper()
    if not ref:
        raise ValueError("Referensi kolom tidak boleh kosong.")
    if ref.isdigit():
        return int(ref)
    idx = 0
    for ch in ref:
        if not ("A" <= ch <= "Z"):
            raise ValueError(f"Referensi kolom tidak valid: '{col_ref}'")
        idx = idx * 26 + (ord(ch) - ord("A") + 1)
    return idx - 1


def _parse_csv_to_dataframe(uploaded_file) -> pd.DataFrame:
    raw_bytes = uploaded_file.read()
    try:
        text_content = raw_bytes.decode("utf-8-sig")
    except UnicodeDecodeError:
        text_content = raw_bytes.decode("latin-1")

    lines = text_content.splitlines()
    sample_line = lines[0] if lines else ""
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
    return df_raw


def _prepare_clean_metric_df(
    df_raw: pd.DataFrame,
    periode: date,
    col_kdtk: str,
    metric_col_refs: dict[str, str],
) -> tuple[pd.DataFrame, date, int, list[str]]:
    idx_kdtk = _excel_col_to_idx(col_kdtk)

    resolved_metrics: dict[str, int | None] = {}
    selected_metrics: list[str] = []
    for metric_name, ref in metric_col_refs.items():
        clean_ref = (ref or "").strip()
        if clean_ref:
            resolved_metrics[metric_name] = _excel_col_to_idx(clean_ref)
            selected_metrics.append(metric_name)
        else:
            resolved_metrics[metric_name] = None

    if not selected_metrics:
        raise ValueError("Minimal 1 kolom metrik harus dipilih untuk melakukan upload/update.")

    all_indices = [idx_kdtk] + [idx for idx in resolved_metrics.values() if idx is not None]
    max_idx = max(all_indices)
    if len(df_raw.columns) <= max_idx:
        raise ValueError(
            f"Jumlah kolom CSV hanya {len(df_raw.columns)}, sedangkan index tertinggi yang diminta adalah kolom ke-{max_idx + 1}."
        )

    df = pd.DataFrame()
    df["kdtk"] = df_raw.iloc[:, idx_kdtk].astype(str).str.strip().str.upper()

    for metric_name, col_idx in resolved_metrics.items():
        if col_idx is not None:
            df[metric_name] = clean_numeric(df_raw.iloc[:, col_idx])
        else:
            df[metric_name] = None

    # Bersihkan baris kosong & header
    df = df[df["kdtk"].notna() & (df["kdtk"] != "") & (df["kdtk"] != "NAN")].copy()
    df = df[~df["kdtk"].str.contains("KDTK", case=False, na=False)].copy()

    periode_norm = date(periode.year, periode.month, 1)
    df["periode"] = periode_norm.isoformat()

    before_dedup = len(df)
    df = df.drop_duplicates(subset=["kdtk", "periode"], keep="last").reset_index(drop=True)
    duplicates_removed = before_dedup - len(df)

    if df.empty:
        raise ValueError("Tidak ada baris valid yang tersisa setelah pembersihan header dan KDTK.")

    return df, periode_norm, duplicates_removed, selected_metrics


def process_spd_csv_upload(
    uploaded_file,
    periode: date,
    col_kdtk: str = "E",
    col_spd: str = "",
    col_spd_dry: str = "",
    col_spd_coffee: str = "",
    col_spd_noncoffee: str = "",
    col_std: str = "",
    col_apc: str = "",
    col_gm: str = "",
) -> dict:
    """
    Bulk upsert ke tabel `fact_spd_monthly` di `master_toko_db` menggunakan
    PostgreSQL TEMP TABLE + COPY FROM STDIN + ON CONFLICT (kdtk, periode) DO UPDATE
    dengan COALESCE pada SELURUH kolom metrik (mendukung upload penuh maupun parsial).
    """
    df_raw = _parse_csv_to_dataframe(uploaded_file)
    metric_refs = {
        "spd": col_spd,
        "spd_dry": col_spd_dry,
        "spd_coffee": col_spd_coffee,
        "spd_noncoffee": col_spd_noncoffee,
        "std": col_std,
        "apc": col_apc,
        "gm": col_gm,
    }
    df, periode_norm, duplicates_removed, selected_metrics = _prepare_clean_metric_df(
        df_raw=df_raw,
        periode=periode,
        col_kdtk=col_kdtk,
        metric_col_refs=metric_refs,
    )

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

    with transaction.atomic(using="master_toko_db"):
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
            copy_sql = f"COPY tmp_spd_upload ({', '.join(ordered_cols)}) FROM STDIN WITH (FORMAT text, DELIMITER E'\\t', NULL '\\N')"
            with cursor.copy(copy_sql) as copy:
                copy.write(buf.getvalue())
            cursor.execute(
                """
                INSERT INTO fact_spd_monthly (
                    kdtk, periode, spd, spd_dry, spd_coffee, spd_noncoffee, std, apc, gm
                )
                SELECT
                    kdtk, periode, spd, spd_dry, spd_coffee, spd_noncoffee, std, apc, gm
                FROM tmp_spd_upload
                ON CONFLICT (kdtk, periode) DO UPDATE SET
                    spd           = COALESCE(EXCLUDED.spd, fact_spd_monthly.spd),
                    spd_dry       = COALESCE(EXCLUDED.spd_dry, fact_spd_monthly.spd_dry),
                    spd_coffee    = COALESCE(EXCLUDED.spd_coffee, fact_spd_monthly.spd_coffee),
                    spd_noncoffee = COALESCE(EXCLUDED.spd_noncoffee, fact_spd_monthly.spd_noncoffee),
                    std           = COALESCE(EXCLUDED.std, fact_spd_monthly.std),
                    apc           = COALESCE(EXCLUDED.apc, fact_spd_monthly.apc),
                    gm            = COALESCE(EXCLUDED.gm, fact_spd_monthly.gm);
                """
            )
            affected_rows = cursor.rowcount

    return {
        "periode": periode_norm.isoformat(),
        "processed_rows": len(df),
        "duplicates_removed": duplicates_removed,
        "affected_rows": affected_rows,
        "updated_columns": selected_metrics,
    }


def process_pnl_csv_upload(
    uploaded_file,
    periode: date,
    col_kdtk: str = "E",
    col_pnl: str = "",
    col_ebit: str = "",
    col_ebitda: str = "",
) -> dict:
    """
    Bulk upsert ke tabel `fact_pnl` di `master_toko_db` menggunakan
    PostgreSQL TEMP TABLE + COPY FROM STDIN + ON CONFLICT (kdtk, periode) DO UPDATE
    dengan COALESCE pada SELURUH kolom metrik (pnl, ebit, ebitda).
    """
    df_raw = _parse_csv_to_dataframe(uploaded_file)
    metric_refs = {
        "pnl": col_pnl,
        "ebit": col_ebit,
        "ebitda": col_ebitda,
    }
    df, periode_norm, duplicates_removed, selected_metrics = _prepare_clean_metric_df(
        df_raw=df_raw,
        periode=periode,
        col_kdtk=col_kdtk,
        metric_col_refs=metric_refs,
    )

    ordered_cols = ["kdtk", "periode", "pnl", "ebit", "ebitda"]
    buf = io.StringIO()
    writer = csv.writer(buf, delimiter="\t", lineterminator="\n")
    for row in df[ordered_cols].itertuples(index=False):
        writer.writerow([r"\N" if pd.isna(val) else val for val in row])
    buf.seek(0)

    with transaction.atomic(using="master_toko_db"):
        with connections["master_toko_db"].cursor() as cursor:
            cursor.execute(
                """
                CREATE TEMP TABLE tmp_pnl_upload (
                    kdtk VARCHAR(20),
                    periode DATE,
                    pnl DOUBLE PRECISION,
                    ebit DOUBLE PRECISION,
                    ebitda DOUBLE PRECISION
                ) ON COMMIT DROP;
                """
            )
            copy_sql = f"COPY tmp_pnl_upload ({', '.join(ordered_cols)}) FROM STDIN WITH (FORMAT text, DELIMITER E'\\t', NULL '\\N')"
            with cursor.copy(copy_sql) as copy:
                copy.write(buf.getvalue())
            cursor.execute(
                """
                INSERT INTO fact_pnl (
                    kdtk, periode, pnl, ebit, ebitda
                )
                SELECT
                    kdtk, periode, pnl, ebit, ebitda
                FROM tmp_pnl_upload
                ON CONFLICT (kdtk, periode) DO UPDATE SET
                    pnl    = COALESCE(EXCLUDED.pnl, fact_pnl.pnl),
                    ebit   = COALESCE(EXCLUDED.ebit, fact_pnl.ebit),
                    ebitda = COALESCE(EXCLUDED.ebitda, fact_pnl.ebitda);
                """
            )
            affected_rows = cursor.rowcount

    return {
        "periode": periode_norm.isoformat(),
        "processed_rows": len(df),
        "duplicates_removed": duplicates_removed,
        "affected_rows": affected_rows,
        "updated_columns": selected_metrics,
    }


def process_spd_weekly_csv_upload(
    uploaded_file,
    periode: date,
    col_kdtk: str = "A",
    col_spd: str = "C",
) -> dict:
    """
    Bulk upsert ke tabel `fact_spd_weekly` (3 kolom: kdtk, periode, spd) di `master_toko_db`
    menggunakan PostgreSQL TEMP TABLE + COPY FROM STDIN + ON CONFLICT (kdtk, periode) DO UPDATE.
    """
    df_raw = _parse_csv_to_dataframe(uploaded_file)
    idx_kdtk = _excel_col_to_idx(col_kdtk)
    idx_spd = _excel_col_to_idx(col_spd)

    max_idx = max(idx_kdtk, idx_spd)
    if len(df_raw.columns) <= max_idx:
        raise ValueError(
            f"Jumlah kolom CSV hanya {len(df_raw.columns)}, sedangkan index tertinggi yang diminta adalah kolom ke-{max_idx + 1}."
        )

    df = pd.DataFrame()
    df["kdtk"] = df_raw.iloc[:, idx_kdtk].astype(str).str.strip().str.upper()
    df["spd"] = clean_numeric(df_raw.iloc[:, idx_spd])

    df = df[df["kdtk"].notna() & (df["kdtk"] != "") & (df["kdtk"] != "NAN")].copy()
    df = df[~df["kdtk"].str.contains("KDTK", case=False, na=False)].copy()
    df["periode"] = periode.isoformat()

    before_dedup = len(df)
    df = df.drop_duplicates(subset=["kdtk", "periode"], keep="last").reset_index(drop=True)
    duplicates_removed = before_dedup - len(df)

    if df.empty:
        raise ValueError("Tidak ada baris valid yang tersisa setelah pembersihan header dan KDTK.")

    ordered_cols = ["kdtk", "periode", "spd"]
    buf = io.StringIO()
    writer = csv.writer(buf, delimiter="\t", lineterminator="\n")
    for row in df[ordered_cols].itertuples(index=False):
        writer.writerow([r"\N" if pd.isna(val) else val for val in row])
    buf.seek(0)

    with transaction.atomic(using="master_toko_db"):
        with connections["master_toko_db"].cursor() as cursor:
            cursor.execute(
                """
                CREATE TEMP TABLE tmp_spd_weekly_upload (
                    kdtk VARCHAR(20),
                    periode DATE,
                    spd DOUBLE PRECISION
                ) ON COMMIT DROP;
                """
            )
            copy_sql = f"COPY tmp_spd_weekly_upload ({', '.join(ordered_cols)}) FROM STDIN WITH (FORMAT text, DELIMITER E'\\t', NULL '\\N')"
            with cursor.copy(copy_sql) as copy:
                copy.write(buf.getvalue())
            cursor.execute(
                """
                INSERT INTO fact_spd_weekly (kdtk, periode, spd)
                SELECT kdtk, periode, spd
                FROM tmp_spd_weekly_upload
                ON CONFLICT (kdtk, periode) DO UPDATE SET
                    spd = COALESCE(EXCLUDED.spd, fact_spd_weekly.spd);
                """
            )
            affected_rows = cursor.rowcount

    return {
        "periode": periode.isoformat(),
        "processed_rows": len(df),
        "duplicates_removed": duplicates_removed,
        "affected_rows": affected_rows,
        "updated_columns": ["spd"],
    }
