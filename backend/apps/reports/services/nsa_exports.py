import io
from datetime import datetime
from zoneinfo import ZoneInfo

from django.db import connections
from openpyxl import Workbook
from openpyxl.chart import LineChart, Reference
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from reportlab.graphics.charts.legends import Legend
from reportlab.graphics.charts.lineplots import LinePlot
from reportlab.graphics.shapes import Circle, Drawing, Line, String
from reportlab.graphics.widgets.markers import makeMarker
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape, portrait
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import (
    BaseDocTemplate,
    Flowable,
    Frame,
    NextPageTemplate,
    PageBreak,
    PageTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
)

from apps.accounts.models import User
from apps.master_toko.models import Branch
from apps.master_toko.services.analytics import (
    get_resume_new_store_performance,
    get_resume_trend_pivot,
    normalize_month_list,
    resolve_hierarchy_rows,
)
from apps.reports.models import NsaPublishSession
from apps.reports.services.supabase_storage import upload_nsa_artifact

# Palet Bucket Proporsional Under (A - F)
BUCKET_HEX = {
    "A": ("E1E100", "000000"),
    "B": ("FFDD9C", "000000"),
    "C": ("F9B637", "000000"),
    "D": ("FB6C00", "000000"),
    "E": ("E73F1E", "FFFFFF"),
    "F": ("000000", "FFFFFF"),
}

BUCKET_LABELS = [
    ("A", "1-10%"),
    ("B", "11-20%"),
    ("C", "21-30%"),
    ("D", "31-40%"),
    ("E", "41-50%"),
    ("F", ">50%"),
]

# ==============================================================================
# 1. CENTRALIZED COLUMN COLOR MAPPING (BERLAKU UNTUK XLSX & PDF)
# ==============================================================================
HEADER_THEME_CONFIG = {
    "data_cell": {
        "bg": "FFFFFF",
        "fg": "0F172A",
        "neg_fg": "DC2626",
        "total_bg": "E2E8F0",
        "total_fg": "0F172A",
    },
    "resume_performance": {
        "BULAN GO": {"bg": "494848", "fg": "FFFFFF"},
        "JUMLAH TOKO": {"bg": "494848", "fg": "FFFFFF"},
        "SPD OVER": {"bg": "266210", "fg": "FFFFFF"},
        "SPD UNDER": {"bg": "8E1523", "fg": "FFFFFF"},
        "SPD %OVER": {"bg": "90B800", "fg": "000000"},
        "P&L PROFIT": {"bg": "266210", "fg": "FFFFFF"},
        "P&L LOSS": {"bg": "8E1523", "fg": "FFFFFF"},
        "%PROFIT": {"bg": "90B800", "fg": "000000"},
        "K I": {"bg": "276F27", "fg": "FFFFFF"},
        "K II": {"bg": "FBC02D", "fg": "000000"},
        "K III": {"bg": "95271D", "fg": "FFFFFF"},
        "K IV": {"bg": "000000", "fg": "FFFFFF"},
    },
    "weekly_trend": {
        "USIA TOKO": {"bg": "494848", "fg": "FFFFFF"},
        "WEEK_GROUP": {"bg": "0F172A", "fg": "FFFFFF"},
        "OVER": {"bg": "266210", "fg": "FFFFFF"},
        "UNDER": {"bg": "8E1523", "fg": "FFFFFF"},
        "TOTAL": {"bg": "494848", "fg": "FFFFFF"},
        "% OVER": {"bg": "90B800", "fg": "000000"},
    },
    "overview_performance": {
        "HIERARCHY": {"bg": "0F172A", "fg": "FFFFFF"},
        "OVER": {"bg": "266210", "fg": "FFFFFF"},
        "UNDER": {"bg": "8E1523", "fg": "FFFFFF"},
        "TOTAL": {"bg": "0F172A", "fg": "FFFFFF"},
        "PROPORSIONAL UNDER": {"bg": "0F172A", "fg": "FFFFFF"},
        "%OVER": {"bg": "0F172A", "fg": "FFFFFF"},
        "buckets": BUCKET_HEX,
    },
    "evaluasi_investasi": {
        "HIERARCHY": {"bg": "0F172A", "fg": "FFFFFF"},
        "TOKO OVER": {"bg": "266210", "fg": "FFFFFF"},
        "PNL TOTAL OVER": {"bg": "266210", "fg": "FFFFFF"},
        "TOKO OVER-PROFIT": {"bg": "266210", "fg": "FFFFFF"},
        "PNL OVER-PROFIT": {"bg": "266210", "fg": "FFFFFF"},
        "TOKO OVER-LOSS": {"bg": "266210", "fg": "FFFFFF"},
        "PNL OVER-LOSS": {"bg": "266210", "fg": "FFFFFF"},
        "TOKO UNDER": {"bg": "8E1523", "fg": "FFFFFF"},
        "PNL TOTAL UNDER": {"bg": "8E1523", "fg": "FFFFFF"},
        "TOKO UNDER-PROFIT": {"bg": "8E1523", "fg": "FFFFFF"},
        "PNL UNDER-PROFIT": {"bg": "8E1523", "fg": "FFFFFF"},
        "TOKO UNDER-LOSS": {"bg": "8E1523", "fg": "FFFFFF"},
        "PNL UNDER-LOSS": {"bg": "8E1523", "fg": "FFFFFF"},
        "TOTAL TOKO": {"bg": "0F172A", "fg": "FFFFFF"},
        "TOTAL PNL": {"bg": "0F172A", "fg": "FFFFFF"},
        "PROPORSIONAL UNDER": {"bg": "0F172A", "fg": "FFFFFF"},
        "AVG SPD RAB": {"bg": "0F172A", "fg": "FFFFFF"},
        "AVG SPD ACT": {"bg": "0F172A", "fg": "FFFFFF"},
        "buckets": BUCKET_HEX,
    },
    "breakdown_modis": {
        "HIERARCHY": {"bg": "0F172A", "fg": "FFFFFF"},
        "GROUP_HEADER": {"bg": "0F172A", "fg": "FFFFFF"},
        "OVER": {"bg": "266210", "fg": "FFFFFF"},
        "UNDER": {"bg": "8E1523", "fg": "FFFFFF"},
        "TOTAL": {"bg": "494848", "fg": "FFFFFF"},
        "%OVER": {"bg": "90B800", "fg": "000000"},
    },
}

# ==============================================================================
# 2. CENTRALIZED ROW HEIGHT & FONT SIZE PER TABEL (BERLAKU UNTUK XLSX & PDF)
# ==============================================================================
TABLE_LAYOUT_CONFIG = {
    "resume_performance": {"header_height": 22.0, "data_height": 18.0, "header_font": 9, "data_font": 9},
    "weekly_trend": {"header_height": 32.0, "data_height": 28.0, "header_font": 11, "data_font": 9},
    "overview_performance": {"header_height": 22.0, "data_height": 18.0, "header_font": 8, "data_font": 8},
    "evaluasi_investasi": {"header_height": 21.0, "data_height": 15.0, "header_font": 4, "data_font": 6},
    "breakdown_modis": {"header_height": 22.0, "data_height": 18.0, "header_font": 8, "data_font": 8},
}


# Warna & Nama Spesifik Tabel ke-3 Page/Sheet 1 (Resume Performance New Store)
RESUME_T3_COLS = [
    ("BULAN GO", "494848", "FFFFFF", "bulan_opening", "text"),
    ("SPD OVER", "266210", "FFFFFF", "spd_over", "int"),
    ("SPD UNDER", "8E1523", "FFFFFF", "spd_under", "int"),
    ("JUMLAH TOKO", "494848", "FFFFFF", "spd_total", "int"),
    ("SPD %OVER", "90B800", "000000", "spd_pct_over", "pct"),
    ("P&L PROFIT", "266210", "FFFFFF", "pnl_profit", "int"),
    ("P&L LOSS", "8E1523", "FFFFFF", "pnl_loss", "int"),
    ("JUMLAH TOKO", "494848", "FFFFFF", "pnl_total", "int"),
    ("%PROFIT", "90B800", "000000", "pnl_pct_profit", "pct"),
    ("K I", "276F27", "FFFFFF", "k1", "int"),
    ("K II", "FBC02D", "000000", "k2", "int"),
    ("K III", "95271D", "FFFFFF", "k3", "int"),
    ("K IV", "000000", "FFFFFF", "k4", "int"),
    ("JUMLAH TOKO", "494848", "FFFFFF", "k_total", "int"),
]

# Kategori Investasi (Urutan Bullets Baru: A. Overall, B. > 3M, C. 2.5M-3M, D. 2M-2.5M, E. < 2M)
INVESTASI_CATEGORIES = [
    ("A", "A. Overall"),
    ("B", "B. Investasi > 3M"),
    ("C", "C. Investasi 2.5M s/d 3M"),
    ("D", "D. Investasi 2M s/d 2.5M"),
    ("E", "E. Investasi < 2M"),
]

# Format angka Excel (raw string agar tidak memicu SyntaxWarning '\(')
ACCT_INT_FMT = r'_(* #,##0_);_(* \(#,##0\);_(* "-"_);_(@_)'
DEV_INT_FMT = r'_(#,##0_);[Red](#,##0)'


def _fmt_month_short(d) -> str:
    if not d:
        return "-"
    if isinstance(d, str):
        try:
            d = datetime.strptime(d[:10], "%Y-%m-%d").date()
        except ValueError:
            return d
    return d.strftime("%b %Y").upper()


def _fmt_date_short(d) -> str:
    if not d:
        return "-"
    if isinstance(d, str):
        try:
            d = datetime.strptime(d[:10], "%Y-%m-%d").date()
        except ValueError:
            return d
    return d.strftime("%d %b %Y")


def _fmt_wib(dt) -> str:
    if not dt:
        return "-"
    return dt.astimezone(ZoneInfo("Asia/Jakarta")).strftime("%d %b %Y %H:%M WIB")


def _get_published_by_username(session: NsaPublishSession) -> str:
    if getattr(session, "published_by", None) and getattr(session, "published_by", None).username:
        return session.published_by.username
    nik = getattr(session, "published_by_nik", None)
    if nik:
        u = User.objects.filter(nik=nik).values_list("username", flat=True).first()
        if u:
            return u
    return str(nik or "system")


def _resolve_eval_context(session: NsaPublishSession) -> tuple[str, str, str]:
    """
    Mengembalikan (eval_date_iso, eval_mode: 'monthly'|'weekly', formatted_subtitle_token).
    Contoh: ('2026-11-01', 'monthly', '2026-11-01(monthly)') atau ('2026-11-30', 'weekly', '2026-11-30(weekly)').
    """
    raw = str(getattr(session, "periode_evaluasi", None) or "").strip()
    weekly_list = list(getattr(session, "periode_spd_weekly_list", None) or [])
    if session.periode_spd_weekly:
        w_single = session.periode_spd_weekly.strftime("%Y-%m-%d")
        if w_single not in weekly_list:
            weekly_list.append(w_single)

    if raw:
        low = raw.lower()
        date_part = raw[:10]
        if "(weekly)" in low or "weekly" in low:
            return date_part, "weekly", f"{date_part}(weekly)"
        if "(monthly)" in low or "monthly" in low:
            return date_part, "monthly", f"{date_part}(monthly)"
        if date_part in weekly_list:
            return date_part, "weekly", f"{date_part}(weekly)"
        return date_part, "monthly", f"{date_part}(monthly)"

    m_iso = session.periode_spd_monthly.strftime("%Y-%m-%d")
    return m_iso, "monthly", f"{m_iso}(monthly)"


def _fmt_num(val) -> str:
    if val is None or val == "-":
        return "-"
    num = int(round(float(val)))
    if num == 0:
        return "-"
    if num < 0:
        return f"({abs(num):,})".replace(",", ".")
    return f"{num:,}".replace(",", ".")


def _fmt_acct_comma(val) -> str:
    """Format accounting dengan pemisah koma & kurung untuk negatif; 0 -> '-'"""
    if val is None or val == "-":
        return "-"
    num = int(round(float(val)))
    if num == 0:
        return "-"
    if num < 0:
        return f"({abs(num):,})"
    return f"{num:,}"


def _fmt_dec(val, digits: int = 1) -> str:
    if val is None or val == "-":
        return "-"
    fval = float(val)
    if round(fval, digits) == 0:
        return "-"
    if fval < 0:
        s = f"{abs(fval):,.{digits}f}".replace(",", "X").replace(".", ",").replace("X", ".")
        return f"({s})"
    return f"{fval:,.{digits}f}".replace(",", "X").replace(".", ",").replace("X", ".")


def _fmt_pct(val) -> str:
    if val is None or val == "-":
        return "-"
    return f"{float(val):.2f}%"


def _bucket_code_from_pct_under(pct_under: float) -> str:
    if pct_under <= 10.0:
        return "A"
    if pct_under <= 20.0:
        return "B"
    if pct_under <= 30.0:
        return "C"
    if pct_under <= 40.0:
        return "D"
    if pct_under <= 50.0:
        return "E"
    return "F"


def _range_from_pct_spd(pct_ratio: float) -> str:
    """
    Single Source of Truth untuk kolom RANGE berbasis rasio %SPD (spd / spdrab).
    """
    if pct_ratio > 1.0:
        return "OVER"
    if pct_ratio <= 0.5:
        return "F"
    if pct_ratio <= 0.6:
        return "E"
    if pct_ratio <= 0.7:
        return "D"
    if pct_ratio <= 0.8:
        return "C"
    if pct_ratio <= 0.9:
        return "B"
    return "A"


def _build_resume_line_chart_drawing(resume_trend: dict, width_pt: float, height_pt: float = 132.0) -> Drawing:
    month_labels = resume_trend.get("month_labels") or [
        "Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"
    ]
    series_list = resume_trend.get("chart_series") or [
        {"year": r["year"], "data": r["values"]} for r in resume_trend.get("table_rows", [])
    ]

    palette = [
        colors.HexColor("#786212"),
        colors.HexColor("#0066B3"),
        colors.HexColor("#FF9800"),
        colors.HexColor("#E73F1E"),
    ]

    d = Drawing(width_pt, height_pt)
    title = String(
        width_pt / 2.0,
        height_pt - 12,
        "TREND BULANAN RESUME PERFORMANCE (%)",
        fontName="Helvetica-Bold",
        fontSize=8.5,
        fillColor=colors.HexColor("#0F172A"),
        textAnchor="middle",
    )
    d.add(title)

    lp = LinePlot()
    lp.x = 28
    lp.y = 18
    lp.width = width_pt - 42
    lp.height = height_pt - 46

    plot_data = []
    valid_series = []
    for s in series_list:
        pts = [(idx, float(v)) for idx, v in enumerate(s.get("data", [])) if v is not None]
        if pts:
            plot_data.append(pts)
            valid_series.append(s)

    if not plot_data:
        plot_data = [[(0, 0.0)]]

    lp.data = plot_data
    lp.xValueAxis.valueMin = 0
    lp.xValueAxis.valueMax = max(1, len(month_labels) - 1)
    lp.xValueAxis.valueSteps = list(range(len(month_labels)))
    lp.xValueAxis.labelTextFormat = lambda v: month_labels[int(v)] if 0 <= int(v) < len(month_labels) else ""
    lp.xValueAxis.labels.fontName = "Helvetica"
    lp.xValueAxis.labels.fontSize = 6.5
    lp.xValueAxis.strokeColor = colors.HexColor("#64748B")

    lp.yValueAxis.valueMin = 0
    lp.yValueAxis.valueMax = 100
    lp.yValueAxis.valueSteps = list(range(0, 105, 5))
    lp.yValueAxis.labelTextFormat = "%d%%"
    lp.yValueAxis.labels.fontName = "Helvetica"
    lp.yValueAxis.labels.fontSize = 5.2
    lp.yValueAxis.strokeColor = colors.HexColor("#CBD5E1")
    lp.yValueAxis.visibleGrid = 1
    lp.yValueAxis.gridStrokeColor = colors.HexColor("#E2E8F0")
    lp.yValueAxis.gridStrokeWidth = 0.5

    for idx in range(len(plot_data)):
        c = palette[idx % len(palette)]
        lp.lines[idx].strokeColor = c
        lp.lines[idx].strokeWidth = 1.6
        lp.lines[idx].symbol = makeMarker("FilledCircle")
        lp.lines[idx].symbol.size = 3.5
        lp.lines[idx].symbol.fillColor = c
        lp.lines[idx].symbol.strokeColor = c

    d.add(lp)

    if valid_series:
        leg = Legend()
        leg.x = width_pt / 2.0 - (len(valid_series) * 26)
        leg.y = height_pt - 22
        leg.fontName = "Helvetica-Bold"
        leg.fontSize = 6.5
        leg.alignment = "right"
        leg.columnMaximum = 1
        leg.deltax = 48
        leg.dxTextSpace = 4
        leg.colorNamePairs = [
            (palette[i % len(palette)], str(s["year"])) for i, s in enumerate(valid_series)
        ]
        d.add(leg)

    return d


def _get_national_hierarchy() -> tuple[list[dict], dict[str, dict], dict[str, str]]:
    all_users = list(
        User.objects.filter(is_active=True).values(
            "nik", "username", "role", "manager_id", "kode_cabang"
        )
    )
    user_by_nik = {u["nik"]: u for u in all_users}

    branches_qs = list(Branch.objects.using("master_toko_db").values("branch_id", "region"))
    valid_db_branches = set()
    region_by_cabang: dict[str, str] = {}
    for b in branches_qs:
        code = (b.get("branch_id") or "").strip().upper()
        if code:
            valid_db_branches.add(code)
            region_by_cabang[code] = (b.get("region") or "-").strip().upper()

    branch_rows = []
    mapped = set()
    for u in all_users:
        if u["role"] != User.RoleChoices.CABANG:
            continue
        cab = (u["kode_cabang"] or u["username"] or "").strip().upper()
        if not cab:
            continue
        mapped.add(cab)
        chain = {"SM": "-", "RLM": "-", "LOCAM": "-", "CAB": cab}
        curr = u["manager_id"]
        visited = {u["nik"]}
        while curr and curr not in visited:
            visited.add(curr)
            mgr = user_by_nik.get(curr)
            if not mgr:
                break
            if mgr["role"] in ("SM", "RLM", "LOCAM"):
                chain[mgr["role"]] = (mgr["username"] or "-").strip().upper()
            curr = mgr["manager_id"]
        branch_rows.append(chain)

    for b_code in sorted(valid_db_branches - mapped):
        branch_rows.append({"SM": "-", "RLM": "-", "LOCAM": "-", "CAB": b_code})

    branch_rows.sort(key=lambda r: (r["SM"], r["RLM"], r["LOCAM"], r["CAB"]))
    hier_by_cabang = {r["CAB"]: r for r in branch_rows}
    return branch_rows, hier_by_cabang, region_by_cabang


def _aggregate_overview_all_months(
    bulan_go_list: list[str],
    eval_date_iso: str,
    eval_mode: str,
    branch_rows: list[dict],
    hier_by_cabang: dict[str, dict],
) -> dict[str, dict]:
    if not bulan_go_list:
        return {}
    min_b = min(bulan_go_list)
    max_b = max(bulan_go_list)
    spd_table = "fact_spd_weekly" if eval_mode == "weekly" else "fact_spd_monthly"
    sql = f"""
    SELECT
        DATE_TRUNC('month', sp.tglbuka)::date AS b_go,
        TRIM(sl.branch_id) AS cabang,
        COUNT(*) FILTER (WHERE COALESCE(spd.spd, 0) > COALESCE(sp.spdrab, 0))::int AS over_cnt,
        COUNT(*) FILTER (WHERE COALESCE(spd.spd, 0) <= COALESCE(sp.spdrab, 0))::int AS under_cnt,
        COUNT(*)::int AS total_cnt,
        COUNT(*) FILTER (
            WHERE COALESCE(spd.spd, 0) <= COALESCE(sp.spdrab, 0)
              AND (CASE WHEN COALESCE(sp.spdrab, 0) <= 0 THEN 100.0 ELSE ((sp.spdrab - COALESCE(spd.spd, 0)) / sp.spdrab) * 100.0 END) <= 10.0
        )::int AS b_a,
        COUNT(*) FILTER (
            WHERE COALESCE(spd.spd, 0) <= COALESCE(sp.spdrab, 0)
              AND (CASE WHEN COALESCE(sp.spdrab, 0) <= 0 THEN 100.0 ELSE ((sp.spdrab - COALESCE(spd.spd, 0)) / sp.spdrab) * 100.0 END) > 10.0
              AND (CASE WHEN COALESCE(sp.spdrab, 0) <= 0 THEN 100.0 ELSE ((sp.spdrab - COALESCE(spd.spd, 0)) / sp.spdrab) * 100.0 END) <= 20.0
        )::int AS b_b,
        COUNT(*) FILTER (
            WHERE COALESCE(spd.spd, 0) <= COALESCE(sp.spdrab, 0)
              AND (CASE WHEN COALESCE(sp.spdrab, 0) <= 0 THEN 100.0 ELSE ((sp.spdrab - COALESCE(spd.spd, 0)) / sp.spdrab) * 100.0 END) > 20.0
              AND (CASE WHEN COALESCE(sp.spdrab, 0) <= 0 THEN 100.0 ELSE ((sp.spdrab - COALESCE(spd.spd, 0)) / sp.spdrab) * 100.0 END) <= 30.0
        )::int AS b_c,
        COUNT(*) FILTER (
            WHERE COALESCE(spd.spd, 0) <= COALESCE(sp.spdrab, 0)
              AND (CASE WHEN COALESCE(sp.spdrab, 0) <= 0 THEN 100.0 ELSE ((sp.spdrab - COALESCE(spd.spd, 0)) / sp.spdrab) * 100.0 END) > 30.0
              AND (CASE WHEN COALESCE(sp.spdrab, 0) <= 0 THEN 100.0 ELSE ((sp.spdrab - COALESCE(spd.spd, 0)) / sp.spdrab) * 100.0 END) <= 40.0
        )::int AS b_d,
        COUNT(*) FILTER (
            WHERE COALESCE(spd.spd, 0) <= COALESCE(sp.spdrab, 0)
              AND (CASE WHEN COALESCE(sp.spdrab, 0) <= 0 THEN 100.0 ELSE ((sp.spdrab - COALESCE(spd.spd, 0)) / sp.spdrab) * 100.0 END) > 40.0
              AND (CASE WHEN COALESCE(sp.spdrab, 0) <= 0 THEN 100.0 ELSE ((sp.spdrab - COALESCE(spd.spd, 0)) / sp.spdrab) * 100.0 END) <= 50.0
        )::int AS b_e,
        COUNT(*) FILTER (
            WHERE COALESCE(spd.spd, 0) <= COALESCE(sp.spdrab, 0)
              AND (CASE WHEN COALESCE(sp.spdrab, 0) <= 0 THEN 100.0 ELSE ((sp.spdrab - COALESCE(spd.spd, 0)) / sp.spdrab) * 100.0 END) > 50.0
        )::int AS b_f
    FROM store_profile sp
    JOIN store_location sl ON sp.loc_id = sl.loc_id
    LEFT JOIN {spd_table} spd
        ON sp.kdtk = spd.kdtk AND spd.periode = %s::date
    WHERE sl.status = 'ACTIVE'
      AND sp.is_current = TRUE
      AND sp.store_format = 'REG'
      AND (sp.predecessor IS NULL OR TRIM(sp.predecessor) = '')
      AND sp.tglbuka >= %s::date
      AND sp.tglbuka < (%s::date + INTERVAL '1 month')::date
      AND DATE_TRUNC('month', sp.tglbuka)::date = ANY(%s::date[])
    GROUP BY DATE_TRUNC('month', sp.tglbuka)::date, TRIM(sl.branch_id);
    """

    metrics_by_month_cab: dict[str, dict[str, dict]] = {b: {} for b in bulan_go_list}
    with connections["master_toko_db"].cursor() as cursor:
        cursor.execute(sql, [eval_date_iso, min_b, max_b, bulan_go_list])
        for r in cursor.fetchall():
            b_iso = r[0].strftime("%Y-%m-%d")
            cab = (r[1] or "").strip().upper()
            if b_iso in metrics_by_month_cab:
                metrics_by_month_cab[b_iso][cab] = {
                    "over": r[2] or 0, "under": r[3] or 0, "total": r[4] or 0,
                    "A": r[5] or 0, "B": r[6] or 0, "C": r[7] or 0,
                    "D": r[8] or 0, "E": r[9] or 0, "F": r[10] or 0,
                }

    def _build_group(metrics_by_cab: dict[str, dict], keys: list[str]) -> tuple[list[dict], dict]:
        agg: dict[tuple, dict] = {}
        for br in branch_rows:
            k = tuple(br[c] for c in keys)
            if k not in agg:
                agg[k] = {
                    **{c: br[c] for c in keys},
                    "over": 0, "under": 0, "total": 0,
                    "A": 0, "B": 0, "C": 0, "D": 0, "E": 0, "F": 0,
                }
        for cab, m in metrics_by_cab.items():
            h = hier_by_cabang.get(cab, {"SM": "-", "RLM": "-", "LOCAM": "-", "CAB": cab})
            k = tuple(h[c] for c in keys)
            if k not in agg:
                agg[k] = {
                    **{c: h[c] for c in keys},
                    "over": 0, "under": 0, "total": 0,
                    "A": 0, "B": 0, "C": 0, "D": 0, "E": 0, "F": 0,
                }
            for f in ("over", "under", "total", "A", "B", "C", "D", "E", "F"):
                agg[k][f] += m[f]

        rows = []
        tot = {"over": 0, "under": 0, "total": 0, "A": 0, "B": 0, "C": 0, "D": 0, "E": 0, "F": 0}
        for item in agg.values():
            item["pct_over"] = round(item["over"] * 100.0 / item["total"], 2) if item["total"] > 0 else None
            rows.append(item)
            for f in tot:
                tot[f] += item[f]

        rows.sort(
            key=lambda x: (
                1 if x["pct_over"] is None else 0,
                x["pct_over"] if x["pct_over"] is not None else 999999.0,
                -x["total"],
                tuple(x[c] for c in keys),
            )
        )
        tot["pct_over"] = round(tot["over"] * 100.0 / tot["total"], 2) if tot["total"] > 0 else None
        return rows, tot

    out: dict[str, dict] = {}
    for b_iso in bulan_go_list:
        m_cab = metrics_by_month_cab.get(b_iso, {})
        sm_rows, sm_tot = _build_group(m_cab, ["SM"])
        rlm_rows, rlm_tot = _build_group(m_cab, ["SM", "RLM"])
        locam_rows, locam_tot = _build_group(m_cab, ["SM", "RLM", "LOCAM"])
        cab_rows, cab_tot = _build_group(m_cab, ["SM", "RLM", "LOCAM", "CAB"])
        out[b_iso] = {
            "sm_rows": sm_rows, "sm_total": sm_tot,
            "rlm_rows": rlm_rows, "rlm_total": rlm_tot,
            "locam_rows": locam_rows, "locam_total": locam_tot,
            "cab_rows": cab_rows, "cab_total": cab_tot,
        }
    return out


