from __future__ import annotations

import csv
import io
from collections.abc import Iterable, Mapping
from datetime import date
from decimal import Decimal
from typing import Any

from django.db import connections, transaction

from apps.master_toko.services.csv_helpers import (
    FACT_LEASE_ALL_COLS,
    coerce_lease_field,
)

UPDATABLE_LEASE_COLS: tuple[str, ...] = tuple(
    c for c in FACT_LEASE_ALL_COLS if c not in ("kdtk", "awal_periode_sewa", "is_current")
)


def normalize_lease_records(
    records: Iterable[Mapping[str, Any]],
    *,
    default_is_current: bool = True,
) -> list[dict[str, Any]]:
    deduped: dict[tuple[str, date], dict[str, Any]] = {}

    for idx, raw_row in enumerate(records, start=1):
        lowered = {str(k).strip().lower(): v for k, v in raw_row.items()}

        if "awal_periode_sewa" not in lowered and "periode" in lowered:
            lowered["awal_periode_sewa"] = lowered["periode"]
        if "total_investasi_pph_ppn" not in lowered and "investasi" in lowered:
            lowered["total_investasi_pph_ppn"] = lowered["investasi"]
        if "ebitda_investasi" not in lowered and "ebitda" in lowered:
            lowered["ebitda_investasi"] = lowered["ebitda"]

        kdtk = coerce_lease_field("kdtk", lowered.get("kdtk"))
        awal_periode_sewa = coerce_lease_field("awal_periode_sewa", lowered.get("awal_periode_sewa"))
        if not kdtk or not awal_periode_sewa:
            continue

        cleaned: dict[str, Any] = {
            "kdtk": kdtk,
            "awal_periode_sewa": awal_periode_sewa,
        }
        for col in UPDATABLE_LEASE_COLS:
            if col in lowered:
                try:
                    cleaned[col] = coerce_lease_field(col, lowered[col])
                except ValueError as exc:
                    raise ValueError(f"Baris #{idx} ({kdtk} @ {awal_periode_sewa}): {exc}") from exc
            else:
                cleaned[col] = None

        if "is_current" in lowered and lowered["is_current"] is not None:
            cleaned["is_current"] = coerce_lease_field("is_current", lowered["is_current"])
        else:
            cleaned["is_current"] = default_is_current

        key = (kdtk, awal_periode_sewa)
        if key in deduped:
            prev = deduped[key]
            for col in UPDATABLE_LEASE_COLS:
                if cleaned[col] is None and prev[col] is not None:
                    cleaned[col] = prev[col]
        deduped[key] = cleaned

    rows = sorted(deduped.values(), key=lambda r: (r["kdtk"], r["awal_periode_sewa"]))
    latest_by_kdtk: dict[str, date] = {}
    for r in rows:
        if r["is_current"]:
            k = r["kdtk"]
            if k not in latest_by_kdtk or r["awal_periode_sewa"] > latest_by_kdtk[k]:
                latest_by_kdtk[k] = r["awal_periode_sewa"]

    for r in rows:
        if r["is_current"] and latest_by_kdtk.get(r["kdtk"]) != r["awal_periode_sewa"]:
            r["is_current"] = False

    return rows


