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
                        f"Baris {csv_row_num}: panjang KDTK melebihi 20 karakter (old='{kdtk_old[:25]}', new='{kdtk_new[:25]}')."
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

                mutasiout_csv = clean_date(prof_series["mutasiout"][i]) if "mutasiout" in prof_series else None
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
                    csv_val = coerce_profile_field(col, prof_series[col][i])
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
