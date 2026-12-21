from datetime import date, datetime
from decimal import Decimal
from typing import Any

from django.db import connections, transaction
from django.utils import timezone

from apps.accounts.models import User
from apps.master_toko.services.analytics import resolve_hierarchy_rows
from apps.master_toko.services.csv_helpers import (
    FACT_LEASE_ALL_COLS,
    VALID_JENIS_BANGUNAN,
    VALID_KEPEMILIKAN,
    coerce_lease_field,
)
from apps.master_toko.services.lease_sync import sync_fact_lease_scd2

REQUIRED_NEW_LEASE_FIELDS: tuple[str, ...] = (
    "awal_periode_sewa",
    "estimasi_opsi",
    "akhir_periode_sewa",
    "total_investasi_pph_ppn",
    "ebitda_investasi",
)

EDITABLE_LEASE_FIELDS: tuple[str, ...] = tuple(
    c for c in FACT_LEASE_ALL_COLS if c not in ("kdtk", "awal_periode_sewa", "is_current")
)


def _to_iso(val) -> str | None:
    if val is None:
        return None
    if isinstance(val, (date, datetime)):
        return val.isoformat()
    s = str(val).strip()
    return s or None


def _to_float(val) -> float | None:
    if val is None:
        return None
    if isinstance(val, Decimal):
        return float(val)
    return float(val)


def _build_branch_hierarchy_lookup(user: User | None = None) -> dict[str, dict]:
    """
    Resolusi rantai hierarki SM -> RLM -> LOCAM -> CABANG menggunakan Single Source of Truth
    analytics.resolve_hierarchy_rows().
    """
    actor = user or User(role=User.RoleChoices.SUPERADMIN, is_superuser=True, username="SYSTEM")
    scoped_rows, _ = resolve_hierarchy_rows(actor)
    lookup: dict[str, dict] = {}
    for row in scoped_rows:
        code = (row.get("CABANG") or "").strip().upper()
        if code:
            lookup[code] = {
                "sm": row.get("SM") or "-",
                "rlm": row.get("RLM") or "-",
                "locam": row.get("LOCAM") or "-",
            }
    return lookup


def get_store_branch_code(kdtk: str) -> str | None:
    """Mengambil branch_id milik kdtk dari master_toko_db (mengembalikan '' jika toko ada tapi cabang kosong, None jika kdtk tidak ada)."""
    kdtk_clean = (kdtk or "").strip().upper()
    if not kdtk_clean:
        return None
    with connections["master_toko_db"].cursor() as cursor:
        cursor.execute(
            """
            SELECT TRIM(sl.branch_id)
            FROM store_profile sp
            LEFT JOIN store_location sl ON sp.loc_id = sl.loc_id
            WHERE UPPER(TRIM(sp.kdtk)) = %s
            LIMIT 1;
            """,
            [kdtk_clean],
        )
        row = cursor.fetchone()
        if not row:
            return None
        return (row[0] or "").strip().upper()


def get_all_branches_list(allowed_branch_id: str | None = None) -> list[dict]:
    branch_filter = (allowed_branch_id or "").strip().upper()
    with connections["master_toko_db"].cursor() as cursor:
        if branch_filter:
            cursor.execute(
                """
                SELECT TRIM(branch_id) AS branch_id, name, region
                FROM branch
                WHERE UPPER(TRIM(branch_id)) = %s
                ORDER BY TRIM(branch_id) ASC;
                """,
                [branch_filter],
            )
        else:
            cursor.execute(
                """
                SELECT TRIM(branch_id) AS branch_id, name, region
                FROM branch
                ORDER BY TRIM(branch_id) ASC;
                """
            )
        return [
            {"branch_id": r[0], "name": r[1], "region": r[2]}
            for r in cursor.fetchall()
        ]