def sync_fact_lease_scd2(
    records: Iterable[Mapping[str, Any]],
    *,
    using: str = "master_toko_db",
    default_is_current: bool = True,
) -> dict[str, int]:
    cleaned_rows = normalize_lease_records(records, default_is_current=default_is_current)
    if not cleaned_rows:
        return {"processed": 0, "deactivated": 0, "upserted": 0}

    current_targets = [
        (r["kdtk"], r["awal_periode_sewa"])
        for r in cleaned_rows
        if r["is_current"] is True
    ]

    conn = connections[using]
    is_postgres = conn.vendor == "postgresql"
    deactivated_count = 0
    upserted_count = 0

    set_clauses = [
        f"{col} = COALESCE(EXCLUDED.{col}, fact_lease.{col})"
        for col in UPDATABLE_LEASE_COLS
    ]
    set_clauses.append("is_current = EXCLUDED.is_current")
    all_cols_sql = ", ".join(FACT_LEASE_ALL_COLS)
    set_sql = ",\n                    ".join(set_clauses)

    conn = connections[using]
    if conn.vendor != "postgresql":
        with transaction.atomic(using=using):
            with conn.cursor() as cursor:
                if current_targets:
                    for kdtk, new_periode in current_targets:
                        cursor.execute(
                            "SELECT awal_periode_sewa FROM fact_lease WHERE kdtk = %s AND is_current = 1;",
                            [kdtk],
                        )
                        existing_active = cursor.fetchone()
                        if existing_active and str(existing_active[0])[:10] != new_periode.strftime("%Y-%m-%d"):
                            cursor.execute(
                                "UPDATE fact_lease SET is_current = 0 WHERE kdtk = %s AND is_current = 1;",
                                [kdtk],
                            )
                            deactivated_count += cursor.rowcount

                all_cols_sql = ", ".join(FACT_LEASE_ALL_COLS)
                placeholders = ", ".join(["%s"] * len(FACT_LEASE_ALL_COLS))
                update_sets = ", ".join(
                    f"{col} = COALESCE(excluded.{col}, fact_lease.{col})"
                    for col in UPDATABLE_LEASE_COLS
                ) + ", is_current = excluded.is_current"

                for r in cleaned_rows:
                    vals = []
                    for col in FACT_LEASE_ALL_COLS:
                        v = r.get(col)
                        if isinstance(v, date):
                            vals.append(v.strftime("%Y-%m-%d"))
                        elif isinstance(v, bool):
                            vals.append(1 if v else 0)
                        elif v is not None and hasattr(v, "__float__") and not isinstance(v, (int, float)):
                            vals.append(float(v))
                        else:
                            vals.append(v)
                    cursor.execute(
                        f"""
                        INSERT INTO fact_lease ({all_cols_sql})
                        VALUES ({placeholders})
                        ON CONFLICT (kdtk, awal_periode_sewa) DO UPDATE SET {update_sets};
                        """,
                        vals,
                    )
                    upserted_count += cursor.rowcount

        return {
            "processed": len(cleaned_rows),
            "deactivated": deactivated_count,
            "upserted": upserted_count,
        }

    with transaction.atomic(using=using):
        with conn.cursor() as cursor:
            # 1. Nonaktifkan baris aktif lama jika awal_periode_sewa baru berbeda (SCD Type 2)
            if current_targets:
                target_kdtks = sorted({k for k, _ in current_targets})
                if is_postgres:
                    cursor.execute(
                        """
                        SELECT kdtk, awal_periode_sewa
                        FROM fact_lease
                        WHERE kdtk = ANY(%s)
                          AND is_current = TRUE
                        FOR UPDATE;
                        """,
                        [target_kdtks],
                    )
                else:
                    placeholders = ", ".join(["%s"] * len(target_kdtks))
                    cursor.execute(
                        f"""
                        SELECT kdtk, awal_periode_sewa
                        FROM fact_lease
                        WHERE kdtk IN ({placeholders})
                          AND is_current = TRUE;
                        """,
                        target_kdtks,
                    )

                existing_active = {}
                for k_row, p_row in cursor.fetchall():
                    if isinstance(p_row, str):
                        p_row = date.fromisoformat(p_row[:10])
                    existing_active[k_row] = p_row

                kdtks_to_deactivate = [
                    kdtk
                    for kdtk, new_periode in current_targets
                    if kdtk in existing_active and existing_active[kdtk] != new_periode
                ]
                if kdtks_to_deactivate:
                    if is_postgres:
                        cursor.execute(
                            """
                            UPDATE fact_lease
                            SET is_current = FALSE
                            WHERE kdtk = ANY(%s)
                              AND is_current = TRUE;
                            """,
                            [kdtks_to_deactivate],
                        )
                    else:
                        placeholders = ", ".join(["%s"] * len(kdtks_to_deactivate))
                        cursor.execute(
                            f"""
                            UPDATE fact_lease
                            SET is_current = FALSE
                            WHERE kdtk IN ({placeholders})
                              AND is_current = TRUE;
                            """,
                            kdtks_to_deactivate,
                        )
                    deactivated_count = cursor.rowcount

            # 2. Upsert ke fact_lease (PostgreSQL memakai TEMP TABLE + COPY FROM; SQLite memakai parameterized UPSERT)
            if is_postgres:
                cursor.execute(
                    """
                    CREATE TEMP TABLE tmp_fact_lease_sync (
                        kdtk VARCHAR(20) NOT NULL,
                        awal_periode_sewa DATE NOT NULL,
                        estimasi_opsi DATE NULL,
                        akhir_periode_sewa DATE NULL,
                        ppn DOUBLE PRECISION NULL,
                        total_investasi_pph DOUBLE PRECISION NULL,
                        total_investasi_pph_ppn DOUBLE PRECISION NULL,
                        nilai_sipil DOUBLE PRECISION NULL,
                        ebitda_investasi DOUBLE PRECISION NULL,
                        payback NUMERIC(10, 2) NULL,
                        jenis_bangunan VARCHAR(100) NULL,
                        kepemilikan VARCHAR(50) NULL,
                        sewa_per_tahun DOUBLE PRECISION NULL,
                        sewa_murah DOUBLE PRECISION NULL,
                        sewa_wajar DOUBLE PRECISION NULL,
                        sewa_mahal DOUBLE PRECISION NULL,
                        sipil_murah DOUBLE PRECISION NULL,
                        sipil_wajar DOUBLE PRECISION NULL,
                        sipil_mahal DOUBLE PRECISION NULL,
                        is_current BOOLEAN NOT NULL
                    ) ON COMMIT DROP;
                    """
                )

                buf = io.StringIO()
                writer = csv.writer(buf, delimiter="\t", lineterminator="\n")
                for r in cleaned_rows:
                    row_vals = []
                    for col in FACT_LEASE_ALL_COLS:
                        val = r.get(col)
                        if val is None:
                            row_vals.append(r"\N")
                        elif isinstance(val, bool):
                            row_vals.append("true" if val else "false")
                        elif isinstance(val, date):
                            row_vals.append(val.strftime("%Y-%m-%d"))
                        else:
                            row_vals.append(str(val))
                    writer.writerow(row_vals)
                buf.seek(0)

                buf.seek(0)


                if hasattr(cursor, 'copy_from'):


                    cursor.copy_from(buf, "tmp_fact_lease_sync", sep='\t', null=r'\N', columns=FACT_LEASE_ALL_COLS)


                else:


                    cols_sql = ', '.join(FACT_LEASE_ALL_COLS)


                    placeholders = ', '.join(['%s'] * len(FACT_LEASE_ALL_COLS))


                    rows_to_insert = [


                        [None if cell == r'\N' else cell for cell in line.split('\t')]


                        for line in buf.getvalue().splitlines()


                        if line.strip()


                    ]


                    if rows_to_insert:


                        cursor.executemany(


                            f'INSERT INTO ' + "tmp_fact_lease_sync" + f' ({cols_sql}) VALUES ({placeholders})',


                            rows_to_insert,


                        )

                cursor.execute(
                    f"""
                    INSERT INTO fact_lease ({all_cols_sql})
                    SELECT {all_cols_sql}
                    FROM tmp_fact_lease_sync
                    ON CONFLICT (kdtk, awal_periode_sewa) DO UPDATE SET
                        {set_sql};
                    """
                )
                upserted_count = cursor.rowcount
            else:
                val_placeholders = ", ".join(["%s"] * len(FACT_LEASE_ALL_COLS))
                upsert_sql = f"""
                    INSERT INTO fact_lease ({all_cols_sql})
                    VALUES ({val_placeholders})
                    ON CONFLICT (kdtk, awal_periode_sewa) DO UPDATE SET
                        {set_sql};
                """
                for r in cleaned_rows:
                    params = []
                    for col in FACT_LEASE_ALL_COLS:
                        val = r.get(col)
                        if isinstance(val, Decimal):
                            params.append(float(val))
                        elif isinstance(val, date):
                            params.append(val.strftime("%Y-%m-%d"))
                        else:
                            params.append(val)
                    cursor.execute(upsert_sql, params)
                    upserted_count += cursor.rowcount

    return {
        "processed": len(cleaned_rows),
        "deactivated": deactivated_count,
        "upserted": upserted_count,
    }