def _aggregate_overview_for_year(
    tahun_go: int,
    eval_date_iso: str,
    eval_mode: str,
    branch_rows: list[dict],
    hier_by_cabang: dict[str, dict],
) -> dict:
    spd_table = "fact_spd_weekly" if eval_mode == "weekly" else "fact_spd_monthly"
    sql = f"""
    SELECT
        TRIM(sl.branch_id) AS cabang,
        COUNT(*) FILTER (WHERE COALESCE(spd.spd, 0) > COALESCE(sp.spdrab, 0))::int AS over_cnt,
        COUNT(*) FILTER (WHERE COALESCE(spd.spd, 0) <= COALESCE(sp.spdrab, 0))::int AS under_cnt,
        COUNT(*)::int AS total_cnt,
        COUNT(*) FILTER (
            WHERE COALESCE(spd.spd, 0) <= COALESCE(sp.spdrab, 0)
              AND (CASE WHEN COALESCE(sp.spdrab, 0) <= 0 THEN 100.0 ELSE ((sp.spdrab - COALESCE(spd.spd, 0)) / sp.spdrab) * 100.0 END) <= 10.0
        )::int AS b_a,
        COUNT(*) FILTER (
            WHERE COALESCE(spd.spd, 0) <= COALESCE(sp.spdrab, 0)
              AND (CASE WHEN COALESCE(sp.spdrab, 0) <= 0 THEN 100.0 ELSE ((sp.spdrab - COALESCE(spd.spd, 0)) / sp.spdrab) * 100.0 END) > 10.0
              AND (CASE WHEN COALESCE(sp.spdrab, 0) <= 0 THEN 100.0 ELSE ((sp.spdrab - COALESCE(spd.spd, 0)) / sp.spdrab) * 100.0 END) <= 20.0
        )::int AS b_b,
        COUNT(*) FILTER (
            WHERE COALESCE(spd.spd, 0) <= COALESCE(sp.spdrab, 0)
              AND (CASE WHEN COALESCE(sp.spdrab, 0) <= 0 THEN 100.0 ELSE ((sp.spdrab - COALESCE(spd.spd, 0)) / sp.spdrab) * 100.0 END) > 20.0
              AND (CASE WHEN COALESCE(sp.spdrab, 0) <= 0 THEN 100.0 ELSE ((sp.spdrab - COALESCE(spd.spd, 0)) / sp.spdrab) * 100.0 END) <= 30.0
        )::int AS b_c,
        COUNT(*) FILTER (
            WHERE COALESCE(spd.spd, 0) <= COALESCE(sp.spdrab, 0)
              AND (CASE WHEN COALESCE(sp.spdrab, 0) <= 0 THEN 100.0 ELSE ((sp.spdrab - COALESCE(spd.spd, 0)) / sp.spdrab) * 100.0 END) > 30.0
              AND (CASE WHEN COALESCE(sp.spdrab, 0) <= 0 THEN 100.0 ELSE ((sp.spdrab - COALESCE(spd.spd, 0)) / sp.spdrab) * 100.0 END) <= 40.0
        )::int AS b_d,
        COUNT(*) FILTER (
            WHERE COALESCE(spd.spd, 0) <= COALESCE(sp.spdrab, 0)
              AND (CASE WHEN COALESCE(sp.spdrab, 0) <= 0 THEN 100.0 ELSE ((sp.spdrab - COALESCE(spd.spd, 0)) / sp.spdrab) * 100.0 END) > 40.0
              AND (CASE WHEN COALESCE(sp.spdrab, 0) <= 0 THEN 100.0 ELSE ((sp.spdrab - COALESCE(spd.spd, 0)) / sp.spdrab) * 100.0 END) <= 50.0
        )::int AS b_e,
        COUNT(*) FILTER (
            WHERE COALESCE(spd.spd, 0) <= COALESCE(sp.spdrab, 0)
              AND (CASE WHEN COALESCE(sp.spdrab, 0) <= 0 THEN 100.0 ELSE ((sp.spdrab - COALESCE(spd.spd, 0)) / sp.spdrab) * 100.0 END) > 50.0
        )::int AS b_f
    FROM store_profile sp
    JOIN store_location sl ON sp.loc_id = sl.loc_id
    LEFT JOIN {spd_table} spd
        ON sp.kdtk = spd.kdtk AND spd.periode = %s::date
    WHERE sl.status = 'ACTIVE'
      AND sp.is_current = TRUE
      AND sp.store_format = 'REG'
      AND (sp.predecessor IS NULL OR TRIM(sp.predecessor) = '')
      AND sp.tglbuka IS NOT NULL
      AND sp.tglbuka >= make_date(%s, 1, 1) AND sp.tglbuka < make_date(%s + 1, 1, 1)
    GROUP BY TRIM(sl.branch_id);
    """

    metrics_by_cab: dict[str, dict] = {}
    with connections["master_toko_db"].cursor() as cursor:
        cursor.execute(sql, [eval_date_iso, tahun_go, tahun_go])
        for r in cursor.fetchall():
            cab = (r[0] or "").strip().upper()
            metrics_by_cab[cab] = {
                "over": r[1] or 0,
                "under": r[2] or 0,
                "total": r[3] or 0,
                "A": r[4] or 0,
                "B": r[5] or 0,
                "C": r[6] or 0,
                "D": r[7] or 0,
                "E": r[8] or 0,
                "F": r[9] or 0,
            }

    def _build_group(keys: list[str]) -> tuple[list[dict], dict]:
        agg: dict[tuple, dict] = {}
        for br in branch_rows:
            k = tuple(br[c] for c in keys)
            if k not in agg:
                agg[k] = {
                    **{c: br[c] for c in keys},
                    "over": 0, "under": 0, "total": 0,
                    "A": 0, "B": 0, "C": 0, "D": 0, "E": 0, "F": 0,
                }
        for cab, m in metrics_by_cab.items():
            h = hier_by_cabang.get(cab, {"SM": "-", "RLM": "-", "LOCAM": "-", "CAB": cab})
            k = tuple(h[c] for c in keys)
            if k not in agg:
                agg[k] = {
                    **{c: h[c] for c in keys},
                    "over": 0, "under": 0, "total": 0,
                    "A": 0, "B": 0, "C": 0, "D": 0, "E": 0, "F": 0,
                }
            for f in ("over", "under", "total", "A", "B", "C", "D", "E", "F"):
                agg[k][f] += m[f]

        rows = []
        tot = {"over": 0, "under": 0, "total": 0, "A": 0, "B": 0, "C": 0, "D": 0, "E": 0, "F": 0}
        for item in agg.values():
            item["pct_over"] = round(item["over"] * 100.0 / item["total"], 2) if item["total"] > 0 else None
            rows.append(item)
            for f in tot:
                tot[f] += item[f]

        rows.sort(
            key=lambda x: (
                1 if x["pct_over"] is None else 0,
                x["pct_over"] if x["pct_over"] is not None else 999999.0,
                -x["total"],
                tuple(x[c] for c in keys),
            )
        )
        tot["pct_over"] = round(tot["over"] * 100.0 / tot["total"], 2) if tot["total"] > 0 else None
        return rows, tot

    sm_rows, sm_tot = _build_group(["SM"])
    rlm_rows, rlm_tot = _build_group(["SM", "RLM"])
    locam_rows, locam_tot = _build_group(["SM", "RLM", "LOCAM"])
    cab_rows, cab_tot = _build_group(["SM", "RLM", "LOCAM", "CAB"])

    return {
        "tahun": tahun_go,
        "sm_rows": sm_rows, "sm_total": sm_tot,
        "rlm_rows": rlm_rows, "rlm_total": rlm_tot,
        "locam_rows": locam_rows, "locam_total": locam_tot,
        "cab_rows": cab_rows, "cab_total": cab_tot,
    }


def _build_weekly_trend_block(
    bulan_go_list: list[str],
    weekly_dates: list[str],
) -> tuple[list[str | None], list[dict], dict]:
    w_sorted = sorted(weekly_dates)[:4]
    fixed_slots: list[str | None] = [w_sorted[i] if i < len(w_sorted) else None for i in range(4)]
    if not bulan_go_list:
        return fixed_slots, [], {}

    cell_map: dict[tuple[str, str], tuple[int, int]] = {}
    if w_sorted:
        sql = """
        SELECT
            DATE_TRUNC('month', sp.tglbuka)::date AS b_go,
            w.periode AS w_per,
            COUNT(*) FILTER (WHERE w.periode >= sp.tglbuka AND COALESCE(w.spd, 0) > COALESCE(sp.spdrab, 0))::int AS over_cnt,
            COUNT(*) FILTER (WHERE w.periode >= sp.tglbuka AND COALESCE(w.spd, 0) <= COALESCE(sp.spdrab, 0))::int AS under_cnt,
            COALESCE(SUM(CASE WHEN w.periode >= sp.tglbuka THEN COALESCE(w.spd, 0) ELSE 0 END), 0)::float8 AS sum_spd,
            COALESCE(SUM(CASE WHEN w.periode >= sp.tglbuka THEN COALESCE(sp.spdrab, 0) ELSE 0 END), 0)::float8 AS sum_rab
        FROM store_profile sp
        JOIN store_location sl ON sp.loc_id = sl.loc_id
        JOIN fact_spd_weekly w
            ON sp.kdtk = w.kdtk AND w.periode = ANY(%s::date[])
        WHERE sl.status = 'ACTIVE'
          AND sp.is_current = TRUE
          AND sp.store_format = 'REG'
          AND (sp.predecessor IS NULL OR TRIM(sp.predecessor) = '')
          AND sp.tglbuka >= %s::date
          AND sp.tglbuka < (%s::date + INTERVAL '1 month')::date
          AND DATE_TRUNC('month', sp.tglbuka)::date = ANY(%s::date[])
        GROUP BY DATE_TRUNC('month', sp.tglbuka)::date, w.periode;
        """
        with connections["master_toko_db"].cursor() as cursor:
            cursor.execute(sql, [w_sorted, min(bulan_go_list), max(bulan_go_list), bulan_go_list])
            for b_go, w_per, ov, un, s_spd, s_rab in cursor.fetchall():
                if b_go and w_per:
                    cell_map[(b_go.strftime("%Y-%m-%d"), w_per.strftime("%Y-%m-%d"))] = (
                        ov or 0,
                        un or 0,
                        float(s_spd or 0.0),
                        float(s_rab or 0.0),
                    )

    rows = []
    tot_by_slot = [
        {"over": 0, "under": 0, "sum_spd": 0.0, "sum_rab": 0.0, "has_date": (slot is not None)}
        for slot in fixed_slots
    ]

    for b_iso in sorted(bulan_go_list, reverse=True):
        weeks_data = []
        for idx_s, w_iso in enumerate(fixed_slots):
            if w_iso is None:
                weeks_data.append(
                    {
                        "active": False, "over": None, "under": None, "total": None, "pct_over": None,
                        "spd": None, "dev": None, "pct_spd": None, "range": "-", "cat": "-",
                    }
                )
                continue
            ov, un, s_spd, s_rab = cell_map.get((b_iso, w_iso), (0, 0, 0.0, 0.0))
            tot_w = ov + un
            pct_w = round(ov * 100.0 / tot_w, 2) if tot_w > 0 else None
            avg_spd = (s_spd / tot_w) if tot_w > 0 else 0.0
            avg_rab = (s_rab / tot_w) if tot_w > 0 else 0.0
            dev_w = avg_spd - avg_rab
            ratio_w = (s_spd / s_rab) if s_rab > 0 else 0.0
            weeks_data.append(
                {
                    "active": True,
                    "over": ov,
                    "under": un,
                    "total": tot_w,
                    "pct_over": pct_w,
                    "spd": avg_spd,
                    "dev": dev_w,
                    "pct_spd": ratio_w,
                    "range": _range_from_pct_spd(ratio_w),
                    "cat": "OVER" if dev_w > 0 else "UNDER",
                }
            )
            tot_by_slot[idx_s]["over"] += ov
            tot_by_slot[idx_s]["under"] += un
            tot_by_slot[idx_s]["sum_spd"] += s_spd
            tot_by_slot[idx_s]["sum_rab"] += s_rab

        rows.append(
            {
                "bulan_go": _fmt_month_short(b_iso),
                "weeks": weeks_data,
            }
        )

    tot_weeks = []
    for st in tot_by_slot:
        if not st["has_date"]:
            tot_weeks.append(
                {
                    "active": False, "over": None, "under": None, "total": None, "pct_over": None,
                    "spd": None, "dev": None, "pct_spd": None, "range": "-", "cat": "-",
                }
            )
            continue
        ov = st["over"]
        un = st["under"]
        t = ov + un
        s_spd = st["sum_spd"]
        s_rab = st["sum_rab"]
        avg_spd = (s_spd / t) if t > 0 else 0.0
        avg_rab = (s_rab / t) if t > 0 else 0.0
        dev_w = avg_spd - avg_rab
        ratio_w = (s_spd / s_rab) if s_rab > 0 else 0.0
        tot_weeks.append(
            {
                "active": True,
                "over": ov,
                "under": un,
                "total": t,
                "pct_over": round(ov * 100.0 / t, 2) if t > 0 else None,
                "spd": avg_spd,
                "dev": dev_w,
                "pct_spd": ratio_w,
                "range": _range_from_pct_spd(ratio_w),
                "cat": "OVER" if dev_w > 0 else "UNDER",
            }
        )

    total_row = {
        "bulan_go": "TOTAL",
        "weeks": tot_weeks,
    }
    return fixed_slots, rows, total_row


def _match_investasi_bucket(inv_val: float | None, cat_code: str) -> bool:
    """
    A. Overall
    B. Investasi > 3M
    C. Investasi 2.5M s/d 3M
    D. Investasi 2M s/d 2.5M
    E. Investasi < 2M
    Satuan Rupiah penuh dari fact_lease.total_investasi_pph_ppn.
    """
    if cat_code == "A":
        return True
    if inv_val is None:
        return False
    val_rp = float(inv_val)
    if cat_code == "B":
        return val_rp > 3_000_000_000.0
    if cat_code == "C":
        return 2_500_000_000.0 <= val_rp <= 3_000_000_000.0
    if cat_code == "D":
        return 2_000_000_000.0 <= val_rp < 2_500_000_000.0
    if cat_code == "E":
        return val_rp < 2_000_000_000.0
    return False


def _build_investasi_block(
    bulan_go_list: list[str],
    periode_spd_iso: str,
    periode_pnl_iso: str,
    branch_rows: list[dict],
    hier_by_cabang: dict[str, dict],
) -> dict:
    sql = """
    WITH latest_lease AS (
        SELECT DISTINCT ON (UPPER(TRIM(kdtk)))
            UPPER(TRIM(kdtk)) AS kdtk,
            total_investasi_pph_ppn AS investasi
        FROM fact_lease
        WHERE is_current = TRUE
          AND total_investasi_pph_ppn IS NOT NULL
        ORDER BY UPPER(TRIM(kdtk)), awal_periode_sewa DESC NULLS LAST
    )
    SELECT
        TRIM(sl.branch_id) AS cabang,
        COALESCE(sp.spdrab, 0)::float8 AS spdrab,
        COALESCE(spd.spd, 0)::float8 AS spd_act,
        COALESCE(pnl.pnl, 0)::float8 AS pnl_val,
        ll.investasi::float8 AS inv_val
    FROM store_profile sp
    JOIN store_location sl ON sp.loc_id = sl.loc_id
    LEFT JOIN fact_spd_monthly spd
        ON sp.kdtk = spd.kdtk AND spd.periode = %s::date
    LEFT JOIN fact_pnl pnl
        ON sp.kdtk = pnl.kdtk AND pnl.periode = %s::date
    LEFT JOIN latest_lease ll
        ON UPPER(TRIM(sp.kdtk)) = ll.kdtk
    WHERE sl.status = 'ACTIVE'
      AND sp.is_current = TRUE
      AND sp.store_format = 'REG'
      AND (sp.predecessor IS NULL OR TRIM(sp.predecessor) = '')
      AND sp.tglbuka >= %s::date
      AND sp.tglbuka < (%s::date + INTERVAL '1 month')::date
      AND DATE_TRUNC('month', sp.tglbuka)::date = ANY(%s::date[]);
    """

    store_records = []
    with connections["master_toko_db"].cursor() as cursor:
        cursor.execute(sql, [periode_spd_iso, periode_pnl_iso, min(bulan_go_list), max(bulan_go_list), bulan_go_list])
        for cab_raw, rab_v, spd_v, pnl_v, inv_v in cursor.fetchall():
            cab = (cab_raw or "").strip().upper()
            h = hier_by_cabang.get(cab, {"SM": "-", "RLM": "-", "LOCAM": "-", "CAB": cab})
            store_records.append(
                {
                    "SM": h["SM"],
                    "RLM": h["RLM"],
                    "LOCAM": h["LOCAM"],
                    "CAB": cab,
                    "spdrab": float(rab_v or 0.0),
                    "spd_act": float(spd_v or 0.0),
                    "pnl_l3m": float(pnl_v or 0.0),
                    "inv_val": float(inv_v) if inv_v is not None else None,
                }
            )

    def _aggregate_cat(keys: list[str], cat_code: str) -> tuple[list[dict], dict]:
        agg: dict[tuple, dict] = {}
        for br in branch_rows:
            k = tuple(br[c] for c in keys)
            if k not in agg:
                agg[k] = {
                    **{c: br[c] for c in keys},
                    "cnt_over": 0, "cnt_over_profit": 0, "cnt_over_loss": 0, "pnl_over": 0.0,
                    "pnl_over_profit": 0.0, "pnl_over_loss": 0.0,
                    "cnt_under": 0, "cnt_under_profit": 0, "cnt_under_loss": 0, "pnl_under": 0.0,
                    "pnl_under_profit": 0.0, "pnl_under_loss": 0.0,
                    "cnt_total": 0, "pnl_total": 0.0,
                    "A": 0, "B": 0, "C": 0, "D": 0, "E": 0, "F": 0,
                    "sum_rab": 0.0, "sum_act": 0.0, "sum_inv": 0.0,
                }

        for st in store_records:
            if not _match_investasi_bucket(st["inv_val"], cat_code):
                continue
            k = tuple(st[c] for c in keys)
            if k not in agg:
                agg[k] = {
                    **{c: st[c] for c in keys},
                    "cnt_over": 0, "cnt_over_profit": 0, "cnt_over_loss": 0, "pnl_over": 0.0,
                    "pnl_over_profit": 0.0, "pnl_over_loss": 0.0,
                    "cnt_under": 0, "cnt_under_profit": 0, "cnt_under_loss": 0, "pnl_under": 0.0,
                    "pnl_under_profit": 0.0, "pnl_under_loss": 0.0,
                    "cnt_total": 0, "pnl_total": 0.0,
                    "A": 0, "B": 0, "C": 0, "D": 0, "E": 0, "F": 0,
                    "sum_rab": 0.0, "sum_act": 0.0, "sum_inv": 0.0,
                }
            d = agg[k]
            rab_f = st["spdrab"]
            spd_f = st["spd_act"]
            pnl_f = st["pnl_l3m"]
            inv_f = st["inv_val"] or 0.0
            inv_rp = float(inv_f)

            d["cnt_total"] += 1
            d["pnl_total"] += pnl_f
            d["sum_rab"] += rab_f
            d["sum_act"] += spd_f
            d["sum_inv"] += inv_rp

            if spd_f > rab_f:
                d["cnt_over"] += 1
                d["pnl_over"] += pnl_f
                if pnl_f >= 0:
                    d["cnt_over_profit"] += 1
                    d["pnl_over_profit"] += pnl_f
                else:
                    d["cnt_over_loss"] += 1
                    d["pnl_over_loss"] += pnl_f
            else:
                d["cnt_under"] += 1
                d["pnl_under"] += pnl_f
                if pnl_f >= 0:
                    d["cnt_under_profit"] += 1
                    d["pnl_under_profit"] += pnl_f
                else:
                    d["cnt_under_loss"] += 1
                    d["pnl_under_loss"] += pnl_f
                pct_u = 100.0 if rab_f <= 0 else ((rab_f - spd_f) / rab_f) * 100.0
                d[_bucket_code_from_pct_under(pct_u)] += 1

        def _finalize(d: dict):
            tot_c = d["cnt_total"]
            d["pct_over"] = round(d["cnt_over"] * 100.0 / tot_c, 2) if tot_c > 0 else 0.0
            d["avg_spd_rab"] = (d["sum_rab"] / tot_c) if tot_c > 0 else 0.0
            d["avg_spd_act"] = (d["sum_act"] / tot_c) if tot_c > 0 else 0.0
            if d["pnl_total"] > 0 and d["sum_inv"] > 0:
                d["payback_period"] = round(d["sum_inv"] / d["pnl_total"], 1)
            else:
                d["payback_period"] = None

        rows = sorted(agg.values(), key=lambda x: (1 if x["cnt_total"] == 0 else 0, x["pnl_total"], tuple(x[c] for c in keys)))
        tot = {
            "cnt_over": sum(r["cnt_over"] for r in rows),
            "cnt_over_profit": sum(r["cnt_over_profit"] for r in rows),
            "cnt_over_loss": sum(r["cnt_over_loss"] for r in rows),
            "pnl_over": sum(r["pnl_over"] for r in rows),
            "pnl_over_profit": sum(r["pnl_over_profit"] for r in rows),
            "pnl_over_loss": sum(r["pnl_over_loss"] for r in rows),
            "cnt_under": sum(r["cnt_under"] for r in rows),
            "cnt_under_profit": sum(r["cnt_under_profit"] for r in rows),
            "cnt_under_loss": sum(r["cnt_under_loss"] for r in rows),
            "pnl_under": sum(r["pnl_under"] for r in rows),
            "pnl_under_profit": sum(r["pnl_under_profit"] for r in rows),
            "pnl_under_loss": sum(r["pnl_under_loss"] for r in rows),
            "cnt_total": sum(r["cnt_total"] for r in rows),
            "pnl_total": sum(r["pnl_total"] for r in rows),
            "A": sum(r["A"] for r in rows),
            "B": sum(r["B"] for r in rows),
            "C": sum(r["C"] for r in rows),
            "D": sum(r["D"] for r in rows),
            "E": sum(r["E"] for r in rows),
            "F": sum(r["F"] for r in rows),
            "sum_rab": sum(r["sum_rab"] for r in rows),
            "sum_act": sum(r["sum_act"] for r in rows),
            "sum_inv": sum(r["sum_inv"] for r in rows),
        }
        for r in rows:
            _finalize(r)
        _finalize(tot)
        return rows, tot

    result = {"SM": {}, "RLM": {}, "LOCAM": {}}
    for cat_code, cat_title in INVESTASI_CATEGORIES:
        sm_r, sm_t = _aggregate_cat(["SM"], cat_code)
        rlm_r, rlm_t = _aggregate_cat(["SM", "RLM"], cat_code)
        loc_r, loc_t = _aggregate_cat(["SM", "RLM", "LOCAM"], cat_code)
        result["SM"][cat_code] = {"title": cat_title, "rows": sm_r, "total": sm_t}
        result["RLM"][cat_code] = {"title": cat_title, "rows": rlm_r, "total": rlm_t}
        result["LOCAM"][cat_code] = {"title": cat_title, "rows": loc_r, "total": loc_t}
    return result


