from datetime import date, datetime
from django.db import connections, transaction
from django.utils import timezone
from apps.accounts.models import User


def _to_iso(val) -> str | None:
    if val is None:
        return None
    if isinstance(val, (date, datetime)):
        return val.isoformat()
    s = str(val).strip()
    return s or None



def _build_branch_hierarchy_lookup() -> dict[str, dict]:
    """
    Resolusi rantai hierarki SM -> RLM -> LOCAM -> CABANG dari database default (SQLite)
    agar setiap cabang memiliki info hierarki tanpa query lintas database.
    """
    cabang_users = (
        User.objects
        .filter(role=User.RoleChoices.CABANG)
        .select_related("manager__manager__manager")
    )
    lookup: dict[str, dict] = {}
    for u in cabang_users:
        code = (u.kode_cabang or u.username or "").strip().upper()
        if not code:
            continue
        locam_u = u.manager if u.manager and u.manager.role == User.RoleChoices.LOCAM else None
        rlm_u = (
            locam_u.manager
            if locam_u and locam_u.manager and locam_u.manager.role == User.RoleChoices.RLM
            else (u.manager if u.manager and u.manager.role == User.RoleChoices.RLM else None)
        )
        sm_u = (
            rlm_u.manager
            if rlm_u and rlm_u.manager and rlm_u.manager.role == User.RoleChoices.SM
            else None
        )
        lookup[code] = {
            "sm": sm_u.username if sm_u else "-",
            "rlm": rlm_u.username if rlm_u else "-",
            "locam": locam_u.username if locam_u else "-",
        }
    return lookup


def get_all_branches_list() -> list[dict]:
    with connections["master_toko_db"].cursor() as cursor:
        cursor.execute(
            """
            SELECT TRIM(branch_id) AS branch_id, name, region
            FROM public.branch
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

    # Audit terakhir (ambil yang paling baru antara store_profile dan store_location)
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

    with transaction.atomic(using="master_toko_db"):
        with connections["master_toko_db"].cursor() as cursor:
            cursor.execute(
                """
                SELECT sp.kdtk, sp.loc_id
                FROM store_profile sp
                WHERE UPPER(TRIM(sp.kdtk)) = %s
                FOR UPDATE;
                """,
                [kdtk_clean],
            )
            found = cursor.fetchone()
            if not found:
                return None

            db_kdtk, db_loc_id = found[0], found[1]

            # 1. Update store_location jika ada payload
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
                                "SELECT name FROM public.branch WHERE UPPER(TRIM(branch_id)) = %s LIMIT 1;",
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

            # 2. Update store_profile jika ada payload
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
