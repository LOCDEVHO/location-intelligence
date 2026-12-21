from datetime import datetime
from django.db import connections
from apps.accounts.models import User
from apps.master_toko.models import Branch, ResumePerformance
from apps.reports.services.nsa_eval_period import (
    get_merged_evaluation_periods,
    resolve_eval_source_table,
    to_iso_date,
)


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
            try:
                dt = datetime.strptime(s[:10], "%Y-%m-%d").date()
            except ValueError:
                continue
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
    try:
        dt = datetime.strptime(str(val).strip()[:10], "%Y-%m-%d").date()
    except ValueError:
        return None
    return dt.replace(day=1).strftime("%Y-%m-%d")


def normalize_single_date(val: str | None) -> str | None:
    if not val or not str(val).strip():
        return None
    try:
        dt = datetime.strptime(str(val).strip()[:10], "%Y-%m-%d").date()
    except ValueError:
        return None
    return dt.strftime("%Y-%m-%d")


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
        return {"periode_options": [], "bulan_go_options": [], "weekly_month_options": [], "merged_spd_options": []}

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
            SELECT DISTINCT DATE_TRUNC('month', periode)::date AS bulan_weekly
            FROM fact_spd_weekly
            ORDER BY bulan_weekly DESC
            LIMIT 24
            """
        )
        weekly_month_options = [r[0].strftime("%Y-%m-%d") for r in cursor.fetchall() if r[0]]

        cursor.execute(
            """
            SELECT DISTINCT DATE_TRUNC('month', sp.tglbuka)::date AS bulan_go
            FROM store_profile sp
            JOIN store_location sl ON sp.loc_id = sl.loc_id
            WHERE sl.status = 'ACTIVE'
              AND sp.is_current = TRUE
              AND (
                  UPPER(TRIM(COALESCE(sp.store_format, ''))) = 'REG'
                  OR sp.store_format IS NULL
                  OR TRIM(sp.store_format) = ''
              )
              AND (sp.predecessor IS NULL OR TRIM(sp.predecessor) = '')
              AND sp.tglbuka IS NOT NULL
              AND TRIM(sl.branch_id) = ANY(%s)
            ORDER BY bulan_go DESC
            LIMIT 12
            """,
            [allowed_branches],
        )
        bulan_go_options = [r[0].strftime("%Y-%m-%d") for r in cursor.fetchall() if r[0]]

    merged_spd_options = get_merged_evaluation_periods()
    return {
        "periode_options": periode_options,
        "bulan_go_options": bulan_go_options,
        "weekly_month_options": weekly_month_options,
        "merged_spd_options": merged_spd_options,
    }


def _resolve_bulan_go_filter(
    bulan_go_list: list[str] | None,
    bulan_go_options: list[str],
    default_last_6: bool = True,
) -> tuple[list[str], bool]:
    raw_go = [str(v).strip().upper() for v in (bulan_go_list or []) if str(v).strip()]
    if "ALL" in raw_go:
        return [], True
    if raw_go:
        return normalize_month_list(bulan_go_list), False
    if default_last_6:
        return sorted(bulan_go_options[:6]), False
    return [], True


def get_dashboard_overview_data(
    user: User,
    periode_spd: str | None = None,
    bulan_go_list: list[str] | None = None,
) -> dict:
    scoped_rows, levels_to_show = resolve_hierarchy_rows(user)
    branch_rows = [r for r in scoped_rows if r["CABANG"]]
    allowed_branches = sorted({r["CABANG"] for r in branch_rows})

    filter_options = get_filter_period_options(allowed_branches)
    periode_clean = normalize_single_date(periode_spd) or normalize_single_month(periode_spd)
    spd_table = resolve_eval_source_table(periode_clean) if periode_clean else "fact_spd_monthly"
    granularity = "weekly" if spd_table == "fact_spd_weekly" else "monthly"

    bulan_go_clean, _ = _resolve_bulan_go_filter(
        bulan_go_list, filter_options["bulan_go_options"], default_last_6=True
    )

    if not allowed_branches:
        return {
            "active_periode_spd": periode_clean,
            "granularity": granularity,
            "active_bulan_go": bulan_go_clean,
            "levels": levels_to_show,
            "tables": [],
            **filter_options,
        }

    query_branch_agg = f"""
    WITH params AS (
        SELECT
            COALESCE(%s::date, (SELECT MAX(periode) FROM {spd_table})) AS target_spd_periode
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
        LEFT JOIN {spd_table} spd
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
        "granularity": granularity,
        "active_bulan_go": bulan_go_clean,
        "levels": levels_to_show,
        "tables": tables,
        **filter_options,
    }


def _build_hierarchy_tables(
    branch_rows: list[dict],
    levels_to_show: list[str],
    branch_metrics: dict[str, dict],
    include_investasi: bool = False,
) -> list[dict]:
    hier_by_cabang = {r["CABANG"]: r for r in branch_rows}
    level_group_cols = {
        "SM": ["SM"],
        "RLM": ["SM", "RLM"],
        "LOCAM": ["SM", "RLM", "LOCAM"],
        "CABANG": ["SM", "RLM", "LOCAM", "CABANG"],
    }

    metric_keys = ["over", "under", "total"]
    if include_investasi:
        metric_keys.extend([
            "total_investasi",
            "investasi_over",
            "investasi_under",
            "stores_with_investasi",
            "total_ebitda_investasi",
            "total_payback_sum",
            "stores_with_payback",
            "total_nilai_sipil",
            "total_sewa_per_tahun",
            "pnl_over_sum",
            "pnl_under_sum",
            "total_spdrab_sum",
            "stores_with_spdrab",
            "total_spd_act_sum",
            "stores_with_spd_act",
        ])

    tables = []
    for lvl in levels_to_show:
        g_cols = level_group_cols[lvl]
        agg_map = {}
        for r in branch_rows:
            key = tuple(r[c] for c in g_cols)
            if key not in agg_map:
                agg_map[key] = {
                    **{c: r[c] for c in g_cols},
                    **{k: 0 for k in metric_keys},
                }

        for cab, m in branch_metrics.items():
            h_row = hier_by_cabang.get(cab)
            if not h_row:
                continue
            key = tuple(h_row[c] for c in g_cols)
            target = agg_map[key]
            for k_metric in metric_keys:
                target[k_metric] += m.get(k_metric, 0)

        rows_out = []
        tot_summary = {k: 0 for k in metric_keys}

        for item in agg_map.values():
            pct_num = round((item["over"] * 100.0 / item["total"]), 2) if item["total"] > 0 else 0.0
            item["pct_over_num"] = pct_num
            item["pct_over"] = f"{pct_num:.2f}%"
            if include_investasi:
                item["avg_investasi"] = (
                    round(item["total_investasi"] / item["stores_with_investasi"], 2)
                    if item["stores_with_investasi"] > 0
                    else 0.0
                )
                item["avg_payback"] = (
                    round(item["total_payback_sum"] / item["stores_with_payback"], 2)
                    if item["stores_with_payback"] > 0
                    else 0.0
                )
                item["spd_over_count"] = item["over"]
                item["spd_under_count"] = item["under"]
                item["total_pnl"] = round(float(item.get("pnl_over_sum", 0.0)) + float(item.get("pnl_under_sum", 0.0)), 2)
                item["avg_spdrab"] = (
                    round(item["total_spdrab_sum"] / item["stores_with_spdrab"], 2)
                    if item["stores_with_spdrab"] > 0
                    else 0.0
                )
                item["avg_spd_act"] = (
                    round(item["total_spd_act_sum"] / item["stores_with_spd_act"], 2)
                    if item["stores_with_spd_act"] > 0
                    else 0.0
                )
            rows_out.append(item)
            for k_metric in metric_keys:
                tot_summary[k_metric] += item[k_metric]

        rows_out.sort(
            key=lambda x: (
                1 if x["total"] == 0 else 0,
                -x["total_investasi"] if include_investasi else x["pct_over_num"],
                -x["total"],
                tuple(x[c] for c in g_cols),
            )
        )

        for item in rows_out:
            del item["pct_over_num"]

        tot_pct = round((tot_summary["over"] * 100.0 / tot_summary["total"]), 2) if tot_summary["total"] > 0 else 0.0
        tot_summary["pct_over"] = f"{tot_pct:.2f}%"
        if include_investasi:
            tot_summary["avg_investasi"] = (
                round(tot_summary["total_investasi"] / tot_summary["stores_with_investasi"], 2)
                if tot_summary["stores_with_investasi"] > 0
                else 0.0
            )
            tot_summary["avg_payback"] = (
                round(tot_summary["total_payback_sum"] / tot_summary["stores_with_payback"], 2)
                if tot_summary["stores_with_payback"] > 0
                else 0.0
            )
            tot_summary["spd_over_count"] = tot_summary["over"]
            tot_summary["spd_under_count"] = tot_summary["under"]
            tot_summary["total_pnl"] = round(float(tot_summary.get("pnl_over_sum", 0.0)) + float(tot_summary.get("pnl_under_sum", 0.0)), 2)
            tot_summary["avg_spdrab"] = (
                round(tot_summary["total_spdrab_sum"] / tot_summary["stores_with_spdrab"], 2)
                if tot_summary["stores_with_spdrab"] > 0
                else 0.0
            )
            tot_summary["avg_spd_act"] = (
                round(tot_summary["total_spd_act_sum"] / tot_summary["stores_with_spd_act"], 2)
                if tot_summary["stores_with_spd_act"] > 0
                else 0.0
            )

        tables.append({
            "level": lvl,
            "hierarchy_cols": g_cols,
            "row_count": len(rows_out),
            "rows": rows_out,
            "total": tot_summary,
        })

    return tables



