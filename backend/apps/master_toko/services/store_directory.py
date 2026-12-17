from datetime import date, datetime
from decimal import Decimal
from django.db import connections
from apps.accounts.models import User
from apps.master_toko.services.analytics import normalize_month_list, resolve_hierarchy_rows


def _serialize_val(val):
    if isinstance(val, (datetime, date)):
        return val.isoformat()
    if isinstance(val, Decimal):
        return float(val)
    return val


def _row_to_dict(cursor, row) -> dict:
    cols = [col[0] for col in cursor.description]
    return {cols[i]: _serialize_val(row[i]) for i in range(len(cols))}


def get_store_directory_data(
    user: User,
    q: str = "",
    sm: str = "",
    rlm: str = "",
    locam: str = "",
    branch_id: str = "",
    status: str = "",
    store_format: str = "",
    store_type: str = "",
    domain: str = "",
    is_current: str = "true",
    bulan_go: list[str] | None = None,
    page: int = 1,
    page_size: int = 20,
) -> dict:
    """
    Direktori pencarian & paginasi toko dalam cakupan allowed_branches RBAC user.
    """
    page = max(1, int(page or 1))
    page_size = min(100, max(5, int(page_size or 20)))

    scoped_rows, _ = resolve_hierarchy_rows(user)
    hierarchy_by_branch = {}
    for r in scoped_rows:
        cab = (r.get("CABANG") or "").strip()
        if cab:
            hierarchy_by_branch[cab] = {
                "SM": r.get("SM") or "-",
                "RLM": r.get("RLM") or "-",
                "LOCAM": r.get("LOCAM") or "-",
                "CABANG": cab,
            }

    # Filter opsi dropdown hierarki sesuai scope user
    sm_options = sorted({r["SM"] for r in scoped_rows if r.get("SM")})
    rlm_options = sorted({
        r["RLM"] for r in scoped_rows
        if r.get("RLM") and (not sm or r.get("SM") == sm)
    })
    locam_options = sorted({
        r["LOCAM"] for r in scoped_rows
        if r.get("LOCAM")
        and (not sm or r.get("SM") == sm)
        and (not rlm or r.get("RLM") == rlm)
    })
    branch_options = sorted({
        r["CABANG"] for r in scoped_rows
        if r.get("CABANG")
        and (not sm or r.get("SM") == sm)
        and (not rlm or r.get("RLM") == rlm)
        and (not locam or r.get("LOCAM") == locam)
    })

    effective_branches = [b for b in branch_options if (not branch_id or b == branch_id)]

    if not effective_branches:
        return {
            "total_count": 0,
            "page": page,
            "page_size": page_size,
            "total_pages": 0,
            "items": [],
            "filter_options": {
                "sm": sm_options,
                "rlm": rlm_options,
                "locam": locam_options,
                "branches": branch_options,
                "statuses": ["ACTIVE", "INACTIVE"],
                "store_formats": [],
                "store_types": [],
                "domains": [],
            },
        }

    with connections["master_toko_db"].cursor() as cursor:
        # 1. Ambil opsi filter unik dalam scope allowed_branches user
        all_allowed = sorted(hierarchy_by_branch.keys())
        cursor.execute(
            """
            SELECT
                ARRAY(
                    SELECT DISTINCT TRIM(sp.store_format)
                    FROM store_profile sp
                    JOIN store_location sl ON sp.loc_id = sl.loc_id
                    WHERE TRIM(sl.branch_id) = ANY(%s)
                      AND sp.store_format IS NOT NULL AND TRIM(sp.store_format) <> ''
                    ORDER BY 1
                ),
                ARRAY(
                    SELECT DISTINCT TRIM(sp.store_type)
                    FROM store_profile sp
                    JOIN store_location sl ON sp.loc_id = sl.loc_id
                    WHERE TRIM(sl.branch_id) = ANY(%s)
                      AND sp.store_type IS NOT NULL AND TRIM(sp.store_type) <> ''
                    ORDER BY 1
                ),
                ARRAY(
                    SELECT DISTINCT TRIM(sp.domain)
                    FROM store_profile sp
                    JOIN store_location sl ON sp.loc_id = sl.loc_id
                    WHERE TRIM(sl.branch_id) = ANY(%s)
                      AND sp.domain IS NOT NULL AND TRIM(sp.domain) <> ''
                    ORDER BY 1
                )
            """,
            [all_allowed, all_allowed, all_allowed],
        )
        opt_row = cursor.fetchone() or ([], [], [])

        # 2. Bangun kondisi WHERE dinamis
        where_clauses = ["TRIM(sl.branch_id) = ANY(%s)"]
        params: list = [effective_branches]

        q_clean = (q or "").strip()
        if q_clean:
            where_clauses.append(
                "(sp.kdtk ILIKE %s OR sp.loc_id ILIKE %s OR sp.store_name ILIKE %s)"
            )
            like_val = f"%{q_clean}%"
            params.extend([like_val, like_val, like_val])

        status_clean = (status or "").strip().upper()
        if status_clean in ("ACTIVE", "INACTIVE"):
            where_clauses.append("UPPER(TRIM(sl.status)) = %s")
            params.append(status_clean)

        if store_format and store_format.strip():
            where_clauses.append("TRIM(sp.store_format) = %s")
            params.append(store_format.strip())

        if store_type and store_type.strip():
            where_clauses.append("TRIM(sp.store_type) = %s")
            params.append(store_type.strip())

        if domain and domain.strip():
            where_clauses.append("TRIM(sp.domain) = %s")
            params.append(domain.strip())

        bulan_go_clean = normalize_month_list(bulan_go) if bulan_go else []
        if bulan_go_clean:
            conditions.append("DATE_TRUNC('month', sp.tglbuka)::date = ANY(%s::date[])")
            params.append(bulan_go_clean)

        is_cur_clean = (is_current or "").strip().lower()
        if is_cur_clean == "true":
            where_clauses.append("sp.is_current IS TRUE")
        elif is_cur_clean == "false":
            where_clauses.append("sp.is_current IS FALSE")

        where_sql = " AND ".join(where_clauses)

        # 3. Hitung total baris
        cursor.execute(
            f"""
            SELECT COUNT(*)
            FROM store_profile sp
            JOIN store_location sl ON sp.loc_id = sl.loc_id
            WHERE {where_sql}
            """,
            params,
        )
        total_count = cursor.fetchone()[0] or 0
        total_pages = (total_count + page_size - 1) // page_size if total_count > 0 else 0
        offset = (page - 1) * page_size

        # 4. Ambil data paginasi + SPD periode terbaru
        cursor.execute(
            f"""
            WITH latest_period AS (
                SELECT MAX(periode) AS max_p FROM fact_spd_monthly
            )
            SELECT
                sp.kdtk,
                sp.loc_id,
                sp.store_name,
                TRIM(sl.branch_id) AS branch_id,
                COALESCE(b.name, sp.branch_name, TRIM(sl.branch_id)) AS branch_name,
                b.region,
                sl.status AS location_status,
                sl.province,
                sl.regency,
                sp.is_current,
                sp.predecessor,
                sp.store_format,
                sp.store_type,
                sp.domain,
                sp.class,
                sp.tglbuka,
                sp.spdrab,
                lp.max_p AS latest_spd_periode,
                spd.spd AS latest_spd,
                CASE
                    WHEN spd.spd IS NULL OR sp.spdrab IS NULL OR sp.spdrab <= 0 THEN NULL
                    WHEN spd.spd > sp.spdrab THEN 'OVER'
                    ELSE 'UNDER'
                END AS spd_status,
                CASE
                    WHEN spd.spd IS NULL OR sp.spdrab IS NULL OR sp.spdrab <= 0 THEN NULL
                    ELSE ROUND(((spd.spd / sp.spdrab) * 100.0)::numeric, 2)
                END AS spd_ach_pct
            FROM store_profile sp
            JOIN store_location sl ON sp.loc_id = sl.loc_id
            LEFT JOIN branch b ON TRIM(sl.branch_id) = TRIM(b.branch_id)
            CROSS JOIN latest_period lp
            LEFT JOIN fact_spd_monthly spd
                ON sp.kdtk = spd.kdtk AND spd.periode = lp.max_p
            WHERE {where_sql}
            ORDER BY sp.is_current DESC, sp.tglbuka DESC NULLS LAST, sp.kdtk ASC
            LIMIT %s OFFSET %s
            """,
            params + [page_size, offset],
        )

        items = []
        for row in cursor.fetchall():
            item = _row_to_dict(cursor, row)
            h = hierarchy_by_branch.get(item["branch_id"], {})
            item["sm"] = h.get("SM", "-")
            item["rlm"] = h.get("RLM", "-")
            item["locam"] = h.get("LOCAM", "-")
            items.append(item)

    return {
        "total_count": total_count,
        "page": page,
        "page_size": page_size,
        "total_pages": total_pages,
        "items": items,
        "filter_options": {
            "sm": sm_options,
            "rlm": rlm_options,
            "locam": locam_options,
            "branches": branch_options,
            "statuses": ["ACTIVE", "INACTIVE"],
            "store_formats": list(opt_row[0] or []),
            "store_types": list(opt_row[1] or []),
            "domains": list(opt_row[2] or []),
        },
    }


