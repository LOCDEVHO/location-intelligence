from __future__ import annotations

import re
from typing import Any

from django.db import connections, transaction

from apps.accounts.models import User
from apps.master_toko.services.csv_helpers import (
    PROFILE_INHERITABLE_COLS,
    clean_str,
    coerce_profile_field,
    extract_col_series,
    extract_csv_dataframe,
)


def _parse_lat_lon(lat_raw: Any, lon_raw: Any) -> tuple[float | None, float | None]:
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


def _get_next_loc_id_generator(cursor):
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


def process_new_store_csv(
    uploaded_file,
    col_map: dict[str, str | None],
    user: User,
) -> dict:
    df = extract_csv_dataframe(uploaded_file)
    if df.empty:
        raise ValueError("File CSV kosong (tidak ada baris data).")

    kdtk_vals = extract_col_series(df, col_map.get("col_kdtk"))
    branch_vals = extract_col_series(df, col_map.get("col_branch_id"))
    store_name_vals = extract_col_series(df, col_map.get("col_store_name"))

    loc_fields = ["province", "regency", "district", "village"]
    loc_series = {f: extract_col_series(df, col_map.get(f"col_{f}")) for f in loc_fields}
    lat_series = extract_col_series(df, col_map.get("col_latitude"))
    lon_series = extract_col_series(df, col_map.get("col_longitude"))

    prof_series = {
        col: extract_col_series(df, col_map.get(f"col_{col}"))
        for col in PROFILE_INHERITABLE_COLS
        if col != "store_name"
    }

    inserted_stores: list[dict] = []
    updated_existing_kdtk: list[str] = []
    skipped_existing_kdtk: list[str] = []
    skipped_invalid_rows = 0
    actor_nik = getattr(user, "nik", None)

    with transaction.atomic(using="master_toko_db"):
        with connections["master_toko_db"].cursor() as cursor:
            cursor.execute("SELECT TRIM(kdtk) FROM store_profile")
            existing_kdtks = {str(r[0]).strip().upper() for r in cursor.fetchall() if r[0]}

            cursor.execute("SELECT TRIM(branch_id), name FROM branch")
            branch_lookup = {
                str(r[0]).strip().upper(): (r[1] or str(r[0]).strip().upper())
                for r in cursor.fetchall()
                if r[0]
            }

            generate_loc_id = _get_next_loc_id_generator(cursor)

            for i in range(len(df)):
                kdtk = clean_str(kdtk_vals[i], uppercase=True)
                branch_id = clean_str(branch_vals[i], uppercase=True)
                store_name = clean_str(store_name_vals[i], uppercase=True)

                if not kdtk or not branch_id or not store_name:
                    skipped_invalid_rows += 1
                    continue

                if kdtk in existing_kdtks:
                    cursor.execute(
                        "SELECT TRIM(loc_id) FROM store_profile WHERE TRIM(UPPER(kdtk)) = %s LIMIT 1",
                        [kdtk],
                    )
                    loc_row = cursor.fetchone()
                    existing_loc_id = str(loc_row[0]).strip() if (loc_row and loc_row[0]) else None

                    if existing_loc_id:
                        loc_updates = ["branch_id = %s", "updated_by_id = %s", "updated_at = NOW()"]
                        loc_params: list[Any] = [branch_id, actor_nik]
                        province = clean_str(loc_series["province"][i], uppercase=True)
                        regency = clean_str(loc_series["regency"][i], uppercase=True)
                        district = clean_str(loc_series["district"][i], uppercase=True)
                        village = clean_str(loc_series["village"][i], uppercase=True)
                        lat, lon = _parse_lat_lon(lat_series[i], lon_series[i])
                        if province is not None:
                            loc_updates.append("province = %s")
                            loc_params.append(province)
                        if regency is not None:
                            loc_updates.append("regency = %s")
                            loc_params.append(regency)
                        if district is not None:
                            loc_updates.append("district = %s")
                            loc_params.append(district)
                        if village is not None:
                            loc_updates.append("village = %s")
                            loc_params.append(village)
                        if lat is not None and lon is not None:
                            loc_updates.append("coordinate = ST_SetSRID(ST_MakePoint(%s, %s), 4326)::geography")
                            loc_params.extend([lon, lat])
                        loc_params.append(existing_loc_id)
                        cursor.execute(
                            f"UPDATE store_location SET {', '.join(loc_updates)} WHERE TRIM(loc_id) = %s",
                            loc_params,
                        )

                    prof_updates: dict[str, Any] = {
                        "store_name": store_name,
                        "updated_by_id": actor_nik,
                    }
                    for col, vals in prof_series.items():
                        coerced = coerce_profile_field(col, vals[i])
                        if coerced is not None:
                            prof_updates[col] = coerced
                    if not prof_updates.get("branch_name"):
                        prof_updates["branch_name"] = branch_lookup.get(branch_id, branch_id)

                    set_clause = ", ".join(f'"{c}" = %s' for c in prof_updates.keys()) + ", updated_at = NOW()"
                    cursor.execute(
                        f"UPDATE store_profile SET {set_clause} WHERE TRIM(UPPER(kdtk)) = %s",
                        list(prof_updates.values()) + [kdtk],
                    )
                    updated_existing_kdtk.append(kdtk)
                    continue

                loc_id = generate_loc_id()
                province = clean_str(loc_series["province"][i], uppercase=True)
                regency = clean_str(loc_series["regency"][i], uppercase=True)
                district = clean_str(loc_series["district"][i], uppercase=True)
                village = clean_str(loc_series["village"][i], uppercase=True)
                lat, lon = _parse_lat_lon(lat_series[i], lon_series[i])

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
                        [loc_id, branch_id, province, regency, district, village, lon, lat, actor_nik, actor_nik],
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
                        [loc_id, branch_id, province, regency, district, village, actor_nik, actor_nik],
                    )

                prof_payload: dict[str, Any] = {
                    "kdtk": kdtk,
                    "loc_id": loc_id,
                    "store_name": store_name,
                    "is_current": True,
                    "predecessor": None,
                    "created_by_id": actor_nik,
                    "updated_by_id": actor_nik,
                }
                for col, vals in prof_series.items():
                    prof_payload[col] = coerce_profile_field(col, vals[i])

                if not prof_payload.get("branch_name"):
                    prof_payload["branch_name"] = branch_lookup.get(branch_id, branch_id)

                cols = list(prof_payload.keys()) + ["updated_at"]
                placeholders = ["%s"] * len(prof_payload) + ["NOW()"]
                sql_cols = ", ".join(f'"{c}"' for c in cols)
                sql_vals = ", ".join(placeholders)

                cursor.execute(
                    f"INSERT INTO store_profile ({sql_cols}) VALUES ({sql_vals})",
                    list(prof_payload.values()),
                )

                existing_kdtks.add(kdtk)
                inserted_stores.append({"kdtk": kdtk, "loc_id": loc_id, "store_name": store_name})

    return {
        "rows_in_csv": len(df),
        "inserted_count": len(inserted_stores),
        "updated_existing_count": len(updated_existing_kdtk),
        "updated_existing_kdtk": updated_existing_kdtk[:30],
        "skipped_existing_count": len(skipped_existing_kdtk),
        "skipped_existing_kdtk": skipped_existing_kdtk[:30],
        "skipped_invalid_rows": skipped_invalid_rows,
        "sample_inserted": inserted_stores[:15],
    }