def _build_modis_block(
    bulan_go_list: list[str],
    periode_spd_monthly_iso: str,
    branch_rows: list[dict],
    hier_by_cabang: dict[str, dict],
) -> dict:
    """
    BREAKDOWN MODIS NEW STORE:
    Selalu menggunakan fact_spd_monthly (periode_spd_monthly_iso) meskipun periode evaluasi weekly.
    Kolom: [Role cols], JUMLAH TOKO SPD OVER, JUMLAH TOKO SPD UNDER, JUMLAH TOKO,
           DRY(OVER, UNDER, TOTAL, %OVER), COFFEE(OVER, UNDER, TOTAL, %OVER), NON-COFFEE(OVER, UNDER, TOTAL, %OVER).
    """
    sql = """
    SELECT
        TRIM(sl.branch_id) AS cabang,
        COUNT(*) FILTER (WHERE COALESCE(spd.spd, 0) > COALESCE(sp.spdrab, 0))::int AS spd_over,
        COUNT(*) FILTER (WHERE COALESCE(spd.spd, 0) <= COALESCE(sp.spdrab, 0))::int AS spd_under,
        COUNT(*)::int AS spd_total,
        COUNT(*) FILTER (WHERE COALESCE(spd.spd_dry, 0) > COALESCE(sp.spdrab_dry, 0))::int AS dry_over,
        COUNT(*) FILTER (WHERE COALESCE(spd.spd_dry, 0) <= COALESCE(sp.spdrab_dry, 0))::int AS dry_under,
        COUNT(*) FILTER (WHERE COALESCE(spd.spd_coffee, 0) > COALESCE(sp.spdrab_coffee, 0))::int AS cof_over,
        COUNT(*) FILTER (WHERE COALESCE(spd.spd_coffee, 0) <= COALESCE(sp.spdrab_coffee, 0))::int AS cof_under,
        COUNT(*) FILTER (WHERE COALESCE(spd.spd_noncoffee, 0) > COALESCE(sp.spdrab_noncoffee, 0))::int AS non_over,
        COUNT(*) FILTER (WHERE COALESCE(spd.spd_noncoffee, 0) <= COALESCE(sp.spdrab_noncoffee, 0))::int AS non_under
    FROM store_profile sp
    JOIN store_location sl ON sp.loc_id = sl.loc_id
    LEFT JOIN fact_spd_monthly spd
        ON sp.kdtk = spd.kdtk AND spd.periode = %s::date
    WHERE sl.status = 'ACTIVE'
      AND sp.is_current = TRUE
      AND sp.store_format = 'REG'
      AND (sp.predecessor IS NULL OR TRIM(sp.predecessor) = '')
      AND sp.tglbuka >= %s::date
      AND sp.tglbuka < (%s::date + INTERVAL '1 month')::date
      AND DATE_TRUNC('month', sp.tglbuka)::date = ANY(%s::date[])
    GROUP BY TRIM(sl.branch_id);
    """

    cab_metrics: dict[str, dict] = {}
    fields = (
        "spd_over", "spd_under", "spd_total",
        "dry_over", "dry_under",
        "cof_over", "cof_under",
        "non_over", "non_under",
    )
    with connections["master_toko_db"].cursor() as cursor:
        cursor.execute(sql, [periode_spd_monthly_iso, min(bulan_go_list), max(bulan_go_list), bulan_go_list])
        for r in cursor.fetchall():
            cab = (r[0] or "").strip().upper()
            cab_metrics[cab] = {f: (r[i + 1] or 0) for i, f in enumerate(fields)}

    def _enrich(d: dict):
        for prefix in ("dry", "cof", "non"):
            tot_p = d[f"{prefix}_over"] + d[f"{prefix}_under"]
            d[f"{prefix}_total"] = tot_p
            d[f"{prefix}_pct"] = round(d[f"{prefix}_over"] * 100.0 / tot_p, 2) if tot_p > 0 else 0.0

    def _group(keys: list[str]) -> tuple[list[dict], dict]:
        agg: dict[tuple, dict] = {}
        for br in branch_rows:
            k = tuple(br[c] for c in keys)
            if k not in agg:
                agg[k] = {**{c: br[c] for c in keys}, **{f: 0 for f in fields}}
        for cab, m in cab_metrics.items():
            h = hier_by_cabang.get(cab, {"SM": "-", "RLM": "-", "LOCAM": "-", "CAB": cab})
            k = tuple(h[c] for c in keys)
            if k not in agg:
                agg[k] = {**{c: h[c] for c in keys}, **{f: 0 for f in fields}}
            for f in fields:
                agg[k][f] += m[f]

        rows = sorted(agg.values(), key=lambda x: (1 if x["spd_total"] == 0 else 0, tuple(x[c] for c in keys)))
        tot = {f: sum(r[f] for r in rows) for f in fields}
        for r in rows:
            _enrich(r)
        _enrich(tot)
        return rows, tot

    sm_r, sm_t = _group(["SM"])
    rlm_r, rlm_t = _group(["SM", "RLM"])
    loc_r, loc_t = _group(["SM", "RLM", "LOCAM"])
    cab_r, cab_t = _group(["CAB"])

    return {
        "sm_rows": sm_r, "sm_total": sm_t,
        "rlm_rows": rlm_r, "rlm_total": rlm_t,
        "locam_rows": loc_r, "locam_total": loc_t,
        "cab_rows": cab_r, "cab_total": cab_t,
    }


def _build_raw_data_sheet(
    user: User | None,
    bulan_go_list: list[str],
    periode_pnl_iso: str,
    weekly_dates: list[str | None],
    hier_by_cabang: dict[str, dict],
    region_by_cabang: dict[str, str],
) -> tuple[list[str], list[str | None], list[dict]]:
    allowed_branches: list[str] | None = None
    if user is not None:
        scoped_rows, _ = resolve_hierarchy_rows(user)
        allowed_branches = sorted({r["CABANG"] for r in scoped_rows if r["CABANG"]})
        if not allowed_branches:
            return [], [None, None, None, None], []

    branch_clause = ""
    params: list = [periode_pnl_iso, min(bulan_go_list), max(bulan_go_list), bulan_go_list]
    if allowed_branches is not None:
        branch_clause = "AND TRIM(sl.branch_id) = ANY(%s)"
        params.append(allowed_branches)

    sql_stores = f"""
    SELECT
        TRIM(sl.branch_id) AS cabang,
        TRIM(sp.kdtk) AS kdtk,
        COALESCE(NULLIF(TRIM(sp.store_name), ''), TRIM(sp.kdtk)) AS store_name,
        sp.tglbuka,
        COALESCE(NULLIF(TRIM(sp.store_format), ''), 'REG') AS store_format,
        COALESCE(NULLIF(TRIM(sp.store_type), ''), '-') AS store_type,
        COALESCE(NULLIF(TRIM(sp.domain), ''), '-') AS domain,
        COALESCE(NULLIF(TRIM(sl.province), ''), '-') AS province,
        COALESCE(NULLIF(TRIM(sl.regency), ''), '-') AS regency,
        COALESCE(sp.spdrab, 0)::float8 AS spdrab,
        pnl.pnl::float8 AS pnl_val
    FROM store_profile sp
    JOIN store_location sl ON sp.loc_id = sl.loc_id
    LEFT JOIN fact_pnl pnl
        ON sp.kdtk = pnl.kdtk AND pnl.periode = %s::date
    WHERE sl.status = 'ACTIVE'
      AND sp.is_current = TRUE
      AND sp.store_format IN ('REG', 'FRC')
      AND (sp.predecessor IS NULL OR TRIM(sp.predecessor) = '')
      AND sp.tglbuka >= %s::date
      AND sp.tglbuka < (%s::date + INTERVAL '1 month')::date
      AND DATE_TRUNC('month', sp.tglbuka)::date = ANY(%s::date[])
      {branch_clause}
    ORDER BY TRIM(sl.branch_id), sp.tglbuka, TRIM(sp.kdtk);
    """

    stores_list = []
    kdtk_list = []
    with connections["master_toko_db"].cursor() as cursor:
        cursor.execute(sql_stores, params)
        for r in cursor.fetchall():
            cab = (r[0] or "").strip().upper()
            kdtk = (r[1] or "").strip().upper()
            kdtk_list.append(kdtk)
            stores_list.append(
                {
                    "cabang": cab,
                    "kdtk": kdtk,
                    "store_name": r[2],
                    "tgl_go": r[3],
                    "store_format": r[4],
                    "store_type": r[5],
                    "domain": r[6],
                    "province": r[7],
                    "regency": r[8],
                    "spdrab": float(r[9] or 0.0),
                    "pnl": float(r[10]) if r[10] is not None else None,
                }
            )

    w_slots = (list(weekly_dates or []) + [None, None, None, None])[:4]
    w_active = [w for w in w_slots if w]
    if not kdtk_list:
        return [], w_slots, []

    min_go_iso = min(bulan_go_list)
    with connections["master_toko_db"].cursor() as cursor:
        cursor.execute(
            """
            SELECT DISTINCT periode
            FROM fact_spd_monthly
            WHERE periode >= %s::date
            ORDER BY periode ASC
            """,
            [min_go_iso],
        )
        hist_months = [r[0].strftime("%Y-%m-%d") for r in cursor.fetchall() if r[0]]

        spd_map: dict[tuple[str, str], float] = {}
        if hist_months:
            cursor.execute(
                """
                SELECT TRIM(kdtk), periode, COALESCE(spd, 0)::float8
                FROM fact_spd_monthly
                WHERE kdtk = ANY(%s)
                  AND periode = ANY(%s::date[])
                """,
                [kdtk_list, hist_months],
            )
            for k_raw, p_dt, s_val in cursor.fetchall():
                if k_raw and p_dt:
                    spd_map[(k_raw.strip().upper(), p_dt.strftime("%Y-%m-%d"))] = float(s_val or 0.0)

        w_spd_map: dict[tuple[str, str], float] = {}
        if w_active:
            cursor.execute(
                """
                SELECT TRIM(kdtk), periode, COALESCE(spd, 0)::float8
                FROM fact_spd_weekly
                WHERE kdtk = ANY(%s)
                  AND periode = ANY(%s::date[])
                """,
                [kdtk_list, w_active],
            )
            for k_raw, p_dt, s_val in cursor.fetchall():
                if k_raw and p_dt:
                    w_spd_map[(k_raw.strip().upper(), p_dt.strftime("%Y-%m-%d"))] = float(s_val or 0.0)

    out_rows = []
    for st in stores_list:
        cab = st["cabang"]
        h = hier_by_cabang.get(cab, {"SM": "-", "RLM": "-", "LOCAM": "-"})
        rab = st["spdrab"]
        go_month_iso = st["tgl_go"].replace(day=1).strftime("%Y-%m-%d") if st["tgl_go"] else ""

        hist_blocks = {}
        last_cat = "-"
        for m_iso in hist_months:
            if go_month_iso and m_iso < go_month_iso:
                hist_blocks[m_iso] = {"spd": None, "dev": None, "pct": None, "range": "-", "cat": "-"}
                continue
            spd_val = spd_map.get((st["kdtk"], m_iso), 0.0)
            dev_val = spd_val - rab
            pct_ratio = (spd_val / rab) if rab > 0 else 0.0
            pct_spd = round(pct_ratio * 100.0, 2)
            cat = "OVER" if spd_val > rab else "UNDER"
            rng = _range_from_pct_spd(pct_ratio)
            last_cat = cat
            hist_blocks[m_iso] = {
                "spd": spd_val,
                "dev": dev_val,
                "pct": pct_spd,
                "range": rng,
                "cat": cat,
            }

        pnl_v = st["pnl"]
        if pnl_v is None or last_cat == "-":
            kuadran = "-"
        elif last_cat == "OVER" and pnl_v >= 0:
            kuadran = "K1"
        elif last_cat == "UNDER" and pnl_v >= 0:
            kuadran = "K2"
        elif last_cat == "OVER" and pnl_v < 0:
            kuadran = "K3"
        else:
            kuadran = "K4"

        tgl_go_iso = st["tgl_go"].strftime("%Y-%m-%d") if st["tgl_go"] else "-"
        weekly_blocks = []
        for w_iso in w_slots:
            if not w_iso or (tgl_go_iso != "-" and w_iso < tgl_go_iso) or (st["kdtk"], w_iso) not in w_spd_map:
                weekly_blocks.append({"spd": None, "dev": None, "pct": None, "range": "-", "cat": "-"})
                continue
            w_spd = w_spd_map[(st["kdtk"], w_iso)]
            w_dev = w_spd - rab
            w_ratio = (w_spd / rab) if rab > 0 else 0.0
            weekly_blocks.append(
                {
                    "spd": w_spd,
                    "dev": w_dev,
                    "pct": w_ratio,
                    "range": _range_from_pct_spd(w_ratio),
                    "cat": "OVER" if w_spd > rab else "UNDER",
                }
            )

        out_rows.append(
            {
                "reg": region_by_cabang.get(cab, "-"),
                "sm": h["SM"],
                "rlm": h["RLM"],
                "locam": h["LOCAM"],
                "cab": cab,
                "kdtk": st["kdtk"],
                "store_name": st["store_name"],
                "tgl_go": tgl_go_iso,
                "format": st["store_format"],
                "tipe": st["store_type"],
                "domain": st["domain"],
                "provinsi": st["province"],
                "kota": st["regency"],
                "spdrab": rab,
                "hist": hist_blocks,
                "pnl": pnl_v,
                "kuadran": kuadran,
                "weekly": weekly_blocks,
            }
        )

    out_rows.sort(key=lambda r: (r["reg"], r["cab"], r["tgl_go"]))
    return hist_months, w_slots, out_rows


def _collect_all_report_data(session_id: int, user: User | None = None) -> dict:
    session = NsaPublishSession.objects.using("master_toko_db").get(pk=session_id)
    bulan_go_list = sorted(normalize_month_list(session.bulan_go_list or [])[:6])
    periode_spd_iso = session.periode_spd_monthly.strftime("%Y-%m-%d")
    periode_pnl_iso = session.periode_pnl.strftime("%Y-%m-%d")
    eval_date_iso, eval_mode, periode_eval_lbl = _resolve_eval_context(session)
    published_by_username = _get_published_by_username(session)
    footer_publish_text = f"Publish: {_fmt_wib(session.published_at)} by {published_by_username}"

    weekly_dates = sorted(
        getattr(session, "periode_spd_weekly_list", None)
        or ([session.periode_spd_weekly.strftime("%Y-%m-%d")] if session.periode_spd_weekly else [])
    )

    branch_rows, hier_by_cabang, region_by_cabang = _get_national_hierarchy()

    resume_trend = get_resume_trend_pivot()
    resume_ns = get_resume_new_store_performance(
        allowed_branches=None,
        bulan_go_list=bulan_go_list,
        periode_spd=eval_date_iso,
        periode_pnl=periode_pnl_iso,
        eval_mode=eval_mode,
    )

    w_dates, weekly_rows, weekly_total = _build_weekly_trend_block(bulan_go_list, weekly_dates)

    ov_map = _aggregate_overview_all_months(bulan_go_list, eval_date_iso, eval_mode, branch_rows, hier_by_cabang)
    overview_months = []
    for idx_m, b_iso in enumerate(bulan_go_list):
        usia_ke = len(bulan_go_list) - idx_m
        ov_data = ov_map[b_iso]
        overview_months.append(
            {
                "bulan_go_iso": b_iso,
                "bulan_go_label": _fmt_month_short(b_iso),
                "bulan_ke": usia_ke,
                **ov_data,
            }
        )

    tahun_spd = int(periode_spd_iso[:4])
    overview_year = _aggregate_overview_for_year(
        tahun_spd, eval_date_iso, eval_mode, branch_rows, hier_by_cabang
    )

    inv_data = _build_investasi_block(
        bulan_go_list, periode_spd_iso, periode_pnl_iso, branch_rows, hier_by_cabang
    )

    # Breakdown Modis SELALU menggunakan periode_spd_iso (monthly)
    modis_data = _build_modis_block(
        bulan_go_list, periode_spd_iso, branch_rows, hier_by_cabang
    )

    hist_months, raw_w_slots, raw_data_rows = _build_raw_data_sheet(
        user, bulan_go_list, periode_pnl_iso, w_dates, hier_by_cabang, region_by_cabang
    )

    return {
        "session": session,
        "bulan_go_list": bulan_go_list,
        "periode_spd_iso": periode_spd_iso,
        "periode_pnl_iso": periode_pnl_iso,
        "eval_date_iso": eval_date_iso,
        "eval_mode": eval_mode,
        "periode_eval_lbl": periode_eval_lbl,
        "footer_publish_text": footer_publish_text,
        "weekly_dates": w_dates,
        "resume_trend": resume_trend,
        "resume_ns": resume_ns,
        "weekly_rows": weekly_rows,
        "weekly_total": weekly_total,
        "overview_months": overview_months,
        "overview_year": overview_year,
        "inv": inv_data,
        "modis": modis_data,
        "raw_sheet": {
            "hist_months": hist_months,
            "weekly_slots": raw_w_slots,
            "rows": raw_data_rows,
        },
    }


# ==============================================================================
# HELPER CHART (PDF) & RENTANG USIA MODIS
# ==============================================================================
def _draw_bottom_circle_legend(d: Drawing, width_pt: float, items: list[tuple], y_pos: float = 6.0):
    if not items:
        return
    font_name = "Helvetica-Bold"
    font_size = 6.5
    gap = 14.0
    widths = [12.0 + len(lbl) * 3.8 for _, lbl in items]
    total_w = sum(widths) + gap * max(0, len(items) - 1)
    curr_x = max(16.0, (width_pt - total_w) / 2.0)

    for (col_c, lbl), item_w in zip(items, widths):
        d.add(Line(curr_x, y_pos + 2.2, curr_x + 8.0, y_pos + 2.2, strokeColor=col_c, strokeWidth=1.5))
        d.add(Circle(curr_x + 4.0, y_pos + 2.2, 2.3, fillColor=col_c, strokeColor=col_c))
        d.add(
            String(
                curr_x + 11.0,
                y_pos,
                lbl,
                fontName=font_name,
                fontSize=font_size,
                fillColor=colors.HexColor("#0F172A"),
                textAnchor="start",
            )
        )
        curr_x += item_w + gap


