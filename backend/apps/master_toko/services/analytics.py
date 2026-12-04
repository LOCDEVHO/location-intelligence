from collections import defaultdict
from datetime import datetime
from django.db import connections
from apps.accounts.models import User
from apps.master_toko.models import Branch, ResumePerformance


def normalize_month_list(raw_values: list[str] | None) -> list[str]:
    if not raw_values:
        return []
    normalized = set()
    for val in raw_values:
        if not val:
            continue
        for part in str(val).split(","):
            s = part.strip()
            if not s:
                continue
            dt = datetime.strptime(s[:10], "%Y-%m-%d").date()
            normalized.add(dt.replace(day=1).strftime("%Y-%m-%d"))
    return sorted(normalized)


def normalize_str_list(raw_values: list[str] | None) -> list[str]:
    if not raw_values:
        return []
    normalized = set()
    for val in raw_values:
        if not val:
            continue
        for part in str(val).split(","):
            s = part.strip().upper()
            if s:
                normalized.add(s)
    return sorted(normalized)


def normalize_single_month(val: str | None) -> str | None:
    if not val or not str(val).strip():
        return None
    dt = datetime.strptime(str(val).strip()[:10], "%Y-%m-%d").date()
    return dt.replace(day=1).strftime("%Y-%m-%d")


def resolve_hierarchy_rows(user: User) -> tuple[list[dict], list[str]]:
    """
    Membaca relasi berjenjang SM -> RLM -> LOCAM -> CABANG dari accounts.User (SQLite).
    Mengembalikan (hierarchy_rows, levels_to_show).
    """
    all_users = list(
        User.objects.filter(is_active=True)
        .values("nik", "username", "full_name", "role", "manager_id", "kode_cabang")
    )
    user_by_nik = {u["nik"]: u for u in all_users}

    branch_ids_db = list(
        Branch.objects.using("master_toko_db").values_list("branch_id", flat=True)
    )
    valid_db_branches = {b.strip().upper() for b in branch_ids_db if b}

    raw_rows = []
    mapped_branches = set()

    # Daftarkan kombinasi SM -> RLM -> LOCAM terdaftar agar dropdown filter Trend selalu terisi
    for u in all_users:
        if u["role"] in ("SM", "RLM", "LOCAM"):
            chain_u = {"SM": "-", "RLM": "-", "LOCAM": "-", "CABANG": ""}
            chain_u[u["role"]] = u["username"].strip().upper()
            curr_mgr_id = u["manager_id"]
            visited = {u["nik"]}
            while curr_mgr_id and curr_mgr_id not in visited:
                visited.add(curr_mgr_id)
                mgr = user_by_nik.get(curr_mgr_id)
                if not mgr:
                    break
                if mgr["role"] in ("SM", "RLM", "LOCAM"):
                    chain_u[mgr["role"]] = mgr["username"].strip().upper()
                curr_mgr_id = mgr["manager_id"]
            raw_rows.append(chain_u)

    # Daftarkan setiap akun CABANG dan rantai atasannya
    for u in all_users:
        if u["role"] != User.RoleChoices.CABANG:
            continue
        cab_code = (u["kode_cabang"] or u["username"] or "").strip().upper()
        if not cab_code:
            continue

        mapped_branches.add(cab_code)
        chain = {"SM": "-", "RLM": "-", "LOCAM": "-", "CABANG": cab_code}

        curr_mgr_id = u["manager_id"]
        visited = {u["nik"]}
        while curr_mgr_id and curr_mgr_id not in visited:
            visited.add(curr_mgr_id)
            mgr = user_by_nik.get(curr_mgr_id)
            if not mgr:
                break
            m_role = mgr["role"]
            if m_role in ("SM", "RLM", "LOCAM"):
                chain[m_role] = mgr["username"].strip().upper()
            curr_mgr_id = mgr["manager_id"]

        raw_rows.append(chain)

    # Tambahkan cabang dari master_toko_db yang belum memiliki akun user CABANG
    for b_code in sorted(valid_db_branches - mapped_branches):
        raw_rows.append({"SM": "-", "RLM": "-", "LOCAM": "-", "CABANG": b_code})

    role = user.role
    uname = user.username.strip().upper()

    if user.is_superadmin or role == User.RoleChoices.ADMIN:
        scoped_rows = raw_rows
        levels_to_show = ["SM", "RLM", "LOCAM", "CABANG"]
    elif role == User.RoleChoices.HO:
        ho_branches = {
            str(b).strip().upper()
            for b in (getattr(user, "assigned_branches", None) or [])
            if str(b).strip()
        }
        if ho_branches:
            scoped_rows = [r for r in raw_rows if r["CABANG"] in ho_branches]
        else:
            scoped_rows = raw_rows
        levels_to_show = ["SM", "RLM", "LOCAM", "CABANG"]
    elif role == User.RoleChoices.SM:
        scoped_rows = [r for r in raw_rows if r["SM"] == uname]
        levels_to_show = ["RLM", "LOCAM", "CABANG"]
    elif role == User.RoleChoices.RLM:
        scoped_rows = [r for r in raw_rows if r["RLM"] == uname]
        levels_to_show = ["LOCAM", "CABANG"]
    elif role == User.RoleChoices.LOCAM:
        scoped_rows = [r for r in raw_rows if r["LOCAM"] == uname]
        levels_to_show = ["CABANG"]
    elif role == User.RoleChoices.CABANG:
        user_cab = (user.kode_cabang or uname).strip().upper()
        scoped_rows = [r for r in raw_rows if r["CABANG"] == user_cab]
        levels_to_show = ["CABANG"]
    else:
        scoped_rows = []
        levels_to_show = []

    return scoped_rows, levels_to_show


