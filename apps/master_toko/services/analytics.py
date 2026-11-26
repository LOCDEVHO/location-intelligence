from datetime import date
from decimal import Decimal
from django.db import connections

from apps.accounts.models import User
from apps.master_toko.models import Branch, ResumePerformance


def get_user_hierarchy_scope(user: User) -> dict:
    """Mengembalikan daftar kode_cabang dan mapping nama cabang sesuai hierarki user."""
    branch_map = {
        b.branch_id.strip().upper(): b.name
        for b in Branch.objects.using("master_toko_db").all()
    }
    all_branches = sorted(branch_map.keys())

    if user.role in {User.RoleChoices.SUPERADMIN, User.RoleChoices.ADMIN, User.RoleChoices.HO}:
        allowed = all_branches
    elif user.role == User.RoleChoices.SM:
        allowed = list(
            User.objects.filter(
                role=User.RoleChoices.CABANG,
                is_active=True,
                manager__manager__manager=user,
            ).values_list("kode_cabang", flat=True)
        )
    elif user.role == User.RoleChoices.RLM:
        allowed = list(
            User.objects.filter(
                role=User.RoleChoices.CABANG,
                is_active=True,
                manager__manager=user,
            ).values_list("kode_cabang", flat=True)
        )
    elif user.role == User.RoleChoices.LOCAM:
        allowed = list(
            User.objects.filter(
                role=User.RoleChoices.CABANG,
                is_active=True,
                manager=user,
            ).values_list("kode_cabang", flat=True)
        )
    elif user.role == User.RoleChoices.CABANG:
        allowed = [user.kode_cabang.strip().upper()] if user.kode_cabang else []
    else:
        allowed = []

    cleaned = sorted({c.strip().upper() for c in allowed if c})
    return {
        "allowed_branches": cleaned,
        "branch_map": {c: branch_map.get(c, c) for c in cleaned},
    }


def get_resume_trend_pivot() -> dict:
    """Mengubah unpivoted table ResumePerformance menjadi struktur Chart + Tabel Pivot Jan-Dec."""
    qs = ResumePerformance.objects.all().order_by("periode")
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
    Jika allowed_branches is None, menampilkan seluruh toko aktif secara nasional (bebas hierarki).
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
        COUNT(*) FILTER (WHERE spd > spdrab) AS spd_over,
        COUNT(*) FILTER (WHERE spd <= spdrab) AS spd_under,
        COUNT(*) AS spd_total,
        COUNT(*) FILTER (WHERE pnl_val IS NOT NULL AND pnl_val >= 0) AS pnl_profit,
        COUNT(*) FILTER (WHERE pnl_val IS NOT NULL AND pnl_val < 0) AS pnl_loss,
        COUNT(*) FILTER (WHERE pnl_val IS NOT NULL) AS pnl_total,
        COUNT(*) FILTER (WHERE pnl_val IS NOT NULL AND spd > spdrab AND pnl_val >= 0) AS k1,
        COUNT(*) FILTER (WHERE pnl_val IS NOT NULL AND spd <= spdrab AND pnl_val >= 0) AS k2,
        COUNT(*) FILTER (WHERE pnl_val IS NOT NULL AND spd > spdrab AND pnl_val < 0) AS k3,
        COUNT(*) FILTER (WHERE pnl_val IS NOT NULL AND spd <= spdrab AND pnl_val < 0) AS k4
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
            "k1_pct": round(k1 * 100.0 / k_tot) if k_tot else 0,
            "k2_pct": round(k2 * 100.0 / k_tot) if k_tot else 0,
            "k3_pct": round(k3 * 100.0 / k_tot) if k_tot else 0,
            "k4_pct": round(k4 * 100.0 / k_tot) if k_tot else 0,
        }
        rows.append(row_dict)

        for key in tot:
            tot[key] += row_dict[key]

    tot_k = tot["k1"] + tot["k2"] + tot["k3"] + tot["k4"]
    tot["spd_pct_over"] = round(tot["spd_over"] * 100.0 / tot["spd_total"]) if tot["spd_total"] else 0
    tot["pnl_pct_profit"] = round(tot["pnl_profit"] * 100.0 / tot["pnl_total"]) if tot["pnl_total"] else 0
    tot["k_total"] = tot_k
    tot["k1_pct"] = round(tot["k1"] * 100.0 / tot_k) if tot_k else 0
    tot["k2_pct"] = round(tot["k2"] * 100.0 / tot_k) if tot_k else 0
    tot["k3_pct"] = round(tot["k3"] * 100.0 / tot_k) if tot_k else 0
    tot["k4_pct"] = round(tot["k4"] * 100.0 / tot_k) if tot_k else 0

    return {
        "spd_periode": spd_per,
        "pnl_periode": pnl_per,
        "rows": rows,
        "total": tot,
    }