def _build_resume_chart_bottom_legend(resume_trend: dict, width_pt: float, height_pt: float = 142.0) -> Drawing:
    month_labels = resume_trend.get("month_labels") or [
        "Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"
    ]
    series_list = resume_trend.get("chart_series") or [
        {"year": r["year"], "data": r["values"]} for r in resume_trend.get("table_rows", [])
    ]
    palette = [
        colors.HexColor("#786212"),
        colors.HexColor("#0066B3"),
        colors.HexColor("#FF9800"),
        colors.HexColor("#E73F1E"),
    ]

    d = Drawing(width_pt, height_pt)
    d.add(
        String(
            width_pt / 2.0,
            height_pt - 12,
            "TREND BULANAN RESUME PERFORMANCE (%)",
            fontName="Helvetica-Bold",
            fontSize=8.5,
            fillColor=colors.HexColor("#0F172A"),
            textAnchor="middle",
        )
    )

    lp = LinePlot()
    lp.x = 28
    lp.y = 30
    lp.width = width_pt - 42
    lp.height = height_pt - 48

    plot_data = []
    valid_series = []
    for s in series_list:
        pts = [(idx, float(v)) for idx, v in enumerate(s.get("data", [])) if v is not None]
        if pts:
            plot_data.append(pts)
            valid_series.append(s)

    if not plot_data:
        plot_data = [[(0, 0.0)]]

    lp.data = plot_data
    lp.xValueAxis.valueMin = 0
    lp.xValueAxis.valueMax = max(1, len(month_labels) - 1)
    lp.xValueAxis.valueSteps = list(range(len(month_labels)))
    lp.xValueAxis.labelTextFormat = lambda v: month_labels[int(v)] if 0 <= int(v) < len(month_labels) else ""
    lp.xValueAxis.labels.fontName = "Helvetica"
    lp.xValueAxis.labels.fontSize = 6.5
    lp.xValueAxis.strokeColor = colors.HexColor("#64748B")

    lp.yValueAxis.valueMin = 0
    lp.yValueAxis.valueMax = 100
    lp.yValueAxis.valueSteps = list(range(0, 105, 5))
    lp.yValueAxis.labelTextFormat = "%d%%"
    lp.yValueAxis.labels.fontName = "Helvetica"
    lp.yValueAxis.labels.fontSize = 5.2
    lp.yValueAxis.strokeColor = colors.HexColor("#CBD5E1")
    lp.yValueAxis.visibleGrid = 1
    lp.yValueAxis.gridStrokeColor = colors.HexColor("#E2E8F0")
    lp.yValueAxis.gridStrokeWidth = 0.5

    for idx in range(len(plot_data)):
        c = palette[idx % len(palette)]
        lp.lines[idx].strokeColor = c
        lp.lines[idx].strokeWidth = 1.6
        lp.lines[idx].symbol = makeMarker("FilledCircle")
        lp.lines[idx].symbol.size = 3.6
        lp.lines[idx].symbol.fillColor = c
        lp.lines[idx].symbol.strokeColor = c

    d.add(lp)

    leg_items = [(palette[i % len(palette)], str(s["year"])) for i, s in enumerate(valid_series)]
    _draw_bottom_circle_legend(d, width_pt, leg_items, y_pos=5.0)
    return d


def _build_weekly_trend_chart_drawing(
    w_dates: list[str | None],
    weekly_rows: list[dict],
    width_pt: float,
    height_pt: float = 136.0,
) -> Drawing:
    slots = (list(w_dates) + [None, None, None, None])[:4]
    x_labels = [
        f"MINGGU {i+1} ({w})" if w else f"MINGGU {i+1}"
        for i, w in enumerate(slots)
    ]
    palette = [
        colors.HexColor("#0066B3"),
        colors.HexColor("#266210"),
        colors.HexColor("#FF9800"),
        colors.HexColor("#E73F1E"),
        colors.HexColor("#7C3AED"),
        colors.HexColor("#0F172A"),
    ]

    d = Drawing(width_pt, height_pt)
    d.add(
        String(
            width_pt / 2.0,
            height_pt - 11,
            "TREND %OVER PER MINGGU (MINGGU 1 - MINGGU 4)",
            fontName="Helvetica-Bold",
            fontSize=8.5,
            fillColor=colors.HexColor("#0F172A"),
            textAnchor="middle",
        )
    )

    lp = LinePlot()
    lp.x = 32
    lp.y = 30
    lp.width = width_pt - 48
    lp.height = height_pt - 48

    plot_data = []
    valid_series = []
    for wr in weekly_rows:
        pts = [
            (idx, float(wd["pct_over"]))
            for idx, wd in enumerate(wr.get("weeks", []))
            if wd.get("pct_over") is not None
        ]
        if pts:
            plot_data.append(pts)
            valid_series.append(wr)

    if not plot_data:
        plot_data = [[(0, 0.0)]]

    lp.data = plot_data
    lp.xValueAxis.valueMin = 0
    lp.xValueAxis.valueMax = 3
    lp.xValueAxis.valueSteps = [0, 1, 2, 3]
    lp.xValueAxis.labelTextFormat = lambda v: x_labels[int(v)] if 0 <= int(v) < len(x_labels) else ""
    lp.xValueAxis.labels.fontName = "Helvetica"
    lp.xValueAxis.labels.fontSize = 6.5
    lp.xValueAxis.strokeColor = colors.HexColor("#64748B")

    lp.yValueAxis.valueMin = 0
    lp.yValueAxis.valueMax = 100
    lp.yValueAxis.valueSteps = list(range(0, 105, 5))
    lp.yValueAxis.labelTextFormat = "%d%%"
    lp.yValueAxis.labels.fontName = "Helvetica"
    lp.yValueAxis.labels.fontSize = 5.2
    lp.yValueAxis.strokeColor = colors.HexColor("#CBD5E1")
    lp.yValueAxis.visibleGrid = 1
    lp.yValueAxis.gridStrokeColor = colors.HexColor("#E2E8F0")
    lp.yValueAxis.gridStrokeWidth = 0.5

    for idx in range(len(plot_data)):
        c = palette[idx % len(palette)]
        lp.lines[idx].strokeColor = c
        lp.lines[idx].strokeWidth = 1.6
        lp.lines[idx].symbol = makeMarker("FilledCircle")
        lp.lines[idx].symbol.size = 3.6
        lp.lines[idx].symbol.fillColor = c
        lp.lines[idx].symbol.strokeColor = c

    d.add(lp)

    leg_items = [
        (palette[i % len(palette)], str(s.get("usia_label") or s.get("bulan_go")))
        for i, s in enumerate(valid_series)
    ]
    _draw_bottom_circle_legend(d, width_pt, leg_items, y_pos=5.0)
    return d


def _format_resume_eval_headers(data: dict) -> tuple[str, str]:
    eval_mode = data.get("eval_mode", "monthly")
    eval_date_iso = data.get("eval_date_iso") or data.get("periode_spd_iso") or ""
    pnl_iso = data.get("periode_pnl_iso") or ""
    if eval_mode == "weekly":
        spd_hdr = f"SPD {eval_date_iso}"
    else:
        spd_hdr = f"SPD CUT OFF {_fmt_month_short(eval_date_iso)}"
    pnl_hdr = f"PNL {_fmt_month_short(pnl_iso)}"
    return spd_hdr, pnl_hdr


def _format_modis_range_labels(bulan_go_list: list[str]) -> tuple[str, str]:
    n = len(bulan_go_list)
    if n == 0:
        return "0", "-"
    sorted_m = sorted(bulan_go_list)
    first_lbl = _fmt_month_short(sorted_m[0])
    last_lbl = _fmt_month_short(sorted_m[-1])
    rentang_usia = "1" if n == 1 else f"1 S/D {n}"
    rentang_go = first_lbl if n == 1 else f"{first_lbl} - {last_lbl}"
    return rentang_usia, rentang_go