VALID_INVESTASI_RANGES = (
    "OVERALL",
    "UNDER 2M",
    "2M s/d 2.5M",
    "2.5M s/d 3M",
    "UPPER 3M",
)


def normalize_investasi_range(val: str | None) -> str:
    if not val:
        return "OVERALL"
    s = " ".join(str(val).strip().split()).upper()
    mapping = {
        "OVERALL": "OVERALL",
        "ALL": "OVERALL",
        "UNDER 2M": "UNDER 2M",
        "2M S/D 2.5M": "2M s/d 2.5M",
        "2.5M S/D 3M": "2.5M s/d 3M",
        "UPPER 3M": "UPPER 3M",
    }
    return mapping.get(s, "OVERALL")


def _investasi_range_sql(col_expr: str, inv_range: str) -> str:
    if inv_range == "UNDER 2M":
        return f"({col_expr} IS NOT NULL AND {col_expr} < 2000000000)"
    if inv_range == "2M s/d 2.5M":
        return f"({col_expr} IS NOT NULL AND {col_expr} >= 2000000000 AND {col_expr} < 2500000000)"
    if inv_range == "2.5M s/d 3M":
        return f"({col_expr} IS NOT NULL AND {col_expr} >= 2500000000 AND {col_expr} <= 3000000000)"
    if inv_range == "UPPER 3M":
        return f"({col_expr} IS NOT NULL AND {col_expr} > 3000000000)"
    return "TRUE"


