import io
from datetime import date, datetime

from django.db import connections
from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import (
    BaseDocTemplate,
    Frame,
    PageBreak,
    PageTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
)

from apps.accounts.models import User
from apps.master_toko.services.analytics import (
    normalize_month_list,
    resolve_hierarchy_rows,
)
from apps.reports.services.nsa_exports import (
    BUCKET_HEX,
    BUCKET_LABELS,
    _bucket_code_from_pct_under,
    _fmt_month_short,
    _fmt_num,
    _fmt_pct,
    _fmt_wib,
    _get_national_hierarchy,
)

INV_CATEGORIES = [
    ("A", "OVERALL"),
    ("B", "< 2M"),
    ("C", "2 s/d 2.5M"),
    ("D", "2.5 s/d 3M"),
    ("E", "> 3M"),
]

TWO_B = 2_000_000_000.0
TWO_HALF_B = 2_500_000_000.0
THREE_B = 3_000_000_000.0


def _inv_category_code(total_inv: float | None) -> str | None:
    if total_inv is None or total_inv <= 0:
        return None
    if total_inv < TWO_B:
        return "B"
    if total_inv <= TWO_HALF_B:
        return "C"
    if total_inv <= THREE_B:
        return "D"
    return "E"


def _parse_iso_date(val: str | date) -> date:
    if isinstance(val, date) and not isinstance(val, datetime):
        return val
    return datetime.strptime(str(val).strip()[:10], "%Y-%m-%d").date()


def get_investment_setup_options() -> dict:
    with connections["master_toko_db"].cursor() as cursor:
        cursor.execute(
            """
            SELECT DISTINCT periode
            FROM fact_spd_monthly
            ORDER BY periode DESC
            LIMIT 36
            """
        )
        spd_monthly_options = [
            r[0].strftime("%Y-%m-%d") for r in cursor.fetchall() if r[0]
        ]

        cursor.execute(
            """
            SELECT DISTINCT periode
            FROM fact_pnl
            ORDER BY periode DESC
            LIMIT 36
            """
        )
        pnl_options = [
            r[0].strftime("%Y-%m-%d") for r in cursor.fetchall() if r[0]
        ]

    return {
        "periode_spd_monthly_options": spd_monthly_options,
        "periode_pnl_options": pnl_options,
    }