# ==============================================================================
# EXCEL (.XLSX) GENERATOR — 1:1 DENGAN PDF + 1 SHEET DATA MENTAH
# ==============================================================================
def export_nsa_session_xlsx(session_id: int, user: User | None = None, precomputed_data: dict | None = None) -> tuple[str, bytes]:
    data = precomputed_data if precomputed_data is not None else _collect_all_report_data(session_id, user=user)
    session = data["session"]

    usia_by_label = {
        ov["bulan_go_label"]: f"USIA {ov['bulan_ke']} BULAN ({ov['bulan_go_label']})"
        for ov in data["overview_months"]
    }
    for wr in data["weekly_rows"]:
        wr["usia_label"] = usia_by_label.get(wr["bulan_go"], wr["bulan_go"])

    wb = Workbook()
    default_ws = wb.active

    font_title = Font(name="Calibri", size=12, bold=True, color="0F172A")
    font_sub = Font(name="Calibri", size=9.5, italic=True, color="475569")
    font_sec = Font(name="Calibri", size=10, bold=True, color="0F172A")
    font_hdr = Font(name="Calibri", size=9, bold=True, color="FFFFFF")
    font_tot = Font(name="Calibri", size=9, bold=True, color="0F172A")
    font_reg = Font(name="Calibri", size=9, color="1E293B")

    fill_navy = PatternFill(start_color="0F172A", end_color="0F172A", fill_type="solid")
    fill_blue = PatternFill(start_color="0066B3", end_color="0066B3", fill_type="solid")
    fill_slate = PatternFill(start_color="334155", end_color="334155", fill_type="solid")
    fill_tot = PatternFill(start_color="E2E8F0", end_color="E2E8F0", fill_type="solid")

    bucket_fills = {
        k: (
            PatternFill(start_color=bg, end_color=bg, fill_type="solid"),
            Font(name="Calibri", size=9, bold=True, color=fg),
        )
        for k, (bg, fg) in BUCKET_HEX.items()
    }

    thin = Side(style="thin", color="CBD5E1")
    border_all = Border(left=thin, right=thin, top=thin, bottom=thin)
    align_cm = Alignment(horizontal="center", vertical="center", wrap_text=True)

    def _style_range(ws, min_col, min_row, max_col, max_row, fill=None, font=None, align=None):
        for r in range(min_row, max_row + 1):
            for c in range(min_col, max_col + 1):
                cell = ws.cell(row=r, column=c)
                cell.border = border_all
                if fill:
                    cell.fill = fill
                if font:
                    cell.font = font
                if align:
                    cell.alignment = align

    def _auto_width(ws, min_w=8, max_w=32, scale: float = 1.0):
        for col in ws.columns:
            col_letter = get_column_letter(col[0].column)
            longest = 0
            for cell in col:
                if cell.row <= 2:
                    continue
                val = str(cell.value or "")
                longest = max(longest, len(val))
            w = max(min_w, min(max_w, longest + 3)) * scale
            ws.column_dimensions[col_letter].width = round(w, 1)

    # ==========================================================================
    # SHEET 1: RESUME PERFORMANCE NEW STORE
    # - Legend Bottom & Center, Circle Marker
    # - Margin bottom 40px (30pt) untuk Chart, Tabel Trend, & Tabel Resume
    # ==========================================================================
    ws1 = wb.create_sheet("1. Resume")
    ws1.merge_cells(start_row=1, start_column=1, end_row=1, end_column=len(RESUME_T3_COLS))
    ws1["A1"] = "RESUME PERFORMANCE NEW STORE"
    ws1["A1"].font = font_title
    ws1["A1"].alignment = align_cm
    ws1.row_dimensions[1].height = 24

    ws1.merge_cells(start_row=2, start_column=1, end_row=2, end_column=len(RESUME_T3_COLS))
    ws1["A2"] = (
        f"Periode SPD Bulanan : {_fmt_month_short(data['periode_spd_iso'])} | "
        f"Periode PNL : {_fmt_month_short(data['periode_pnl_iso'])} | "
        f"Periode Evaluasi : {data['periode_eval_lbl']}"
    )
    ws1["A2"].font = font_sub
    ws1["A2"].alignment = align_cm

    ws1["A4"] = "1. Line Chart Trend Bulanan Resume Performance (%)"
    ws1["A4"].font = font_sec

    # Margin bottom 40px (30pt) di bawah area chart sebelum section 2
    ws1.row_dimensions[20].height = 30.0
    t1_title_row = 21
    ws1.cell(row=t1_title_row, column=1, value="2. Trend Bulanan Resume Performance (%)").font = font_sec
    t1_hdr_row = t1_title_row + 1
    month_labels = data["resume_trend"]["month_labels"]
    t1_headers = ["Tahun"] + month_labels + ["AVG"]
    for idx, h in enumerate(t1_headers, start=1):
        ws1.cell(row=t1_hdr_row, column=idx, value=h)
    _style_range(ws1, 1, t1_hdr_row, len(t1_headers), t1_hdr_row, fill=fill_navy, font=font_hdr, align=align_cm)
    ws1.row_dimensions[t1_hdr_row].height = 22.0

    cur_r = t1_hdr_row + 1
    t1_data_start = cur_r
    for tr in data["resume_trend"]["table_rows"]:
        ws1.cell(row=cur_r, column=1, value=tr["year"]).alignment = align_cm
        vals_12 = tr["values"]
        for m_i, val in enumerate(vals_12, start=2):
            c = ws1.cell(row=cur_r, column=m_i, value=(val / 100.0 if val is not None else None))
            if val is not None:
                c.number_format = "0%"
            c.alignment = align_cm
        non_null = [v for v in vals_12 if v is not None]
        avg_v = tr.get("avg") if tr.get("avg") is not None else (round(sum(non_null) / len(non_null)) if non_null else None)
        c_avg = ws1.cell(row=cur_r, column=len(t1_headers), value=(avg_v / 100.0 if avg_v is not None else None))
        if avg_v is not None:
            c_avg.number_format = "0%"
        c_avg.alignment = align_cm
        _style_range(ws1, 1, cur_r, len(t1_headers), cur_r, font=font_reg, align=align_cm)
        c_avg.font = font_tot
        c_avg.fill = fill_tot
        ws1.row_dimensions[cur_r].height = 18.0
        cur_r += 1
    t1_data_end = cur_r - 1

    if t1_data_end >= t1_data_start:
        chart = LineChart()
        chart.title = "TREND BULANAN RESUME PERFORMANCE (%)"
        chart.style = 10
        chart.legend.position = "b"
        chart.y_axis.title = "%"
        chart.y_axis.number_format = "0%"
        chart.y_axis.scaling.min = 0
        chart.y_axis.scaling.max = 1.0
        chart.y_axis.majorUnit = 0.05
        chart.width = 24
        chart.height = 7.2
        max_month_col = 1 + len(month_labels)
        data_ref = Reference(ws1, min_col=1, min_row=t1_data_start, max_col=max_month_col, max_row=t1_data_end)
        cats_ref = Reference(ws1, min_col=2, min_row=t1_hdr_row, max_col=max_month_col, max_row=t1_hdr_row)
        chart.add_data(data_ref, from_rows=True, titles_from_data=True)
        chart.set_categories(cats_ref)
        for s in chart.series:
            s.marker.symbol = "circle"
            s.marker.size = 6
        ws1.add_chart(chart, "A5")

    # Margin bottom 40px (30pt) setelah Tabel Trend Bulanan
    ws1.row_dimensions[cur_r].height = 30.0
    cur_r += 1
    ws1.cell(row=cur_r, column=1, value="3. Resume Performance New Store per Bulan Opening & Usia Toko").font = font_sec
    cur_r += 1

    spd_grp_hdr, pnl_grp_hdr = _format_resume_eval_headers(data)
    h1_r = cur_r
    h2_r = cur_r + 1

    fill_hdr_gray = PatternFill(start_color="94A3B8", end_color="94A3B8", fill_type="solid")
    fill_hdr_sub = PatternFill(start_color="CBD5E1", end_color="CBD5E1", fill_type="solid")
    fill_over = PatternFill(start_color="266210", end_color="266210", fill_type="solid")
    fill_under = PatternFill(start_color="8E1523", end_color="8E1523", fill_type="solid")
    font_cat = Font(name="Calibri", size=9, bold=True, color="FFFFFF")
    font_hdr_dark = Font(name="Calibri", size=9, bold=True, color="0F172A")

    ws1.cell(row=h1_r, column=1, value="USIA TOKO")
    ws1.cell(row=h1_r, column=2, value="BULAN OPENING")
    ws1.cell(row=h1_r, column=3, value=spd_grp_hdr)
    ws1.cell(row=h1_r, column=7, value=pnl_grp_hdr)
    ws1.cell(row=h1_r, column=11, value="KUADRAN PERFORMANCE")

    sub_headers = [
        (3, "CAT", fill_hdr_sub, font_hdr_dark),
        (4, "JUMLAH TOKO", fill_hdr_sub, font_hdr_dark),
        (5, "TOTAL", fill_hdr_sub, font_hdr_dark),
        (6, "%", fill_hdr_sub, font_hdr_dark),
        (7, "CAT", fill_hdr_sub, font_hdr_dark),
        (8, "JUMLAH TOKO", fill_hdr_sub, font_hdr_dark),
        (9, "TOTAL", fill_hdr_sub, font_hdr_dark),
        (10, "%", fill_hdr_sub, font_hdr_dark),
        (11, "K I", PatternFill(start_color="276F27", end_color="276F27", fill_type="solid"), font_hdr),
        (12, "K II", PatternFill(start_color="FBC02D", end_color="FBC02D", fill_type="solid"), font_hdr_dark),
        (13, "K III", PatternFill(start_color="95271D", end_color="95271D", fill_type="solid"), font_hdr),
        (14, "K IV", PatternFill(start_color="000000", end_color="000000", fill_type="solid"), font_hdr),
    ]

    _style_range(ws1, 1, h1_r, 14, h2_r, fill=fill_hdr_gray, font=font_hdr_dark, align=align_cm)
    _style_range(ws1, 3, h1_r, 14, h1_r, fill=fill_navy, font=font_hdr, align=align_cm)
    for col_i, lbl_s, fl_s, fn_s in sub_headers:
        cell_s = ws1.cell(row=h2_r, column=col_i, value=lbl_s)
        cell_s.fill = fl_s
        cell_s.font = fn_s
        cell_s.alignment = align_cm

    ws1.merge_cells(start_row=h1_r, start_column=1, end_row=h2_r, end_column=1)
    ws1.merge_cells(start_row=h1_r, start_column=2, end_row=h2_r, end_column=2)
    ws1.merge_cells(start_row=h1_r, start_column=3, end_row=h1_r, end_column=6)
    ws1.merge_cells(start_row=h1_r, start_column=7, end_row=h1_r, end_column=10)
    ws1.merge_cells(start_row=h1_r, start_column=11, end_row=h1_r, end_column=14)
    ws1.row_dimensions[h1_r].height = 20.0
    ws1.row_dimensions[h2_r].height = 22.0

    cur_r = h2_r + 1
    ns_rows_sorted = sorted(
        sorted(data["resume_ns"]["rows"], key=lambda x: (-x.get("usia_bulan", 0), x.get("bulan_opening", ""))),
        key=lambda x: x.get("usia_bulan", 0),
        reverse=True,
    )

    def _write_resume_2row_block(ws, start_r, usia_txt, bulan_txt, item_dict, is_total=False):
        r1 = start_r
        r2 = start_r + 1
        base_font = font_tot if is_total else font_reg

        ws.cell(row=r1, column=1, value=usia_txt)
        ws.cell(row=r1, column=2, value=bulan_txt)

        ws.cell(row=r1, column=3, value="OVER")
        ws.cell(row=r2, column=3, value="UNDER")
        ws.cell(row=r1, column=4, value=item_dict.get("spd_over", 0))
        ws.cell(row=r2, column=4, value=item_dict.get("spd_under", 0))
        ws.cell(row=r1, column=5, value=item_dict.get("spd_total", 0))
        ws.cell(row=r1, column=6, value=(item_dict.get("spd_pct_over", 0) / 100.0))

        ws.cell(row=r1, column=7, value="PROFIT")
        ws.cell(row=r2, column=7, value="LOSS")
        ws.cell(row=r1, column=8, value=item_dict.get("pnl_profit", 0))
        ws.cell(row=r2, column=8, value=item_dict.get("pnl_loss", 0))
        ws.cell(row=r1, column=9, value=item_dict.get("pnl_total", 0))
        ws.cell(row=r1, column=10, value=(item_dict.get("pnl_pct_profit", 0) / 100.0))

        ws.cell(row=r1, column=11, value=item_dict.get("k1", 0))
        ws.cell(row=r1, column=12, value=item_dict.get("k2", 0))
        ws.cell(row=r1, column=13, value=item_dict.get("k3", 0))
        ws.cell(row=r1, column=14, value=item_dict.get("k4", 0))

        _style_range(ws, 1, r1, 14, r2, font=base_font, align=align_cm)

        for cat_c in (3, 7):
            c_top = ws.cell(row=r1, column=cat_c)
            c_top.fill = fill_over
            c_top.font = font_cat
            c_bot = ws.cell(row=r2, column=cat_c)
            c_bot.fill = fill_under
            c_bot.font = font_cat

        for int_c in (4, 5, 8, 9, 11, 12, 13, 14):
            ws.cell(row=r1, column=int_c).number_format = ACCT_INT_FMT
            ws.cell(row=r2, column=int_c).number_format = ACCT_INT_FMT
        for pct_c in (6, 10):
            c_p = ws.cell(row=r1, column=pct_c)
            c_p.number_format = "0%"
            c_p.font = font_tot

        if is_total:
            ws.merge_cells(start_row=r1, start_column=1, end_row=r2, end_column=2)
        else:
            ws.merge_cells(start_row=r1, start_column=1, end_row=r2, end_column=1)
            ws.merge_cells(start_row=r1, start_column=2, end_row=r2, end_column=2)
        for m_col in (5, 6, 9, 10, 11, 12, 13, 14):
            ws.merge_cells(start_row=r1, start_column=m_col, end_row=r2, end_column=m_col)

        ws.row_dimensions[r1].height = 17.0
        ws.row_dimensions[r2].height = 17.0

    for r_ns in ns_rows_sorted:
        _write_resume_2row_block(
            ws1,
            cur_r,
            r_ns.get("usia_label") or "-",
            r_ns.get("bulan_opening") or "-",
            r_ns,
            is_total=False,
        )
        cur_r += 2

    tot_ns = data["resume_ns"].get("total")
    if tot_ns:
        ws1.cell(row=cur_r, column=1, value="TOTAL")
        ws1.cell(row=cur_r, column=3, value=tot_ns.get("spd_total", 0)).number_format = ACCT_INT_FMT
        ws1.cell(row=cur_r, column=7, value=tot_ns.get("pnl_total", 0)).number_format = ACCT_INT_FMT
        ws1.cell(row=cur_r, column=11, value=tot_ns.get("k_total", 0)).number_format = ACCT_INT_FMT
        _style_range(ws1, 1, cur_r, 14, cur_r, fill=fill_tot, font=font_tot, align=align_cm)
        ws1.merge_cells(start_row=cur_r, start_column=1, end_row=cur_r, end_column=2)
        ws1.merge_cells(start_row=cur_r, start_column=3, end_row=cur_r, end_column=6)
        ws1.merge_cells(start_row=cur_r, start_column=7, end_row=cur_r, end_column=10)
        ws1.merge_cells(start_row=cur_r, start_column=11, end_row=cur_r, end_column=14)
        ws1.row_dimensions[cur_r].height = 18.0
        cur_r += 1

        rentang_usia, _ = _format_modis_range_labels(data["bulan_go_list"])
        _write_resume_2row_block(
            ws1,
            cur_r,
            f"TOTAL USIA {rentang_usia} BULAN",
            "",
            tot_ns,
            is_total=True,
        )
        cur_r += 2

    # Margin bottom 40px (30pt) setelah Tabel Resume Performance
    ws1.row_dimensions[cur_r].height = 30.0
    ws1.cell(row=cur_r + 1, column=1, value=data["footer_publish_text"]).font = font_sub
    ws1.oddFooter.left.text = data["footer_publish_text"]
    _auto_width(ws1)

    # ==========================================================================
    # SHEET 2: WEEKLY TREND NEW STORE ACHIEVEMENT (FIXED 4 MINGGU, TANPA TOTAL KANAN)
    # ==========================================================================
    ws2 = wb.create_sheet("2. Weekly Trend")
    w_slots = (list(data["weekly_dates"]) + [None, None, None, None])[:4]
    max_col_w = 1 + 4 * 4  # USIA TOKO + 4 minggu * 4 kolom = 17 kolom

    ws2.merge_cells(start_row=1, start_column=1, end_row=1, end_column=max_col_w)
    ws2["A1"] = "WEEKLY TREND NEW STORE ACHIEVEMENT"
    ws2["A1"].font = font_title
    ws2["A1"].alignment = align_cm
    ws2.row_dimensions[1].height = 24

    wk_theme = HEADER_THEME_CONFIG["weekly_trend"]
    wk_layout = TABLE_LAYOUT_CONFIG["weekly_trend"]
    dc_theme = HEADER_THEME_CONFIG["data_cell"]
    hdr_r1 = 3
    hdr_r2 = 4

    align_cm_wrap = Alignment(horizontal="center", vertical="center", wrap_text=True)
    font_wk_data = Font(name="Calibri", size=wk_layout["data_font"], bold=False, color=dc_theme["fg"])
    font_wk_tot = Font(name="Calibri", size=wk_layout["data_font"], bold=True, color=dc_theme["total_fg"])

    u_spec = wk_theme["USIA TOKO"]
    c_usia = ws2.cell(row=hdr_r1, column=1, value="USIA TOKO")
    ws2.merge_cells(start_row=hdr_r1, start_column=1, end_row=hdr_r2, end_column=1)
    c_usia.fill = PatternFill(start_color=u_spec["bg"], end_color=u_spec["bg"], fill_type="solid")
    c_usia.font = Font(name="Calibri", size=wk_layout["header_font"], bold=True, color=u_spec["fg"])
    c_usia.alignment = align_cm_wrap
    c_usia.border = border_all
    ws2.cell(row=hdr_r2, column=1).border = border_all

    wk_sub_specs = [
        ("OVER", wk_theme["OVER"]),
        ("UNDER", wk_theme["UNDER"]),
        ("TOTAL", wk_theme["TOTAL"]),
        ("%OVER", wk_theme["% OVER"]),
    ]
    wg_spec = wk_theme["WEEK_GROUP"]
    fill_wg = PatternFill(start_color=wg_spec["bg"], end_color=wg_spec["bg"], fill_type="solid")
    font_wg = Font(name="Calibri", size=wk_layout["header_font"], bold=True, color=wg_spec["fg"])

    col_ptr = 2
    for idx_w, w_iso in enumerate(w_slots, start=1):
        grp_lbl = f"W{idx_w} ({w_iso})" if w_iso else f"W{idx_w}"
        ws2.cell(row=hdr_r1, column=col_ptr, value=grp_lbl)
        ws2.merge_cells(start_row=hdr_r1, start_column=col_ptr, end_row=hdr_r1, end_column=col_ptr + 3)
        _style_range(ws2, col_ptr, hdr_r1, col_ptr + 3, hdr_r1, fill=fill_wg, font=font_wg, align=align_cm_wrap)
        for off, (sub_lbl, sub_theme) in enumerate(wk_sub_specs):
            cs = ws2.cell(row=hdr_r2, column=col_ptr + off, value=sub_lbl)
            cs.fill = PatternFill(start_color=sub_theme["bg"], end_color=sub_theme["bg"], fill_type="solid")
            cs.font = Font(name="Calibri", size=wk_layout["header_font"], bold=True, color=sub_theme["fg"])
            cs.alignment = align_cm_wrap
            cs.border = border_all
        col_ptr += 4

    ws2.row_dimensions[hdr_r1].height = wk_layout["header_height"]
    ws2.row_dimensions[hdr_r2].height = wk_layout["header_height"]

    def _write_wk_xlsx_row(row_idx: int, label_txt: str, weeks_arr: list[dict], is_total: bool = False):
        ws2.cell(row=row_idx, column=1, value=label_txt)
        c_p = 2
        for wd in weeks_arr:
            if not wd.get("active") or wd.get("total") is None:
                for off in range(4):
                    ws2.cell(row=row_idx, column=c_p + off, value="-")
            else:
                c_ov = ws2.cell(row=row_idx, column=c_p, value=wd["over"])
                c_ov.number_format = ACCT_INT_FMT
                c_un = ws2.cell(row=row_idx, column=c_p + 1, value=wd["under"])
                c_un.number_format = ACCT_INT_FMT
                c_tot = ws2.cell(row=row_idx, column=c_p + 2, value=wd["total"])
                c_tot.number_format = ACCT_INT_FMT
                pct_val = (wd["pct_over"] / 100.0) if wd.get("pct_over") is not None else None
                c_pct = ws2.cell(row=row_idx, column=c_p + 3, value=pct_val if pct_val is not None else "-")
                if pct_val is not None:
                    c_pct.number_format = "0.0%"
            c_p += 4
        _style_range(
            ws2,
            1,
            row_idx,
            max_col_w,
            row_idx,
            fill=(fill_tot if is_total else None),
            font=(font_wk_tot if is_total else font_wk_data),
            align=align_cm_wrap,
        )
        ws2.row_dimensions[row_idx].height = wk_layout["data_height"]

    cur_r = hdr_r2 + 1
    for wr in reversed(data["weekly_rows"]):
        _write_wk_xlsx_row(cur_r, wr["usia_label"], wr["weeks"], is_total=False)
        cur_r += 1

    if data["weekly_total"]:
        _write_wk_xlsx_row(cur_r, "TOTAL", data["weekly_total"]["weeks"], is_total=True)
        cur_r += 1

    ws2.page_setup.orientation = ws2.ORIENTATION_LANDSCAPE
    ws2.sheet_properties.pageSetUpPr.fitToPage = True
    ws2.page_setup.fitToWidth = 1
    ws2.page_setup.fitToHeight = 1
    ws2.print_options.horizontalCentered = True
    ws2.print_options.verticalCentered = True

    ws2.oddFooter.left.text = data["footer_publish_text"]
    _auto_width(ws2)

    # ==========================================================================
    # SHEET OVERVIEW ROLE & CABANG
    # - Header Height = 35px (26.25pt), Cell Data Height = 30px (22.5pt)
    # - Font Header = 16pt Bold, Font Data = 14pt (Bold untuk TOTAL)
    # - Col Header OVER = #266210, Col Header UNDER = #8E1523
    # - Nilai 0 -> "-", pembagi 0 pada %OVER -> "-"
    # ==========================================================================
    font_ov_hdr = Font(name="Calibri", size=7, bold=True, color="FFFFFF")
    font_ov_data = Font(name="Calibri", size=7, bold=False, color="1E293B")
    font_ov_tot = Font(name="Calibri", size=7, bold=True, color="0F172A")
    fill_ov_over = PatternFill(start_color="266210", end_color="266210", fill_type="solid")
    fill_ov_under = PatternFill(start_color="8E1523", end_color="8E1523", fill_type="solid")
    ov_bucket_fonts = {
        k: Font(name="Calibri", size=7, bold=True, color=fg)
        for k, (_, fg) in BUCKET_HEX.items()
    }
    ov_bucket_hdr_fonts = {
        k: Font(name="Calibri", size=7, bold=True, color=fg)
        for k, (_, fg) in BUCKET_HEX.items()
    }

    def _write_overview_table(
        ws,
        title_row: int,
        title_text: str,
        hier_cols: list[str],
        rows: list[dict],
        tot: dict,
    ) -> int:
        n_h = len(hier_cols)
        pct_col = n_h + 10

        ws.merge_cells(start_row=title_row, start_column=1, end_row=title_row, end_column=pct_col)
        c_t = ws.cell(row=title_row, column=1, value=title_text)
        c_t.font = Font(name="Calibri", size=11, bold=True, color="0F172A")
        c_t.alignment = align_cm
        ws.row_dimensions[title_row].height = 30.0

        start_row = title_row + 1
        for i, hc in enumerate(hier_cols, start=1):
            ws.cell(row=start_row, column=i, value=hc)
            ws.merge_cells(start_row=start_row, start_column=i, end_row=start_row + 1, end_column=i)

        fixed_cols = [("OVER", "over"), ("UNDER", "under"), ("TOTAL", "total")]
        for idx_f, (lbl, _) in enumerate(fixed_cols, start=n_h + 1):
            ws.cell(row=start_row, column=idx_f, value=lbl)
            ws.merge_cells(start_row=start_row, start_column=idx_f, end_row=start_row + 1, end_column=idx_f)

        b_start = n_h + 4
        ws.cell(row=start_row, column=b_start, value="PROPORSIONAL UNDER")
        ws.merge_cells(start_row=start_row, start_column=b_start, end_row=start_row, end_column=b_start + 5)
        for b_i, (b_code, b_rng) in enumerate(BUCKET_LABELS):
            ws.cell(row=start_row + 1, column=b_start + b_i, value=f"{b_code}({b_rng})")

        ws.cell(row=start_row, column=pct_col, value="%OVER")
        ws.merge_cells(start_row=start_row, start_column=pct_col, end_row=start_row + 1, end_column=pct_col)

        ov_theme = HEADER_THEME_CONFIG["overview_performance"]
        ov_h_spec = ov_theme["HIERARCHY"]
        fill_ov_base = PatternFill(start_color=ov_h_spec["bg"], end_color=ov_h_spec["bg"], fill_type="solid")
        font_ov_base = Font(name="Calibri", size=7, bold=True, color=ov_h_spec["fg"])

        _style_range(ws, 1, start_row, pct_col, start_row + 1, fill=fill_ov_base, font=font_ov_base, align=align_cm)

        ov_col_specs = [
            (n_h + 1, ov_theme["OVER"]),
            (n_h + 2, ov_theme["UNDER"]),
            (n_h + 3, ov_theme["TOTAL"]),
            (pct_col, ov_theme["%OVER"]),
        ]
        for col_idx, c_spec in ov_col_specs:
            fl = PatternFill(start_color=c_spec["bg"], end_color=c_spec["bg"], fill_type="solid")
            fn = Font(name="Calibri", size=7, bold=True, color=c_spec["fg"])
            for rr in (start_row, start_row + 1):
                c_cell = ws.cell(row=rr, column=col_idx)
                c_cell.fill = fl
                c_cell.font = fn

        pu_spec = ov_theme["PROPORSIONAL UNDER"]
        fl_pu = PatternFill(start_color=pu_spec["bg"], end_color=pu_spec["bg"], fill_type="solid")
        fn_pu = Font(name="Calibri", size=7, bold=True, color=pu_spec["fg"])
        for c_b in range(b_start, b_start + 6):
            c_pu = ws.cell(row=start_row, column=c_b)
            c_pu.fill = fl_pu
            c_pu.font = fn_pu

        for b_i, (b_code, _) in enumerate(BUCKET_LABELS):
            b_bg, b_fg = ov_theme["buckets"][b_code]
            c_hdr = ws.cell(row=start_row + 1, column=b_start + b_i)
            c_hdr.fill = PatternFill(start_color=b_bg, end_color=b_bg, fill_type="solid")
            c_hdr.font = Font(name="Calibri", size=7, bold=True, color=b_fg)

        ws.row_dimensions[start_row].height = 24.0
        ws.row_dimensions[start_row + 1].height = 24.0

        r_ptr = start_row + 2
        for item in rows:
            for i, hc in enumerate(hier_cols, start=1):
                ws.cell(row=r_ptr, column=i, value=item[hc])
            ws.cell(row=r_ptr, column=n_h + 1, value=item["over"]).number_format = ACCT_INT_FMT
            ws.cell(row=r_ptr, column=n_h + 2, value=item["under"]).number_format = ACCT_INT_FMT
            ws.cell(row=r_ptr, column=n_h + 3, value=item["total"]).number_format = ACCT_INT_FMT
            _style_range(ws, 1, r_ptr, pct_col, r_ptr, font=font_ov_data, align=align_cm)
            for b_i, (b_code, _) in enumerate(BUCKET_LABELS):
                cb = ws.cell(row=r_ptr, column=b_start + b_i, value=item[b_code])
                cb.number_format = '#,##0;[Red](#,##0);"-"'
                cb.font = font_ov_data
                cb.alignment = align_cm
            if item["pct_over"] is None:
                ws.cell(row=r_ptr, column=pct_col, value="-")
            else:
                cp = ws.cell(row=r_ptr, column=pct_col, value=item["pct_over"] / 100.0)
                cp.number_format = "0.00%"
            ws.row_dimensions[r_ptr].height = 20.0
            r_ptr += 1

        ws.cell(row=r_ptr, column=1, value="TOTAL")
        if n_h > 1:
            ws.merge_cells(start_row=r_ptr, start_column=1, end_row=r_ptr, end_column=n_h)
        ws.cell(row=r_ptr, column=n_h + 1, value=tot["over"]).number_format = ACCT_INT_FMT
        ws.cell(row=r_ptr, column=n_h + 2, value=tot["under"]).number_format = ACCT_INT_FMT
        ws.cell(row=r_ptr, column=n_h + 3, value=tot["total"]).number_format = ACCT_INT_FMT
        _style_range(ws, 1, r_ptr, pct_col, r_ptr, fill=fill_tot, font=font_ov_tot, align=align_cm)
        for b_i, (b_code, _) in enumerate(BUCKET_LABELS):
            cb = ws.cell(row=r_ptr, column=b_start + b_i, value=tot[b_code])
            cb.number_format = '#,##0;[Red](#,##0);"-"'
            cb.font = font_ov_tot
            cb.alignment = align_cm
        if tot["pct_over"] is None:
            ws.cell(row=r_ptr, column=pct_col, value="-")
        else:
            cp = ws.cell(row=r_ptr, column=pct_col, value=tot["pct_over"] / 100.0)
            cp.number_format = "0.00%"
        ws.row_dimensions[r_ptr].height = 20.0

        ws.row_dimensions[r_ptr + 1].height = 18.0
        return r_ptr + 1

    for ov_m in data["overview_months"]:
        b_ke = ov_m["bulan_ke"]
        b_lbl = ov_m["bulan_go_label"]
        ov_page_hdr = f"OVERVIEW PERFORMANCE TOKO USIA {b_ke} BULAN (GO {b_lbl})"

        ws_ov = wb.create_sheet(f"GO {b_lbl}")
        ws_ov.merge_cells("A1:N1")
        ws_ov["A1"] = ov_page_hdr
        ws_ov["A1"].font = font_title
        ws_ov["A1"].alignment = align_cm
        ws_ov.row_dimensions[1].height = 28.0

        end_sm = _write_overview_table(
            ws_ov,
            3,
            f"USIA {b_ke} BULAN TOKO REGULER (GO {b_lbl})\nPERFORMANCE TOKO BARU BY SM",
            ["SM"],
            ov_m["sm_rows"],
            ov_m["sm_total"],
        )
        end_rlm = _write_overview_table(
            ws_ov,
            end_sm + 1,
            f"USIA {b_ke} BULAN TOKO REGULER (GO {b_lbl})\nPERFORMANCE TOKO BARU BY RLM",
            ["SM", "RLM"],
            ov_m["rlm_rows"],
            ov_m["rlm_total"],
        )
        end_locam = _write_overview_table(
            ws_ov,
            end_rlm + 1,
            f"USIA {b_ke} BULAN TOKO REGULER (GO {b_lbl})\nPERFORMANCE TOKO BARU BY LOCAM",
            ["SM", "RLM", "LOCAM"],
            ov_m["locam_rows"],
            ov_m["locam_total"],
        )
        _write_overview_table(
            ws_ov,
            end_locam + 1,
            f"USIA {b_ke} BULAN TOKO REGULER (GO {b_lbl})\nPERFORMANCE TOKO BARU BY CABANG",
            ["SM", "RLM", "LOCAM", "CAB"],
            ov_m["cab_rows"],
            ov_m["cab_total"],
        )
        ws_ov.oddFooter.left.text = data["footer_publish_text"]
        _auto_width(ws_ov, min_w=12, max_w=34, scale=1.15)
        ws_ov.page_setup.orientation = ws_ov.ORIENTATION_PORTRAIT
        ws_ov.page_setup.paperSize = ws_ov.PAPERSIZE_A4
        ws_ov.sheet_properties.pageSetUpPr.fitToPage = True
        ws_ov.page_setup.fitToWidth = 1
        ws_ov.page_setup.fitToHeight = 0

    ov_y = data["overview_year"]
    thn_go = ov_y["tahun"]
    ov_yr_hdr = f"OVERVIEW PERFORMANCE TOKO TAHUN {thn_go}"

    ws_yr = wb.create_sheet(f"GO {thn_go}")
    ws_yr.merge_cells("A1:N1")
    ws_yr["A1"] = ov_yr_hdr
    ws_yr["A1"].font = font_title
    ws_yr["A1"].alignment = align_cm
    ws_yr.row_dimensions[1].height = 28.0

    end_yr_sm = _write_overview_table(
        ws_yr,
        3,
        f"TOKO REGULER GO TAHUN {thn_go}\nPERFORMANCE TOKO BARU BY SM",
        ["SM"],
        ov_y["sm_rows"],
        ov_y["sm_total"],
    )
    end_yr_rlm = _write_overview_table(
        ws_yr,
        end_yr_sm + 1,
        f"TOKO REGULER GO TAHUN {thn_go}\nPERFORMANCE TOKO BARU BY RLM",
        ["SM", "RLM"],
        ov_y["rlm_rows"],
        ov_y["rlm_total"],
    )
    end_yr_locam = _write_overview_table(
        ws_yr,
        end_yr_rlm + 1,
        f"TOKO REGULER GO TAHUN {thn_go}\nPERFORMANCE TOKO BARU BY LOCAM",
        ["SM", "RLM", "LOCAM"],
        ov_y["locam_rows"],
        ov_y["locam_total"],
    )
    _write_overview_table(
        ws_yr,
        end_yr_locam + 1,
        f"TOKO REGULER GO TAHUN {thn_go}\nPERFORMANCE TOKO BARU BY CABANG",
        ["SM", "RLM", "LOCAM", "CAB"],
        ov_y["cab_rows"],
        ov_y["cab_total"],
    )
    ws_yr.oddFooter.left.text = data["footer_publish_text"]
    _auto_width(ws_yr, min_w=12, max_w=34, scale=1.15)
    ws_yr.page_setup.orientation = ws_yr.ORIENTATION_PORTRAIT
    ws_yr.page_setup.paperSize = ws_yr.PAPERSIZE_A4
    ws_yr.sheet_properties.pageSetUpPr.fitToPage = True
    ws_yr.page_setup.fitToWidth = 1
    ws_yr.page_setup.fitToHeight = 0

    # ==========================================================================
    # SHEET EVALUASI INVESTASI & P&L
    # ==========================================================================
    def _write_investasi_block_table(ws, start_row: int, title_cat: str, hier_cols: list[str], rows: list[dict], tot: dict) -> int:
        ws.cell(row=start_row, column=1, value=title_cat).font = font_sec
        ws.row_dimensions[start_row].height = 20.0
        h1 = start_row + 1
        h2 = start_row + 2
        n_h = len(hier_cols)

        for i, hc in enumerate(hier_cols, start=1):
            ws.cell(row=h1, column=i, value=hc)
            ws.merge_cells(start_row=h1, start_column=i, end_row=h2, end_column=i)

        acct_fmt = '#,##0;[Red](#,##0);"-"'
        pre_cols = [
            ("TOKO OVER", "cnt_over", "#,##0"),
            ("PNL TOTAL OVER", "pnl_over", acct_fmt),
            ("TOKO OVER-PROFIT", "cnt_over_profit", "#,##0"),
            ("PNL OVER-PROFIT", "pnl_over_profit", acct_fmt),
            ("TOKO OVER-LOSS", "cnt_over_loss", "#,##0"),
            ("PNL OVER-LOSS", "pnl_over_loss", acct_fmt),
            ("TOKO UNDER", "cnt_under", "#,##0"),
            ("PNL TOTAL UNDER", "pnl_under", acct_fmt),
            ("TOKO UNDER-PROFIT", "cnt_under_profit", "#,##0"),
            ("PNL UNDER-PROFIT", "pnl_under_profit", acct_fmt),
            ("TOKO UNDER-LOSS", "cnt_under_loss", "#,##0"),
            ("PNL UNDER-LOSS", "pnl_under_loss", acct_fmt),
            ("TOTAL TOKO", "cnt_total", "#,##0"),
            ("TOTAL PNL", "pnl_total", acct_fmt),
        ]
        for idx_p, (lbl, _, _) in enumerate(pre_cols, start=n_h + 1):
            ws.cell(row=h1, column=idx_p, value=lbl)
            ws.merge_cells(start_row=h1, start_column=idx_p, end_row=h2, end_column=idx_p)

        b_start = n_h + 15
        ws.cell(row=h1, column=b_start, value="PROPORSIONAL UNDER")
        ws.merge_cells(start_row=h1, start_column=b_start, end_row=h1, end_column=b_start + 5)
        for b_i, (b_code, _) in enumerate(BUCKET_LABELS):
            ws.cell(row=h2, column=b_start + b_i, value=b_code)

        post_cols = [
            ("AVG SPD RAB", "avg_spd_rab", "#,##0"),
            ("AVG SPD ACT", "avg_spd_act", "#,##0"),
        ]
        for idx_e, (lbl, _, _) in enumerate(post_cols, start=b_start + 6):
            ws.cell(row=h1, column=idx_e, value=lbl)
            ws.merge_cells(start_row=h1, start_column=idx_e, end_row=h2, end_column=idx_e)

        inv_theme = HEADER_THEME_CONFIG["evaluasi_investasi"]
        inv_layout = TABLE_LAYOUT_CONFIG["evaluasi_investasi"]
        dc_theme = HEADER_THEME_CONFIG["data_cell"]
        h_spec = inv_theme["HIERARCHY"]
        fill_inv_hdr = PatternFill(start_color=h_spec["bg"], end_color=h_spec["bg"], fill_type="solid")
        font_inv_hdr = Font(name="Calibri", size=inv_layout["header_font"], bold=True, color=h_spec["fg"])
        font_inv_data = Font(name="Calibri", size=inv_layout["data_font"], bold=False, color=dc_theme["fg"])
        font_inv_tot = Font(name="Calibri", size=inv_layout["data_font"], bold=True, color=dc_theme["total_fg"])

        max_c = b_start + 7
        _style_range(ws, 1, h1, max_c, h2, fill=fill_inv_hdr, font=font_inv_hdr, align=align_cm)

        # Terapkan warna per-kolom dari HEADER_THEME_CONFIG["evaluasi_investasi"]
        for idx_p, (col_lbl, _, _) in enumerate(pre_cols, start=n_h + 1):
            c_spec = inv_theme.get(col_lbl, h_spec)
            for rr in (h1, h2):
                cell_h = ws.cell(row=rr, column=idx_p)
                cell_h.fill = PatternFill(start_color=c_spec["bg"], end_color=c_spec["bg"], fill_type="solid")
                cell_h.font = Font(name="Calibri", size=inv_layout["header_font"], bold=True, color=c_spec["fg"])

        for b_i, (b_code, _) in enumerate(BUCKET_LABELS):
            b_bg, b_fg = inv_theme["buckets"][b_code]
            ch = ws.cell(row=h2, column=b_start + b_i)
            ch.fill = PatternFill(start_color=b_bg, end_color=b_bg, fill_type="solid")
            ch.font = Font(name="Calibri", size=inv_layout["header_font"], bold=True, color=b_fg)

        for idx_e, (col_lbl, _, _) in enumerate(post_cols, start=b_start + 6):
            c_spec = inv_theme.get(col_lbl, h_spec)
            for rr in (h1, h2):
                cell_h = ws.cell(row=rr, column=idx_e)
                cell_h.fill = PatternFill(start_color=c_spec["bg"], end_color=c_spec["bg"], fill_type="solid")
                cell_h.font = Font(name="Calibri", size=inv_layout["header_font"], bold=True, color=c_spec["fg"])

        ws.row_dimensions[h1].height = inv_layout["header_height"]
        ws.row_dimensions[h2].height = inv_layout["header_height"]
        r_ptr = h2 + 1
        for item in rows:
            for i, hc in enumerate(hier_cols, start=1):
                ws.cell(row=r_ptr, column=i, value=item[hc])
            for idx_p, (_, kf, num_fmt) in enumerate(pre_cols, start=n_h + 1):
                c = ws.cell(row=r_ptr, column=idx_p, value=item[kf])
                c.number_format = num_fmt
            _style_range(ws, 1, r_ptr, max_c, r_ptr, font=font_inv_data, align=align_cm)
            for b_i, (b_code, _) in enumerate(BUCKET_LABELS):
                cb = ws.cell(row=r_ptr, column=b_start + b_i, value=item[b_code])
                cb.number_format = '#,##0;[Red](#,##0);"-"'
                cb.font = font_inv_data
                cb.alignment = align_cm
            for idx_e, (_, kf, num_fmt) in enumerate(post_cols, start=b_start + 6):
                raw_v = item[kf]
                if raw_v is None:
                    ws.cell(row=r_ptr, column=idx_e, value="-")
                else:
                    val = (raw_v / 100.0) if kf == "pct_over" else raw_v
                    c = ws.cell(row=r_ptr, column=idx_e, value=val)
                    c.number_format = num_fmt
            ws.row_dimensions[r_ptr].height = inv_layout["data_height"]
            r_ptr += 1

        ws.cell(row=r_ptr, column=1, value="TOTAL")
        if n_h > 1:
            ws.merge_cells(start_row=r_ptr, start_column=1, end_row=r_ptr, end_column=n_h)
        for idx_p, (_, kf, num_fmt) in enumerate(pre_cols, start=n_h + 1):
            c = ws.cell(row=r_ptr, column=idx_p, value=tot[kf])
            c.number_format = num_fmt
        _style_range(ws, 1, r_ptr, max_c, r_ptr, fill=fill_tot, font=font_inv_tot, align=align_cm)
        for b_i, (b_code, _) in enumerate(BUCKET_LABELS):
            cb = ws.cell(row=r_ptr, column=b_start + b_i, value=tot[b_code])
            cb.number_format = '#,##0;[Red](#,##0);"-"'
            cb.font = font_inv_tot
            cb.alignment = align_cm
        for idx_e, (_, kf, num_fmt) in enumerate(post_cols, start=b_start + 6):
            raw_v = tot[kf]
            if raw_v is None:
                ws.cell(row=r_ptr, column=idx_e, value="-")
            else:
                val = (raw_v / 100.0) if kf == "pct_over" else raw_v
                c = ws.cell(row=r_ptr, column=idx_e, value=val)
                c.number_format = num_fmt
        ws.row_dimensions[r_ptr].height = inv_layout["data_height"]
        return r_ptr + 2

    investasi_sheet_specs = [
        ("Inv SM", "SM", ["SM"], ["A", "B", "C", "D", "E"]),
        ("Inv RLM", "RLM", ["SM", "RLM"], ["A", "B", "C", "D", "E"]),
        ("Inv LOCAM", "LOCAM", ["SM", "RLM", "LOCAM"], ["A", "B", "C", "D", "E"]),
    ]

    for s_name, role_key, hier_cols, cat_codes in investasi_sheet_specs:
        ws_inv = wb.create_sheet(s_name)
        ws_inv["A1"] = "EVALUASI INVESTASI & P&L"
        ws_inv["A1"].font = font_title
        ws_inv["A2"] = (
            f"Periode SPD: {_fmt_month_short(data['periode_spd_iso'])} | "
            f"Periode PNL: {_fmt_month_short(data['periode_pnl_iso'])}"
        )
        ws_inv["A2"].font = font_sub
        cur_r = 4
        for cc in cat_codes:
            blk = data["inv"][role_key][cc]
            cur_r = _write_investasi_block_table(ws_inv, cur_r, blk["title"], hier_cols, blk["rows"], blk["total"])
        ws_inv.oddFooter.left.text = data["footer_publish_text"]
        _auto_width(ws_inv, min_w=8, max_w=22)
        b_start_col = len(hier_cols) + 9
        for b_i in range(6):
            ws_inv.column_dimensions[get_column_letter(b_start_col + b_i)].width = 4.5

    # ==========================================================================
    # SHEET BREAKDOWN BY MODIS
    # ==========================================================================
    rentang_usia, rentang_go = _format_modis_range_labels(data["bulan_go_list"])

    def _write_modis_subtable(ws, title_row: int, sec_title: str, hier_cols: list[str], rows: list[dict], tot: dict) -> int:
        n_h = len(hier_cols)
        max_c = n_h + 15

        ws.merge_cells(start_row=title_row, start_column=1, end_row=title_row, end_column=max_c)
        c_t = ws.cell(row=title_row, column=1, value=sec_title)
        c_t.font = font_sec
        c_t.alignment = align_cm
        ws.row_dimensions[title_row].height = 28.0

        h1 = title_row + 1
        h2 = title_row + 2

        for i, hc in enumerate(hier_cols, start=1):
            ws.cell(row=h1, column=i, value=hc)
            ws.merge_cells(start_row=h1, start_column=i, end_row=h2, end_column=i)

        base_hdrs = [
            ("JUMLAH TOKO SPD OVER", "spd_over"),
            ("JUMLAH TOKO SPD UNDER", "spd_under"),
            ("JUMLAH TOKO", "spd_total"),
        ]
        for idx_b, (lbl, _) in enumerate(base_hdrs, start=n_h + 1):
            ws.cell(row=h1, column=idx_b, value=lbl)
            ws.merge_cells(start_row=h1, start_column=idx_b, end_row=h2, end_column=idx_b)

        modis_groups = [("DRY", "dry"), ("COFFEE", "cof"), ("NON-COFFEE", "non")]
        g_start = n_h + 4
        for g_lbl, _ in modis_groups:
            ws.cell(row=h1, column=g_start, value=g_lbl)
            ws.merge_cells(start_row=h1, start_column=g_start, end_row=h1, end_column=g_start + 3)
            for off, sub_l in enumerate(["OVER", "UNDER", "TOTAL", "%OVER"]):
                ws.cell(row=h2, column=g_start + off, value=sub_l)
            g_start += 4

        _style_range(ws, 1, h1, max_c, h2, fill=fill_blue, font=font_hdr, align=align_cm)
        ws.row_dimensions[h1].height = 30.0
        ws.row_dimensions[h2].height = 30.0

        r_ptr = h2 + 1
        for item in rows:
            for i, hc in enumerate(hier_cols, start=1):
                ws.cell(row=r_ptr, column=i, value=item[hc])
            for idx_b, (_, kf) in enumerate(base_hdrs, start=n_h + 1):
                ws.cell(row=r_ptr, column=idx_b, value=item[kf]).number_format = ACCT_INT_FMT
            gp = n_h + 4
            for _, pfx in modis_groups:
                ws.cell(row=r_ptr, column=gp, value=item[f"{pfx}_over"]).number_format = ACCT_INT_FMT
                ws.cell(row=r_ptr, column=gp + 1, value=item[f"{pfx}_under"]).number_format = ACCT_INT_FMT
                ws.cell(row=r_ptr, column=gp + 2, value=item[f"{pfx}_total"]).number_format = ACCT_INT_FMT
                ws.cell(row=r_ptr, column=gp + 3, value=item[f"{pfx}_pct"] / 100.0).number_format = "0.00%"
                gp += 4
            _style_range(ws, 1, r_ptr, max_c, r_ptr, font=font_reg, align=align_cm)
            ws.row_dimensions[r_ptr].height = 24.0
            r_ptr += 1

        ws.cell(row=r_ptr, column=1, value="TOTAL")
        if n_h > 1:
            ws.merge_cells(start_row=r_ptr, start_column=1, end_row=r_ptr, end_column=n_h)
        for idx_b, (_, kf) in enumerate(base_hdrs, start=n_h + 1):
            ws.cell(row=r_ptr, column=idx_b, value=tot[kf]).number_format = ACCT_INT_FMT
        gp = n_h + 4
        for _, pfx in modis_groups:
            ws.cell(row=r_ptr, column=gp, value=tot[f"{pfx}_over"]).number_format = ACCT_INT_FMT
            ws.cell(row=r_ptr, column=gp + 1, value=tot[f"{pfx}_under"]).number_format = ACCT_INT_FMT
            ws.cell(row=r_ptr, column=gp + 2, value=tot[f"{pfx}_total"]).number_format = ACCT_INT_FMT
            ws.cell(row=r_ptr, column=gp + 3, value=tot[f"{pfx}_pct"] / 100.0).number_format = "0.00%"
            gp += 4
        _style_range(ws, 1, r_ptr, max_c, r_ptr, fill=fill_tot, font=font_tot, align=align_cm)
        ws.row_dimensions[r_ptr].height = 24.0
        ws.row_dimensions[r_ptr + 1].height = 18.0
        return r_ptr + 2

    ws_mod = wb.create_sheet("MODIS")
    ws_mod.merge_cells("A1:R1")
    ws_mod["A1"] = "BREAKDOWN BY MODIS"
    ws_mod["A1"].font = font_title
    ws_mod["A1"].alignment = align_cm
    ws_mod.row_dimensions[1].height = 24.0

    cur_r = 3
    cur_r = _write_modis_subtable(
        ws_mod,
        cur_r,
        f"USIA {rentang_usia} BULAN TOKO REGULER ({rentang_go})\nPERFORMANCE TOKO BARU BY SM",
        ["SM"],
        data["modis"]["sm_rows"],
        data["modis"]["sm_total"],
    )
    cur_r = _write_modis_subtable(
        ws_mod,
        cur_r,
        f"USIA {rentang_usia} BULAN TOKO REGULER ({rentang_go})\nPERFORMANCE TOKO BARU BY RLM",
        ["SM", "RLM"],
        data["modis"]["rlm_rows"],
        data["modis"]["rlm_total"],
    )
    cur_r = _write_modis_subtable(
        ws_mod,
        cur_r,
        f"USIA {rentang_usia} BULAN TOKO REGULER ({rentang_go})\nPERFORMANCE TOKO BARU BY LOCAM",
        ["SM", "RLM", "LOCAM"],
        data["modis"]["locam_rows"],
        data["modis"]["locam_total"],
    )
    _write_modis_subtable(
        ws_mod,
        cur_r,
        f"USIA {rentang_usia} BULAN TOKO REGULER ({rentang_go})\nPERFORMANCE TOKO BARU BY CABANG",
        ["CAB"],
        data["modis"]["cab_rows"],
        data["modis"]["cab_total"],
    )
    ws_mod.oddFooter.left.text = data["footer_publish_text"]
    _auto_width(ws_mod, min_w=7, max_w=26, scale=0.92)

    # ==========================================================================
    # SHEET TAMBAHAN (+1 KHUSUS XLSX): DATA MENTAH TOKO BARU
    # ==========================================================================
    ws_raw = wb.create_sheet("Data Mentah")
    ws_raw["A1"] = "DATA MENTAH TOKO BARU (DETAIL SESI PUBLISH)"
    ws_raw["A1"].font = font_title
    ws_raw["A2"] = f"{data['footer_publish_text']} | Jumlah Toko: {len(data['raw_sheet']['rows'])}"
    ws_raw["A2"].font = font_sub

    master_cols = [
        "REG", "SM", "RLM", "LOCAM", "CAB", "KDTK", "NAMA TOKO",
        "TGL GO", "FORMAT", "TIPE", "DOMAIN", "PROVINSI", "KOTA/KABUPATEN", "SPDRAB",
    ]
    for idx_m, h_lbl in enumerate(master_cols, start=1):
        ws_raw.cell(row=4, column=idx_m, value=h_lbl)
        ws_raw.merge_cells(start_row=4, start_column=idx_m, end_row=5, end_column=idx_m)

    hist_months = data["raw_sheet"]["hist_months"]
    c_ptr = len(master_cols) + 1
    for m_iso in hist_months:
        ws_raw.cell(row=4, column=c_ptr, value=_fmt_month_short(m_iso))
        ws_raw.merge_cells(start_row=4, start_column=c_ptr, end_row=4, end_column=c_ptr + 4)
        for off, sub_h in enumerate(["SPD", "DEV", "%SPD", "RANGE", "CAT"]):
            ws_raw.cell(row=5, column=c_ptr + off, value=sub_h)
        c_ptr += 5

    ws_raw.cell(row=4, column=c_ptr, value=f"PNL ({_fmt_month_short(data['periode_pnl_iso'])})")
    ws_raw.merge_cells(start_row=4, start_column=c_ptr, end_row=5, end_column=c_ptr)
    ws_raw.cell(row=4, column=c_ptr + 1, value="KUADRAN")
    ws_raw.merge_cells(start_row=4, start_column=c_ptr + 1, end_row=5, end_column=c_ptr + 1)
    ws_raw.cell(row=4, column=c_ptr + 2, value="PRIORITY")
    ws_raw.merge_cells(start_row=4, start_column=c_ptr + 2, end_row=5, end_column=c_ptr + 2)

    raw_w_slots = (list(data["raw_sheet"].get("weekly_slots") or data["weekly_dates"]) + [None, None, None, None])[:4]
    w_ptr = c_ptr + 3
    for idx_w, w_iso in enumerate(raw_w_slots, start=1):
        w_lbl = f"W{idx_w} ({w_iso})" if w_iso else f"W{idx_w}"
        ws_raw.cell(row=4, column=w_ptr, value=w_lbl)
        ws_raw.merge_cells(start_row=4, start_column=w_ptr, end_row=4, end_column=w_ptr + 4)
        for off, sub_h in enumerate(["SPD", "DEV", "%SPD", "RANGE", "CAT"]):
            ws_raw.cell(row=5, column=w_ptr + off, value=sub_h)
        w_ptr += 5

    max_c_raw = w_ptr - 1
    _style_range(ws_raw, 1, 4, max_c_raw, 5, fill=fill_slate, font=font_hdr, align=align_cm)

    r_ptr = 6
    for row_d in data["raw_sheet"]["rows"]:
        base_vals = [
            row_d["reg"], row_d["sm"], row_d["rlm"], row_d["locam"], row_d["cab"],
            row_d["kdtk"], row_d["store_name"], row_d["tgl_go"], row_d["format"],
            row_d["tipe"], row_d["domain"], row_d["provinsi"], row_d["kota"], row_d["spdrab"],
        ]
        for idx_v, v in enumerate(base_vals, start=1):
            c = ws_raw.cell(row=r_ptr, column=idx_v, value=v)
            if idx_v == len(master_cols):
                c.number_format = ACCT_INT_FMT
        _style_range(ws_raw, 1, r_ptr, max_c_raw, r_ptr, font=font_reg, align=align_cm)

        cp = len(master_cols) + 1
        for m_iso in hist_months:
            hb = row_d["hist"].get(m_iso, {"spd": None, "dev": None, "pct": None, "range": "-", "cat": "-"})
            c_spd = ws_raw.cell(row=r_ptr, column=cp, value=(hb["spd"] if hb["spd"] is not None else "-"))
            if hb["spd"] is not None:
                c_spd.number_format = ACCT_INT_FMT
            c_dev = ws_raw.cell(row=r_ptr, column=cp + 1, value=(hb["dev"] if hb["dev"] is not None else "-"))
            if hb["dev"] is not None:
                c_dev.number_format = DEV_INT_FMT
            c_pct = ws_raw.cell(row=r_ptr, column=cp + 2, value=(hb["pct"] / 100.0 if hb["pct"] is not None else "-"))
            if hb["pct"] is not None:
                c_pct.number_format = "0.0%"
            c_rng = ws_raw.cell(row=r_ptr, column=cp + 3, value=hb["range"])
            c_rng.alignment = align_cm
            if hb["range"] in bucket_fills:
                b_fill, b_font = bucket_fills[hb["range"]]
                c_rng.fill = b_fill
                c_rng.font = b_font
            c_cat = ws_raw.cell(row=r_ptr, column=cp + 4, value=hb["cat"])
            c_cat.alignment = align_cm
            cp += 5

        c_pnl = ws_raw.cell(row=r_ptr, column=cp, value=(row_d["pnl"] if row_d["pnl"] is not None else "-"))
        if row_d["pnl"] is not None:
            c_pnl.number_format = ACCT_INT_FMT
        c_kuad = ws_raw.cell(row=r_ptr, column=cp + 1, value=row_d["kuadran"])
        c_kuad.alignment = align_cm

        prio_val = row_d.get("priority")
        if not prio_val:
            rab_f = float(row_d.get("spdrab") or 0.0)
            recent_3 = [
                row_d["hist"].get(m, {}).get("spd")
                for m in hist_months[-3:]
                if row_d["hist"].get(m, {}).get("spd") is not None
            ]
            if recent_3 and rab_f > 0:
                spd_cur = float(recent_3[-1])
                avg_l3m = sum(float(x) for x in recent_3) / len(recent_3)
                pct_cur = (spd_cur / rab_f) * 100.0
                if spd_cur >= rab_f and avg_l3m >= rab_f:
                    prio_val = "HEALTHY"
                elif spd_cur < rab_f and pct_cur > 80.0:
                    prio_val = "PRIORITY I"
                elif spd_cur > rab_f and avg_l3m < rab_f:
                    prio_val = "PRIORITY II"
                elif spd_cur < rab_f and pct_cur <= 80.0:
                    prio_val = "PRIORITY III"
                else:
                    prio_val = "PRIORITY I" if spd_cur < rab_f else "HEALTHY"
            else:
                prio_val = "-"
        c_prio = ws_raw.cell(row=r_ptr, column=cp + 2, value=prio_val)
        c_prio.alignment = align_cm

        wp = cp + 3
        for wb_item in (row_d.get("weekly") or []):
            if wb_item["spd"] is None:
                for off in range(5):
                    c_dash = ws_raw.cell(row=r_ptr, column=wp + off, value="-")
                    c_dash.alignment = align_cm
            else:
                cw_spd = ws_raw.cell(row=r_ptr, column=wp, value=wb_item["spd"])
                cw_spd.number_format = ACCT_INT_FMT
                cw_dev = ws_raw.cell(row=r_ptr, column=wp + 1, value=wb_item["dev"])
                cw_dev.number_format = DEV_INT_FMT
                cw_pct = ws_raw.cell(row=r_ptr, column=wp + 2, value=wb_item["pct"])
                cw_pct.number_format = "0.0%"
                cw_rng = ws_raw.cell(row=r_ptr, column=wp + 3, value=wb_item["range"])
                cw_rng.alignment = align_cm
                if wb_item["range"] in bucket_fills:
                    b_fill, b_font = bucket_fills[wb_item["range"]]
                    cw_rng.fill = b_fill
                    cw_rng.font = b_font
                cw_cat = ws_raw.cell(row=r_ptr, column=wp + 4, value=wb_item["cat"])
                cw_cat.alignment = align_cm
            wp += 5
        r_ptr += 1

    _auto_width(ws_raw)
    ws_raw.freeze_panes = "H6"

    wb.remove(default_ws)

    out = io.BytesIO()
    wb.save(out)
    filename = f"Report_New_Store_Achievement_Session_{session.id}_{session.published_at:%Y%m%d}.xlsx"
    return filename, out.getvalue()