def search_admin_stores(q: str = "", branch_id: str = "", limit: int = 30) -> list[dict]:
    conditions = ["1=1"]
    params: list = []

    q_clean = (q or "").strip()
    if q_clean:
        like_term = f"%{q_clean}%"
        conditions.append(
            "(sp.kdtk ILIKE %s OR sp.loc_id ILIKE %s OR sp.store_name ILIKE %s)"
        )
        params.extend([like_term, like_term, like_term])

    branch_clean = (branch_id or "").strip().upper()
    if branch_clean:
        conditions.append("UPPER(TRIM(sl.branch_id)) = %s")
        params.append(branch_clean)

    where_sql = " AND ".join(conditions)
    params.append(min(max(limit, 1), 100))

    sql = f"""
        SELECT
            sp.kdtk,
            sp.loc_id,
            sp.store_name,
            TRIM(sl.branch_id) AS branch_id,
            b.name AS branch_name,
            b.region,
            sl.status,
            sp.is_current,
            sp.store_format,
            sp.store_type
        FROM store_profile sp
        LEFT JOIN store_location sl ON sp.loc_id = sl.loc_id
        LEFT JOIN branch b ON UPPER(TRIM(sl.branch_id)) = UPPER(TRIM(b.branch_id))
        WHERE {where_sql}
        ORDER BY sp.is_current DESC, sp.kdtk ASC
        LIMIT %s;
    """

    with connections["master_toko_db"].cursor() as cursor:
        cursor.execute(sql, params)
        rows = cursor.fetchall()

    return [
        {
            "kdtk": r[0],
            "loc_id": r[1],
            "store_name": r[2],
            "branch_id": r[3],
            "branch_name": r[4],
            "region": r[5],
            "status": r[6],
            "is_current": bool(r[7]),
            "store_format": r[8],
            "store_type": r[9],
        }
        for r in rows
    ]


def get_store_leases(kdtk: str) -> list[dict]:
    """Mengambil seluruh histori kontrak sewa & investasi milik kdtk (is_current DESC, awal_periode_sewa DESC)."""
    kdtk_clean = (kdtk or "").strip().upper()
    if not kdtk_clean:
        return []

    cols_sql = ", ".join(FACT_LEASE_ALL_COLS)
    with connections["master_toko_db"].cursor() as cursor:
        cursor.execute(
            f"""
            SELECT {cols_sql}
            FROM fact_lease
            WHERE UPPER(TRIM(kdtk)) = %s
            ORDER BY is_current DESC, awal_periode_sewa DESC;
            """,
            [kdtk_clean],
        )
        rows = cursor.fetchall()

    results: list[dict] = []
    for row in rows:
        item = dict(zip(FACT_LEASE_ALL_COLS, row))
        payback_val = item.get("payback")
        results.append(
            {
                "kdtk": item["kdtk"],
                "awal_periode_sewa": _to_iso(item["awal_periode_sewa"])[:10] if item["awal_periode_sewa"] else None,
                "estimasi_opsi": _to_iso(item["estimasi_opsi"])[:10] if item["estimasi_opsi"] else None,
                "akhir_periode_sewa": (
                    _to_iso(item["akhir_periode_sewa"])[:10]
                    if item["akhir_periode_sewa"]
                    else None
                ),
                "total_investasi_pph_ppn": _to_float(item["total_investasi_pph_ppn"]),
                "ppn": _to_float(item["ppn"]),
                "total_investasi_pph": _to_float(item["total_investasi_pph"]),
                "ebitda_investasi": _to_float(item["ebitda_investasi"]),
                "payback": round(float(payback_val), 2) if payback_val is not None else None,
                "nilai_sipil": _to_float(item["nilai_sipil"]),
                "jenis_bangunan": item["jenis_bangunan"] or "",
                "sewa_per_tahun": _to_float(item["sewa_per_tahun"]),
                "sewa_murah": _to_float(item["sewa_murah"]),
                "sewa_wajar": _to_float(item["sewa_wajar"]),
                "sewa_mahal": _to_float(item["sewa_mahal"]),
                "sipil_murah": _to_float(item["sipil_murah"]),
                "sipil_wajar": _to_float(item["sipil_wajar"]),
                "sipil_mahal": _to_float(item["sipil_mahal"]),
                "kepemilikan": item["kepemilikan"] or "",
                "is_current": bool(item["is_current"]),
            }
        )
    return results