def get_filter_period_options(allowed_branches: list[str]) -> dict:
    if not allowed_branches:
        return {"periode_options": [], "bulan_go_options": []}

    with connections["master_toko_db"].cursor() as cursor:
        cursor.execute(
            """
            SELECT DISTINCT periode
            FROM fact_spd_monthly
            ORDER BY periode DESC
            LIMIT 36
            """
        )
        periode_options = [r[0].strftime("%Y-%m-%d") for r in cursor.fetchall() if r[0]]

        # Hanya 12 bulan terakhir dari kolom tglbuka (tglgo)
        cursor.execute(
            """
            SELECT DISTINCT DATE_TRUNC('month', sp.tglbuka)::date AS bulan_go
            FROM store_profile sp
            JOIN store_location sl ON sp.loc_id = sl.loc_id
            WHERE sl.status = 'ACTIVE'
              AND sp.is_current = TRUE
              AND sp.store_format = 'REG'
              AND (sp.predecessor IS NULL OR TRIM(sp.predecessor) = '')
              AND sp.tglbuka IS NOT NULL
              AND TRIM(sl.branch_id) = ANY(%s)
            ORDER BY bulan_go DESC
            LIMIT 12
            """,
            [allowed_branches],
        )
        bulan_go_options = [r[0].strftime("%Y-%m-%d") for r in cursor.fetchall() if r[0]]

    return {
        "periode_options": periode_options,
        "bulan_go_options": bulan_go_options,
    }