# ==============================================================================
# PDF GENERATOR — 1 PAGE PDF = 1 SHEET XLSX (KECUALI DATA MENTAH)
# ==============================================================================
def export_nsa_session_pdf(session_id: int, precomputed_data: dict | None = None) -> tuple[str, bytes]:
    data = precomputed_data if precomputed_data is not None else _collect_all_report_data(session_id, user=None)
    session = data["session"]

    usia_by_label = {
        ov["bulan_go_label"]: f"USIA {ov['bulan_ke']} BULAN ({ov['bulan_go_label']})"
        for ov in data["overview_months"]
    }
    for wr in data["weekly_rows"]:
        wr["usia_label"] = usia_by_label.get(wr["bulan_go"], wr["bulan_go"])

    buf = io.BytesIO()
    margin = 8 * mm
    port_w, port_h = portrait(A4)
    land_w, land_h = landscape(A4)

    doc = BaseDocTemplate(
        buf,
        pagesize=portrait(A4),
        leftMargin=margin,
        rightMargin=margin,
        topMargin=margin,
        bottomMargin=12 * mm,
        title=f"Resume Performance New Store - Sesi #{session.id}",
    )

    def _draw_page_footer(canvas, doc_obj):
        canvas.saveState()
        canvas.setFont("Helvetica", 7)
        canvas.setFillColor(colors.HexColor("#475569"))
        canvas.drawString(margin, 6 * mm, data["footer_publish_text"])
        canvas.drawRightString(doc_obj.pagesize[0] - margin, 6 * mm, f"Hal. {doc_obj.page}")
        canvas.restoreState()

    frame_port = Frame(margin, 11 * mm, port_w - 2 * margin, port_h - margin - 11 * mm, id="frame_port")
    frame_land = Frame(margin, 11 * mm, land_w - 2 * margin, land_h - margin - 11 * mm, id="frame_land")
    doc.addPageTemplates(
        [
            PageTemplate(id="PortraitPage", frames=[frame_port], pagesize=portrait(A4), onPage=_draw_page_footer),
            PageTemplate(id="LandscapePage", frames=[frame_land], pagesize=landscape(A4), onPage=_draw_page_footer),
        ]
    )

    styles = getSampleStyleSheet()
    st_title = ParagraphStyle(
        "PdfTitle",
        parent=styles["Heading1"],
        fontName="Helvetica-Bold",
        fontSize=10.5,
        textColor=colors.HexColor("#0F172A"),
        spaceAfter=1.5,
    )
    st_title_center = ParagraphStyle(
        "PdfTitleCenter",
        parent=st_title,
        alignment=1,
    )
    st_sub = ParagraphStyle(
        "PdfSub",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=7.2,
        textColor=colors.HexColor("#475569"),
        spaceAfter=4,
    )
    st_sub_center = ParagraphStyle(
        "PdfSubCenter",
        parent=st_sub,
        alignment=1,
    )
    st_sec = ParagraphStyle(
        "PdfSec",
        parent=styles["Heading2"],
        fontName="Helvetica-Bold",
        fontSize=8.0,
        textColor=colors.HexColor("#0F172A"),
        spaceBefore=2.0,
        spaceAfter=2.0,
    )
    st_tbl_center_hdr = ParagraphStyle(
        "PdfTblCenterHdr",
        parent=styles["Heading2"],
        fontName="Helvetica-Bold",
        fontSize=7.5,
        leading=9.0,
        alignment=1,
        textColor=colors.HexColor("#0F172A"),
        spaceBefore=1.5,
        spaceAfter=1.5,
    )
    st_ov_sec_28 = ParagraphStyle(
        "PdfOvSec28",
        parent=styles["Heading2"],
        fontName="Helvetica-Bold",
        fontSize=11,
        leading=13.5,
        alignment=1,
        textColor=colors.HexColor("#0F172A"),
        spaceBefore=2,
        spaceAfter=3,
    )

    story = []

    # ==========================================================================
    # PAGE 1 (PORTRAIT): RESUME PERFORMANCE NEW STORE
    # - Legend Bottom & Center, Circle Marker
    # - Margin bottom 40px (30pt) untuk Chart, Tabel Trend, & Tabel Resume
    # ==========================================================================
    story.append(Paragraph("RESUME PERFORMANCE NEW STORE", st_title_center))
    story.append(
        Paragraph(
            f"Periode SPD Bulanan : {_fmt_month_short(data['periode_spd_iso'])} &nbsp;|&nbsp; "
            f"Periode PNL : {_fmt_month_short(data['periode_pnl_iso'])} &nbsp;|&nbsp; "
            f"Periode Evaluasi : {data['periode_eval_lbl']}",
            st_sub_center,
        )
    )

    story.append(_build_resume_chart_bottom_legend(data["resume_trend"], width_pt=port_w - 2 * margin, height_pt=142.0))
    story.append(Spacer(1, 30))  # Margin bottom 40px

    story.append(Paragraph("Trend Bulanan Resume Performance (%)", st_sec))
    t1_rows = [["Tahun"] + data["resume_trend"]["month_labels"] + ["AVG"]]
    for tr in data["resume_trend"]["table_rows"]:
        vals_12 = tr["values"]
        non_null = [v for v in vals_12 if v is not None]
        avg_v = tr.get("avg") if tr.get("avg") is not None else (round(sum(non_null) / len(non_null)) if non_null else None)
        t1_rows.append(
            [str(tr["year"])]
            + [f"{v}%" if v is not None else "-" for v in vals_12]
            + [f"{avg_v}%" if avg_v is not None else "-"]
        )
    t1 = Table(t1_rows, colWidths=[15 * mm] + [13.7 * mm] * 13, repeatRows=1)
    t1.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0F172A")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTNAME", (-1, 1), (-1, -1), "Helvetica-Bold"),
                ("BACKGROUND", (-1, 1), (-1, -1), colors.HexColor("#E2E8F0")),
                ("FONTSIZE", (0, 0), (-1, -1), 6.4),
                ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("GRID", (0, 0), (-1, -1), 0.35, colors.HexColor("#CBD5E1")),
                ("ROWBACKGROUNDS", (0, 1), (-2, -1), [colors.white, colors.HexColor("#F8FAFC")]),
                ("TOPPADDING", (0, 0), (-1, -1), 2.0),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 2.0),
            ]
        )
    )
    story.append(t1)
    story.append(Spacer(1, 30))  # Margin bottom 40px

    story.append(Paragraph("Resume Performance New Store per Bulan Opening & Usia Toko", st_sec))
    spd_grp_hdr, pnl_grp_hdr = _format_resume_eval_headers(data)
    t3_rows = [
        [
            "USIA\nTOKO", "BULAN\nOPENING",
            spd_grp_hdr, "", "", "",
            pnl_grp_hdr, "", "", "",
            "KUADRAN PERFORMANCE", "", "", "",
        ],
        [
            "", "",
            "CAT", "JUMLAH\nTOKO", "TOTAL", "%",
            "CAT", "JUMLAH\nTOKO", "TOTAL", "%",
            "K I", "K II", "K III", "K IV",
        ],
    ]
    t3_styles = [
        ("FONTNAME", (0, 0), (-1, 1), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 6.0),
        ("ALIGN", (0, 0), (-1, -1), "CENTER"),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("GRID", (0, 0), (-1, -1), 0.35, colors.HexColor("#94A3B8")),
        ("TOPPADDING", (0, 0), (-1, -1), 1.8),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 1.8),
        ("SPAN", (0, 0), (0, 1)),
        ("SPAN", (1, 0), (1, 1)),
        ("SPAN", (2, 0), (5, 0)),
        ("SPAN", (6, 0), (9, 0)),
        ("SPAN", (10, 0), (13, 0)),
        ("BACKGROUND", (0, 0), (1, 1), colors.HexColor("#94A3B8")),
        ("TEXTCOLOR", (0, 0), (1, 1), colors.HexColor("#0F172A")),
        ("BACKGROUND", (2, 0), (13, 0), colors.HexColor("#0F172A")),
        ("TEXTCOLOR", (2, 0), (13, 0), colors.white),
        ("BACKGROUND", (2, 1), (9, 1), colors.HexColor("#CBD5E1")),
        ("TEXTCOLOR", (2, 1), (9, 1), colors.HexColor("#0F172A")),
        ("BACKGROUND", (10, 1), (10, 1), colors.HexColor("#276F27")),
        ("TEXTCOLOR", (10, 1), (10, 1), colors.white),
        ("BACKGROUND", (11, 1), (11, 1), colors.HexColor("#FBC02D")),
        ("TEXTCOLOR", (11, 1), (11, 1), colors.HexColor("#0F172A")),
        ("BACKGROUND", (12, 1), (12, 1), colors.HexColor("#95271D")),
        ("TEXTCOLOR", (12, 1), (12, 1), colors.white),
        ("BACKGROUND", (13, 1), (13, 1), colors.HexColor("#000000")),
        ("TEXTCOLOR", (13, 1), (13, 1), colors.white),
    ]

    ns_rows_sorted = sorted(
        sorted(data["resume_ns"]["rows"], key=lambda x: (-x.get("usia_bulan", 0), x.get("bulan_opening", ""))),
        key=lambda x: x.get("usia_bulan", 0),
        reverse=True,
    )

    def _append_pdf_2row_block(usia_txt, bulan_txt, item_dict, is_total=False):
        r1 = len(t3_rows)
        r2 = r1 + 1
        t3_rows.append([
            usia_txt,
            bulan_txt,
            "OVER",
            _fmt_num(item_dict.get("spd_over", 0)),
            _fmt_num(item_dict.get("spd_total", 0)),
            f"{item_dict.get('spd_pct_over', 0)}%",
            "PROFIT",
            _fmt_num(item_dict.get("pnl_profit", 0)),
            _fmt_num(item_dict.get("pnl_total", 0)),
            f"{item_dict.get('pnl_pct_profit', 0)}%",
            _fmt_num(item_dict.get("k1", 0)),
            _fmt_num(item_dict.get("k2", 0)),
            _fmt_num(item_dict.get("k3", 0)),
            _fmt_num(item_dict.get("k4", 0)),
        ])
        t3_rows.append([
            "", "",
            "UNDER",
            _fmt_num(item_dict.get("spd_under", 0)),
            "", "",
            "LOSS",
            _fmt_num(item_dict.get("pnl_loss", 0)),
            "", "",
            "", "", "", "",
        ])

        if is_total:
            t3_styles.append(("SPAN", (0, r1), (1, r2)))
            t3_styles.append(("FONTNAME", (0, r1), (-1, r2), "Helvetica-Bold"))
        else:
            t3_styles.append(("SPAN", (0, r1), (0, r2)))
            t3_styles.append(("SPAN", (1, r1), (1, r2)))
            t3_styles.append(("FONTNAME", (5, r1), (5, r2), "Helvetica-Bold"))
            t3_styles.append(("FONTNAME", (9, r1), (9, r2), "Helvetica-Bold"))

        for m_col in (4, 5, 8, 9, 10, 11, 12, 13):
            t3_styles.append(("SPAN", (m_col, r1), (m_col, r2)))

        for cat_c in (2, 6):
            t3_styles.append(("BACKGROUND", (cat_c, r1), (cat_c, r1), colors.HexColor("#266210")))
            t3_styles.append(("TEXTCOLOR", (cat_c, r1), (cat_c, r1), colors.white))
            t3_styles.append(("FONTNAME", (cat_c, r1), (cat_c, r1), "Helvetica-Bold"))
            t3_styles.append(("BACKGROUND", (cat_c, r2), (cat_c, r2), colors.HexColor("#8E1523")))
            t3_styles.append(("TEXTCOLOR", (cat_c, r2), (cat_c, r2), colors.white))
            t3_styles.append(("FONTNAME", (cat_c, r2), (cat_c, r2), "Helvetica-Bold"))

    for r_ns in ns_rows_sorted:
        _append_pdf_2row_block(
            r_ns.get("usia_label") or "-",
            r_ns.get("bulan_opening") or "-",
            r_ns,
            is_total=False,
        )

    tot_ns = data["resume_ns"].get("total")
    if tot_ns:
        r_tot1 = len(t3_rows)
        t3_rows.append([
            "TOTAL", "",
            _fmt_num(tot_ns.get("spd_total", 0)), "", "", "",
            _fmt_num(tot_ns.get("pnl_total", 0)), "", "", "",
            _fmt_num(tot_ns.get("k_total", 0)), "", "", "",
        ])
        t3_styles.extend([
            ("SPAN", (0, r_tot1), (1, r_tot1)),
            ("SPAN", (2, r_tot1), (5, r_tot1)),
            ("SPAN", (6, r_tot1), (9, r_tot1)),
            ("SPAN", (10, r_tot1), (13, r_tot1)),
            ("BACKGROUND", (0, r_tot1), (-1, r_tot1), colors.HexColor("#E2E8F0")),
            ("FONTNAME", (0, r_tot1), (-1, r_tot1), "Helvetica-Bold"),
        ])

        rentang_usia, _ = _format_modis_range_labels(data["bulan_go_list"])
        _append_pdf_2row_block(
            f"TOTAL USIA {rentang_usia} BULAN",
            "",
            tot_ns,
            is_total=True,
        )

    t3_w = [
        16 * mm, 24 * mm,
        13 * mm, 13 * mm, 12 * mm, 11 * mm,
        13 * mm, 13 * mm, 12 * mm, 11 * mm,
        11 * mm, 11 * mm, 11 * mm, 11 * mm,
    ]
    t3 = Table(t3_rows, colWidths=t3_w, repeatRows=2)
    t3.setStyle(TableStyle(t3_styles))
    story.append(t3)
    story.append(Spacer(1, 30))  # Margin bottom 40px

    # ==========================================================================
    # PAGE 2 (LANDSCAPE): WEEKLY TREND NEW STORE ACHIEVEMENT (FIXED 4 MINGGU)
    # ==========================================================================
    story.append(NextPageTemplate("LandscapePage"))
    story.append(PageBreak())
    story.append(Paragraph("WEEKLY TREND NEW STORE ACHIEVEMENT", st_title_center))

    wk_theme = HEADER_THEME_CONFIG["weekly_trend"]
    wk_layout = TABLE_LAYOUT_CONFIG["weekly_trend"]
    dc_theme = HEADER_THEME_CONFIG["data_cell"]
    w_slots = (list(data["weekly_dates"]) + [None, None, None, None])[:4]
    avail_land_w = land_w - 2 * margin
    avail_land_h = land_h - margin - 14 * mm

    n_w_cols = 17
    nat_usia_w = 95.0
    nat_metric_w = 54.0
    nat_total_w = nat_usia_w + nat_metric_w * (n_w_cols - 1)
    wk_scale = min(1.0, avail_land_w / nat_total_w)

    st_wk_usia_hdr = ParagraphStyle(
        "WkUsiaHdr",
        fontName="Helvetica-Bold",
        fontSize=wk_layout["header_font"] * wk_scale,
        leading=(wk_layout["header_font"] + 2) * wk_scale,
        alignment=1,
        textColor=colors.HexColor(f"#{wk_theme['USIA TOKO']['fg']}"),
    )
    st_wk_usia_cell = ParagraphStyle(
        "WkUsiaCell",
        fontName="Helvetica",
        fontSize=wk_layout["data_font"] * wk_scale,
        leading=(wk_layout["data_font"] + 2) * wk_scale,
        alignment=1,
        textColor=colors.HexColor(f"#{dc_theme['fg']}"),
    )

    w_hdr_top = [Paragraph("USIA<br/>TOKO", st_wk_usia_hdr)]
    w_hdr_sub = [""]
    w_spans = [("SPAN", (0, 0), (0, 1))]
    w_color_styles = [
        ("BACKGROUND", (0, 0), (0, 1), colors.HexColor(f"#{wk_theme['USIA TOKO']['bg']}")),
        ("TEXTCOLOR", (0, 0), (0, 1), colors.HexColor(f"#{wk_theme['USIA TOKO']['fg']}")),
    ]
    c_i = 1
    for idx_w, w_iso in enumerate(w_slots, start=1):
        grp_lbl = f"MINGGU {idx_w} ({w_iso})" if w_iso else f"MINGGU {idx_w}"
        w_hdr_top.extend([grp_lbl, "", "", ""])
        w_hdr_sub.extend(["OVER", "UNDER", "TOTAL", "% OVER"])
        w_spans.append(("SPAN", (c_i, 0), (c_i + 3, 0)))
        for off, sub_k in enumerate(("OVER", "UNDER", "TOTAL", "% OVER")):
            w_color_styles.extend([
                ("BACKGROUND", (c_i + off, 1), (c_i + off, 1), colors.HexColor(f"#{wk_theme[sub_k]['bg']}")),
                ("TEXTCOLOR", (c_i + off, 1), (c_i + off, 1), colors.HexColor(f"#{wk_theme[sub_k]['fg']}")),
            ])
        c_i += 4

    w_tbl_rows = [w_hdr_top, w_hdr_sub]
    for wr in data["weekly_rows"]:
        r_cells = [Paragraph(str(wr["usia_label"]), st_wk_usia_cell)]
        for wd in wr["weeks"]:
            if not wd.get("active"):
                r_cells.extend(["-", "-", "-", "-"])
            else:
                r_cells.extend([
                    _fmt_num(wd["over"]),
                    _fmt_num(wd["under"]),
                    _fmt_num(wd["total"]),
                    _fmt_pct(wd["pct_over"]),
                ])
        w_tbl_rows.append(r_cells)

    if data["weekly_total"]:
        wtot = data["weekly_total"]
        r_cells = ["TOTAL"]
        for wd in wtot["weeks"]:
            if not wd.get("active"):
                r_cells.extend(["-", "-", "-", "-"])
            else:
                r_cells.extend([
                    _fmt_num(wd["over"]),
                    _fmt_num(wd["under"]),
                    _fmt_num(wd["total"]),
                    _fmt_pct(wd["pct_over"]),
                ])
        w_tbl_rows.append(r_cells)

    w_col_widths = [nat_usia_w * wk_scale] + [nat_metric_w * wk_scale] * (n_w_cols - 1)
    w_row_heights = (
        [wk_layout["header_height"] * wk_scale] * 2
        + [wk_layout["data_height"] * wk_scale] * (len(w_tbl_rows) - 2)
    )
    top_center_pad = max(6.0, (avail_land_h - 24.0 - sum(w_row_heights)) / 2.0)

    story.append(Spacer(1, top_center_pad))
    wt = Table(w_tbl_rows, colWidths=w_col_widths, rowHeights=w_row_heights, repeatRows=2, hAlign="CENTER")
    wt.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor(f"#{wk_theme['WEEK_GROUP']['bg']}")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.HexColor(f"#{wk_theme['WEEK_GROUP']['fg']}")),
                ("FONTNAME", (0, 0), (-1, 1), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, 1), wk_layout["header_font"] * wk_scale),
                ("FONTSIZE", (0, 2), (-1, -1), wk_layout["data_font"] * wk_scale),
                ("TEXTCOLOR", (0, 2), (-1, -1), colors.HexColor(f"#{dc_theme['fg']}")),
                ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("BACKGROUND", (0, -1), (-1, -1), colors.HexColor(f"#{dc_theme['total_bg']}")),
                ("FONTNAME", (0, -1), (-1, -1), "Helvetica-Bold"),
                ("GRID", (0, 0), (-1, -1), 0.35, colors.HexColor("#CBD5E1")),
                ("LEFTPADDING", (0, 0), (-1, -1), 1.5),
                ("RIGHTPADDING", (0, 0), (-1, -1), 1.5),
                ("TOPPADDING", (0, 0), (-1, -1), 1.0),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 1.0),
                *w_spans,
                *w_color_styles,
            ]
        )
    )
    story.append(wt)

    # ==========================================================================
    # OVERVIEW BULAN GO PER ROLE & CABANG (PORTRAIT — LEBAR PENUH 549.9pt)
    # ==========================================================================
    story.append(NextPageTemplate("PortraitPage"))

    def _pdf_overview_table(hier_cols: list[str], rows: list[dict], tot: dict, col_scale: float = 1.0) -> Table:
        n_h = len(hier_cols)
        hdr1 = hier_cols + ["OVER", "UNDER", "TOTAL", "PROPORSIONAL UNDER", "", "", "", "", "", "%OVER"]
        hdr2 = [""] * (n_h + 3) + [f"{b}({r})" for b, r in BUCKET_LABELS] + [""]
        spans = [("SPAN", (i, 0), (i, 1)) for i in range(n_h + 3)]
        spans.append(("SPAN", (n_h + 3, 0), (n_h + 8, 0)))
        spans.append(("SPAN", (n_h + 9, 0), (n_h + 9, 1)))

        t_rows = [hdr1, hdr2]
        for it in rows:
            t_rows.append(
                [it[c] for c in hier_cols]
                + [
                    _fmt_num(it["over"]),
                    _fmt_num(it["under"]),
                    _fmt_num(it["total"]),
                    _fmt_num(it["A"]),
                    _fmt_num(it["B"]),
                    _fmt_num(it["C"]),
                    _fmt_num(it["D"]),
                    _fmt_num(it["E"]),
                    _fmt_num(it["F"]),
                    _fmt_pct(it["pct_over"]),
                ]
            )
        t_rows.append(
            (["TOTAL"] + [""] * (n_h - 1))
            + [
                _fmt_num(tot["over"]),
                _fmt_num(tot["under"]),
                _fmt_num(tot["total"]),
                _fmt_num(tot["A"]),
                _fmt_num(tot["B"]),
                _fmt_num(tot["C"]),
                _fmt_num(tot["D"]),
                _fmt_num(tot["E"]),
                _fmt_num(tot["F"]),
                _fmt_pct(tot["pct_over"]),
            ]
        )
        if n_h > 1:
            spans.append(("SPAN", (0, len(t_rows) - 1), (n_h - 1, len(t_rows) - 1)))

        ov_theme = HEADER_THEME_CONFIG["overview_performance"]
        b_styles = [
            ("BACKGROUND", (n_h, 0), (n_h, 1), colors.HexColor(f"#{ov_theme['OVER']['bg']}")),
            ("TEXTCOLOR", (n_h, 0), (n_h, 1), colors.HexColor(f"#{ov_theme['OVER']['fg']}")),
            ("BACKGROUND", (n_h + 1, 0), (n_h + 1, 1), colors.HexColor(f"#{ov_theme['UNDER']['bg']}")),
            ("TEXTCOLOR", (n_h + 1, 0), (n_h + 1, 1), colors.HexColor(f"#{ov_theme['UNDER']['fg']}")),
            ("BACKGROUND", (n_h + 2, 0), (n_h + 2, 1), colors.HexColor(f"#{ov_theme['TOTAL']['bg']}")),
            ("TEXTCOLOR", (n_h + 2, 0), (n_h + 2, 1), colors.HexColor(f"#{ov_theme['TOTAL']['fg']}")),
            ("BACKGROUND", (n_h + 3, 0), (n_h + 8, 0), colors.HexColor(f"#{ov_theme['PROPORSIONAL UNDER']['bg']}")),
            ("TEXTCOLOR", (n_h + 3, 0), (n_h + 8, 0), colors.HexColor(f"#{ov_theme['PROPORSIONAL UNDER']['fg']}")),
            ("BACKGROUND", (n_h + 9, 0), (n_h + 9, 1), colors.HexColor(f"#{ov_theme['%OVER']['bg']}")),
            ("TEXTCOLOR", (n_h + 9, 0), (n_h + 9, 1), colors.HexColor(f"#{ov_theme['%OVER']['fg']}")),
        ]
        for b_i, (b_code, _) in enumerate(BUCKET_LABELS):
            bg, fg = ov_theme["buckets"][b_code]
            col_b = n_h + 3 + b_i
            b_styles.append(("BACKGROUND", (col_b, 1), (col_b, 1), colors.HexColor(f"#{bg}")))
            b_styles.append(("TEXTCOLOR", (col_b, 1), (col_b, 1), colors.HexColor(f"#{fg}")))

        avail_w = port_w - 2 * margin
        h_w = [14 * mm * col_scale] * n_h
        rem_w = avail_w - sum(h_w)
        other_w = [rem_w / 10.0] * 10
        tbl = Table(t_rows, colWidths=h_w + other_w, repeatRows=2)
        tbl.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 1), colors.HexColor(f"#{ov_theme['HIERARCHY']['bg']}")),
                    ("TEXTCOLOR", (0, 0), (-1, 1), colors.HexColor(f"#{ov_theme['HIERARCHY']['fg']}")),
                    ("FONTNAME", (0, 0), (-1, 1), "Helvetica-Bold"),
                    ("FONTSIZE", (0, 0), (-1, -1), 7),
                    ("LEADING", (0, 0), (-1, -1), 8.2),
                    ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                    ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                    ("BACKGROUND", (0, -1), (-1, -1), colors.HexColor("#E2E8F0")),
                    ("FONTNAME", (0, -1), (-1, -1), "Helvetica-Bold"),
                    ("GRID", (0, 0), (-1, -1), 0.25, colors.HexColor("#CBD5E1")),
                    ("LEFTPADDING", (0, 0), (-1, -1), 1.0),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 1.0),
                    ("TOPPADDING", (0, 0), (-1, 1), 2.2),
                    ("BOTTOMPADDING", (0, 0), (-1, 1), 2.2),
                    ("TOPPADDING", (0, 2), (-1, -1), 1.4),
                    ("BOTTOMPADDING", (0, 2), (-1, -1), 1.4),
                    *spans,
                    *b_styles,
                ]
            )
        )
        return tbl

    for ov_m in data["overview_months"]:
        b_ke = ov_m["bulan_ke"]
        b_lbl = ov_m["bulan_go_label"]
        ov_page_hdr = f"OVERVIEW PERFORMANCE TOKO USIA {b_ke} BULAN (GO {b_lbl})"

        story.append(PageBreak())
        story.append(Paragraph(ov_page_hdr, st_title_center))
        story.append(
            Paragraph(
                f"USIA {b_ke} BULAN TOKO REGULER (GO {b_lbl})<br/>PERFORMANCE TOKO BARU BY SM",
                st_ov_sec_28,
            )
        )
        story.append(_pdf_overview_table(["SM"], ov_m["sm_rows"], ov_m["sm_total"]))
        story.append(Spacer(1, 18))

        story.append(
            Paragraph(
                f"USIA {b_ke} BULAN TOKO REGULER (GO {b_lbl})<br/>PERFORMANCE TOKO BARU BY RLM",
                st_ov_sec_28,
            )
        )
        story.append(_pdf_overview_table(["SM", "RLM"], ov_m["rlm_rows"], ov_m["rlm_total"]))
        story.append(Spacer(1, 18))

        story.append(
            Paragraph(
                f"USIA {b_ke} BULAN TOKO REGULER (GO {b_lbl})<br/>PERFORMANCE TOKO BARU BY LOCAM",
                st_ov_sec_28,
            )
        )
        story.append(_pdf_overview_table(["SM", "RLM", "LOCAM"], ov_m["locam_rows"], ov_m["locam_total"]))

        story.append(PageBreak())
        story.append(Paragraph(ov_page_hdr, st_title_center))
        story.append(
            Paragraph(
                f"USIA {b_ke} BULAN TOKO REGULER (GO {b_lbl})<br/>PERFORMANCE TOKO BARU BY CABANG",
                st_ov_sec_28,
            )
        )
        story.append(
            _pdf_overview_table(["SM", "RLM", "LOCAM", "CAB"], ov_m["cab_rows"], ov_m["cab_total"], col_scale=0.90)
        )

    ov_y = data["overview_year"]
    thn_go = ov_y["tahun"]
    ov_yr_hdr = f"OVERVIEW PERFORMANCE TOKO TAHUN {thn_go}"

    story.append(PageBreak())
    story.append(Paragraph(ov_yr_hdr, st_title_center))
    story.append(
        Paragraph(
            f"TOKO REGULER GO TAHUN {thn_go}<br/>PERFORMANCE TOKO BARU BY SM",
            st_ov_sec_28,
        )
    )
    story.append(_pdf_overview_table(["SM"], ov_y["sm_rows"], ov_y["sm_total"]))
    story.append(Spacer(1, 18))

    story.append(
        Paragraph(
            f"TOKO REGULER GO TAHUN {thn_go}<br/>PERFORMANCE TOKO BARU BY RLM",
            st_ov_sec_28,
        )
    )
    story.append(_pdf_overview_table(["SM", "RLM"], ov_y["rlm_rows"], ov_y["rlm_total"]))
    story.append(Spacer(1, 18))

    story.append(
        Paragraph(
            f"TOKO REGULER GO TAHUN {thn_go}<br/>PERFORMANCE TOKO BARU BY LOCAM",
            st_ov_sec_28,
        )
    )
    story.append(_pdf_overview_table(["SM", "RLM", "LOCAM"], ov_y["locam_rows"], ov_y["locam_total"]))

    story.append(PageBreak())
    story.append(Paragraph(ov_yr_hdr, st_title_center))
    story.append(
        Paragraph(
            f"TOKO REGULER GO TAHUN {thn_go}<br/>PERFORMANCE TOKO BARU BY CABANG",
            st_ov_sec_28,
        )
    )
    story.append(
        _pdf_overview_table(["SM", "RLM", "LOCAM", "CAB"], ov_y["cab_rows"], ov_y["cab_total"], col_scale=0.90)
    )

    # ==========================================================================
    # EVALUASI INVESTASI & P&L
    # ==========================================================================
    story.append(NextPageTemplate("LandscapePage"))

    def _pdf_investasi_block(hier_cols: list[str], rows: list[dict], tot: dict) -> Table:
        n_h = len(hier_cols)
        hdr1 = hier_cols + [
            "JUMLAH TOKO\nSPD OVER",
            "PNL TOKO\nSPD OVER-PROFIT",
            "PNL TOKO\nSPD OVER-LOSS",
            "JUMLAH TOKO\nSPD UNDER",
            "PNL TOKO\nSPD UNDER-PROFIT",
            "PNL TOKO\nSPD UNDER-LOSS",
            "JUMLAH\nTOKO",
            "TOTAL\nPNL",
            "PROPORSIONAL UNDER",
            "",
            "",
            "",
            "",
            "",
            "AVG SPD\nRAB",
            "AVG SPD\nACT",
        ]
        hdr2 = [""] * (n_h + 8) + [b for b, _ in BUCKET_LABELS] + ["", ""]
        spans = [("SPAN", (i, 0), (i, 1)) for i in range(n_h + 8)]
        spans.append(("SPAN", (n_h + 8, 0), (n_h + 13, 0)))
        for k_idx in range(n_h + 20, n_h + 22):
            spans.append(("SPAN", (k_idx, 0), (k_idx, 1)))

        t_rows = [hdr1, hdr2]
        neg_styles = []

        def _append_inv_row(row_idx: int, label_cells: list[str], rec: dict):
            pnl_ov = rec["pnl_over"]
            pnl_ov_p = rec["pnl_over_profit"]
            pnl_ov_l = rec["pnl_over_loss"]
            pnl_un = rec["pnl_under"]
            pnl_un_p = rec["pnl_under_profit"]
            pnl_un_l = rec["pnl_under_loss"]
            pnl_tt = rec["pnl_total"]
            t_rows.append(
                label_cells
                + [
                    _fmt_num(rec["cnt_over"]),
                    _fmt_acct_comma(pnl_ov),
                    _fmt_num(rec["cnt_over_profit"]),
                    _fmt_acct_comma(pnl_ov_p),
                    _fmt_num(rec["cnt_over_loss"]),
                    _fmt_acct_comma(pnl_ov_l),
                    _fmt_num(rec["cnt_under"]),
                    _fmt_acct_comma(pnl_un),
                    _fmt_num(rec["cnt_under_profit"]),
                    _fmt_acct_comma(pnl_un_p),
                    _fmt_num(rec["cnt_under_loss"]),
                    _fmt_acct_comma(pnl_un_l),
                    _fmt_num(rec["cnt_total"]),
                    _fmt_acct_comma(pnl_tt),
                    _fmt_num(rec["A"]),
                    _fmt_num(rec["B"]),
                    _fmt_num(rec["C"]),
                    _fmt_num(rec["D"]),
                    _fmt_num(rec["E"]),
                    _fmt_num(rec["F"]),
                    _fmt_num(rec["avg_spd_rab"]),
                    _fmt_num(rec["avg_spd_act"]),
                ]
            )
            for col_off, v_chk in ((1, pnl_ov), (3, pnl_ov_p), (5, pnl_ov_l), (7, pnl_un), (9, pnl_un_p), (11, pnl_un_l), (13, pnl_tt)):
                if v_chk < 0:
                    neg_styles.append(("TEXTCOLOR", (n_h + col_off, row_idx), (n_h + col_off, row_idx), colors.HexColor("#DC2626")))

        for idx_r, it in enumerate(rows, start=2):
            _append_inv_row(idx_r, [it[c] for c in hier_cols], it)
        _append_inv_row(len(t_rows), ["TOTAL"] + [""] * (n_h - 1), tot)

        if n_h > 1:
            spans.append(("SPAN", (0, len(t_rows) - 1), (n_h - 1, len(t_rows) - 1)))

        inv_theme = HEADER_THEME_CONFIG["evaluasi_investasi"]
        inv_layout = TABLE_LAYOUT_CONFIG["evaluasi_investasi"]
        dc_theme = HEADER_THEME_CONFIG["data_cell"]
        b_styles = list(neg_styles)

        # Terapkan warna per-kolom dari HEADER_THEME_CONFIG["evaluasi_investasi"]
        inv_col_keys = [
            "TOKO OVER", "PNL TOTAL OVER", "TOKO OVER-PROFIT", "PNL OVER-PROFIT", "TOKO OVER-LOSS", "PNL OVER-LOSS",
            "TOKO UNDER", "PNL TOTAL UNDER", "TOKO UNDER-PROFIT", "PNL UNDER-PROFIT", "TOKO UNDER-LOSS", "PNL UNDER-LOSS",
            "TOTAL TOKO", "TOTAL PNL",
            None, None, None, None, None, None,
            "AVG SPD RAB", "AVG SPD ACT",
        ]
        for off_c, ck in enumerate(inv_col_keys):
            if ck and ck in inv_theme:
                col_idx = n_h + off_c
                b_styles.append(("BACKGROUND", (col_idx, 0), (col_idx, 1), colors.HexColor(f"#{inv_theme[ck]['bg']}")))
                b_styles.append(("TEXTCOLOR", (col_idx, 0), (col_idx, 1), colors.HexColor(f"#{inv_theme[ck]['fg']}")))

        for b_i, (b_code, _) in enumerate(BUCKET_LABELS):
            bg, fg = inv_theme["buckets"][b_code]
            col_b = n_h + 14 + b_i
            b_styles.append(("BACKGROUND", (col_b, 1), (col_b, 1), colors.HexColor(f"#{bg}")))
            b_styles.append(("TEXTCOLOR", (col_b, 1), (col_b, 1), colors.HexColor(f"#{fg}")))

        h_w = [14 * mm] * n_h
        single_b_w = 6.0 * mm
        bucket_w = [single_b_w] * 6
        cnt_w = single_b_w * 2.0  # 7 kolom jumlah toko = 2x lebar 1 kolom A-F
        rem_w = avail_land_w - sum(h_w) - sum(bucket_w) - (7 * cnt_w)
        num_w = max(8.5 * mm, rem_w / 9.0)
        other_w = [
            cnt_w, num_w, cnt_w, num_w, cnt_w, num_w,
            cnt_w, num_w, cnt_w, num_w, cnt_w, num_w,
            cnt_w, num_w,
        ] + bucket_w + [num_w, num_w]
        inv_row_heights = [inv_layout["header_height"]] * 2 + [inv_layout["data_height"]] * (len(t_rows) - 2)
        tbl = Table(t_rows, colWidths=h_w + other_w, rowHeights=inv_row_heights, repeatRows=2, hAlign="CENTER")
        tbl.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 1), colors.HexColor(f"#{inv_theme['HIERARCHY']['bg']}")),
                    ("TEXTCOLOR", (0, 0), (-1, 1), colors.HexColor(f"#{inv_theme['HIERARCHY']['fg']}")),
                    ("FONTNAME", (0, 0), (-1, 1), "Helvetica-Bold"),
                    ("FONTSIZE", (0, 0), (-1, 1), inv_layout["header_font"]),
                    ("FONTSIZE", (0, 2), (-1, -1), inv_layout["data_font"]),
                    ("TEXTCOLOR", (0, 2), (-1, -1), colors.HexColor(f"#{dc_theme['fg']}")),
                    ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                    ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                    ("BACKGROUND", (0, -1), (-1, -1), colors.HexColor(f"#{dc_theme['total_bg']}")),
                    ("FONTNAME", (0, -1), (-1, -1), "Helvetica-Bold"),
                    ("GRID", (0, 0), (-1, -1), 0.25, colors.HexColor("#CBD5E1")),
                    ("LEFTPADDING", (0, 0), (-1, -1), 1.0),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 1.0),
                    ("TOPPADDING", (0, 0), (-1, -1), 1.0),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 1.0),
                    *spans,
                    *b_styles,
                ]
            )
        )
        return tbl

    investasi_page_specs = [
        ("SM", ["SM"], ["A"]),
        ("SM", ["SM"], ["E", "D"]),
        ("SM", ["SM"], ["C", "B"]),
        ("RLM", ["SM", "RLM"], ["A"]),
        ("RLM", ["SM", "RLM"], ["E"]),
        ("RLM", ["SM", "RLM"], ["D"]),
        ("RLM", ["SM", "RLM"], ["C"]),
        ("RLM", ["SM", "RLM"], ["B"]),
        ("LOCAM", ["SM", "RLM", "LOCAM"], ["A"]),
        ("LOCAM", ["SM", "RLM", "LOCAM"], ["E"]),
        ("LOCAM", ["SM", "RLM", "LOCAM"], ["D"]),
        ("LOCAM", ["SM", "RLM", "LOCAM"], ["C"]),
        ("LOCAM", ["SM", "RLM", "LOCAM"], ["B"]),
    ]

    for role_key, hier_cols, cat_codes in investasi_page_specs:
        story.append(PageBreak())
        story.append(Paragraph("EVALUASI INVESTASI & P&L", st_title))
        story.append(
            Paragraph(
                f"Periode SPD: {_fmt_month_short(data['periode_spd_iso'])} | "
                f"Periode PNL: {_fmt_month_short(data['periode_pnl_iso'])}",
                st_sub,
            )
        )
        for cc in cat_codes:
            blk = data["inv"][role_key][cc]
            story.append(Paragraph(blk["title"], st_sec))
            story.append(_pdf_investasi_block(hier_cols, blk["rows"], blk["total"]))
            story.append(Spacer(1, 2 * mm))

    # ==========================================================================
    # BREAKDOWN BY MODIS (PORTRAIT)
    # - Header Page dipertahankan: BREAKDOWN BY MODIS
    # - Header Height = 30pt, Cell Data Height = 24pt
    # - Halaman 1: SM, RLM, LOCAM | Halaman 2: CABANG
    # ==========================================================================
    story.append(NextPageTemplate("PortraitPage"))
    story.append(PageBreak())
    story.append(Paragraph("BREAKDOWN BY MODIS", st_title_center))

    rentang_usia, rentang_go = _format_modis_range_labels(data["bulan_go_list"])

    def _pdf_modis_subtable(hier_cols: list[str], rows: list[dict], tot: dict) -> Table:
        n_h = len(hier_cols)
        hdr1 = hier_cols + [
            "JML TOKO\nSPD OVER",
            "JML TOKO\nSPD UNDER",
            "JUMLAH\nTOKO",
            "DRY", "", "", "",
            "COFFEE", "", "", "",
            "NON-COFFEE", "", "", "",
        ]
        hdr2 = [""] * (n_h + 3) + ["OVER", "UNDER", "TOTAL", "%OVER"] * 3
        spans = [("SPAN", (i, 0), (i, 1)) for i in range(n_h + 3)]
        spans.append(("SPAN", (n_h + 3, 0), (n_h + 6, 0)))
        spans.append(("SPAN", (n_h + 7, 0), (n_h + 10, 0)))
        spans.append(("SPAN", (n_h + 11, 0), (n_h + 14, 0)))

        t_rows = [hdr1, hdr2]
        for it in rows:
            t_rows.append(
                [it[c] for c in hier_cols]
                + [
                    _fmt_num(it["spd_over"]),
                    _fmt_num(it["spd_under"]),
                    _fmt_num(it["spd_total"]),
                    _fmt_num(it["dry_over"]),
                    _fmt_num(it["dry_under"]),
                    _fmt_num(it["dry_total"]),
                    _fmt_pct(it["dry_pct"]),
                    _fmt_num(it["cof_over"]),
                    _fmt_num(it["cof_under"]),
                    _fmt_num(it["cof_total"]),
                    _fmt_pct(it["cof_pct"]),
                    _fmt_num(it["non_over"]),
                    _fmt_num(it["non_under"]),
                    _fmt_num(it["non_total"]),
                    _fmt_pct(it["non_pct"]),
                ]
            )
        t_rows.append(
            (["TOTAL"] + [""] * (n_h - 1))
            + [
                _fmt_num(tot["spd_over"]),
                _fmt_num(tot["spd_under"]),
                _fmt_num(tot["spd_total"]),
                _fmt_num(tot["dry_over"]),
                _fmt_num(tot["dry_under"]),
                _fmt_num(tot["dry_total"]),
                _fmt_pct(tot["dry_pct"]),
                _fmt_num(tot["cof_over"]),
                _fmt_num(tot["cof_under"]),
                _fmt_num(tot["cof_total"]),
                _fmt_pct(tot["cof_pct"]),
                _fmt_num(tot["non_over"]),
                _fmt_num(tot["non_under"]),
                _fmt_num(tot["non_total"]),
                _fmt_pct(tot["non_pct"]),
            ]
        )
        if n_h > 1:
            spans.append(("SPAN", (0, len(t_rows) - 1), (n_h - 1, len(t_rows) - 1)))

        avail_w = port_w - 2 * margin
        h_w = [13 * mm] * n_h
        rem_w = avail_w - sum(h_w)
        other_w = [rem_w / 15.0] * 15
        tbl = Table(t_rows, colWidths=h_w + other_w, repeatRows=2)
        tbl.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 1), colors.HexColor("#0066B3")),
                    ("TEXTCOLOR", (0, 0), (-1, 1), colors.white),
                    ("FONTNAME", (0, 0), (-1, 1), "Helvetica-Bold"),
                    ("FONTSIZE", (0, 0), (-1, -1), 4.6),
                    ("LEADING", (0, 0), (-1, -1), 5.4),
                    ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                    ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                    ("BACKGROUND", (0, -1), (-1, -1), colors.HexColor("#E2E8F0")),
                    ("FONTNAME", (0, -1), (-1, -1), "Helvetica-Bold"),
                    ("GRID", (0, 0), (-1, -1), 0.25, colors.HexColor("#CBD5E1")),
                    ("TOPPADDING", (0, 0), (-1, 1), 2.8),
                    ("BOTTOMPADDING", (0, 0), (-1, 1), 2.8),
                    ("TOPPADDING", (0, 2), (-1, -1), 1.8),
                    ("BOTTOMPADDING", (0, 2), (-1, -1), 1.8),
                    *spans,
                ]
            )
        )
        return tbl

    modis_role_sections = [
        (
            f"USIA {rentang_usia} BULAN TOKO REGULER ({rentang_go})<br/>PERFORMANCE TOKO BARU BY SM",
            ["SM"],
            data["modis"]["sm_rows"],
            data["modis"]["sm_total"],
        ),
        (
            f"USIA {rentang_usia} BULAN TOKO REGULER ({rentang_go})<br/>PERFORMANCE TOKO BARU BY RLM",
            ["SM", "RLM"],
            data["modis"]["rlm_rows"],
            data["modis"]["rlm_total"],
        ),
        (
            f"USIA {rentang_usia} BULAN TOKO REGULER ({rentang_go})<br/>PERFORMANCE TOKO BARU BY LOCAM",
            ["SM", "RLM", "LOCAM"],
            data["modis"]["locam_rows"],
            data["modis"]["locam_total"],
        ),
    ]
    for sec_lbl, h_cols, m_rows, m_tot in modis_role_sections:
        story.append(Paragraph(sec_lbl, st_tbl_center_hdr))
        story.append(_pdf_modis_subtable(h_cols, m_rows, m_tot))
        story.append(Spacer(1, 15))  # Margin bottom 20px

    # Halaman berikutnya khusus CABANG
    story.append(PageBreak())
    story.append(Paragraph("BREAKDOWN BY MODIS", st_title_center))
    story.append(
        Paragraph(
            f"USIA {rentang_usia} BULAN TOKO REGULER ({rentang_go})<br/>PERFORMANCE TOKO BARU BY CAB",
            st_tbl_center_hdr,
        )
    )
    story.append(_pdf_modis_subtable(["CAB"], data["modis"]["cab_rows"], data["modis"]["cab_total"]))

    doc.build(story)
    filename = f"Report_New_Store_Achievement_Session_{session.id}_{session.published_at:%Y%m%d}.pdf"
    return filename, buf.getvalue()