def get_admin_store_detail(kdtk: str) -> dict | None:
    kdtk_clean = (kdtk or "").strip().upper()
    if not kdtk_clean:
        return None

    sql = """
        SELECT
            sp.kdtk,
            sp.loc_id,
            sp.predecessor,
            sp.is_current,
            sp.store_name,
            sp.store_format,
            sp.store_type,
            sp.class,
            sp.subclass,
            sp.domain,
            sp.subdomain,
            sp.socioclass,
            sp.dc,
            sp.spdrab,
            sp.spdrab_dry,
            sp.spdrab_coffee,
            sp.spdrab_noncoffee,
            sp.tglbuka,
            sp.tglpkm,
            sp.tgltutup,
            sp.modis,
            sp.cooler,
            sp.updated_at AS profile_updated_at,
            sp.updated_by_id AS profile_updated_by_id,
            TRIM(sl.branch_id) AS branch_id,
            sl.status,
            sl.province,
            sl.regency,
            sl.district,
            sl.village,
            sl.updated_at AS location_updated_at,
            sl.updated_by_id AS location_updated_by_id,
            b.name AS branch_name,
            b.region
        FROM store_profile sp
        LEFT JOIN store_location sl ON sp.loc_id = sl.loc_id
        LEFT JOIN branch b ON UPPER(TRIM(sl.branch_id)) = UPPER(TRIM(b.branch_id))
        WHERE UPPER(TRIM(sp.kdtk)) = %s
        LIMIT 1;
    """

    with connections["master_toko_db"].cursor() as cursor:
        cursor.execute(sql, [kdtk_clean])
        row = cursor.fetchone()

    if not row:
        return None

    branch_code = (row[24] or "").strip().upper()
    hier_lookup = _build_branch_hierarchy_lookup()
    hier = hier_lookup.get(branch_code, {"sm": "-", "rlm": "-", "locam": "-"})

    prof_upd_at = row[22]
    prof_upd_by = row[23]
    loc_upd_at = row[30]
    loc_upd_by = row[31]

    last_updated_at = prof_upd_at
    last_updated_by_id = prof_upd_by
    if loc_upd_at and (not prof_upd_at or loc_upd_at > prof_upd_at):
        last_updated_at = loc_upd_at
        last_updated_by_id = loc_upd_by
    elif last_updated_by_id is None and loc_upd_by is not None:
        last_updated_by_id = loc_upd_by

    updated_by_name = None
    if last_updated_by_id:
        upd_user = (
            User.objects
            .filter(nik=last_updated_by_id)
            .values("username", "full_name")
            .first()
        )
        if upd_user:
            updated_by_name = upd_user["full_name"] or upd_user["username"]

    return {
        "context": {
            "kdtk": row[0],
            "loc_id": row[1],
            "predecessor": row[2],
            "is_current": bool(row[3]),
            "region": row[33] or "-",
            "sm": hier["sm"],
            "rlm": hier["rlm"],
            "locam": hier["locam"],
            "branch_id": branch_code,
            "branch_name": row[32] or branch_code,
            "status": row[25] or "ACTIVE",
            "updated_at": _to_iso(last_updated_at),
            "updated_by_id": last_updated_by_id,
            "updated_by_name": updated_by_name,
        },
        "location": {
            "branch_id": branch_code,
            "status": row[25] or "ACTIVE",
            "province": row[26] or "",
            "regency": row[27] or "",
            "district": row[28] or "",
            "village": row[29] or "",
        },
        "profile": {
            "store_name": row[4] or "",
            "is_current": bool(row[3]),
            "store_format": row[5] or "",
            "store_type": row[6] or "",
            "class": row[7] or "",
            "subclass": row[8] or "",
            "domain": row[9] or "",
            "subdomain": row[10] or "",
            "socioclass": row[11] or "",
            "dc": row[12] or "",
            "spdrab": float(row[13]) if row[13] is not None else None,
            "spdrab_dry": float(row[14]) if row[14] is not None else None,
            "spdrab_coffee": float(row[15]) if row[15] is not None else None,
            "spdrab_noncoffee": float(row[16]) if row[16] is not None else None,
            "tglbuka": _to_iso(row[17]),
            "tglpkm": _to_iso(row[18]),
            "tgltutup": _to_iso(row[19]),
            "modis": row[20],
            "cooler": row[21],
        },
        "leases": get_store_leases(row[0]),
        "lease_options": {
            "jenis_bangunan": list(VALID_JENIS_BANGUNAN),
            "kepemilikan": list(VALID_KEPEMILIKAN),
        },
    }