def get_dashboard_breakdown_data(
    user: User,
    periode_spd: str | None = None,
    bulan_go_list: list[str] | None = None,
    sm_list: list[str] | None = None,
    rlm_list: list[str] | None = None,
    locam_list: list[str] | None = None,
    cabang_list: list[str] | None = None,
    investasi_range: str | None = None,
) -> dict:
    """
    Agregasi performa New Store Reguler dalam 4 tab:
    1. Tipe Toko (store_profile.store_type)
    2. Domain (store_profile.domain)
    3. Investasi (fact_lease periode terbaru per kdtk -> tabel hierarki + Proporsional Under A-F)
    4. Modis (DRY, COFFEE, NON-COFFEE dengan evaluasi spd_<modis> >= spdrab_<modis> = OVER)
    """
    scoped_rows, levels_to_show = resolve_hierarchy_rows(user)
    all_branch_rows = [r for r in scoped_rows if r["CABANG"]]
    all_allowed_branches = sorted({r["CABANG"] for r in all_branch_rows})

    def _norm_codes(vals: list[str] | None) -> list[str]:
        return sorted({str(v).strip().upper() for v in (vals or []) if str(v).strip()})

    sm_clean = _norm_codes(sm_list)
    rlm_clean = _norm_codes(rlm_list)
    locam_clean = _norm_codes(locam_list)
    cabang_clean = _norm_codes(cabang_list)
    inv_range_clean = normalize_investasi_range(investasi_range)
    inv_where_sql = _investasi_range_sql('nilai_investasi', inv_range_clean)

    filtered_branch_rows = all_branch_rows
    if sm_clean:
        filtered_branch_rows = [r for r in filtered_branch_rows if (r.get("SM") or "").upper() in sm_clean]
    if rlm_clean:
        filtered_branch_rows = [r for r in filtered_branch_rows if (r.get("RLM") or "").upper() in rlm_clean]
    if locam_clean:
        filtered_branch_rows = [r for r in filtered_branch_rows if (r.get("LOCAM") or "").upper() in locam_clean]
    if cabang_clean:
        filtered_branch_rows = [r for r in filtered_branch_rows if (r.get("CABANG") or "").upper() in cabang_clean]

    target_branches = sorted({r["CABANG"] for r in filtered_branch_rows})

    filter_options = get_filter_period_options(all_allowed_branches)
    bulan_go_12 = filter_options["bulan_go_options"][:12]
    periode_options = filter_options["periode_options"]
    merged_spd_options = filter_options.get("merged_spd_options", [])

    periode_clean = normalize_single_date(periode_spd) or normalize_single_month(periode_spd)
    spd_table = resolve_eval_source_table(periode_clean) if periode_clean else "fact_spd_monthly"
    granularity = "weekly" if spd_table == "fact_spd_weekly" else "monthly"
    # Pengecualian WAJIB: Tab Modis SELALU pakai fact_spd_monthly
    modis_periode_clean = periode_clean if granularity == "monthly" else None
    bulan_go_clean, is_all_bulan_go = _resolve_bulan_go_filter(
        bulan_go_list, bulan_go_12, default_last_6=True
    )

    role_upper = (getattr(user, "role", "") or "").upper()
    is_top = bool(getattr(user, "is_superadmin", False)) or role_upper in ("SUPERADMIN", "ADMIN", "HO")
    visible_filters = {
        "sm": is_top,
        "rlm": is_top or role_upper == "SM",
        "locam": is_top or role_upper in ("SM", "RLM"),
        "cabang": role_upper != "CABANG",
    }
    hierarchy_options = {
        "sm": sorted({r["SM"] for r in all_branch_rows if r.get("SM") and r["SM"] != "-"}),
        "rlm": sorted({r["RLM"] for r in all_branch_rows if r.get("RLM") and r["RLM"] != "-"}),
        "locam": sorted({r["LOCAM"] for r in all_branch_rows if r.get("LOCAM") and r.get("LOCAM") != "-"}),
        "cabang": sorted({r["CABANG"] for r in all_branch_rows if r.get("CABANG") and r["CABANG"] != "-"}),
    }

    if not target_branches:
        return {
            "active_periode_spd": periode_clean or (periode_options[0] if periode_options else None),
            "active_modis_periode": modis_periode_clean or (periode_options[0] if periode_options else None),
            "active_bulan_go": bulan_go_clean,
            "is_all_bulan_go": is_all_bulan_go,
            "active_investasi_range": inv_range_clean,
            "investasi_range_options": list(VALID_INVESTASI_RANGES),
            "granularity": granularity,
            "periode_options": periode_options,
            "merged_spd_options": merged_spd_options,
            "bulan_go_options": bulan_go_12,
            "levels": levels_to_show,
            "hierarchy_rows": all_branch_rows,
            "hierarchy_options": hierarchy_options,
            "visible_filters": visible_filters,
            "by_store_type": {"row_count": 0, "rows": [], "total": None},
            "by_domain": {"row_count": 0, "rows": [], "total": None},
            "by_investment": {"levels": levels_to_show, "tables": []},
            "by_modis": {"row_count": 0, "rows": [], "total": None},
        }

    query_breakdown = f"""
    WITH params AS (
        SELECT
            COALESCE(%s::date, (SELECT MAX(periode) FROM {spd_table})) AS target_spd_periode,
            COALESCE(%s::date, (SELECT MAX(periode) FROM fact_spd_monthly)) AS target_modis_periode,
            (SELECT MAX(periode) FROM fact_pnl) AS target_pnl_periode
    ),
    latest_lease AS (
        SELECT DISTINCT ON (UPPER(TRIM(kdtk)))
            UPPER(TRIM(kdtk)) AS kdtk,
            total_investasi_pph_ppn AS investasi,
            ebitda_investasi,
            payback,
            nilai_sipil,
            sewa_per_tahun
        FROM fact_lease
        WHERE is_current = TRUE
        ORDER BY UPPER(TRIM(kdtk)), awal_periode_sewa DESC NULLS LAST
    ),
    toko_base AS (
        SELECT
            UPPER(TRIM(sp.kdtk)) AS kdtk,
            TRIM(sl.branch_id) AS cabang,
            COALESCE(NULLIF(TRIM(sp.store_type), ''), 'UNDEFINED') AS store_type,
            COALESCE(NULLIF(TRIM(sp.domain), ''), 'UNDEFINED') AS domain,
            p.target_spd_periode AS periode_spd_dipakai,
            COALESCE(sp.spdrab, 0) AS spdrab,
            COALESCE(spd.spd, 0) AS spd,
            COALESCE(sp.spdrab_dry, 0) AS spdrab_dry,
            COALESCE(spdm.spd_dry, 0) AS spd_dry,
            COALESCE(sp.spdrab_coffee, 0) AS spdrab_coffee,
            COALESCE(spdm.spd_coffee, 0) AS spd_coffee,
            COALESCE(sp.spdrab_noncoffee, 0) AS spdrab_noncoffee,
            COALESCE(spdm.spd_noncoffee, 0) AS spd_noncoffee,
            ll.investasi AS nilai_investasi,
            ll.ebitda_investasi,
            ll.payback,
            ll.nilai_sipil,
            ll.sewa_per_tahun,
            pnl.pnl AS pnl_val
        FROM store_profile sp
        JOIN store_location sl ON sp.loc_id = sl.loc_id
        CROSS JOIN params p
        LEFT JOIN {spd_table} spd
            ON sp.kdtk = spd.kdtk AND spd.periode = p.target_spd_periode
        LEFT JOIN fact_spd_monthly spdm
            ON sp.kdtk = spdm.kdtk AND spdm.periode = p.target_modis_periode
        LEFT JOIN fact_pnl pnl
            ON sp.kdtk = pnl.kdtk AND pnl.periode = p.target_pnl_periode
        LEFT JOIN latest_lease ll
            ON UPPER(TRIM(sp.kdtk)) = ll.kdtk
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
    ),
    toko_eval AS (
        SELECT
            *,
            CASE WHEN spd > spdrab THEN 1 ELSE 0 END AS is_over,
            CASE WHEN spd <= spdrab THEN 1 ELSE 0 END AS is_under,
            CASE
                WHEN spd > spdrab THEN 0
                WHEN spdrab <= 0 THEN 100
                ELSE ((spdrab - spd) / spdrab) * 100.0
            END AS pct_under
        FROM toko_base
    ),
    modis_unpivot AS (
        SELECT
            'DRY'::text AS kategori,
            1 AS sort_ord,
            periode_spd_dipakai,
            CASE WHEN spd_dry >= spdrab_dry THEN 1 ELSE 0 END AS is_over,
            CASE WHEN spd_dry < spdrab_dry THEN 1 ELSE 0 END AS is_under,
            CASE
                WHEN spd_dry >= spdrab_dry THEN 0
                WHEN spdrab_dry <= 0 THEN 100
                ELSE ((spdrab_dry - spd_dry) / spdrab_dry) * 100.0
            END AS pct_under
        FROM toko_base
        UNION ALL
        SELECT
            'COFFEE'::text AS kategori,
            2 AS sort_ord,
            periode_spd_dipakai,
            CASE WHEN spd_coffee >= spdrab_coffee THEN 1 ELSE 0 END AS is_over,
            CASE WHEN spd_coffee < spdrab_coffee THEN 1 ELSE 0 END AS is_under,
            CASE
                WHEN spd_coffee >= spdrab_coffee THEN 0
                WHEN spdrab_coffee <= 0 THEN 100
                ELSE ((spdrab_coffee - spd_coffee) / spdrab_coffee) * 100.0
            END AS pct_under
        FROM toko_base
        UNION ALL
        SELECT
            'NON-COFFEE'::text AS kategori,
            3 AS sort_ord,
            periode_spd_dipakai,
            CASE WHEN spd_noncoffee >= spdrab_noncoffee THEN 1 ELSE 0 END AS is_over,
            CASE WHEN spd_noncoffee < spdrab_noncoffee THEN 1 ELSE 0 END AS is_under,
            CASE
                WHEN spd_noncoffee >= spdrab_noncoffee THEN 0
                WHEN spdrab_noncoffee <= 0 THEN 100
                ELSE ((spdrab_noncoffee - spd_noncoffee) / spdrab_noncoffee) * 100.0
            END AS pct_under
        FROM toko_base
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
        COUNT(*) FILTER (WHERE is_under = 1 AND pct_under > 50)::int AS u_gt_50,
        0::double precision AS ext_1,
        0::double precision AS ext_2,
        0::double precision AS ext_3,
        0::int AS ext_4,
        0::double precision AS ext_5,
        0::double precision AS ext_6,
        0::int AS ext_7,
        0::double precision AS ext_8,
        0::double precision AS ext_9,
        0::double precision AS ext_10,
        0::double precision AS ext_11,
        0::double precision AS ext_12,
        0::int AS ext_13,
        0::double precision AS ext_14,
        0::int AS ext_15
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
        COUNT(*) FILTER (WHERE is_under = 1 AND pct_under > 50)::int AS u_gt_50,
        0::double precision AS ext_1,
        0::double precision AS ext_2,
        0::double precision AS ext_3,
        0::int AS ext_4,
        0::double precision AS ext_5,
        0::double precision AS ext_6,
        0::int AS ext_7,
        0::double precision AS ext_8,
        0::double precision AS ext_9,
        0::double precision AS ext_10,
        0::double precision AS ext_11,
        0::double precision AS ext_12,
        0::int AS ext_13,
        0::double precision AS ext_14,
        0::int AS ext_15
    FROM toko_eval
    GROUP BY domain

    UNION ALL

    SELECT
        'INVESTASI_CABANG' AS dimension,
        cabang AS label,
        MAX(periode_spd_dipakai) AS periode_spd_dipakai,
        SUM(is_over)::int AS over_cnt,
        SUM(is_under)::int AS under_cnt,
        COUNT(*)::int AS total_cnt,
        COUNT(*) FILTER (WHERE is_under = 1 AND pct_under >= 0  AND pct_under <= 10)::int AS u_0_10,
        COUNT(*) FILTER (WHERE is_under = 1 AND pct_under > 10  AND pct_under <= 20)::int AS u_10_20,
        COUNT(*) FILTER (WHERE is_under = 1 AND pct_under > 20  AND pct_under <= 30)::int AS u_20_30,
        COUNT(*) FILTER (WHERE is_under = 1 AND pct_under > 30  AND pct_under <= 40)::int AS u_30_40,
        COUNT(*) FILTER (WHERE is_under = 1 AND pct_under > 40  AND pct_under <= 50)::int AS u_40_50,
        COUNT(*) FILTER (WHERE is_under = 1 AND pct_under > 50)::int AS u_gt_50,
        COALESCE(SUM(nilai_investasi), 0)::double precision AS ext_1,
        COALESCE(SUM(nilai_investasi) FILTER (WHERE is_over = 1), 0)::double precision AS ext_2,
        COALESCE(SUM(nilai_investasi) FILTER (WHERE is_under = 1), 0)::double precision AS ext_3,
        COUNT(nilai_investasi)::int AS ext_4,
        COALESCE(SUM(ebitda_investasi), 0)::double precision AS ext_5,
        COALESCE(SUM(payback), 0)::double precision AS ext_6,
        COUNT(payback)::int AS ext_7,
        COALESCE(SUM(nilai_sipil), 0)::double precision AS ext_8,
        COALESCE(SUM(sewa_per_tahun), 0)::double precision AS ext_9,
        COALESCE(SUM(pnl_val) FILTER (WHERE is_over = 1 AND pnl_val IS NOT NULL), 0)::double precision AS ext_10,
        COALESCE(SUM(pnl_val) FILTER (WHERE is_under = 1 AND pnl_val IS NOT NULL), 0)::double precision AS ext_11,
        COALESCE(SUM(spdrab), 0)::double precision AS ext_12,
        COUNT(spdrab)::int AS ext_13,
        COALESCE(SUM(spd), 0)::double precision AS ext_14,
        COUNT(spd)::int AS ext_15
    FROM toko_eval
    WHERE {inv_where_sql}
    GROUP BY cabang

    UNION ALL

    SELECT
        'MODIS' AS dimension,
        kategori AS label,
        MAX(periode_spd_dipakai) AS periode_spd_dipakai,
        SUM(is_over)::int AS over_cnt,
        SUM(is_under)::int AS under_cnt,
        COUNT(*)::int AS total_cnt,
        COUNT(*) FILTER (WHERE is_under = 1 AND pct_under >= 0  AND pct_under <= 10)::int AS u_0_10,
        COUNT(*) FILTER (WHERE is_under = 1 AND pct_under > 10  AND pct_under <= 20)::int AS u_10_20,
        COUNT(*) FILTER (WHERE is_under = 1 AND pct_under > 20  AND pct_under <= 30)::int AS u_20_30,
        COUNT(*) FILTER (WHERE is_under = 1 AND pct_under > 30  AND pct_under <= 40)::int AS u_30_40,
        COUNT(*) FILTER (WHERE is_under = 1 AND pct_under > 40  AND pct_under <= 50)::int AS u_40_50,
        COUNT(*) FILTER (WHERE is_under = 1 AND pct_under > 50)::int AS u_gt_50,
        MAX(sort_ord)::double precision AS ext_1,
        0::double precision AS ext_2,
        0::double precision AS ext_3,
        0::int AS ext_4,
        0::double precision AS ext_5,
        0::double precision AS ext_6,
        0::int AS ext_7,
        0::double precision AS ext_8,
        0::double precision AS ext_9,
        0::double precision AS ext_10,
        0::double precision AS ext_11,
        0::double precision AS ext_12,
        0::int AS ext_13,
        0::double precision AS ext_14,
        0::int AS ext_15
    FROM modis_unpivot
    GROUP BY kategori;
    """

    raw_by_dim = {"STORE_TYPE": [], "DOMAIN": [], "MODIS": []}
    branch_inv_metrics = {}
    resolved_periode = periode_clean

    with connections["master_toko_db"].cursor() as cursor:
        cursor.execute(
            query_breakdown,
            [periode_clean, modis_periode_clean, target_branches, bulan_go_clean, bulan_go_clean],
        )
        for row in cursor.fetchall():
            dim = row[0]
            if row[2]:
                resolved_periode = row[2].strftime("%Y-%m-%d")

            if dim == "INVESTASI_CABANG":
                branch_inv_metrics[row[1]] = {
                    "over": row[3] or 0,
                    "under": row[4] or 0,
                    "total": row[5] or 0,
                    "u_0_10": row[6] or 0,
                    "u_10_20": row[7] or 0,
                    "u_20_30": row[8] or 0,
                    "u_30_40": row[9] or 0,
                    "u_40_50": row[10] or 0,
                    "u_gt_50": row[11] or 0,
                    "total_investasi": round(float(row[12] or 0.0), 2),
                    "investasi_over": round(float(row[13] or 0.0), 2),
                    "investasi_under": round(float(row[14] or 0.0), 2),
                    "stores_with_investasi": row[15] or 0,
                    "total_ebitda_investasi": round(float(row[16] or 0.0), 2),
                    "total_payback_sum": round(float(row[17] or 0.0), 4),
                    "stores_with_payback": row[18] or 0,
                    "total_nilai_sipil": round(float(row[19] or 0.0), 2),
                    "total_sewa_per_tahun": round(float(row[20] or 0.0), 2),
                    "pnl_over_sum": round(float(row[21] or 0.0), 2),
                    "pnl_under_sum": round(float(row[22] or 0.0), 2),
                    "total_spdrab_sum": round(float(row[23] or 0.0), 2),
                    "stores_with_spdrab": row[24] or 0,
                    "total_spd_act_sum": round(float(row[25] or 0.0), 2),
                    "stores_with_spd_act": row[26] or 0,
                }
            else:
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
                    "sort_ord": int(row[12] or 0),
                })

    if not resolved_periode and periode_options:
        resolved_periode = periode_options[0]

    def format_dimension_table(items: list[dict], preserve_order: bool = False) -> dict:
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

        if preserve_order:
            items.sort(key=lambda x: x.get("sort_ord", 0))
        else:
            items.sort(
                key=lambda x: (
                    1 if x["total"] == 0 else 0,
                    x["pct_over_num"],
                    -x["total"],
                    x["label"],
                )
            )

        for item in items:
            item.pop("pct_over_num", None)
            item.pop("sort_ord", None)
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

    investment_tables = _build_hierarchy_tables(
        branch_rows=filtered_branch_rows,
        levels_to_show=levels_to_show,
        branch_metrics=branch_inv_metrics,
        include_investasi=True,
    )

    # Pastikan kolom bucket u_0_10..u_gt_50 pada tabel investasi teragregasi per entitas & total
    bucket_keys = ("u_0_10", "u_10_20", "u_20_30", "u_30_40", "u_40_50", "u_gt_50")
    for tbl in investment_tables:
        lvl = tbl["level"]
        tot_buckets = {bk: 0 for bk in bucket_keys}
        for r_obj in tbl["rows"]:
            ent_val = r_obj.get(lvl)
            matching_cabs = [
                br["CABANG"]
                for br in filtered_branch_rows
                if br.get(lvl) == ent_val
                and all(
                    br.get(hcol) == r_obj.get(hcol)
                    for hcol in tbl["hierarchy_cols"]
                )
            ]
            for bk in bucket_keys:
                b_sum = sum(branch_inv_metrics.get(c, {}).get(bk, 0) for c in matching_cabs)
                tot_buckets[bk] += b_sum
                r_obj[bk] = "-" if b_sum == 0 else b_sum
        if tbl.get("total"):
            for bk in bucket_keys:
                tbl["total"][bk] = "-" if tot_buckets[bk] == 0 else tot_buckets[bk]

    return {
        "active_periode_spd": resolved_periode,
        "granularity": granularity,
        "active_bulan_go": bulan_go_clean,
        "is_all_bulan_go": is_all_bulan_go,
        "active_investasi_range": inv_range_clean,
        "investasi_range_options": list(VALID_INVESTASI_RANGES),
        "periode_options": periode_options,
        "merged_spd_options": merged_spd_options,
        "bulan_go_options": bulan_go_12,
        "levels": levels_to_show,
        "hierarchy_rows": all_branch_rows,
        "hierarchy_options": hierarchy_options,
        "visible_filters": visible_filters,
        "by_store_type": format_dimension_table(raw_by_dim["STORE_TYPE"]),
        "by_domain": format_dimension_table(raw_by_dim["DOMAIN"]),
        "by_investment": {
            "levels": levels_to_show,
            "tables": investment_tables,
        },
        "by_modis": format_dimension_table(raw_by_dim["MODIS"], preserve_order=True),
    }