# ==============================================================================
# SUPABASE STORAGE PRE-GENERATE & RBAC FILTER UNTUK XLSX BASE
# ==============================================================================
def filter_xlsx_base_for_user(base_xlsx_bytes: bytes, user: User | None) -> bytes:
    """
    Memfilter sheet terakhir ('Data Mentah') pada workbook dasar nasional sesuai
    allowed_branches milik user tanpa menjalankan ulang query SQL.
    """
    if user is None:
        return base_xlsx_bytes

    scoped_rows, _ = resolve_hierarchy_rows(user)
    allowed_branches = {
        (r.get("CABANG") or "").strip().upper()
        for r in scoped_rows
        if r.get("CABANG")
    }
    # Jika user memiliki akses penuh semua cabang (admin/superadmin/HO nasional)
    all_db_branches = {
        (b or "").strip().upper()
        for b in Branch.objects.using("master_toko_db").values_list("branch_id", flat=True)
        if b
    }
    if all_db_branches and allowed_branches >= all_db_branches:
        return base_xlsx_bytes

    from openpyxl import load_workbook

    wb = load_workbook(io.BytesIO(base_xlsx_bytes))
    if "Data Mentah" in wb.sheetnames:
        ws = wb["Data Mentah"]
        # Header berada di baris 4-5, data mulai baris 6; kolom CAB adalah kolom ke-5 (E)
        rows_to_delete = []
        for r_idx in range(6, ws.max_row + 1):
            cab_val = str(ws.cell(row=r_idx, column=5).value or "").strip().upper()
            if cab_val and cab_val not in allowed_branches:
                rows_to_delete.append(r_idx)

        for r_idx in reversed(rows_to_delete):
            ws.delete_rows(r_idx, 1)

        remaining_count = max(0, ws.max_row - 5)
        sub_val = str(ws["A2"].value or "")
        if "| Jumlah Toko:" in sub_val:
            prefix = sub_val.split("| Jumlah Toko:")[0].rstrip()
            ws["A2"] = f"{prefix} | Jumlah Toko: {remaining_count}"

    out = io.BytesIO()
    wb.save(out)
    return out.getvalue()