def update_admin_store(
    kdtk: str,
    location_data: dict,
    profile_data: dict,
    updated_by_nik: int,
) -> dict | None:
    """
    Menyimpan perubahan ke store_location dan store_profile secara atomik
    di master_toko_db sambil mencatat updated_by_id = request.user.nik dan updated_at.
    """
    kdtk_clean = (kdtk or "").strip().upper()
    now_ts = timezone.now()
    conn = connections["master_toko_db"]
    is_postgres = conn.vendor == "postgresql"

    with transaction.atomic(using="master_toko_db"):
        with conn.cursor() as cursor:
            lock_suffix = "FOR UPDATE" if is_postgres else ""
            cursor.execute(
                f"""
                SELECT sp.kdtk, sp.loc_id
                FROM store_profile sp
                WHERE UPPER(TRIM(sp.kdtk)) = %s
                {lock_suffix};
                """,
                [kdtk_clean],
            )
            found = cursor.fetchone()
            if not found:
                return None

            db_kdtk, db_loc_id = found[0], found[1]

            if location_data:
                # Hindari UPDATE redundan pada store_location jika hanya branch_id yang dikirim dan nilainya identik
                if set(location_data.keys()) == {"branch_id"}:
                    cursor.execute(
                        "SELECT UPPER(TRIM(branch_id)) FROM store_location WHERE loc_id = %s LIMIT 1;",
                        [db_loc_id],
                    )
                    cur_b = cursor.fetchone()
                    if cur_b and cur_b[0] == str(location_data["branch_id"] or "").strip().upper():
                        location_data = {}

            if location_data:
                loc_fields_map = {
                    "branch_id": "branch_id",
                    "status": "status",
                    "province": "province",
                    "regency": "regency",
                    "district": "district",
                    "village": "village",
                }
                set_clauses = []
                params = []
                branch_name_sync = None

                for key, col in loc_fields_map.items():
                    if key in location_data:
                        val = location_data[key]
                        if key == "branch_id" and val:
                            val = str(val).strip().upper()
                            cursor.execute(
                                "SELECT name FROM branch WHERE UPPER(TRIM(branch_id)) = %s LIMIT 1;",
                                [val],
                            )
                            b_row = cursor.fetchone()
                            if not b_row:
                                raise ValueError(f"Kode cabang '{val}' tidak ditemukan di tabel branch.")
                            branch_name_sync = b_row[0]
                        elif isinstance(val, str):
                            val = val.strip() or None
                        set_clauses.append(f"{col} = %s")
                        params.append(val)

                if set_clauses:
                    set_clauses.extend(["updated_by_id = %s", "updated_at = %s"])
                    params.extend([updated_by_nik, now_ts, db_loc_id])
                    cursor.execute(
                        f"""
                        UPDATE store_location
                        SET {", ".join(set_clauses)}
                        WHERE loc_id = %s;
                        """,
                        params,
                    )

                if branch_name_sync is not None:
                    cursor.execute(
                        """
                        UPDATE store_profile
                        SET branch_name = %s
                        WHERE kdtk = %s;
                        """,
                        [branch_name_sync, db_kdtk],
                    )

            if profile_data:
                prof_fields_map = {
                    "store_name": "store_name",
                    "is_current": "is_current",
                    "store_format": "store_format",
                    "store_type": "store_type",
                    "class": '"class"',
                    "subclass": "subclass",
                    "domain": "domain",
                    "subdomain": "subdomain",
                    "socioclass": "socioclass",
                    "dc": "dc",
                    "spdrab": "spdrab",
                    "spdrab_dry": "spdrab_dry",
                    "spdrab_coffee": "spdrab_coffee",
                    "spdrab_noncoffee": "spdrab_noncoffee",
                    "tglbuka": "tglbuka",
                    "tglpkm": "tglpkm",
                    "tgltutup": "tgltutup",
                    "modis": "modis",
                    "cooler": "cooler",
                }
                set_clauses = []
                params = []
                for key, col in prof_fields_map.items():
                    if key in profile_data:
                        val = profile_data[key]
                        if isinstance(val, str):
                            val = val.strip() or None
                        set_clauses.append(f"{col} = %s")
                        params.append(val)

                if set_clauses:
                    set_clauses.extend(["updated_by_id = %s", "updated_at = %s"])
                    params.extend([updated_by_nik, now_ts, db_kdtk])
                    cursor.execute(
                        f"""
                        UPDATE store_profile
                        SET {", ".join(set_clauses)}
                        WHERE kdtk = %s;
                        """,
                        params,
                    )

    return get_admin_store_detail(db_kdtk)