def get_dashboard_overview_data(
    user: User,
    periode_spd: str | None = None,
    bulan_go_list: list[str] | None = None,
) -> dict:
    scoped_rows, levels_to_show = resolve_hierarchy_rows(user)
    branch_rows = [r for r in scoped_rows if r["CABANG"]]
    allowed_branches = sorted({r["CABANG"] for r in branch_rows})

    filter_options = get_filter_period_options(allowed_branches)
    periode_clean = normalize_single_month(periode_spd)

    raw_go = [str(v).strip().upper() for v in (bulan_go_list or []) if str(v).strip()]
    if "ALL" in raw_go:
        bulan_go_clean = []
    elif raw_go:
        bulan_go_clean = normalize_month_list(bulan_go_list)
    else:
        # Default: rentang 6 bulan terakhir dari bulan tglgo terbaru
        bulan_go_clean = sorted(filter_options["bulan_go_options"][:6])

    if not allowed_branches:
        return {
            "active_periode_spd": periode_clean,
            "active_bulan_go": bulan_go_clean,
            "levels": levels_to_show,
            "tables": [],
            **filter_options,
        }

    query_branch_agg = """
    WITH params AS (
        SELECT
            COALESCE(%s::date, (SELECT MAX(periode) FROM fact_spd_monthly)) AS target_spd_periode
    ),
    toko_eval AS (
        SELECT
            TRIM(sl.branch_id) AS cabang,
            p.target_spd_periode AS periode_spd_dipakai,
            CASE WHEN COALESCE(spd.spd, 0) > COALESCE(sp.spdrab, 0) THEN 1 ELSE 0 END AS is_over,
            CASE WHEN COALESCE(spd.spd, 0) <= COALESCE(sp.spdrab, 0) THEN 1 ELSE 0 END AS is_under,
            CASE
                WHEN COALESCE(spd.spd, 0) > COALESCE(sp.spdrab, 0) THEN 0
                WHEN COALESCE(sp.spdrab, 0) <= 0 THEN 100
                ELSE ((COALESCE(sp.spdrab, 0) - COALESCE(spd.spd, 0)) / sp.spdrab) * 100.0
            END AS pct_under
        FROM store_profile sp
        JOIN store_location sl ON sp.loc_id = sl.loc_id
        CROSS JOIN params p
        LEFT JOIN fact_spd_monthly spd
            ON sp.kdtk = spd.kdtk AND spd.periode = p.target_spd_periode
        WHERE sl.status = 'ACTIVE'
          AND sp.is_current = TRUE
          AND sp.store_format = 'REG'
          AND (sp.predecessor IS NULL OR TRIM(sp.predecessor) = '')
          AND sp.tglbuka IS NOT NULL
          AND TRIM(sl.branch_id) = ANY(%s)
          AND (
              COALESCE(array_length(%s::date[], 1), 0) = 0
              OR DATE_TRUNC('month', sp.tglbuka)::date = ANY(%s::date[])
          )
    )
    SELECT
        cabang,
        MAX(periode_spd_dipakai) AS periode_spd_dipakai,
        SUM(is_over)::int AS over_cnt,
        SUM(is_under)::int AS under_cnt,
        COUNT(*)::int AS total_cnt,
        COUNT(*) FILTER (WHERE is_under = 1 AND pct_under >= 0  AND pct_under <= 10)::int AS u_0_10,
        COUNT(*) FILTER (WHERE is_under = 1 AND pct_under > 10  AND pct_under <= 20)::int AS u_10_20,
        COUNT(*) FILTER (WHERE is_under = 1 AND pct_under > 20  AND pct_under <= 30)::int AS u_20_30,
        COUNT(*) FILTER (WHERE is_under = 1 AND pct_under > 30  AND pct_under <= 40)::int AS u_30_40,
        COUNT(*) FILTER (WHERE is_under = 1 AND pct_under > 40  AND pct_under <= 50)::int AS u_40_50,
        COUNT(*) FILTER (WHERE is_under = 1 AND pct_under > 50)::int AS u_gt_50
    FROM toko_eval
    GROUP BY cabang;
    """

    branch_metrics = {}
    resolved_periode = periode_clean

    with connections["master_toko_db"].cursor() as cursor:
        cursor.execute(
            query_branch_agg,
            [periode_clean, allowed_branches, bulan_go_clean, bulan_go_clean],
        )
        for row in cursor.fetchall():
            if row[1]:
                resolved_periode = row[1].strftime("%Y-%m-%d")
            branch_metrics[row[0]] = {
                "over": row[2] or 0,
                "under": row[3] or 0,
                "total": row[4] or 0,
                "u_0_10": row[5] or 0,
                "u_10_20": row[6] or 0,
                "u_20_30": row[7] or 0,
                "u_30_40": row[8] or 0,
                "u_40_50": row[9] or 0,
                "u_gt_50": row[10] or 0,
            }

    if not resolved_periode and filter_options["periode_options"]:
        resolved_periode = filter_options["periode_options"][0]

    hier_by_cabang = {r["CABANG"]: r for r in branch_rows}
    level_group_cols = {
        "SM": ["SM"],
        "RLM": ["SM", "RLM"],
        "LOCAM": ["SM", "RLM", "LOCAM"],
        "CABANG": ["SM", "RLM", "LOCAM", "CABANG"],
    }

    tables = []
    for lvl in levels_to_show:
        g_cols = level_group_cols[lvl]
        agg_map = {}
        for r in branch_rows:
            key = tuple(r[c] for c in g_cols)
            if key not in agg_map:
                agg_map[key] = {
                    **{c: r[c] for c in g_cols},
                    "over": 0, "under": 0, "total": 0,
                    "u_0_10": 0, "u_10_20": 0, "u_20_30": 0,
                    "u_30_40": 0, "u_40_50": 0, "u_gt_50": 0,
                }

        for cab, m in branch_metrics.items():
            h_row = hier_by_cabang.get(cab)
            if not h_row:
                continue
            key = tuple(h_row[c] for c in g_cols)
            target = agg_map[key]
            for k_metric in ("over", "under", "total", "u_0_10", "u_10_20", "u_20_30", "u_30_40", "u_40_50", "u_gt_50"):
                target[k_metric] += m[k_metric]

        rows_out = []
        tot_summary = {
            "over": 0, "under": 0, "total": 0,
            "u_0_10": 0, "u_10_20": 0, "u_20_30": 0, "u_30_40": 0, "u_40_50": 0, "u_gt_50": 0,
        }

        for item in agg_map.values():
            pct_num = round((item["over"] * 100.0 / item["total"]), 2) if item["total"] > 0 else 0.0
            item["pct_over_num"] = pct_num
            item["pct_over"] = f"{pct_num:.2f}%"
            rows_out.append(item)
            for k_metric in tot_summary:
                tot_summary[k_metric] += item[k_metric]

        # Urutkan: baris dengan jumlah toko > 0 diurutkan % OVER ASC (TOTAL DESC), toko == 0 di paling bawah
        rows_out.sort(
            key=lambda x: (
                1 if x["total"] == 0 else 0,
                x["pct_over_num"],
                -x["total"],
                tuple(x[c] for c in g_cols),
            )
        )

        for item in rows_out:
            del item["pct_over_num"]
            for bcol in ("u_0_10", "u_10_20", "u_20_30", "u_30_40", "u_40_50", "u_gt_50"):
                item[bcol] = "-" if item[bcol] == 0 else item[bcol]

        tot_pct = round((tot_summary["over"] * 100.0 / tot_summary["total"]), 2) if tot_summary["total"] > 0 else 0.0
        tot_summary["pct_over"] = f"{tot_pct:.2f}%"
        for bcol in ("u_0_10", "u_10_20", "u_20_30", "u_30_40", "u_40_50", "u_gt_50"):
            tot_summary[bcol] = "-" if tot_summary[bcol] == 0 else tot_summary[bcol]

        tables.append({
            "level": lvl,
            "hierarchy_cols": g_cols,
            "row_count": len(rows_out),
            "rows": rows_out,
            "total": tot_summary,
        })

    return {
        "active_periode_spd": resolved_periode,
        "active_bulan_go": bulan_go_clean,
        "levels": levels_to_show,
        "tables": tables,
        **filter_options,
    }