def _subtract_months(year: int, month: int, delta: int) -> tuple[int, int]:
    total_months = year * 12 + (month - 1) - delta
    return total_months // 12, (total_months % 12) + 1


def get_dashboard_trend_data(
    user: User,
    sm_list: list[str] | None = None,
    rlm_list: list[str] | None = None,
    locam_list: list[str] | None = None,
    cabang_list: list[str] | None = None,
    bulan_go_list: list[str] | None = None,
    periode_bulan_list: list[str] | None = None,
    granularity: str = "monthly",
    n_periode: int = 6,
) -> dict:
    """
    Mendukung 2 tab pada Dashboard Trend:
    - granularity='monthly': 6 periode bulanan terakhir dari fact_spd_monthly + filter multi-select Bulan GO
      (Default initial load tanpa query bulan_go: terkunci pada 1 bulan GO yang berusia genap 6 bulan dari max_spd_periode)
    - granularity='weekly': periode mingguan dari fact_spd_weekly + filter multi-select Periode Bulan & Bulan GO
    """
    mode = (granularity or "monthly").strip().lower()
    if mode not in ("monthly", "weekly"):
        mode = "monthly"

    scoped_rows, filter_levels = resolve_hierarchy_rows(user)
    allowed_branches = sorted({r["CABANG"] for r in scoped_rows if r["CABANG"]})

    role = user.role
    available_filter_levels = [] if role == User.RoleChoices.CABANG else filter_levels

    sm_clean = normalize_str_list(sm_list)
    rlm_clean = normalize_str_list(rlm_list)
    locam_clean = normalize_str_list(locam_list)
    cabang_clean = normalize_str_list(cabang_list)

    raw_go = [str(v).strip().upper() for v in (bulan_go_list or []) if str(v).strip()]
    is_all_bulan_go = "ALL" in raw_go
    explicit_bulan_go = [] if is_all_bulan_go else normalize_month_list(bulan_go_list)
    periode_bulan_clean = normalize_month_list(periode_bulan_list)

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
    weekly_month_opts = period_opts["weekly_month_options"]
    periode_opts = period_opts["periode_options"]
    bulan_go_opts = list(period_opts["bulan_go_options"])

    # Resolusi filter Bulan GO
    if is_all_bulan_go:
        bulan_go_clean = []
    elif explicit_bulan_go:
        bulan_go_clean = explicit_bulan_go
    elif mode == "monthly":
        # Default Monthly: 1 titik bulan GO genap berusia 6 bulan dari max_spd_periode
        max_spd_str = periode_opts[0] if periode_opts else None
        if not max_spd_str:
            with connections["master_toko_db"].cursor() as cursor:
                cursor.execute("SELECT MAX(periode) FROM fact_spd_monthly")
                row_max = cursor.fetchone()
                if row_max and row_max[0]:
                    max_spd_str = row_max[0].strftime("%Y-%m-%d")

        if max_spd_str:
            max_dt = datetime.strptime(max_spd_str[:10], "%Y-%m-%d").date()
            y6, m6 = _subtract_months(max_dt.year, max_dt.month, 5)
            default_go_iso = f"{y6:04d}-{m6:02d}-01"
            bulan_go_clean = [default_go_iso]
            if default_go_iso not in bulan_go_opts:
                bulan_go_opts = sorted(set(bulan_go_opts + [default_go_iso]), reverse=True)
        elif bulan_go_opts:
            bulan_go_clean = [bulan_go_opts[min(5, len(bulan_go_opts) - 1)]]
        else:
            bulan_go_clean = []
            is_all_bulan_go = True
    else:
        bulan_go_clean = []
        is_all_bulan_go = True

    # Default weekly: jika periode_bulan kosong, ambil 2 bulan terakhir yang tersedia di fact_spd_weekly
    if mode == "weekly" and not periode_bulan_clean and weekly_month_opts:
        periode_bulan_clean = sorted(weekly_month_opts[:2])

    base_meta = {
        "granularity": mode,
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
        "bulan_go_options": bulan_go_opts,
        "active_bulan_go": bulan_go_clean,
        "is_all_bulan_go": is_all_bulan_go,
        "weekly_month_options": weekly_month_opts,
        "active_periode_bulan": periode_bulan_clean,
        "target_branch_count": len(target_branches),
        "series": [],
        "table_rows": [],
    }

    if not target_branches:
        return base_meta

    if mode == "weekly":
        query_weekly = """
        WITH target_week_periodes AS (
            SELECT DISTINCT periode
            FROM fact_spd_weekly
            WHERE (
                COALESCE(array_length(%s::date[], 1), 0) = 0
                OR DATE_TRUNC('month', periode)::date = ANY(%s::date[])
            )
            ORDER BY periode DESC
            LIMIT 24
        ),
        toko_eligible AS (
            SELECT
                sp.kdtk,
                sp.tglbuka,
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
                WHERE p.periode >= te.tglbuka
                  AND COALESCE(spd.spd, 0) > te.spdrab
            )::int AS kdtk_over,
            COUNT(*) FILTER (
                WHERE p.periode >= te.tglbuka
                  AND COALESCE(spd.spd, 0) <= te.spdrab
            )::int AS kdtk_under,
            COUNT(*) FILTER (
                WHERE p.periode < te.tglbuka
            )::int AS not_opened_yet,
            COUNT(*) FILTER (
                WHERE p.periode >= te.tglbuka
            )::int AS total_opened,
            COUNT(*)::int AS total_kdtk,
            ROUND(
                (
                    COUNT(*) FILTER (WHERE p.periode >= te.tglbuka AND COALESCE(spd.spd, 0) > te.spdrab) * 100.0
                    / NULLIF(COUNT(*) FILTER (WHERE p.periode >= te.tglbuka), 0)
                )::numeric,
                2
            ) AS pct_over
        FROM target_week_periodes p
        CROSS JOIN toko_eligible te
        LEFT JOIN fact_spd_weekly spd
            ON te.kdtk = spd.kdtk AND spd.periode = p.periode
        GROUP BY p.periode
        ORDER BY p.periode ASC;
        """
        sql_to_run = query_weekly
        sql_params = [
            periode_bulan_clean,
            periode_bulan_clean,
            target_branches,
            bulan_go_clean,
            bulan_go_clean,
        ]
    else:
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
        sql_to_run = query_6_periode
        sql_params = [n_periode, target_branches, bulan_go_clean, bulan_go_clean]

    series = []
    table_rows = []

    with connections["master_toko_db"].cursor() as cursor:
        cursor.execute(sql_to_run, sql_params)
        for row in cursor.fetchall():
            per_date = row[0]
            per_iso = per_date.strftime("%Y-%m-%d")
            per_label = (
                per_date.strftime("%d %b %Y").upper()
                if mode == "weekly"
                else per_date.strftime("%b %Y").upper()
            )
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