def generate_and_store_nsa_artifacts(session_id: int) -> tuple[str, str]:
    report_data = _collect_all_report_data(session_id, user=None)
    session = report_data["session"]
    folder_name = report_data["eval_date_iso"]  # format YYYY-MM-DD, mis. 2026-12-10

    _, pdf_bytes = export_nsa_session_pdf(session_id=session.id, precomputed_data=report_data)
    _, xlsx_bytes = export_nsa_session_xlsx(session_id=session.id, user=None, precomputed_data=report_data)

    pdf_path = f"{folder_name}/report.pdf"
    xlsx_path = f"{folder_name}/report_base.xlsx"

    upload_nsa_artifact(pdf_path, pdf_bytes, "application/pdf")
    upload_nsa_artifact(
        xlsx_path,
        xlsx_bytes,
        "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )

    update_fields = []
    if hasattr(session, "pdf_storage_path"):
        session.pdf_storage_path = pdf_path
        update_fields.append("pdf_storage_path")
    if hasattr(session, "xlsx_storage_path"):
        session.xlsx_storage_path = xlsx_path
        update_fields.append("xlsx_storage_path")
    if hasattr(session, "artifacts_generated_at"):
        session.artifacts_generated_at = datetime.now(ZoneInfo("Asia/Jakarta"))
        update_fields.append("artifacts_generated_at")
    if update_fields:
        session.save(using="master_toko_db", update_fields=update_fields)

    return pdf_path, xlsx_path