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

    for b_code in sorted(valid_db_branches - mapped_branches):
        raw_rows.append({"SM": "-", "RLM": "-", "LOCAM": "-", "CABANG": b_code})

    role = user.role
    uname = user.username.strip().upper()

    if user.is_superadmin or role in {User.RoleChoices.ADMIN, User.RoleChoices.HO}:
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
            LIMIT 36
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
    allowed_branches = sorted({r["CABANG"] for r in scoped_rows if r["CABANG"]})

    filter_options = get_filter_period_options(allowed_branches)
    periode_clean = normalize_single_month(periode_spd)
    bulan_go_clean = normalize_month_list(bulan_go_list)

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

    hier_by_cabang = {r["CABANG"]: r for r in scoped_rows}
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
        for r in scoped_rows:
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

        rows_out.sort(
            key=lambda x: (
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
    Mengambil data ResumePerformance dari SQLite (default) dan menyusunnya
    menjadi pivot per tahun (Jan - Dec) untuk tabel & grafik tren halaman Resume.
    """
    records = ResumePerformance.objects.using("default").order_by("periode")
    months = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
    yearly_map = defaultdict(lambda: [None] * 12)

    for rec in records:
        yr = rec.periode.year
        m_idx = rec.periode.month - 1
        yearly_map[yr][m_idx] = float(rec.perf)

    years = sorted(yearly_map.keys())
    rows = []
    for yr in years:
        vals = yearly_map[yr]
        valid_vals = [v for v in vals if v is not None]
        avg_val = round(sum(valid_vals) / len(valid_vals), 1) if valid_vals else None
        rows.append({
            "year": yr,
            "values": vals,
            "avg": avg_val,
        })

    return {
        "months": months,
        "rows": rows,
        "chart_series": [
            {"year": r["year"], "data": r["values"]}
            for r in rows
        ],
    }


def get_resume_new_store_performance(allowed_branches: list[str] | None = None) -> dict:
    """
    Menghitung performa toko baru usia 1-6 bulan (Nasional) untuk halaman Dashboard Resume.
    """
    query = """
    WITH latest_periods AS (
        SELECT
            (SELECT MAX(periode) FROM fact_spd_monthly) AS spd_periode,
            (SELECT MAX(periode) FROM fact_pnl) AS pnl_periode
    ),
    eligible_stores AS (
        SELECT
            sp.kdtk,
            DATE_TRUNC('month', sp.tglbuka)::date AS bulan_go,
            COALESCE(sp.spdrab, 0) AS spdrab,
            lp.spd_periode,
            lp.pnl_periode,
            (
                (EXTRACT(YEAR FROM lp.spd_periode) - EXTRACT(YEAR FROM DATE_TRUNC('month', sp.tglbuka)::date)) * 12
                + (EXTRACT(MONTH FROM lp.spd_periode) - EXTRACT(MONTH FROM DATE_TRUNC('month', sp.tglbuka)::date))
                + 1
            )::int AS usia_bulan
        FROM store_profile sp
        JOIN store_location sl ON sp.loc_id = sl.loc_id
        CROSS JOIN latest_periods lp
        WHERE sl.status = 'ACTIVE'
          AND sp.is_current = TRUE
          AND sp.store_format = 'REG'
          AND (sp.predecessor IS NULL OR TRIM(sp.predecessor) = '')
          AND sp.tglbuka IS NOT NULL
    ),
    filtered_stores AS (
        SELECT
            es.*,
            COALESCE(spd.spd, 0) AS spd_val,
            COALESCE(pnl.net_income, 0) AS pnl_val
        FROM eligible_stores es
        LEFT JOIN fact_spd_monthly spd
            ON es.kdtk = spd.kdtk AND spd.periode = es.spd_periode
        LEFT JOIN fact_pnl pnl
            ON es.kdtk = pnl.kdtk AND pnl.periode = es.pnl_periode
        WHERE es.usia_bulan BETWEEN 1 AND 6
    )
    SELECT
        usia_bulan,
        MAX(bulan_go) AS bulan_go,
        MAX(spd_periode) AS spd_periode,
        MAX(pnl_periode) AS pnl_periode,
        COUNT(*) FILTER (WHERE spd_val > spdrab)::int AS spd_over,
        COUNT(*) FILTER (WHERE spd_val <= spdrab)::int AS spd_under,
        COUNT(*) FILTER (WHERE pnl_val > 0)::int AS pnl_profit,
        COUNT(*) FILTER (WHERE pnl_val <= 0)::int AS pnl_loss,
        COUNT(*) FILTER (WHERE spd_val > spdrab AND pnl_val > 0)::int AS k1,
        COUNT(*) FILTER (WHERE spd_val <= spdrab AND pnl_val > 0)::int AS k2,
        COUNT(*) FILTER (WHERE spd_val <= spdrab AND pnl_val <= 0)::int AS k3,
        COUNT(*) FILTER (WHERE spd_val > spdrab AND pnl_val <= 0)::int AS k4,
        COUNT(*)::int AS total_toko
    FROM filtered_stores
    GROUP BY usia_bulan
    ORDER BY usia_bulan ASC;
    """

    rows = []
    spd_periode = None
    pnl_periode = None
    tot = {
        "spd_over": 0, "spd_under": 0,
        "pnl_profit": 0, "pnl_loss": 0,
        "k1": 0, "k2": 0, "k3": 0, "k4": 0,
        "total": 0,
    }

    with connections["master_toko_db"].cursor() as cursor:
        cursor.execute(query)
        for r in cursor.fetchall():
            usia = r[0]
            b_go = r[1]
            if r[2]:
                spd_periode = r[2]
            if r[3]:
                pnl_periode = r[3]

            s_over, s_under = r[4] or 0, r[5] or 0
            p_prof, p_loss = r[6] or 0, r[7] or 0
            k1, k2, k3, k4 = r[8] or 0, r[9] or 0, r[10] or 0, r[11] or 0
            total_row = r[12] or 0

            rows.append({
                "usia_bulan": usia,
                "bulan_opening": b_go.strftime("%b %Y").upper() if b_go else "-",
                "spd_over": s_over,
                "spd_under": s_under,
                "pct_spd_over": round((s_over * 100.0 / total_row), 1) if total_row > 0 else 0.0,
                "pnl_profit": p_prof,
                "pnl_loss": p_loss,
                "pct_pnl_profit": round((p_prof * 100.0 / total_row), 1) if total_row > 0 else 0.0,
                "k1": k1,
                "k2": k2,
                "k3": k3,
                "k4": k4,
                "total": total_row,
            })

            tot["spd_over"] += s_over
            tot["spd_under"] += s_under
            tot["pnl_profit"] += p_prof
            tot["pnl_loss"] += p_loss
            tot["k1"] += k1
            tot["k2"] += k2
            tot["k3"] += k3
            tot["k4"] += k4
            tot["total"] += total_row

    tot_cnt = tot["total"]
    tot["pct_spd_over"] = round((tot["spd_over"] * 100.0 / tot_cnt), 1) if tot_cnt > 0 else 0.0
    tot["pct_pnl_profit"] = round((tot["pnl_profit"] * 100.0 / tot_cnt), 1) if tot_cnt > 0 else 0.0

    return {
        "spd_periode": spd_periode,
        "pnl_periode": pnl_periode,
        "rows": rows,
        "total": tot if rows else None,
    }