def get_drilldown_stores_data(
    user: User,
    source: str = "overview",
    periode_spd: str | None = None,
    granularity: str = "monthly",
    bulan_go_list: list[str] | None = None,
    sm_list: list[str] | None = None,
    rlm_list: list[str] | None = None,
    locam_list: list[str] | None = None,
    cabang_list: list[str] | None = None,
    store_type: str | None = None,
    domain: str | None = None,
    modis: str | None = None,
    status: str | None = None,
    under_bucket: str | None = None,
    investasi_range: str | None = None,
) -> dict:
    """
    Endpoint reusable untuk Drilldown daftar toko dari Overview, Breakdown (4 tab), dan Trend (Monthly & Weekly).
    Menghormati RBAC resolve_hierarchy_rows(user).
    """
    scoped_rows, _ = resolve_hierarchy_rows(user)
    branch_rows = [r for r in scoped_rows if r["CABANG"]]
    allowed_branches = sorted({r["CABANG"] for r in branch_rows})

    sm_clean = normalize_str_list(sm_list)
    rlm_clean = normalize_str_list(rlm_list)
    locam_clean = normalize_str_list(locam_list)
    cabang_clean = normalize_str_list(cabang_list)

    filtered_hier = branch_rows
    if sm_clean:
        filtered_hier = [r for r in filtered_hier if r["SM"] in sm_clean]
    if rlm_clean:
        filtered_hier = [r for r in filtered_hier if r["RLM"] in rlm_clean]
    if locam_clean:
        filtered_hier = [r for r in filtered_hier if r["LOCAM"] in locam_clean]
    if cabang_clean:
        filtered_hier = [r for r in filtered_hier if r["CABANG"] in cabang_clean]

    target_branches = sorted({r["CABANG"] for r in filtered_hier if r["CABANG"] in allowed_branches})
    hier_by_cabang = {r["CABANG"]: r for r in branch_rows}

    mode = (granularity or "monthly").strip().lower()
    if mode not in ("monthly", "weekly"):
        mode = "monthly"

    periode_clean = (
        normalize_single_date(periode_spd)
        if mode == "weekly"
        else normalize_single_month(periode_spd)
    )

    raw_go = [str(v).strip().upper() for v in (bulan_go_list or []) if str(v).strip()]
    if "ALL" in raw_go or not raw_go:
        bulan_go_clean = []
    else:
        bulan_go_clean = normalize_month_list(bulan_go_list)

    modis_clean = (modis or "").strip().upper()
    if modis_clean not in ("DRY", "COFFEE", "NON-COFFEE"):
        modis_clean = ""

    status_clean = (status or "").strip().upper()
    if status_clean not in ("OVER", "UNDER", "NOT_OPENED"):
        status_clean = ""

    bucket_clean = (under_bucket or "").strip().upper()
    valid_buckets = {"A", "B", "C", "D", "E", "F"}
    if bucket_clean not in valid_buckets:
        bucket_clean = ""

    store_type_clean = (store_type or "").strip()
    domain_clean = (domain or "").strip()

    if not target_branches:
        return {
            "source": source,
            "granularity": mode,
            "active_periode_spd": periode_clean,
            "modis": modis_clean or None,
            "status": status_clean or None,
            "under_bucket": bucket_clean or None,
            "row_count": 0,
            "summary": {"over": 0, "under": 0, "not_opened": 0, "total": 0, "total_investasi": 0.0},
            "rows": [],
        }

    spd_table = "fact_spd_weekly" if mode == "weekly" else "fact_spd_monthly"
    open_check_expr = (
        "p.target_spd_periode >= sp.tglbuka"
        if mode == "weekly"
        else "p.target_spd_periode >= DATE_TRUNC('month', sp.tglbuka)::date"
    )

    if modis_clean == "DRY":
        rab_expr = "COALESCE(sp.spdrab_dry, 0)"
        act_expr = "COALESCE(spd.spd_dry, 0)"
        over_cond = f"{act_expr} >= {rab_expr}"
    elif modis_clean == "COFFEE":
        rab_expr = "COALESCE(sp.spdrab_coffee, 0)"
        act_expr = "COALESCE(spd.spd_coffee, 0)"
        over_cond = f"{act_expr} >= {rab_expr}"
    elif modis_clean == "NON-COFFEE":
        rab_expr = "COALESCE(sp.spdrab_noncoffee, 0)"
        act_expr = "COALESCE(spd.spd_noncoffee, 0)"
        over_cond = f"{act_expr} >= {rab_expr}"
    else:
        rab_expr = "COALESCE(sp.spdrab, 0)"
        act_expr = "COALESCE(spd.spd, 0)"
        over_cond = f"{act_expr} > {rab_expr}"

    spd_select_cols = (
        "spd.spd, NULL::double precision AS spd_dry, NULL::double precision AS spd_coffee, NULL::double precision AS spd_noncoffee"
        if mode == "weekly"
        else "spd.spd, spd.spd_dry, spd.spd_coffee, spd.spd_noncoffee"
    )

    extra_wheres = []
    extra_params = []

    if store_type_clean:
        extra_wheres.append("store_type = %s")
        extra_params.append(store_type_clean)

    if domain_clean:
        extra_wheres.append("domain = %s")
        extra_params.append(domain_clean)

    inv_range_dd = normalize_investasi_range(investasi_range)
    if inv_range_dd != "OVERALL":
        extra_wheres.append(_investasi_range_sql("investasi", inv_range_dd))

    if status_clean == "OVER":
        extra_wheres.append("is_opened = 1 AND is_over = 1")
    elif status_clean == "UNDER":
        extra_wheres.append("is_opened = 1 AND is_over = 0")
    elif status_clean == "NOT_OPENED":
        extra_wheres.append("is_opened = 0")

    bucket_sql_map = {
        "A": "is_opened = 1 AND is_over = 0 AND pct_under >= 0 AND pct_under <= 10",
        "B": "is_opened = 1 AND is_over = 0 AND pct_under > 10 AND pct_under <= 20",
        "C": "is_opened = 1 AND is_over = 0 AND pct_under > 20 AND pct_under <= 30",
        "D": "is_opened = 1 AND is_over = 0 AND pct_under > 30 AND pct_under <= 40",
        "E": "is_opened = 1 AND is_over = 0 AND pct_under > 40 AND pct_under <= 50",
        "F": "is_opened = 1 AND is_over = 0 AND pct_under > 50",
    }
    if bucket_clean:
        extra_wheres.append(bucket_sql_map[bucket_clean])

    extra_filter_sql = ("WHERE " + " AND ".join(extra_wheres)) if extra_wheres else ""

    query_drilldown = f"""
    WITH params AS (
        SELECT
            COALESCE(%s::date, (SELECT MAX(periode) FROM {spd_table})) AS target_spd_periode
    ),
    latest_lease AS (
        SELECT DISTINCT ON (UPPER(TRIM(kdtk)))
            UPPER(TRIM(kdtk)) AS kdtk,
            total_investasi_pph_ppn AS investasi
        FROM fact_lease
        WHERE is_current = TRUE
          AND total_investasi_pph_ppn IS NOT NULL
        ORDER BY UPPER(TRIM(kdtk)), awal_periode_sewa DESC
    ),
    spd_slice AS (
        SELECT kdtk, {spd_select_cols}
        FROM {spd_table} spd
        CROSS JOIN params p
        WHERE spd.periode = p.target_spd_periode
    ),
    base AS (
        SELECT
            UPPER(TRIM(sp.kdtk)) AS kdtk,
            COALESCE(sp.store_name, '-') AS store_name,
            TRIM(sl.branch_id) AS branch_id,
            COALESCE(NULLIF(TRIM(sp.store_type), ''), 'UNDEFINED') AS store_type,
            COALESCE(NULLIF(TRIM(sp.domain), ''), 'UNDEFINED') AS domain,
            sp.tglbuka,
            p.target_spd_periode AS periode_dipakai,
            {rab_expr} AS target_rab,
            {act_expr} AS aktual_spd,
            ll.investasi AS investasi,
            CASE WHEN {open_check_expr} THEN 1 ELSE 0 END AS is_opened,
            CASE WHEN {over_cond} THEN 1 ELSE 0 END AS is_over,
            CASE
                WHEN {over_cond} THEN 0
                WHEN {rab_expr} <= 0 THEN 100
                ELSE (({rab_expr} - {act_expr}) / {rab_expr}) * 100.0
            END AS pct_under
        FROM store_profile sp
        JOIN store_location sl ON sp.loc_id = sl.loc_id
        CROSS JOIN params p
        LEFT JOIN spd_slice spd
            ON UPPER(TRIM(sp.kdtk)) = UPPER(TRIM(spd.kdtk))
        LEFT JOIN latest_lease ll
            ON UPPER(TRIM(sp.kdtk)) = ll.kdtk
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
        kdtk,
        store_name,
        branch_id,
        store_type,
        domain,
        tglbuka,
        periode_dipakai,
        target_rab,
        aktual_spd,
        investasi,
        is_opened,
        is_over,
        pct_under
    FROM base
    {extra_filter_sql}
    ORDER BY is_opened DESC, is_over ASC, pct_under DESC, kdtk ASC;
    """

    rows_out = []
    resolved_periode = periode_clean
    cnt_over = 0
    cnt_under = 0
    cnt_not_opened = 0
    sum_investasi = 0.0

    with connections["master_toko_db"].cursor() as cursor:
        cursor.execute(
            query_drilldown,
            [periode_clean, target_branches, bulan_go_clean, bulan_go_clean, *extra_params],
        )
        for r in cursor.fetchall():
            kdtk, s_name, b_id, s_type, dom, tgl_buka, per_used, rab_v, act_v, inv_v, is_open, is_ov, pct_u = r
            if per_used:
                resolved_periode = per_used.strftime("%Y-%m-%d")

            h_info = hier_by_cabang.get(b_id, {"SM": "-", "RLM": "-", "LOCAM": "-", "CABANG": b_id})
            rab_f = float(rab_v or 0.0)
            act_f = float(act_v or 0.0)
            inv_f = float(inv_v) if inv_v is not None else None
            if inv_f is not None:
                sum_investasi += inv_f

            if not is_open:
                st_label = "NOT OPENED"
                cnt_not_opened += 1
            elif is_ov:
                st_label = "OVER"
                cnt_over += 1
            else:
                st_label = "UNDER"
                cnt_under += 1

            ach_pct = round((act_f * 100.0 / rab_f), 2) if rab_f > 0 else (100.0 if act_f > 0 else 0.0)

            rows_out.append({
                "kdtk": kdtk,
                "store_name": s_name,
                "branch_id": b_id,
                "sm": h_info["SM"],
                "rlm": h_info["RLM"],
                "locam": h_info["LOCAM"],
                "store_format": "REG",
                "store_type": s_type,
                "domain": dom,
                "tglbuka": tgl_buka.strftime("%Y-%m-%d") if tgl_buka else None,
                "spdrab": round(rab_f, 2),
                "spd": round(act_f, 2),
                "achievement_pct": ach_pct,
                "pct_under": round(float(pct_u or 0.0), 2),
                "status": st_label,
                "investasi": round(inv_f, 2) if inv_f is not None else None,
            })

    return {
        "source": source,
        "granularity": mode,
        "active_periode_spd": resolved_periode,
        "modis": modis_clean or None,
        "status": status_clean or None,
        "under_bucket": bucket_clean or None,
        "row_count": len(rows_out),
        "summary": {
            "over": cnt_over,
            "under": cnt_under,
            "not_opened": cnt_not_opened,
            "total": len(rows_out),
            "total_investasi": round(sum_investasi, 2),
        },
        "rows": rows_out,
    }