def _build_investment_categories(
    bulan_go_list: list[str],
    periode_spd_iso: str,
    periode_pnl_iso: str,
    branch_rows: list[dict],
    hier_by_cabang: dict[str, dict],
) -> tuple[dict, list[dict]]:
    sql = """
    SELECT
        TRIM(sl.branch_id) AS cabang,
        TRIM(sp.kdtk) AS kdtk,
        COALESCE(NULLIF(TRIM(sp.store_name), ''), TRIM(sp.kdtk)) AS store_name,
        sp.tglbuka AS tgl_go,
        COALESCE(sp.spdrab, 0)::float8 AS spdrab,
        COALESCE(spd.spd, 0)::float8 AS spd,
        COALESCE(pnl.pnl, 0)::float8 AS pnl_val,
        fl.total_investasi_pph_ppn::float8 AS total_inv,
        fl.payback::float8 AS payback
    FROM store_profile sp
    JOIN store_location sl ON sp.loc_id = sl.loc_id
    LEFT JOIN fact_spd_monthly spd
        ON TRIM(sp.kdtk) = TRIM(spd.kdtk) AND spd.periode = %s::date
    LEFT JOIN fact_pnl pnl
        ON TRIM(sp.kdtk) = TRIM(pnl.kdtk) AND pnl.periode = %s::date
    LEFT JOIN fact_lease fl
        ON TRIM(sp.kdtk) = TRIM(fl.kdtk) AND fl.is_current = TRUE
    WHERE sl.status = 'ACTIVE'
      AND sp.is_current = TRUE
      AND sp.store_format = 'REG'
      AND (sp.predecessor IS NULL OR TRIM(sp.predecessor) = '')
      AND sp.tglbuka IS NOT NULL
      AND DATE_TRUNC('month', sp.tglbuka)::date = ANY(%s::date[])
    ORDER BY TRIM(sl.branch_id), sp.tglbuka, TRIM(sp.kdtk);
    """

    num_fields = (
        "cnt_over",
        "pnl_over",
        "cnt_under",
        "pnl_under",
        "A",
        "B",
        "C",
        "D",
        "E",
        "F",
        "cnt_total",
        "pnl_total",
        "sum_spdrab",
        "sum_spd",
        "sum_payback",
        "cnt_payback",
    )

    def _empty_metric() -> dict:
        return {f: 0.0 if f.startswith(("pnl_", "sum_")) else 0 for f in num_fields}

    # metrics[cat_code][cabang] -> metric dict
    cat_cab_metrics: dict[str, dict[str, dict]] = {
        code: {} for code, _ in INV_CATEGORIES
    }
    raw_stores: list[dict] = []

    with connections["master_toko_db"].cursor() as cursor:
        cursor.execute(sql, [periode_spd_iso, periode_pnl_iso, bulan_go_list])
        for (
            cab_raw,
            kdtk_raw,
            store_name,
            tgl_go,
            rab_v,
            spd_v,
            pnl_v,
            inv_v,
            pb_v,
        ) in cursor.fetchall():
            cab = (cab_raw or "").strip().upper()
            kdtk = (kdtk_raw or "").strip().upper()
            rab_f = float(rab_v or 0.0)
            spd_f = float(spd_v or 0.0)
            pnl_f = float(pnl_v or 0.0)
            inv_f = float(inv_v) if inv_v is not None else None
            pb_f = float(pb_v) if pb_v is not None else None

            cat_code = _inv_category_code(inv_f)
            target_cats = ["A"] + ([cat_code] if cat_code else [])

            is_over = spd_f > rab_f
            pct_u = 100.0 if rab_f <= 0 else ((rab_f - spd_f) / rab_f) * 100.0
            bucket = None if is_over else _bucket_code_from_pct_under(pct_u)

            h = hier_by_cabang.get(cab, {"SM": "-", "RLM": "-", "LOCAM": "-"})
            raw_stores.append(
                {
                    "sm": h["SM"],
                    "rlm": h["RLM"],
                    "locam": h["LOCAM"],
                    "cab": cab,
                    "kdtk": kdtk,
                    "store_name": store_name,
                    "tgl_go": tgl_go.strftime("%Y-%m-%d") if tgl_go else "-",
                    "spdrab": rab_f,
                    "spd": spd_f,
                    "cat_spd": "OVER" if is_over else "UNDER",
                    "range": "-" if is_over else bucket,
                    "pnl": pnl_f,
                    "total_investasi": inv_f,
                    "inv_category": dict(INV_CATEGORIES).get(cat_code, "-") if cat_code else "-",
                    "payback": pb_f,
                }
            )

            for cc in target_cats:
                m = cat_cab_metrics[cc].setdefault(cab, _empty_metric())
                m["cnt_total"] += 1
                m["pnl_total"] += pnl_f
                m["sum_spdrab"] += rab_f
                m["sum_spd"] += spd_f
                if pb_f is not None:
                    m["sum_payback"] += pb_f
                    m["cnt_payback"] += 1
                if is_over:
                    m["cnt_over"] += 1
                    m["pnl_over"] += pnl_f
                else:
                    m["cnt_under"] += 1
                    m["pnl_under"] += pnl_f
                    if bucket:
                        m[bucket] += 1

    def _finalize(d: dict) -> dict:
        cnt = d["cnt_total"]
        d["pct_over"] = round(d["cnt_over"] * 100.0 / cnt, 2) if cnt > 0 else 0.0
        d["avg_spd_rab"] = round(d["sum_spdrab"] / cnt, 2) if cnt > 0 else 0.0
        d["avg_spd_act"] = round(d["sum_spd"] / cnt, 2) if cnt > 0 else 0.0
        d["payback_period"] = (
            round(d["sum_payback"] / d["cnt_payback"], 2)
            if d["cnt_payback"] > 0
            else None
        )
        return d

    def _group(cat_code: str, keys: list[str]) -> tuple[list[dict], dict]:
        agg: dict[tuple, dict] = {}
        for br in branch_rows:
            k = tuple(br[c] for c in keys)
            if k not in agg:
                agg[k] = {**{c: br[c] for c in keys}, **_empty_metric()}

        for cab, m in cat_cab_metrics[cat_code].items():
            h = hier_by_cabang.get(
                cab, {"SM": "-", "RLM": "-", "LOCAM": "-", "CABANG": cab}
            )
            k = tuple(h[c] for c in keys)
            if k not in agg:
                agg[k] = {**{c: h[c] for c in keys}, **_empty_metric()}
            for f in num_fields:
                agg[k][f] += m[f]

        rows = [_finalize(v) for v in agg.values() if v["cnt_total"] > 0]
        # Sort by TOTAL PNL ASC (terkecil ke terbesar)
        rows.sort(key=lambda x: (x["pnl_total"], tuple(x[c] for c in keys)))

        tot = _empty_metric()
        for r in rows:
            for f in num_fields:
                tot[f] += r[f]
        _finalize(tot)
        return rows, tot

    inv_result: dict[str, dict] = {"SM": {}, "RLM": {}, "LOCAM": {}}
    for code, title in INV_CATEGORIES:
        for level, keys in (
            ("SM", ["SM"]),
            ("RLM", ["SM", "RLM"]),
            ("LOCAM", ["SM", "RLM", "LOCAM"]),
        ):
            r_list, r_tot = _group(code, keys)
            inv_result[level][code] = {
                "title": title,
                "rows": r_list,
                "total": r_tot,
            }

    return inv_result, raw_stores