def get_dashboard_trend_data(
    user: User,
    sm_list: list[str] | None = None,
    rlm_list: list[str] | None = None,
    locam_list: list[str] | None = None,
    cabang_list: list[str] | None = None,
    bulan_go_list: list[str] | None = None,
    n_periode: int = 6,
) -> dict:
    scoped_rows, filter_levels = resolve_hierarchy_rows(user)
    allowed_branches = sorted({r["CABANG"] for r in scoped_rows if r["CABANG"]})

    role = user.role
    if role == User.RoleChoices.CABANG:
        available_filter_levels = []
    else:
        available_filter_levels = filter_levels

    sm_clean = normalize_str_list(sm_list)
    rlm_clean = normalize_str_list(rlm_list)
    locam_clean = normalize_str_list(locam_list)
    cabang_clean = normalize_str_list(cabang_list)
    bulan_go_clean = normalize_month_list(bulan_go_list)

    filtered_rows = scoped_rows
    if sm_clean and "SM" in available_filter_levels:
        filtered_rows = [r for r in filtered_rows if r["SM"] in sm_clean]
    if rlm_clean and "RLM" in available_filter_levels:
        filtered_rows = [r for r in filtered_rows if r["RLM"] in rlm_clean]
    if locam_clean and "LOCAM" in available_filter_levels:
        filtered_rows = [r for r in filtered_rows if r["LOCAM"] in locam_clean]
    if cabang_clean and "CABANG" in available_filter_levels:
        filtered_rows = [r for r in filtered_rows if r["CABANG"] in cabang_clean]

    target_branches = sorted({r["CABANG"] for r in filtered_rows if r["CABANG"] in allowed_branches})

    sm_options = sorted({r["SM"] for r in scoped_rows if r["SM"] and r["SM"] != "-"})
    rlm_scope = [r for r in scoped_rows if not sm_clean or r["SM"] in sm_clean]
    rlm_options = sorted({r["RLM"] for r in rlm_scope if r["RLM"] and r["RLM"] != "-"})
    locam_scope = [r for r in rlm_scope if not rlm_clean or r["RLM"] in rlm_clean]
    locam_options = sorted({r["LOCAM"] for r in locam_scope if r["LOCAM"] and r["LOCAM"] != "-"})
    cabang_scope = [r for r in locam_scope if not locam_clean or r["LOCAM"] in locam_clean]
    cabang_options = sorted({r["CABANG"] for r in cabang_scope if r["CABANG"]})

    period_opts = get_filter_period_options(allowed_branches)

    base_meta = {
        "role": role,
        "username": user.username.upper(),
        "locked_branch": allowed_branches[0] if role == User.RoleChoices.CABANG and allowed_branches else None,
        "available_filter_levels": available_filter_levels,
        "hierarchy_options": {
            "SM": sm_options,
            "RLM": rlm_options,
            "LOCAM": locam_options,
            "CABANG": cabang_options,
        },
        "bulan_go_options": period_opts["bulan_go_options"],
        "target_branch_count": len(target_branches),
        "series": [],
        "table_rows": [],
    }

    if not target_branches:
        return base_meta

    query_6_periode = """
    WITH last_n_periodes AS (
        SELECT DISTINCT periode
        FROM fact_spd_monthly
        ORDER BY periode DESC
        LIMIT %s
    ),
    toko_eligible AS (
        SELECT
            sp.kdtk,
            DATE_TRUNC('month', sp.tglbuka)::date AS bulan_go,
            COALESCE(sp.spdrab, 0) AS spdrab
        FROM store_profile sp
        JOIN store_location sl ON sp.loc_id = sl.loc_id
        WHERE sl.status = 'ACTIVE'
          AND sp.is_current = TRUE
          AND sp.store_format = 'REG'
          AND (sp.predecessor IS NULL OR TRIM(sp.predecessor) = '')
          AND sp.tglbuka IS NOT NULL
          AND TRIM(sl.branch_id) = ANY(%s)
          AND (
              COALESCE(array_length(%s::date[], 1), 0) = 0
              OR DATE_TRUNC('month', sp.tglbuka)::date = ANY(%s::date[])
          )
    )
    SELECT
        p.periode,
        COUNT(*) FILTER (
            WHERE p.periode >= te.bulan_go
              AND COALESCE(spd.spd, 0) > te.spdrab
        )::int AS kdtk_over,
        COUNT(*) FILTER (
            WHERE p.periode >= te.bulan_go
              AND COALESCE(spd.spd, 0) <= te.spdrab
        )::int AS kdtk_under,
        COUNT(*) FILTER (
            WHERE p.periode < te.bulan_go
        )::int AS not_opened_yet,
        COUNT(*) FILTER (
            WHERE p.periode >= te.bulan_go
        )::int AS total_opened,
        COUNT(*)::int AS total_kdtk,
        ROUND(
            (
                COUNT(*) FILTER (WHERE p.periode >= te.bulan_go AND COALESCE(spd.spd, 0) > te.spdrab) * 100.0
                / NULLIF(COUNT(*) FILTER (WHERE p.periode >= te.bulan_go), 0)
            )::numeric,
            2
        ) AS pct_over
    FROM last_n_periodes p
    CROSS JOIN toko_eligible te
    LEFT JOIN fact_spd_monthly spd
        ON te.kdtk = spd.kdtk AND spd.periode = p.periode
    GROUP BY p.periode
    ORDER BY p.periode ASC;
    """

    series = []
    table_rows = []

    with connections["master_toko_db"].cursor() as cursor:
        cursor.execute(
            query_6_periode,
            [n_periode, target_branches, bulan_go_clean, bulan_go_clean],
        )
        for row in cursor.fetchall():
            per_date = row[0]
            per_iso = per_date.strftime("%Y-%m-%d")
            per_label = per_date.strftime("%b %Y").upper()
            k_over = row[1] or 0
            k_under = row[2] or 0
            not_open = row[3] or 0
            tot_open = row[4] or 0
            tot_kdtk = row[5] or 0
            pct_val = float(row[6]) if (row[6] is not None and tot_open > 0) else None

            series.append({
                "periode": per_iso,
                "label": per_label,
                "kdtk_over": k_over,
                "kdtk_under": k_under,
                "total_opened": tot_open,
                "pct_over": pct_val,
            })

            table_rows.append({
                "periode": per_iso,
                "periode_label": per_label,
                "kdtk_over": k_over,
                "kdtk_under": k_under,
                "not_opened_yet": not_open,
                "total_opened": tot_open,
                "total_toko": tot_kdtk,
                "pct_over": f"{pct_val:.2f}%" if pct_val is not None else "-",
            })

    base_meta["series"] = series
    base_meta["table_rows"] = table_rows
    return base_meta