def get_resume_trend_pivot() -> dict:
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
        non_null_raw = []
        for m_idx in range(1, 13):
            val = data_map.get((yr, m_idx))
            if val is not None:
                non_null_raw.append(val)
            row_values.append(round(val) if val is not None else None)
        avg_val = round(sum(non_null_raw) / len(non_null_raw)) if non_null_raw else None
        table_rows.append({"year": yr, "values": row_values, "avg": avg_val})
        chart_series.append({"year": yr, "data": [data_map.get((yr, m)) for m in range(1, 13)]})

    return {
        "years": years,
        "month_labels": month_labels,
        "table_rows": table_rows,
        "chart_series": chart_series,
    }


RESUME_NEW_STORE_CONTROLLER_CACHE_KEY = "dashboard_resume_new_store_controller_v1"


def _get_controller_state_file():
    from pathlib import Path
    from django.conf import settings
    return Path(settings.BASE_DIR) / "resume_controller_state.json"


def get_resume_new_store_controller_state() -> dict:
    """Mengambil state filter aktif yang dikontrol superadmin (persisten lintas worker via JSON file)."""
    import json
    from django.core.cache import cache

    state_file = _get_controller_state_file()
    state = None
    if state_file.exists():
        try:
            state = json.loads(state_file.read_text(encoding="utf-8"))
        except Exception:
            state = None

    if not isinstance(state, dict):
        state = cache.get(RESUME_NEW_STORE_CONTROLLER_CACHE_KEY)

    if not isinstance(state, dict):
        return {"bulan_go": [], "periode_spd": None, "periode_pnl": None}

    return {
        "bulan_go": normalize_month_list(state.get("bulan_go") or []),
        "periode_spd": normalize_single_date(state.get("periode_spd")) or normalize_single_month(state.get("periode_spd")),
        "periode_pnl": normalize_single_date(state.get("periode_pnl")) or normalize_single_month(state.get("periode_pnl")),
    }