def update_single_lease_row(
    kdtk: str,
    awal_periode_sewa_raw: str,
    payload: dict[str, Any],
    updated_by_nik: int,
) -> list[dict]:
    """
    Memperbarui nilai kolom pada baris fact_lease (kdtk, awal_periode_sewa) yang sudah ada (Flow Save).
    Menggunakan coerce_lease_field dari csv_helpers.py untuk validasi domain & tipe data.
    """
    kdtk_clean = (kdtk or "").strip().upper()
    periode_date = coerce_lease_field("awal_periode_sewa", awal_periode_sewa_raw)
    if not kdtk_clean or not periode_date:
        raise ValueError("KDTK dan awal_periode_sewa tidak valid.")

    set_clauses: list[str] = []
    params: list[Any] = []

    for col in EDITABLE_LEASE_FIELDS:
        if col in payload:
            coerced = coerce_lease_field(col, payload[col])
            if isinstance(coerced, Decimal):
                coerced = float(coerced)
            set_clauses.append(f"{col} = %s")
            params.append(coerced)

    if not set_clauses:
        raise ValueError("Tidak ada kolom sewa yang dikirim untuk diperbarui.")

    conn = connections["master_toko_db"]
    with transaction.atomic(using="master_toko_db"):
        with conn.cursor() as cursor:
            cursor.execute(
                """
                SELECT kdtk
                FROM fact_lease
                WHERE UPPER(TRIM(kdtk)) = %s
                  AND awal_periode_sewa = %s;
                """,
                [kdtk_clean, periode_date.strftime("%Y-%m-%d")],
            )
            row = cursor.fetchone()
            if not row:
                raise LookupError(
                    f"Data sewa KDTK '{kdtk_clean}' untuk periode '{periode_date}' tidak ditemukan."
                )

            db_kdtk = row[0]
            params.extend([db_kdtk, periode_date.strftime("%Y-%m-%d")])
            cursor.execute(
                f"""
                UPDATE fact_lease
                SET {", ".join(set_clauses)}
                WHERE kdtk = %s
                  AND awal_periode_sewa = %s;
                """,
                params,
            )

            cursor.execute(
                """
                UPDATE store_profile
                SET updated_by_id = %s, updated_at = %s
                WHERE UPPER(TRIM(kdtk)) = %s;
                """,
                [updated_by_nik, timezone.now(), kdtk_clean],
            )

    return get_store_leases(kdtk_clean)