def get_store_detail_data(user: User, kdtk: str) -> dict | None:
    """
    Mengambil profil lengkap 1 toko (StoreProfile + StoreLocation + Branch + Koordinat PostGIS)
    serta riwayat 12 bulan terakhir FactSpdMonthly dan FactPnl.
    Mengembalikan None jika kdtk tidak ditemukan atau berada di luar scope RBAC user.
    """
    kdtk_clean = (kdtk or "").strip().upper()
    if not kdtk_clean:
        return None

    scoped_rows, _ = resolve_hierarchy_rows(user)
    hierarchy_by_branch = {
        (r.get("CABANG") or "").strip(): r
        for r in scoped_rows
        if r.get("CABANG")
    }
    allowed_branches = sorted(hierarchy_by_branch.keys())
    if not allowed_branches:
        return None

    with connections["master_toko_db"].cursor() as cursor:
        # 1. Profil Lengkap + Lokasi + Ekstraksi PostGIS Latitude & Longitude
        cursor.execute(
            """
            SELECT
                sp.*,
                TRIM(sl.branch_id) AS branch_id,
                b.region AS branch_region,
                COALESCE(b.name, sp.branch_name) AS branch_full_name,
                sl.status AS location_status,
                sl.province,
                sl.regency,
                sl.district,
                sl.village,
                CASE
                    WHEN sl.coordinate IS NOT NULL
                    THEN ROUND(ST_Y(sl.coordinate::geometry)::numeric, 6)
                    ELSE NULL
                END AS latitude,
                CASE
                    WHEN sl.coordinate IS NOT NULL
                    THEN ROUND(ST_X(sl.coordinate::geometry)::numeric, 6)
                    ELSE NULL
                END AS longitude,
                sl.created_at AS location_created_at,
                sl.updated_at AS location_updated_at
            FROM store_profile sp
            JOIN store_location sl ON sp.loc_id = sl.loc_id
            LEFT JOIN branch b ON TRIM(sl.branch_id) = TRIM(b.branch_id)
            WHERE UPPER(TRIM(sp.kdtk)) = %s
              AND TRIM(sl.branch_id) = ANY(%s)
            LIMIT 1
            """,
            [kdtk_clean, allowed_branches],
        )
        profile_row = cursor.fetchone()
        if not profile_row:
            return None

        profile = _row_to_dict(cursor, profile_row)
        cabang = profile.get("branch_id") or ""
        h = hierarchy_by_branch.get(cabang, {})
        profile["hierarchy"] = {
            "sm": h.get("SM") or "-",
            "rlm": h.get("RLM") or "-",
            "locam": h.get("LOCAM") or "-",
            "cabang": cabang,
            "region": profile.get("branch_region") or "-",
        }

        # 2. Cek info Predecessor & KDTK lain pada loc_id yang sama
        predecessor_info = None
        pred_code = (profile.get("predecessor") or "").strip().upper()
        if pred_code:
            cursor.execute(
                """
                SELECT kdtk, store_name, store_format, tglbuka, tgltutup, is_current
                FROM store_profile
                WHERE UPPER(TRIM(kdtk)) = %s
                LIMIT 1
                """,
                [pred_code],
            )
            pred_row = cursor.fetchone()
            if pred_row:
                predecessor_info = _row_to_dict(cursor, pred_row)

        sibling_profiles = []
        if profile.get("loc_id"):
            cursor.execute(
                """
                SELECT kdtk, store_name, store_format, is_current, predecessor, tglbuka, tgltutup
                FROM store_profile
                WHERE loc_id = %s
                ORDER BY is_current DESC, tglbuka DESC NULLS LAST, kdtk ASC
                """,
                [profile["loc_id"]],
            )
            sibling_profiles = [_row_to_dict(cursor, r) for r in cursor.fetchall()]

        # 3. Riwayat FactSpdMonthly 12 Bulan Terakhir (diurutkan kronologis ASC untuk chart)
        cursor.execute(
            """
            SELECT * FROM (
                SELECT
                    periode,
                    spd,
                    spd_dry,
                    spd_coffee,
                    spd_noncoffee,
                    std,
                    apc,
                    gm
                FROM fact_spd_monthly
                WHERE UPPER(TRIM(kdtk)) = %s
                ORDER BY periode DESC
                LIMIT 12
            ) sub
            ORDER BY periode ASC
            """,
            [kdtk_clean],
        )
        spd_history = []
        spdrab_val = profile.get("spdrab")
        for r in cursor.fetchall():
            item = _row_to_dict(cursor, r)
            item["spdrab"] = spdrab_val
            if spdrab_val and spdrab_val > 0 and item.get("spd") is not None:
                item["ach_pct"] = round((item["spd"] / spdrab_val) * 100.0, 2)
                item["status"] = "OVER" if item["spd"] > spdrab_val else "UNDER"
            else:
                item["ach_pct"] = None
                item["status"] = None
            spd_history.append(item)

        # 4. Riwayat FactPnl 12 Bulan Terakhir (diurutkan kronologis ASC untuk chart)
        cursor.execute(
            """
            SELECT * FROM (
                SELECT
                    periode,
                    pnl,
                    ebit,
                    ebitda
                FROM fact_pnl
                WHERE UPPER(TRIM(kdtk)) = %s
                ORDER BY periode DESC
                LIMIT 12
            ) sub
            ORDER BY periode ASC
            """,
            [kdtk_clean],
        )
        pnl_history = [_row_to_dict(cursor, r) for r in cursor.fetchall()]

        # 5. Data Kontrak Sewa & Investasi (fact_lease: aktif is_current=TRUE & seluruh riwayat)
        cursor.execute(
            """
            SELECT
                kdtk,
                periode_sewa,
                is_current,
                kepemilikan,
                jenis_bangunan,
                estimasi_opsi,
                estimasi_jatuh_tempo_opsi,
                sewa_per_tahun,
                sewa_murah,
                sewa_wajar,
                sewa_mahal,
                nilai_sipil,
                sipil_murah,
                sipil_wajar,
                sipil_mahal,
                total_investasi_pph,
                ppn,
                total_investasi_pph_ppn,
                ebitda_investasi,
                payback
            FROM fact_lease
            WHERE UPPER(TRIM(kdtk)) = %s
            ORDER BY is_current DESC, periode_sewa DESC NULLS LAST
            """,
            [kdtk_clean],
        )
        lease_rows = [_row_to_dict(cursor, r) for r in cursor.fetchall()]
        active_lease = next((lr for lr in lease_rows if lr.get("is_current")), None)

        if active_lease:
            today = date.today()
            ref_expiry = (
                active_lease.get("estimasi_jatuh_tempo_opsi")
                or active_lease.get("estimasi_opsi")
            )
            if isinstance(ref_expiry, str):
                try:
                    ref_expiry = date.fromisoformat(ref_expiry[:10])
                except ValueError:
                    ref_expiry = None
            elif isinstance(ref_expiry, datetime):
                ref_expiry = ref_expiry.date()

            if isinstance(ref_expiry, date):
                days_to_expiry = (ref_expiry - today).days
                active_lease["days_to_expiry"] = days_to_expiry
                if days_to_expiry < 0:
                    active_lease["expiry_status"] = "EXPIRED"
                elif days_to_expiry <= 180:
                    active_lease["expiry_status"] = "EXPIRING_SOON"
                else:
                    active_lease["expiry_status"] = "ACTIVE"
            else:
                active_lease["days_to_expiry"] = None
                active_lease["expiry_status"] = "NO_EXPIRY"

            # Evaluasi rata-rata EBITDA aktual 12 bulan terakhir vs target ebitda_investasi
            ebitda_vals = [
                float(p["ebitda"])
                for p in pnl_history[-12:]
                if p.get("ebitda") is not None
            ]
            avg_actual_ebitda = (
                round(sum(ebitda_vals) / len(ebitda_vals), 2) if ebitda_vals else None
            )
            active_lease["avg_actual_ebitda_12m"] = avg_actual_ebitda
            target_ebitda = active_lease.get("ebitda_investasi")
            if avg_actual_ebitda is not None and target_ebitda not in (None, 0):
                active_lease["ebitda_ach_pct"] = round(
                    (avg_actual_ebitda / float(target_ebitda)) * 100.0, 2
                )
            else:
                active_lease["ebitda_ach_pct"] = None


    return {
        "profile": profile,
        "predecessor_info": predecessor_info,
        "sibling_profiles": sibling_profiles,
        "spd_history": spd_history,
        "pnl_history": pnl_history,
        "active_lease": active_lease,
        "lease_history": lease_rows,
    }