def set_resume_new_store_controller_state(
    bulan_go_list: list[str] | None = None,
    periode_spd: str | None = None,
    periode_pnl: str | None = None,
    clear_filters: bool = False,
) -> dict:
    """Menyimpan state filter baru dari superadmin ke file JSON & cache agar konsisten di seluruh role/worker."""
    import json
    from django.core.cache import cache

    if clear_filters:
        clean_state = {"bulan_go": [], "periode_spd": None, "periode_pnl": None}
    else:
        clean_spd = normalize_single_date(periode_spd) or normalize_single_month(periode_spd)
        clean_pnl = normalize_single_date(periode_pnl) or normalize_single_month(periode_pnl)
        clean_state = {
            "bulan_go": normalize_month_list(bulan_go_list or []),
            "periode_spd": clean_spd,
            "periode_pnl": clean_pnl,
        }

    state_file = _get_controller_state_file()
    state_file.write_text(json.dumps(clean_state, indent=2), encoding="utf-8")
    cache.set(RESUME_NEW_STORE_CONTROLLER_CACHE_KEY, clean_state, timeout=None)
    return clean_state


def get_resume_new_store_performance(
    allowed_branches: list[str] | None = None,
    bulan_go_list: list[str] | None = None,
    periode_spd: str | None = None,
    periode_pnl: str | None = None,
    eval_mode: str = "monthly",
) -> dict:
    # Gatekeeper RBAC cabang: list kosong berarti user tidak punya akses cabang sama sekali.
    if allowed_branches is not None and not allowed_branches:
        return {
            "spd_periode": None,
            "pnl_periode": None,
            "bulan_go_options": [],
            "spd_periode_options": [],
            "merged_spd_options": [],
            "pnl_periode_options": [],
            "active_filters": {
                "bulan_go": [],
                "periode_spd": None,
                "periode_pnl": None,
            },
            "rows": [],
            "total": None,
        }

    clean_bulan_go = normalize_month_list(bulan_go_list or [])
    clean_spd = normalize_single_date(periode_spd) or normalize_single_month(periode_spd)
    clean_pnl = normalize_single_date(periode_pnl) or normalize_single_month(periode_pnl)

    branch_filter_sql = ""
    base_params: list = []
    if allowed_branches is not None:
        branch_filter_sql = "AND TRIM(sl.branch_id) = ANY(%s)"
        base_params.append(allowed_branches)

    # Batasi opsi Bulan GO ke toko reguler non-predecessor agar pilihan selaras dengan populasi usia 1-6 bulan.
    options_sql = f"""
    SELECT
        ARRAY(
            SELECT DISTINCT p
            FROM (
                SELECT periode AS p FROM public.fact_spd_monthly
                UNION
                SELECT periode AS p FROM public.fact_pnl
            ) all_per
            WHERE p IS NOT NULL
            ORDER BY p DESC
        ) AS all_periodes,
        ARRAY(
            SELECT DISTINCT periode
            FROM (
                SELECT periode FROM public.fact_spd_monthly WHERE periode IS NOT NULL
                UNION
                SELECT periode FROM public.fact_spd_weekly WHERE periode IS NOT NULL
            ) spd_all
            ORDER BY periode DESC
        ) AS spd_periodes,
        ARRAY(
            SELECT DISTINCT periode
            FROM public.fact_pnl
            WHERE periode IS NOT NULL
            ORDER BY periode DESC
        ) AS pnl_periodes,
        ARRAY(
            SELECT DISTINCT DATE_TRUNC('month', sp.tglbuka)::date AS b_go
            FROM public.store_profile sp
            JOIN public.store_location sl ON sp.loc_id = sl.loc_id
            WHERE sl.status = 'ACTIVE'
              AND sp.is_current = TRUE
              AND (
              UPPER(TRIM(COALESCE(sp.store_format, ''))) = 'REG'
              OR sp.store_format IS NULL
              OR TRIM(sp.store_format) = ''
          )
              AND (sp.predecessor IS NULL OR TRIM(sp.predecessor) = '')
              AND sp.tglbuka IS NOT NULL
              {branch_filter_sql}
            ORDER BY b_go DESC
            LIMIT 24
        ) AS bulan_go_opts;
    """

    with connections["master_toko_db"].cursor() as cursor:
        cursor.execute(options_sql, base_params)
        raw_opt = cursor.fetchone()

    opt_row = raw_opt if (raw_opt and len(raw_opt) >= 4) else ([], [], [], [])
    spd_opts_raw = [d for d in (opt_row[1] or []) if d is not None]
    pnl_opts_raw = [d for d in (opt_row[2] or []) if d is not None]
    bgo_opts_raw = [d for d in (opt_row[3] or []) if d is not None]

    spd_periode_options = [d.strftime("%Y-%m-%d") for d in spd_opts_raw]
    pnl_periode_options = [d.strftime("%Y-%m-%d") for d in pnl_opts_raw]
    bulan_go_options = [d.strftime("%Y-%m-%d") for d in bgo_opts_raw]

    # Abaikan nilai filter yang di luar daftar opsi valid agar input tidak valid tidak memicu error SQL.
    valid_spd = clean_spd if clean_spd in spd_periode_options else None
    valid_pnl = clean_pnl if clean_pnl in pnl_periode_options else None
    valid_bulan_go = [b for b in clean_bulan_go if b in bulan_go_options]

    effective_bulan_go = valid_bulan_go if valid_bulan_go else sorted(bulan_go_options[:6])

    bulan_go_filter_sql = ""
    query_params: list = [valid_spd, valid_pnl]
    if allowed_branches is not None:
        query_params.append(allowed_branches)
    if effective_bulan_go:
        bulan_go_filter_sql = "AND DATE_TRUNC('month', sp.tglbuka)::date = ANY(%s::date[])"
        query_params.append(effective_bulan_go)

    spd_table = (
        resolve_eval_source_table(valid_spd)
        if valid_spd
        else ("fact_spd_weekly" if eval_mode == "weekly" else "fact_spd_monthly")
    )
    sql = f"""
    WITH ref AS (
        SELECT
            COALESCE(%s::date, (SELECT MAX(periode) FROM public.{spd_table})) AS spd_per,
            COALESCE(%s::date, (SELECT MAX(periode) FROM public.fact_pnl)) AS pnl_per,
            (
                SELECT MAX(DATE_TRUNC('month', sp2.tglbuka)::date)
                FROM public.store_profile sp2
                JOIN public.store_location sl2 ON sp2.loc_id = sl2.loc_id
                WHERE sl2.status = 'ACTIVE'
                  AND sp2.is_current = TRUE
                  AND (
                      UPPER(TRIM(COALESCE(sp2.store_format, ''))) = 'REG'
                      OR sp2.store_format IS NULL
                      OR TRIM(sp2.store_format) = ''
                  )
                  AND (sp2.predecessor IS NULL OR TRIM(sp2.predecessor) = '')
                  AND sp2.tglbuka IS NOT NULL
            ) AS max_open_month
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
                (EXTRACT(YEAR FROM r.max_open_month) - EXTRACT(YEAR FROM DATE_TRUNC('month', sp.tglbuka))) * 12
                + (EXTRACT(MONTH FROM r.max_open_month) - EXTRACT(MONTH FROM DATE_TRUNC('month', sp.tglbuka)))
                + 1
            )::int AS usia_bulan
        FROM public.store_profile sp
        JOIN public.store_location sl ON sp.loc_id = sl.loc_id
        CROSS JOIN ref r
        LEFT JOIN public.{spd_table} spd ON sp.kdtk = spd.kdtk AND spd.periode = r.spd_per
        LEFT JOIN public.fact_pnl pnl ON sp.kdtk = pnl.kdtk AND pnl.periode = r.pnl_per
        WHERE sl.status = 'ACTIVE'
          AND sp.is_current = TRUE
          AND (
          UPPER(TRIM(COALESCE(sp.store_format, ''))) = 'REG'
          OR sp.store_format IS NULL
          OR TRIM(sp.store_format) = ''
      )
          AND (sp.predecessor IS NULL OR TRIM(sp.predecessor) = '')
          AND sp.tglbuka IS NOT NULL
          {branch_filter_sql}
          {bulan_go_filter_sql}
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
    GROUP BY open_month, usia_bulan
    ORDER BY usia_bulan DESC, open_month ASC;
    """

    with connections["master_toko_db"].cursor() as cursor:
        cursor.execute(sql, query_params)
        raw_rows = cursor.fetchall()

    resolved_spd = valid_spd or (spd_periode_options[0] if spd_periode_options else None)
    resolved_pnl = valid_pnl or (pnl_periode_options[0] if pnl_periode_options else None)

    if not raw_rows:
        return {
            "spd_periode": resolved_spd,
            "pnl_periode": resolved_pnl,
            "bulan_go_options": bulan_go_options,
            "spd_periode_options": spd_periode_options,
            "pnl_periode_options": pnl_periode_options,
            "active_filters": {
                "bulan_go": valid_bulan_go,
                "periode_spd": valid_spd,
                "periode_pnl": valid_pnl,
            },
            "rows": [],
            "total": None,
        }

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

        # Hindari pembagian nol saat satu grup usia tidak memiliki toko pada salah satu metrik.
        row_dict = {
            "usia_bulan": usia,
            "bulan_opening": open_m.strftime("%B %Y").upper(),
            "usia_label": f"{usia} BULAN" if usia >= 1 else "BELUM BUKA",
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
        "bulan_go_options": bulan_go_options,
        "spd_periode_options": spd_periode_options,
        "merged_spd_options": get_merged_evaluation_periods(),
        "pnl_periode_options": pnl_periode_options,
        "active_filters": {
            "bulan_go": valid_bulan_go,
            "periode_spd": valid_spd,
            "periode_pnl": valid_pnl,
        },
        "rows": rows,
        "total": tot,
    }

def get_dashboard_drilldown_stores_data(
    user: User,
    source: str = "overview",
    periode_spd: str | None = None,
    granularity: str = "monthly",
    bulan_go_list: list[str] | None = None,
    sm_list: list[str] | None = None,
    rlm_list: list[str] | None = None,
    locam_list: list[str] | None = None,
    cabang_list: list[str] | None = None,
    store_type: str | None = None,
    domain: str | None = None,
    modis: str | None = None,
    status: str | None = None,
    under_bucket: str | None = None,
    investasi_range: str | None = None,
) -> dict:
    """Wrapper DRY ke get_drilldown_stores_data sebagai Single Source of Truth drilldown."""
    return get_drilldown_stores_data(
        user=user,
        source=source,
        periode_spd=periode_spd,
        granularity=granularity,
        bulan_go_list=bulan_go_list,
        sm_list=sm_list,
        rlm_list=rlm_list,
        locam_list=locam_list,
        cabang_list=cabang_list,
        store_type=store_type,
        domain=domain,
        modis=modis,
        status=status,
        under_bucket=under_bucket,
        investasi_range=investasi_range,
    )
