from __future__ import annotations

from typing import Any

from django.db import connections, transaction

from apps.accounts.models import User
from apps.master_toko.services.csv_helpers import (
    clean_date,
    clean_str,
    extract_col_series,
    extract_csv_dataframe,
)


def process_close_store_csv(
    uploaded_file,
    col_kdtk: str,
    col_tgltutup: str | None,
    col_tokotutup: str | None,
    user: User,
) -> dict:
    df = extract_csv_dataframe(uploaded_file)
    if df.empty:
        raise ValueError("File CSV kosong (tidak ada baris data terisi di bawah header).")

    csv_rows = df["_csv_row"].tolist()
    kdtk_vals = extract_col_series(df, col_kdtk)
    tgltutup_vals = extract_col_series(df, col_tgltutup)
    tokotutup_vals = extract_col_series(df, col_tokotutup)

    parsed_rows: list[tuple[int, str, Any, Any]] = []
    skipped_invalid_rows = 0
    actor_nik = getattr(user, "nik", None)

    for i in range(len(df)):
        csv_row_num = csv_rows[i]
        kdtk = clean_str(kdtk_vals[i], uppercase=True)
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
        parsed_rows.append((
            csv_row_num,
            kdtk,
            clean_date(tgltutup_vals[i]),
            clean_date(tokotutup_vals[i]),
        ))

    if not parsed_rows:
        raise ValueError("Tidak ada baris KDTK valid di dalam file CSV.")

    unique_kdtks = list({r[1] for r in parsed_rows})
    updated_count = 0
    not_found_kdtk: list[str] = []
    skipped_reasons: list[str] = []

    with transaction.atomic(using="master_toko_db"):
        with connections["master_toko_db"].cursor() as cursor:
            cursor.execute(
                """
                SELECT UPPER(TRIM(kdtk)) AS kdtk_norm, kdtk, TRIM(loc_id)
                FROM store_profile
                WHERE kdtk = ANY(%s) OR UPPER(TRIM(kdtk)) = ANY(%s)
                """,
                [unique_kdtks, unique_kdtks],
            )
            profile_map: dict[str, tuple[str, str]] = {}
            for k_norm, k_raw, loc_id in cursor.fetchall():
                if k_norm and loc_id:
                    profile_map[k_norm] = (k_raw, str(loc_id).strip())

            loc_ids_to_close: list[str] = []
            profile_date_updates: list[tuple[Any, Any, Any, str]] = []

            for csv_row_num, kdtk, tgltutup, tokotutup in parsed_rows:
                found = profile_map.get(kdtk)
                if not found:
                    not_found_kdtk.append(kdtk)
                    if len(skipped_reasons) < 15:
                        skipped_reasons.append(f"Baris {csv_row_num}: KDTK '{kdtk}' tidak ditemukan di store_profile.")
                    continue

                k_raw, loc_id = found
                loc_ids_to_close.append(loc_id)
                if tgltutup or tokotutup:
                    profile_date_updates.append((tgltutup, tokotutup, actor_nik, k_raw))
                updated_count += 1

            if loc_ids_to_close:
                unique_loc_ids = list(set(loc_ids_to_close))
                cursor.execute(
                    """
                    UPDATE store_location
                    SET status = 'INACTIVE',
                        updated_by_id = %s,
                        updated_at = NOW()
                    WHERE loc_id = ANY(%s) OR TRIM(loc_id) = ANY(%s)
                    """,
                    [actor_nik, unique_loc_ids, unique_loc_ids],
                )

            if profile_date_updates:
                cursor.executemany(
                    """
                    UPDATE store_profile
                    SET tgltutup = COALESCE(%s, tgltutup),
                        tokotutup = COALESCE(%s, tokotutup),
                        updated_by_id = %s,
                        updated_at = NOW()
                    WHERE kdtk = %s
                    """,
                    profile_date_updates,
                )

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