def get_resume_trend_pivot() -> dict:
    """
    Mengubah unpivoted table ResumePerformance menjadi struktur Chart + Tabel Pivot Jan-Dec
    yang cocok 100% dengan TrendData di DashboardResumePage.tsx.
    """
    qs = ResumePerformance.objects.order_by("periode")
    years_set = set()
    data_map = {}

    for item in qs:
        yr = item.periode.year
        mo = item.periode.month
        years_set.add(yr)
        data_map[(yr, mo)] = float(item.perf)

    years = sorted(years_set)
    month_labels = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]

    table_rows = []
    chart_series = []

    for yr in years:
        row_values = []
        for m_idx in range(1, 13):
            val = data_map.get((yr, m_idx))
            row_values.append(round(val) if val is not None else None)
        table_rows.append({"year": yr, "values": row_values})
        chart_series.append({"year": yr, "data": [data_map.get((yr, m)) for m in range(1, 13)]})

    return {
        "years": years,
        "month_labels": month_labels,
        "table_rows": table_rows,
        "chart_series": chart_series,
    }


def get_resume_new_store_performance(allowed_branches: list[str] | None = None) -> dict:
    """
    Menghitung tabel Resume Performance New Store (Usia 1-6 Bulan) dari master_toko_db.
    """
    if allowed_branches is not None and not allowed_branches:
        return {"spd_periode": None, "pnl_periode": None, "rows": [], "total": None}

    branch_filter_sql = ""
    params = []
    if allowed_branches is not None:
        branch_filter_sql = "AND TRIM(sl.branch_id) = ANY(%s)"
        params.append(allowed_branches)

    sql = f"""
    WITH ref AS (
        SELECT
            (SELECT MAX(periode) FROM public.fact_spd_monthly) AS spd_per,
            (SELECT MAX(periode) FROM public.fact_pnl) AS pnl_per
    ),
    base_stores AS (
        SELECT
            sp.kdtk,
            DATE_TRUNC('month', sp.tglbuka)::date AS open_month,
            COALESCE(sp.spdrab, 0) AS spdrab,
            COALESCE(spd.spd, 0) AS spd,
            pnl.pnl AS pnl_val,
            r.spd_per,
            r.pnl_per,
            (
                (EXTRACT(YEAR FROM (r.spd_per + INTERVAL '1 month')) - EXTRACT(YEAR FROM DATE_TRUNC('month', sp.tglbuka))) * 12
                + (EXTRACT(MONTH FROM (r.spd_per + INTERVAL '1 month')) - EXTRACT(MONTH FROM DATE_TRUNC('month', sp.tglbuka)))
            )::int AS usia_bulan
        FROM public.store_profile sp
        JOIN public.store_location sl ON sp.loc_id = sl.loc_id
        CROSS JOIN ref r
        LEFT JOIN public.fact_spd_monthly spd ON sp.kdtk = spd.kdtk AND spd.periode = r.spd_per
        LEFT JOIN public.fact_pnl pnl ON sp.kdtk = pnl.kdtk AND pnl.periode = r.pnl_per
        WHERE sl.status = 'ACTIVE'
          AND sp.is_current = TRUE
          AND sp.store_format = 'REG'
          AND (sp.predecessor IS NULL OR TRIM(sp.predecessor) = '')
          AND sp.tglbuka IS NOT NULL
          {branch_filter_sql}
    )
    SELECT
        open_month,
        usia_bulan,
        MAX(spd_per) AS spd_per,
        MAX(pnl_per) AS pnl_per,
        COUNT(*) FILTER (WHERE spd > spdrab)::int AS spd_over,
        COUNT(*) FILTER (WHERE spd <= spdrab)::int AS spd_under,
        COUNT(*)::int AS spd_total,
        COUNT(*) FILTER (WHERE pnl_val IS NOT NULL AND pnl_val >= 0)::int AS pnl_profit,
        COUNT(*) FILTER (WHERE pnl_val IS NOT NULL AND pnl_val < 0)::int AS pnl_loss,
        COUNT(*) FILTER (WHERE pnl_val IS NOT NULL)::int AS pnl_total,
        COUNT(*) FILTER (WHERE pnl_val IS NOT NULL AND spd > spdrab AND pnl_val >= 0)::int AS k1,
        COUNT(*) FILTER (WHERE pnl_val IS NOT NULL AND spd <= spdrab AND pnl_val >= 0)::int AS k2,
        COUNT(*) FILTER (WHERE pnl_val IS NOT NULL AND spd > spdrab AND pnl_val < 0)::int AS k3,
        COUNT(*) FILTER (WHERE pnl_val IS NOT NULL AND spd <= spdrab AND pnl_val < 0)::int AS k4
    FROM base_stores
    WHERE usia_bulan BETWEEN 1 AND 6
    GROUP BY open_month, usia_bulan
    ORDER BY usia_bulan DESC, open_month ASC;
    """

    with connections["master_toko_db"].cursor() as cursor:
        cursor.execute(sql, params)
        raw_rows = cursor.fetchall()

    if not raw_rows:
        return {"spd_periode": None, "pnl_periode": None, "rows": [], "total": None}

    spd_per = raw_rows[0][2]
    pnl_per = raw_rows[0][3]

    rows = []
    tot = {
        "spd_over": 0, "spd_under": 0, "spd_total": 0,
        "pnl_profit": 0, "pnl_loss": 0, "pnl_total": 0,
        "k1": 0, "k2": 0, "k3": 0, "k4": 0,
    }

    for r in raw_rows:
        open_m, usia, _, _, s_over, s_under, s_tot, p_prof, p_loss, p_tot, k1, k2, k3, k4 = r
        k_tot = k1 + k2 + k3 + k4

        row_dict = {
            "bulan_opening": open_m.strftime("%B %Y").upper(),
            "usia_label": f"{usia} BULAN",
            "spd_over": s_over,
            "spd_under": s_under,
            "spd_total": s_tot,
            "spd_pct_over": round(s_over * 100.0 / s_tot) if s_tot else 0,
            "pnl_profit": p_prof,
            "pnl_loss": p_loss,
            "pnl_total": p_tot,
            "pnl_pct_profit": round(p_prof * 100.0 / p_tot) if p_tot else 0,
            "k1": k1,
            "k2": k2,
            "k3": k3,
            "k4": k4,
            "k_total": k_tot,
        }
        rows.append(row_dict)

        for key in tot:
            tot[key] += row_dict[key]

    tot_k = tot["k1"] + tot["k2"] + tot["k3"] + tot["k4"]
    tot["spd_pct_over"] = round(tot["spd_over"] * 100.0 / tot["spd_total"]) if tot["spd_total"] else 0
    tot["pnl_pct_profit"] = round(tot["pnl_profit"] * 100.0 / tot["pnl_total"]) if tot["pnl_total"] else 0
    tot["k_total"] = tot_k

    return {
        "spd_periode": spd_per,
        "pnl_periode": pnl_per,
        "rows": rows,
        "total": tot,
    }