def insert_new_lease_period(
    kdtk: str,
    payload: dict[str, Any],
    updated_by_nik: int,
) -> list[dict]:
    """
    Menambahkan periode sewa baru dengan alur SCD Type 2 (Flow Add -> Insert):
    1. Validasi ketat 5 kolom wajib: awal_periode_sewa, estimasi_opsi, akhir_periode_sewa,
       total_investasi_pph_ppn, dan ebitda_investasi.
    2. Pastikan awal_periode_sewa belum terdaftar pada kdtk tersebut.
    3. Jalankan sync_fact_lease_scd2() untuk menonaktifkan baris lama (is_current = FALSE)
       dan menyisipkan baris baru dengan is_current = TRUE secara atomik.
    """
    kdtk_clean = (kdtk or "").strip().upper()
    if not kdtk_clean:
        raise ValueError("KDTK tidak valid.")

    missing_labels = []
    coerced_payload: dict[str, Any] = {"kdtk": kdtk_clean, "is_current": True}

    for req_col in REQUIRED_NEW_LEASE_FIELDS:
        raw_val = payload.get(req_col)
        coerced_val = coerce_lease_field(req_col, raw_val)
        if coerced_val is None or coerced_val == "":
            missing_labels.append(req_col)
        else:
            coerced_payload[req_col] = coerced_val

    if missing_labels:
        raise ValueError(
            f"Kolom wajib berikut harus diisi: {', '.join(missing_labels)}."
        )

    for opt_col in EDITABLE_LEASE_FIELDS:
        if opt_col not in coerced_payload and opt_col in payload:
            coerced_payload[opt_col] = coerce_lease_field(opt_col, payload.get(opt_col))

    new_periode: date = coerced_payload["awal_periode_sewa"]

    with transaction.atomic(using="master_toko_db"):
        with connections["master_toko_db"].cursor() as cursor:
            cursor.execute(
                "SELECT kdtk FROM store_profile WHERE UPPER(TRIM(kdtk)) = %s LIMIT 1;",
                [kdtk_clean],
            )
            sp_row = cursor.fetchone()
            if not sp_row:
                raise LookupError(f"Toko dengan KDTK '{kdtk_clean}' tidak ditemukan.")
            coerced_payload["kdtk"] = sp_row[0]

            cursor.execute(
                """
                SELECT 1
                FROM fact_lease
                WHERE UPPER(TRIM(kdtk)) = %s
                  AND awal_periode_sewa = %s
                LIMIT 1;
                """,
                [kdtk_clean, new_periode.strftime("%Y-%m-%d")],
            )
            if cursor.fetchone():
                raise ValueError(
                    f"Periode sewa {new_periode.isoformat()} sudah ada untuk KDTK '{kdtk_clean}'. "
                    "Gunakan tombol Save pada baris tersebut untuk memperbarui data."
                )

        sync_fact_lease_scd2(
            [coerced_payload],
            using="master_toko_db",
            default_is_current=True,
        )

        with connections["master_toko_db"].cursor() as cursor:
            cursor.execute(
                """
                UPDATE store_profile
                SET updated_by_id = %s, updated_at = %s
                WHERE UPPER(TRIM(kdtk)) = %s;
                """,
                [updated_by_nik, timezone.now(), kdtk_clean],
            )

    return get_store_leases(kdtk_clean)


def delete_single_lease_row(
    kdtk: str,
    awal_periode_sewa_raw: str,
    updated_by_nik: int,
) -> list[dict]:
    """
    Menghapus satu baris periode sewa dari fact_lease.
    Jika baris yang dihapus berstatus is_current = TRUE, otomatis promosikan periode terbaru yang tersisa menjadi is_current = TRUE.
    """
    kdtk_clean = (kdtk or "").strip().upper()
    periode_date = coerce_lease_field("awal_periode_sewa", awal_periode_sewa_raw)
    if not kdtk_clean or not periode_date:
        raise ValueError("KDTK dan awal_periode_sewa tidak valid.")

    periode_str = periode_date.strftime("%Y-%m-%d")
    conn = connections["master_toko_db"]
    with transaction.atomic(using="master_toko_db"):
        with conn.cursor() as cursor:
            cursor.execute(
                """
                SELECT kdtk, is_current
                FROM fact_lease
                WHERE UPPER(TRIM(kdtk)) = %s
                  AND awal_periode_sewa = %s
                LIMIT 1;
                """,
                [kdtk_clean, periode_str],
            )
            row = cursor.fetchone()
            if not row:
                raise LookupError(
                    f"Data sewa KDTK '{kdtk_clean}' untuk periode '{periode_str}' tidak ditemukan."
                )

            db_kdtk, was_current = row[0], bool(row[1])
            cursor.execute(
                """
                DELETE FROM fact_lease
                WHERE kdtk = %s
                  AND awal_periode_sewa = %s;
                """,
                [db_kdtk, periode_str],
            )

            if was_current:
                cursor.execute(
                    """
                    SELECT awal_periode_sewa
                    FROM fact_lease
                    WHERE kdtk = %s
                    ORDER BY awal_periode_sewa DESC
                    LIMIT 1;
                    """,
                    [db_kdtk],
                )
                latest_remaining = cursor.fetchone()
                if latest_remaining:
                    cursor.execute(
                        """
                        UPDATE fact_lease
                        SET is_current = TRUE
                        WHERE kdtk = %s
                          AND awal_periode_sewa = %s;
                        """,
                        [db_kdtk, latest_remaining[0]],
                    )

            cursor.execute(
                """
                UPDATE store_profile
                SET updated_by_id = %s, updated_at = %s
                WHERE UPPER(TRIM(kdtk)) = %s;
                """,
                [updated_by_nik, timezone.now(), kdtk_clean],
            )

    return get_store_leases(kdtk_clean)
