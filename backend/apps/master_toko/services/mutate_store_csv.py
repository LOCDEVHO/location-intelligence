from __future__ import annotations

from typing import Any

from django.db import connections, transaction

from apps.accounts.models import User
from apps.master_toko.services.csv_helpers import (
    PROFILE_INHERITABLE_COLS,
    clean_date,
    clean_str,
    coerce_profile_field,
    extract_col_series,
    extract_csv_dataframe,
)


def process_mutate_store_csv(
    uploaded_file,
    col_map: dict[str, str | None],
    user: User,
) -> dict:
    df = extract_csv_dataframe(uploaded_file)
    if df.empty:
        raise ValueError("File CSV kosong (tidak ada baris data terisi di bawah header).")

    csv_rows = df["_csv_row"].tolist()
    old_kdtk_vals = extract_col_series(df, col_map.get("col_kdtk_old"))
    new_kdtk_vals = extract_col_series(df, col_map.get("col_kdtk_new"))

    prof_series = {
        col: extract_col_series(df, col_map.get(f"col_{col}"))
        for col in PROFILE_INHERITABLE_COLS
    }

    valid_indices: list[tuple[int, str, str]] = []
    skipped_reasons: list[str] = []
    skipped_invalid_rows = 0
    actor_nik = getattr(user, "nik", None)

    for i in range(len(df)):
        csv_row_num = csv_rows[i]
        kdtk_old = clean_str(old_kdtk_vals[i], uppercase=True)
        kdtk_new = clean_str(new_kdtk_vals[i], uppercase=True)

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

        valid_indices.append((i, kdtk_old, kdtk_new))

    all_lookup_kdtks = list({k for _, old_k, new_k in valid_indices for k in (old_k, new_k)})
    mutated_items: list[dict] = []
    not_found_old_kdtk: list[str] = []

    select_cols_sql = ", ".join(f'"{c}"' for c in PROFILE_INHERITABLE_COLS)

    with transaction.atomic(using="master_toko_db"):
        with connections["master_toko_db"].cursor() as cursor:
            existing_profiles: dict[str, tuple[str, str, dict[str, Any]]] = {}
            if all_lookup_kdtks:
                cursor.execute(
                    f"""
                    SELECT UPPER(TRIM(kdtk)) AS kdtk_norm, kdtk, TRIM(loc_id), {select_cols_sql}
                    FROM store_profile
                    WHERE kdtk = ANY(%s) OR UPPER(TRIM(kdtk)) = ANY(%s)
                    """,
                    [all_lookup_kdtks, all_lookup_kdtks],
                )
                for row in cursor.fetchall():
                    k_norm = row[0]
                    k_raw = row[1]
                    loc_id = str(row[2]).strip() if row[2] else ""
                    attrs = dict(zip(PROFILE_INHERITABLE_COLS, row[3:]))
                    if k_norm:
                        existing_profiles[k_norm] = (k_raw, loc_id, attrs)

            old_updates: list[tuple[Any, Any, str]] = []
            new_updates: list[list[Any]] = []
            new_inserts: list[list[Any]] = []

            update_cols = [
                "loc_id", "predecessor", "is_current", "updated_by_id",
                *PROFILE_INHERITABLE_COLS,
            ]
            insert_cols = [
                "kdtk", "loc_id", "predecessor", "is_current", "created_by_id", "updated_by_id",
                *PROFILE_INHERITABLE_COLS,
            ]

            for i, kdtk_old, kdtk_new in valid_indices:
                csv_row_num = csv_rows[i]
                old_entry = existing_profiles.get(kdtk_old)
                if not old_entry or not old_entry[1]:
                    not_found_old_kdtk.append(kdtk_old)
                    if len(skipped_reasons) < 15:
                        skipped_reasons.append(f"Baris {csv_row_num}: KDTK Lama '{kdtk_old}' tidak ditemukan di store_profile.")
                    continue

                old_k_raw, loc_id, old_attrs = old_entry
                mutasiout_csv = clean_date(prof_series["mutasiout"][i]) if "mutasiout" in prof_series else None
                old_updates.append((mutasiout_csv, actor_nik, old_k_raw))

                new_payload: dict[str, Any] = {
                    "kdtk": kdtk_new,
                    "loc_id": loc_id,
                    "predecessor": kdtk_old,
                    "is_current": True,
                    "created_by_id": actor_nik,
                    "updated_by_id": actor_nik,
                }
                for col in PROFILE_INHERITABLE_COLS:
                    csv_val = coerce_profile_field(col, prof_series[col][i])
                    new_payload[col] = csv_val if csv_val is not None else old_attrs.get(col)

                if kdtk_new in existing_profiles:
                    new_k_raw = existing_profiles[kdtk_new][0]
                    new_updates.append([new_payload[c] for c in update_cols] + [new_k_raw])
                else:
                    new_inserts.append([new_payload[c] for c in insert_cols])
                    existing_profiles[kdtk_new] = (kdtk_new, loc_id, new_payload)

                mutated_items.append(
                    {
                        "kdtk_old": kdtk_old,
                        "kdtk_new": kdtk_new,
                        "loc_id": loc_id,
                        "store_name": new_payload.get("store_name"),
                    }
                )

            if old_updates:
                cursor.executemany(
                    """
                    UPDATE store_profile
                    SET is_current = FALSE,
                        mutasiout = COALESCE(%s, mutasiout),
                        updated_by_id = %s,
                        updated_at = NOW()
                    WHERE kdtk = %s
                    """,
                    old_updates,
                )

            if new_updates:
                set_clause = ", ".join(f'"{c}" = %s' for c in update_cols) + ", updated_at = NOW()"
                cursor.executemany(
                    f"UPDATE store_profile SET {set_clause} WHERE kdtk = %s",
                    new_updates,
                )

            if new_inserts:
                cols_with_ts = insert_cols + ["updated_at"]
                placeholders = ["%s"] * len(insert_cols) + ["NOW()"]
                sql_cols = ", ".join(f'"{c}"' for c in cols_with_ts)
                sql_vals = ", ".join(placeholders)
                cursor.executemany(
                    f"INSERT INTO store_profile ({sql_cols}) VALUES ({sql_vals})",
                    new_inserts,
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