def get_dashboard_breakdown_data(
    user: User,
    periode_spd: str | None = None,
    bulan_go_list: list[str] | None = None,
) -> dict:
    """
    Agregasi performa New Store Reguler berdasarkan:
    - Section 1: Tipe Toko (store_profile.store_type)
    - Section 2: Domain (store_profile.domain)
    Terbatas pada allowed_branches hasil resolusi RBAC user.
    """
    scoped_rows, _ = resolve_hierarchy_rows(user)
    allowed_branches = sorted({r["CABANG"] for r in scoped_rows if r["CABANG"]})

    filter_options = get_filter_period_options(allowed_branches)
    # Batasi opsi dropdown Bulan GO ke 12 bulan terakhir
    bulan_go_12 = filter_options["bulan_go_options"][:12]
    periode_options = filter_options["periode_options"]

    periode_clean = normalize_single_month(periode_spd)
    raw_bulan_go = [str(v).strip().upper() for v in (bulan_go_list or []) if str(v).strip()]
    is_all_bulan_go = "ALL" in raw_bulan_go

    if is_all_bulan_go:
        bulan_go_clean = []
    elif raw_bulan_go:
        bulan_go_clean = normalize_month_list(bulan_go_list)
    else:
        # Default: rentang 6 bulan terakhir dari bulan tglbuka terbaru
        bulan_go_clean = sorted(bulan_go_12[:6])

    if not allowed_branches:
        return {
            "active_periode_spd": periode_clean or (periode_options[0] if periode_options else None),
            "active_bulan_go": bulan_go_clean,
            "is_all_bulan_go": is_all_bulan_go,
            "periode_options": periode_options,
            "bulan_go_options": bulan_go_12,
            "by_store_type": {"rows": [], "total": None},
            "by_domain": {"rows": [], "total": None},
        }

    query_breakdown = """
    WITH params AS (
        SELECT
            COALESCE(%s::date, (SELECT MAX(periode) FROM fact_spd_monthly)) AS target_spd_periode
    ),
    toko_eval AS (
        SELECT
            COALESCE(NULLIF(TRIM(sp.store_type), ''), 'UNDEFINED') AS store_type,
            COALESCE(NULLIF(TRIM(sp.domain), ''), 'UNDEFINED') AS domain,
            p.target_spd_periode AS periode_spd_dipakai,
            CASE WHEN COALESCE(spd.spd, 0) > COALESCE(sp.spdrab, 0) THEN 1 ELSE 0 END AS is_over,
            CASE WHEN COALESCE(spd.spd, 0) <= COALESCE(sp.spdrab, 0) THEN 1 ELSE 0 END AS is_under,
            CASE
                WHEN COALESCE(spd.spd, 0) > COALESCE(sp.spdrab, 0) THEN 0
                WHEN COALESCE(sp.spdrab, 0) <= 0 THEN 100
                ELSE ((COALESCE(sp.spdrab, 0) - COALESCE(spd.spd, 0)) / sp.spdrab) * 100.0
            END AS pct_under
        FROM store_profile sp
        JOIN store_location sl ON sp.loc_id = sl.loc_id
        CROSS JOIN params p
        LEFT JOIN fact_spd_monthly spd
            ON sp.kdtk = spd.kdtk AND spd.periode = p.target_spd_periode
        WHERE sl.status = 'ACTIVE'
          AND sp.is_current = TRUE
          AND sp.store_format = 'REG'
          AND (sp.predecessor IS NULL OR TRIM(sp.predecessor) = '')
          AND sp.tglbuka IS NOT NULL
          AND TRIM(sl.branch_id) = ANY(%s)
          AND (
              COALESCE(array_length(%s::date[], 1), 0) = 0
              OR DATE_TRUNC('month', sp.tglbuka)::date = ANY(%s::date[])
          )
    )
    SELECT
        'STORE_TYPE' AS dimension,
        store_type AS label,
        MAX(periode_spd_dipakai) AS periode_spd_dipakai,
        SUM(is_over)::int AS over_cnt,
        SUM(is_under)::int AS under_cnt,
        COUNT(*)::int AS total_cnt,
        COUNT(*) FILTER (WHERE is_under = 1 AND pct_under >= 0  AND pct_under <= 10)::int AS u_0_10,
        COUNT(*) FILTER (WHERE is_under = 1 AND pct_under > 10  AND pct_under <= 20)::int AS u_10_20,
        COUNT(*) FILTER (WHERE is_under = 1 AND pct_under > 20  AND pct_under <= 30)::int AS u_20_30,
        COUNT(*) FILTER (WHERE is_under = 1 AND pct_under > 30  AND pct_under <= 40)::int AS u_30_40,
        COUNT(*) FILTER (WHERE is_under = 1 AND pct_under > 40  AND pct_under <= 50)::int AS u_40_50,
        COUNT(*) FILTER (WHERE is_under = 1 AND pct_under > 50)::int AS u_gt_50
    FROM toko_eval
    GROUP BY store_type

    UNION ALL

    SELECT
        'DOMAIN' AS dimension,
        domain AS label,
        MAX(periode_spd_dipakai) AS periode_spd_dipakai,
        SUM(is_over)::int AS over_cnt,
        SUM(is_under)::int AS under_cnt,
        COUNT(*)::int AS total_cnt,
        COUNT(*) FILTER (WHERE is_under = 1 AND pct_under >= 0  AND pct_under <= 10)::int AS u_0_10,
        COUNT(*) FILTER (WHERE is_under = 1 AND pct_under > 10  AND pct_under <= 20)::int AS u_10_20,
        COUNT(*) FILTER (WHERE is_under = 1 AND pct_under > 20  AND pct_under <= 30)::int AS u_20_30,
        COUNT(*) FILTER (WHERE is_under = 1 AND pct_under > 30  AND pct_under <= 40)::int AS u_30_40,
        COUNT(*) FILTER (WHERE is_under = 1 AND pct_under > 40  AND pct_under <= 50)::int AS u_40_50,
        COUNT(*) FILTER (WHERE is_under = 1 AND pct_under > 50)::int AS u_gt_50
    FROM toko_eval
    GROUP BY domain;
    """

    raw_by_dim = {"STORE_TYPE": [], "DOMAIN": []}
    resolved_periode = periode_clean

    with connections["master_toko_db"].cursor() as cursor:
        cursor.execute(
            query_breakdown,
            [periode_clean, allowed_branches, bulan_go_clean, bulan_go_clean],
        )
        for row in cursor.fetchall():
            dim = row[0]
            if row[2]:
                resolved_periode = row[2].strftime("%Y-%m-%d")
            raw_by_dim[dim].append({
                "label": row[1],
                "over": row[3] or 0,
                "under": row[4] or 0,
                "total": row[5] or 0,
                "u_0_10": row[6] or 0,
                "u_10_20": row[7] or 0,
                "u_20_30": row[8] or 0,
                "u_30_40": row[9] or 0,
                "u_40_50": row[10] or 0,
                "u_gt_50": row[11] or 0,
            })

    if not resolved_periode and periode_options:
        resolved_periode = periode_options[0]

    def format_dimension_table(items: list[dict]) -> dict:
        tot = {
            "label": "TOTAL",
            "over": 0, "under": 0, "total": 0,
            "u_0_10": 0, "u_10_20": 0, "u_20_30": 0,
            "u_30_40": 0, "u_40_50": 0, "u_gt_50": 0,
        }
        for item in items:
            pct_num = round((item["over"] * 100.0 / item["total"]), 2) if item["total"] > 0 else 0.0
            item["pct_over_num"] = pct_num
            item["pct_over"] = f"{pct_num:.2f}%"
            for k in ("over", "under", "total", "u_0_10", "u_10_20", "u_20_30", "u_30_40", "u_40_50", "u_gt_50"):
                tot[k] += item[k]

        items.sort(
            key=lambda x: (
                1 if x["total"] == 0 else 0,
                x["pct_over_num"],
                -x["total"],
                x["label"],
            )
        )

        for item in items:
            del item["pct_over_num"]
            for bcol in ("u_0_10", "u_10_20", "u_20_30", "u_30_40", "u_40_50", "u_gt_50"):
                item[bcol] = "-" if item[bcol] == 0 else item[bcol]

        tot_pct = round((tot["over"] * 100.0 / tot["total"]), 2) if tot["total"] > 0 else 0.0
        tot["pct_over"] = f"{tot_pct:.2f}%"
        for bcol in ("u_0_10", "u_10_20", "u_20_30", "u_30_40", "u_40_50", "u_gt_50"):
            tot[bcol] = "-" if tot[bcol] == 0 else tot[bcol]

        return {
            "row_count": len(items),
            "rows": items,
            "total": tot,
        }

    return {
        "active_periode_spd": resolved_periode,
        "active_bulan_go": bulan_go_clean,
        "is_all_bulan_go": is_all_bulan_go,
        "periode_options": periode_options,
        "bulan_go_options": bulan_go_12,
        "by_store_type": format_dimension_table(raw_by_dim["STORE_TYPE"]),
        "by_domain": format_dimension_table(raw_by_dim["DOMAIN"]),
    }