def _collect_investment_report_data(
    *,
    bulan_go_list: list[str],
    periode_spd_iso: str,
    periode_pnl_iso: str,
    session_label: str = "-",
    published_at=None,
) -> dict:
    bulan_norm = normalize_month_list(bulan_go_list)
    branch_rows, hier_by_cabang, _ = _get_national_hierarchy()
    inv_data, raw_stores = _build_investment_categories(
        bulan_norm, periode_spd_iso, periode_pnl_iso, branch_rows, hier_by_cabang
    )
    return {
        "session_label": session_label,
        "published_at": published_at,
        "bulan_go_list": bulan_norm,
        "periode_spd_iso": periode_spd_iso,
        "periode_pnl_iso": periode_pnl_iso,
        "inv": inv_data,
        "raw_stores": raw_stores,
    }


def export_investment_xlsx(data: dict, user: User | None = None) -> tuple[str, bytes]:
    wb = Workbook()
    default_ws = wb.active

    font_title = Font(name="Calibri", size=13, bold=True, color="0066B3")
    font_sub = Font(name="Calibri", size=9.5, italic=True, color="475569")
    font_hdr = Font(name="Calibri", size=9.5, bold=True, color="FFFFFF")
    font_tot = Font(name="Calibri", size=9.5, bold=True, color="0F172A")
    font_reg = Font(name="Calibri", size=9.5, color="1E293B")

    fill_navy = PatternFill(start_color="0F172A", end_color="0F172A", fill_type="solid")
    fill_blue = PatternFill(start_color="0066B3", end_color="0066B3", fill_type="solid")
    fill_tot = PatternFill(start_color="E2E8F0", end_color="E2E8F0", fill_type="solid")
    thin = Side(style="thin", color="CBD5E1")
    border_all = Border(left=thin, right=thin, top=thin, bottom=thin)

    bucket_fills = {
        k: (
            PatternFill(start_color=bg, end_color=bg, fill_type="solid"),
            Font(name="Calibri", size=9.5, bold=True, color=fg),
        )
        for k, (bg, fg) in BUCKET_HEX.items()
    }

    def _style_range(ws, c1, r1, c2, r2, fill=None, font=None, align=None):
        for r in range(r1, r2 + 1):
            for c in range(c1, c2 + 1):
                cell = ws.cell(row=r, column=c)
                cell.border = border_all
                if fill:
                    cell.fill = fill
                if font:
                    cell.font = font
                if align:
                    cell.alignment = align

    def _auto_width(ws, min_w=9, max_w=32):
        for col in ws.columns:
            col_letter = get_column_letter(col[0].column)
            longest = 0
            for cell in col:
                if cell.row <= 2:
                    continue
                longest = max(longest, len(str(cell.value or "")))
            ws.column_dimensions[col_letter].width = max(min_w, min(max_w, longest + 3))

    def _write_inv_sheet(sheet_name: str, level: str, hier_cols: list[str]):
        ws = wb.create_sheet(sheet_name)
        ws["A1"] = f"EVALUASI INVESTASI & P&L ({level}) — {data['session_label']}"
        ws["A1"].font = font_title
        ws["A2"] = (
            f"Publish: {_fmt_wib(data.get('published_at'))} | "
            f"SPD: {_fmt_month_short(data['periode_spd_iso'])} | "
            f"PNL: {_fmt_month_short(data['periode_pnl_iso'])} | Sort: TOTAL PNL ASC"
        )
        ws["A2"].font = font_sub

        cur_r = 4
        n_h = len(hier_cols)
        for code, _ in INV_CATEGORIES:
            cat_block = data["inv"][level][code]
            ws.cell(row=cur_r, column=1, value=f"KATEGORI {code}: {cat_block['title']}").font = font_tot
            cur_r += 1

            h_top = cur_r
            h_sub = cur_r + 1
            for i, hc in enumerate(hier_cols, start=1):
                ws.cell(row=h_top, column=i, value=hc)
                ws.merge_cells(start_row=h_top, start_column=i, end_row=h_sub, end_column=i)

            single_hdrs = [
                ("TOKO OVER", "cnt_over", "#,##0"),
                ("PNL OVER", "pnl_over", "#,##0"),
                ("TOKO UNDER", "cnt_under", "#,##0"),
                ("PNL UNDER", "pnl_under", "#,##0"),
            ]
            for idx_s, (lbl, _, _) in enumerate(single_hdrs, start=n_h + 1):
                ws.cell(row=h_top, column=idx_s, value=lbl)
                ws.merge_cells(start_row=h_top, start_column=idx_s, end_row=h_sub, end_column=idx_s)

            b_start = n_h + 5
            ws.cell(row=h_top, column=b_start, value="PROPORSIONAL UNDER")
            ws.merge_cells(start_row=h_top, start_column=b_start, end_row=h_top, end_column=b_start + 5)
            for b_i, (b_code, b_rng) in enumerate(BUCKET_LABELS):
                ws.cell(row=h_sub, column=b_start + b_i, value=f"{b_code} ({b_rng})")

            end_hdrs = [
                ("TOTAL TOKO", "cnt_total", "#,##0"),
                ("TOTAL PNL", "pnl_total", "#,##0"),
                ("% OVER", "pct_over", "0.00%"),
                ("AVG SPD RAB", "avg_spd_rab", "#,##0"),
                ("AVG SPD ACT", "avg_spd_act", "#,##0"),
                ("PAYBACK", "payback_period", "0.00"),
            ]
            for idx_e, (lbl, _, _) in enumerate(end_hdrs, start=b_start + 6):
                ws.cell(row=h_top, column=idx_e, value=lbl)
                ws.merge_cells(start_row=h_top, start_column=idx_e, end_row=h_sub, end_column=idx_e)

            max_c = b_start + 5 + len(end_hdrs)
            _style_range(
                ws, 1, h_top, max_c, h_sub,
                fill=fill_navy, font=font_hdr,
                align=Alignment(horizontal="center", vertical="center", wrap_text=True),
            )
            for b_i, (b_code, _) in enumerate(BUCKET_LABELS):
                bf, bfn = bucket_fills[b_code]
                ch = ws.cell(row=h_sub, column=b_start + b_i)
                ch.fill = bf
                ch.font = bfn

            r_ptr = h_sub + 1
            for item in cat_block["rows"]:
                for i, hc in enumerate(hier_cols, start=1):
                    ws.cell(row=r_ptr, column=i, value=item[hc])
                for idx_s, (_, kf, nf) in enumerate(single_hdrs, start=n_h + 1):
                    c = ws.cell(row=r_ptr, column=idx_s, value=item[kf])
                    c.number_format = nf
                _style_range(ws, 1, r_ptr, max_c, r_ptr, font=font_reg)
                for b_i, (b_code, _) in enumerate(BUCKET_LABELS):
                    bf, bfn = bucket_fills[b_code]
                    cb = ws.cell(row=r_ptr, column=b_start + b_i, value=item[b_code])
                    cb.number_format = "#,##0"
                    cb.fill = bf
                    cb.font = bfn
                for idx_e, (_, kf, nf) in enumerate(end_hdrs, start=b_start + 6):
                    raw_v = item[kf]
                    if kf == "pct_over":
                        val = raw_v / 100.0
                    elif raw_v is None:
                        val = "-"
                    else:
                        val = raw_v
                    c = ws.cell(row=r_ptr, column=idx_e, value=val)
                    if val != "-":
                        c.number_format = nf
                r_ptr += 1

            tot = cat_block["total"]
            ws.cell(row=r_ptr, column=1, value="TOTAL")
            if n_h > 1:
                ws.merge_cells(start_row=r_ptr, start_column=1, end_row=r_ptr, end_column=n_h)
            for idx_s, (_, kf, nf) in enumerate(single_hdrs, start=n_h + 1):
                c = ws.cell(row=r_ptr, column=idx_s, value=tot[kf])
                c.number_format = nf
            _style_range(ws, 1, r_ptr, max_c, r_ptr, fill=fill_tot, font=font_tot)
            for b_i, (b_code, _) in enumerate(BUCKET_LABELS):
                bf, bfn = bucket_fills[b_code]
                cb = ws.cell(row=r_ptr, column=b_start + b_i, value=tot[b_code])
                cb.number_format = "#,##0"
                cb.fill = bf
                cb.font = bfn
            for idx_e, (_, kf, nf) in enumerate(end_hdrs, start=b_start + 6):
                raw_v = tot[kf]
                if kf == "pct_over":
                    val = raw_v / 100.0
                elif raw_v is None:
                    val = "-"
                else:
                    val = raw_v
                c = ws.cell(row=r_ptr, column=idx_e, value=val)
                if val != "-":
                    c.number_format = nf
            cur_r = r_ptr + 2

        _auto_width(ws)

    _write_inv_sheet("Inv SM", "SM", ["SM"])
    _write_inv_sheet("Inv RLM", "RLM", ["SM", "RLM"])
    _write_inv_sheet("Inv LOCAM", "LOCAM", ["SM", "RLM", "LOCAM"])

    # Sheet Data Mentah (terfilter RBAC user)
    ws_raw = wb.create_sheet("Data Investasi")
    raw_rows = data["raw_stores"]
    if user is not None:
        scoped, _ = resolve_hierarchy_rows(user)
        allowed = {r["CABANG"] for r in scoped if r["CABANG"]}
        raw_rows = [r for r in raw_rows if r["cab"] in allowed]

    headers_raw = [
        "SM", "RLM", "LOCAM", "CAB", "KDTK", "NAMA TOKO", "TGL GO",
        "SPDRAB", "SPD", "CAT", "RANGE", "PNL", "TOTAL INVESTASI",
        "KATEGORI INV", "PAYBACK",
    ]
    ws_raw["A1"] = f"DATA TOKO INVESTASI (TERFILTER RBAC) — {data['session_label']}"
    ws_raw["A1"].font = font_title
    ws_raw["A2"] = f"Total Toko: {len(raw_rows)}"
    ws_raw["A2"].font = font_sub
    for idx, h in enumerate(headers_raw, start=1):
        ws_raw.cell(row=4, column=idx, value=h)
    _style_range(
        ws_raw, 1, 4, len(headers_raw), 4,
        fill=fill_blue, font=font_hdr, align=Alignment(horizontal="center"),
    )

    r_ptr = 5
    for st in raw_rows:
        vals = [
            st["sm"], st["rlm"], st["locam"], st["cab"], st["kdtk"],
            st["store_name"], st["tgl_go"], st["spdrab"], st["spd"],
            st["cat_spd"], st["range"], st["pnl"],
            st["total_investasi"] if st["total_investasi"] is not None else "-",
            st["inv_category"],
            st["payback"] if st["payback"] is not None else "-",
        ]
        for idx, v in enumerate(vals, start=1):
            c = ws_raw.cell(row=r_ptr, column=idx, value=v)
            if idx in (8, 9, 12, 13) and v != "-":
                c.number_format = "#,##0"
            elif idx == 15 and v != "-":
                c.number_format = "0.00"
        _style_range(ws_raw, 1, r_ptr, len(headers_raw), r_ptr, font=font_reg)
        r_ptr += 1

    _auto_width(ws_raw)
    ws_raw.freeze_panes = "G5"
    wb.remove(default_ws)

    out = io.BytesIO()
    wb.save(out)
    filename = f"Report_Investasi_NSA_{data['periode_spd_iso']}.xlsx"
    return filename, out.getvalue()


def export_investment_pdf(data: dict) -> tuple[str, bytes]:
    buf = io.BytesIO()
    margin = 10 * mm
    land_w, land_h = landscape(A4)

    doc = BaseDocTemplate(
        buf,
        pagesize=landscape(A4),
        leftMargin=margin,
        rightMargin=margin,
        topMargin=margin,
        bottomMargin=margin,
        title=f"Report Investasi NSA - {data['session_label']}",
    )
    frame = Frame(margin, margin, land_w - 2 * margin, land_h - 2 * margin, id="land")
    doc.addPageTemplates([PageTemplate(id="Land", frames=[frame], pagesize=landscape(A4))])

    styles = getSampleStyleSheet()
    st_title = ParagraphStyle(
        "InvTitle",
        parent=styles["Heading1"],
        fontName="Helvetica-Bold",
        fontSize=11.5,
        textColor=colors.HexColor("#0066B3"),
        spaceAfter=1.5,
    )
    st_sub = ParagraphStyle(
        "InvSub",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=7.5,
        textColor=colors.HexColor("#475569"),
        spaceAfter=4,
    )
    st_sec = ParagraphStyle(
        "InvSec",
        parent=styles["Heading2"],
        fontName="Helvetica-Bold",
        fontSize=9,
        textColor=colors.HexColor("#0F172A"),
        spaceBefore=3,
        spaceAfter=2.5,
    )

    def _pdf_inv_table(hier_cols: list[str], rows: list[dict], tot: dict) -> Table:
        n_h = len(hier_cols)
        hdr1 = hier_cols + [
            "OVER", "PNL OVER", "UNDER", "PNL UNDER",
            "PROPORSIONAL UNDER", "", "", "", "", "",
            "TOTAL", "PNL TOTAL", "%OVER", "PAYBACK",
        ]
        hdr2 = [""] * (n_h + 4) + [b for b, _ in BUCKET_LABELS] + ["", "", "", ""]
        spans = [("SPAN", (i, 0), (i, 1)) for i in range(n_h + 4)]
        spans.append(("SPAN", (n_h + 4, 0), (n_h + 9, 0)))
        for c_end in range(n_h + 10, n_h + 14):
            spans.append(("SPAN", (c_end, 0), (c_end, 1)))

        t_rows = [hdr1, hdr2]
        for it in rows:
            t_rows.append(
                [it[c] for c in hier_cols]
                + [
                    _fmt_num(it["cnt_over"]),
                    _fmt_num(it["pnl_over"]),
                    _fmt_num(it["cnt_under"]),
                    _fmt_num(it["pnl_under"]),
                    _fmt_num(it["A"]),
                    _fmt_num(it["B"]),
                    _fmt_num(it["C"]),
                    _fmt_num(it["D"]),
                    _fmt_num(it["E"]),
                    _fmt_num(it["F"]),
                    _fmt_num(it["cnt_total"]),
                    _fmt_num(it["pnl_total"]),
                    _fmt_pct(it["pct_over"]),
                    f"{it['payback_period']:.2f}" if it["payback_period"] is not None else "-",
                ]
            )
        t_rows.append(
            (["TOTAL"] + [""] * (n_h - 1))
            + [
                _fmt_num(tot["cnt_over"]),
                _fmt_num(tot["pnl_over"]),
                _fmt_num(tot["cnt_under"]),
                _fmt_num(tot["pnl_under"]),
                _fmt_num(tot["A"]),
                _fmt_num(tot["B"]),
                _fmt_num(tot["C"]),
                _fmt_num(tot["D"]),
                _fmt_num(tot["E"]),
                _fmt_num(tot["F"]),
                _fmt_num(tot["cnt_total"]),
                _fmt_num(tot["pnl_total"]),
                _fmt_pct(tot["pct_over"]),
                f"{tot['payback_period']:.2f}" if tot["payback_period"] is not None else "-",
            ]
        )
        if n_h > 1:
            spans.append(("SPAN", (0, len(t_rows) - 1), (n_h - 1, len(t_rows) - 1)))

        b_styles = []
        for b_i, (b_code, _) in enumerate(BUCKET_LABELS):
            bg, fg = BUCKET_HEX[b_code]
            cb = n_h + 4 + b_i
            b_styles.append(("BACKGROUND", (cb, 1), (cb, -1), colors.HexColor(f"#{bg}")))
            b_styles.append(("TEXTCOLOR", (cb, 1), (cb, -1), colors.HexColor(f"#{fg}")))
            b_styles.append(("FONTNAME", (cb, 1), (cb, -1), "Helvetica-Bold"))

        avail_w = land_w - 2 * margin
        h_w = [16 * mm] * n_h
        rem_w = avail_w - sum(h_w)
        other_w = [rem_w / 14.0] * 14

        tbl = Table(t_rows, colWidths=h_w + other_w, repeatRows=2)
        tbl.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 1), colors.HexColor("#0F172A")),
                    ("TEXTCOLOR", (0, 0), (-1, 1), colors.white),
                    ("FONTNAME", (0, 0), (-1, 1), "Helvetica-Bold"),
                    ("FONTSIZE", (0, 0), (-1, -1), 6.2),
                    ("ALIGN", (0, 0), (-1, 1), "CENTER"),
                    ("ALIGN", (n_h, 2), (-1, -1), "RIGHT"),
                    ("BACKGROUND", (0, -1), (-1, -1), colors.HexColor("#E2E8F0")),
                    ("FONTNAME", (0, -1), (-1, -1), "Helvetica-Bold"),
                    ("GRID", (0, 0), (-1, -1), 0.35, colors.HexColor("#CBD5E1")),
                    ("TOPPADDING", (0, 0), (-1, -1), 2.2),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 2.2),
                    *spans,
                    *b_styles,
                ]
            )
        )
        return tbl

    story = []
    # SM: 3 halaman/grup (Overall; <2M & 2 s/d 2.5M; 2.5 s/d 3M & >3M)
    sm_groups = [
        ("SM — OVERALL", ["A"]),
        ("SM — < 2M & 2 s/d 2.5M", ["B", "C"]),
        ("SM — 2.5 s/d 3M & > 3M", ["D", "E"]),
    ]
    first_page = True
    for page_title, codes in sm_groups:
        if not first_page:
            story.append(PageBreak())
        first_page = False
        story.append(Paragraph(f"EVALUASI INVESTASI & P&L — {page_title} | {data['session_label']}", st_title))
        story.append(
            Paragraph(
                f"SPD: {_fmt_month_short(data['periode_spd_iso'])} &nbsp;|&nbsp; "
                f"PNL: {_fmt_month_short(data['periode_pnl_iso'])} &nbsp;|&nbsp; Sort: TOTAL PNL ASC",
                st_sub,
            )
        )
        for cc in codes:
            blk = data["inv"]["SM"][cc]
            story.append(Paragraph(f"KATEGORI {cc}: {blk['title']}", st_sec))
            story.append(_pdf_inv_table(["SM"], blk["rows"], blk["total"]))
            story.append(Spacer(1, 4 * mm))

    # RLM & LOCAM: masing-masing 5 halaman (Overall, <2M, 2-2.5M, 2.5-3M, >3M)
    for level, hier_cols in (("RLM", ["SM", "RLM"]), ("LOCAM", ["SM", "RLM", "LOCAM"])):
        for cc, title in INV_CATEGORIES:
            story.append(PageBreak())
            story.append(Paragraph(f"EVALUASI INVESTASI & P&L — {level} ({title}) | {data['session_label']}", st_title))
            story.append(
                Paragraph(
                    f"SPD: {_fmt_month_short(data['periode_spd_iso'])} &nbsp;|&nbsp; "
                    f"PNL: {_fmt_month_short(data['periode_pnl_iso'])} &nbsp;|&nbsp; Sort: TOTAL PNL ASC",
                    st_sub,
                )
            )
            blk = data["inv"][level][cc]
            story.append(_pdf_inv_table(hier_cols, blk["rows"], blk["total"]))

    doc.build(story)
    filename = f"Report_Investasi_NSA_{data['periode_spd_iso']}.pdf"
    return filename, buf.getvalue()
