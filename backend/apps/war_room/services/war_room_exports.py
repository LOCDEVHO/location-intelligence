import html
import io
from collections import defaultdict
from datetime import date
from types import SimpleNamespace

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from dateutil.relativedelta import relativedelta
from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from PIL import Image as PILImage
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import (
    Image as RLImage,
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

from django.db import connections

from apps.war_room.models import WarRoomBranchSession
from apps.war_room.services.war_room_storage import download_war_room_photo

TARGET_TIPE_TOKO = ["STANDARD", "STD PLUS", "STD NEW", "FRESH", "POINT"]
PIE_TIPE_TOKO = ["STANDARD", "STD NEW", "FRESH", "POINT"]
DEFAULT_DOMAINS = [
    "RESIDENTIAL",
    "TRAFFIC",
    "PERKANTORAN",
    "PERNIAGAAN/RUKO",
    "WISATA/HIBURAN",
    "KAWASAN INDUSTRI / PABRIK",
    "SPBU",
    "APARTEMENT",
    "RUMAH SAKIT",
    "PASAR",
    "PELABUHAN",
    "REST AREA",
    "MALL",
    "STASIUN",
    "UNIVERSITAS/SEKOLAH",
    "BANDARA",
    "HOTEL/PENGINAPAN",
    "TERMINAL/TRANSIT",
]

CLR_HDR = colors.HexColor("#9BC2E6")
CLR_TOTAL = colors.HexColor("#BDD7EE")
CLR_LBL_YEL = colors.HexColor("#FFF2CC")
CLR_PURPLE = colors.HexColor("#9B72CF")
CLR_RED = "#DC2626"
CLR_GREEN = "#15803D"
CLR_PIE_LOSS = "#CC0000"
CLR_PIE_PROFIT = "#008A0E"


def _get_str(obj, *names, default="-") -> str:
    for name in names:
        val = getattr(obj, name, None)
        if val is not None and str(val).strip() != "":
            return str(val).strip()
    return default


def _get_upper(obj, *names, default="TIDAK TERDATA") -> str:
    for name in names:
        val = getattr(obj, name, None)
        if val is not None and str(val).strip() != "":
            return str(val).strip().upper()
    return default


def _get_num(obj, *names):
    for name in names:
        val = getattr(obj, name, None)
        if val is not None and val != "":
            try:
                return float(val)
            except (TypeError, ValueError):
                continue
    return None


def _is_profit(store) -> bool:
    if store.pnl is not None:
        return float(store.pnl) >= 0
    if store.spd is not None and store.spdrab not in (None, 0):
        return float(store.spd) >= float(store.spdrab)
    return False


def _fmt_num(val, html: bool = False, zero_as_dash: bool = True) -> str:
    if val is None:
        return "-"
    rounded = int(round(float(val)))
    if rounded == 0 and zero_as_dash:
        return "-"
    formatted = f"{abs(rounded):,}"
    if rounded < 0:
        return f'<font color="{CLR_RED}">({formatted})</font>' if html else f"({formatted})"
    return formatted


def _fmt_num_raw(val, html: bool = False) -> str:
    """Format minus dengan tanda '-' (dipakai di kartu toko halaman 13+)."""
    if val is None:
        return "-"
    rounded = int(round(float(val)))
    if rounded == 0:
        return "-"
    if rounded < 0:
        txt = f"({abs(rounded):,})"
        return f'<font color="{CLR_RED}"><b>{txt}</b></font>' if html else txt
    return f"<b>{rounded:,}</b>" if html else f"{rounded:,}"


def _fmt_pct_int(part: int, total: int) -> str:
    if total <= 0:
        return "-"
    if part == 0:
        return "-"
    return f"{round((part / total) * 100)}%"


def _fmt_spd_short(val) -> str:
    if val is None:
        return "-"
    v = float(val)
    if v >= 1_000_000:
        jt = v / 1_000_000.0
        return f"{int(round(jt))}JT" if abs(jt - round(jt)) < 0.05 else f"{jt:.1f}JT"
    return f"{int(round(v)):,}"


def _period_labels(ref_date: date) -> dict[str, str]:
    """Hitung label 3 bulan sebelumnya, 3 bulan terakhir, 6 bulan YoY dari periode PNL."""
    end_curr = ref_date
    start_3_curr = end_curr - relativedelta(months=2)
    end_3_prev = start_3_curr - relativedelta(months=1)
    start_3_prev = end_3_prev - relativedelta(months=2)
    start_6_curr = end_curr - relativedelta(months=5)
    start_6_prev = start_6_curr - relativedelta(years=1)
    end_6_prev = end_curr - relativedelta(years=1)

    return {
        "prev3": f"PNL {start_3_prev:%b}<br/>s/d {end_3_prev:%b %Y}".upper(),
        "curr3": f"PNL {start_3_curr:%b}<br/>s/d {end_curr:%b %Y}".upper(),
        "prev6": f"PNL {start_6_prev:%b}<br/>s/d {end_6_prev:%b %Y}".upper(),
        "curr6": f"PNL {start_6_curr:%b}<br/>s/d {end_curr:%b %Y}".upper(),
    }



def _make_auto_fit_text_box(
    raw_text: str,
    box_w_pt: float,
    box_h_pt: float,
    start_font: float = 8.5,
    min_font: float = 5.0,
    text_color: str = "#0F172A",
    bold: bool = False,
    italic: bool = False,
):
    """Box transparan dengan ukuran tetap; font otomatis mengecil jika teks melebihi tinggi box."""
    safe_text = html.escape((raw_text or "-").strip() or "-").replace("\n", "<br/>")
    font_name = "Helvetica-BoldOblique" if (bold and italic) else (
        "Helvetica-Bold" if bold else ("Helvetica-Oblique" if italic else "Helvetica")
    )

    inner_w = max(10.0, box_w_pt - 4.0)
    inner_h = max(10.0, box_h_pt - 4.0)

    chosen_p = None
    font_size = start_font
    while font_size >= min_font:
        style = ParagraphStyle(
            name=f"AutoFit_{font_size:.1f}",
            fontName=font_name,
            fontSize=font_size,
            leading=font_size * 1.25,
            textColor=colors.HexColor(text_color),
            wordWrap="CJK",
        )
        p = Paragraph(safe_text, style)
        _, needed_h = p.wrap(inner_w, 10000)
        chosen_p = p
        if needed_h <= inner_h:
            break
        font_size -= 0.5

    box = Table([[chosen_p]], colWidths=[box_w_pt], rowHeights=[box_h_pt])
    box.setStyle(
        TableStyle(
            [
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LEFTPADDING", (0, 0), (-1, -1), 2),
                ("RIGHTPADDING", (0, 0), (-1, -1), 2),
                ("TOPPADDING", (0, 0), (-1, -1), 2),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 2),
                ("BACKGROUND", (0, 0), (-1, -1), colors.transparent),
                ("BOX", (0, 0), (-1, -1), 0, colors.transparent),
            ]
        )
    )
    return box


def _build_rl_image_from_bytes(img_bytes: bytes | None, max_w: float, max_h: float):
    """Resize foto ke ukuran fixed box. Otomatis deteksi apakah argumen sudah dalam point (pt) atau masih mm."""
    if not img_bytes:
        return None
    try:
        from PIL import Image as PILImage, ImageOps

        # Guard: hindari double-multiply (* mm * mm) yang membuat gambar memenuhi halaman
        box_w_pt = max_w if max_w > 120 else (max_w * mm)
        box_h_pt = max_h if max_h > 120 else (max_h * mm)

        # Konversi ke pixel untuk Pillow (1 pt ~ 1.33 px pada 96 dpi, kita pakai 2x agar tajam)
        target_w_px = max(1, int(box_w_pt * 2))
        target_h_px = max(1, int(box_h_pt * 2))

        pil_img = PILImage.open(io.BytesIO(img_bytes)).convert("RGB")
        pil_img = ImageOps.fit(
            pil_img,
            (target_w_px, target_h_px),
            method=PILImage.Resampling.LANCZOS,
        )
        out = io.BytesIO()
        pil_img.save(out, format="JPEG", quality=85, optimize=True)
        out.seek(0)
        return RLImage(out, width=box_w_pt, height=box_h_pt)
    except Exception:
        return None

def _draw_cover_page(canvas, doc):
    """Page 1 Cover sesuai referensi: putih bersih, kapsul outline kiri, lingkaran ungu atas & bawah."""
    canvas.saveState()
    w, h = landscape(A4)
    canvas.setFillColor(colors.white)
    canvas.rect(0, 0, w, h, stroke=0, fill=1)

    # Outline kapsul hitam di kiri
    canvas.setStrokeColor(colors.black)
    canvas.setLineWidth(1.0)
    canvas.roundRect(-45 * mm, h * 0.56, 155 * mm, 68 * mm, 34 * mm, stroke=1, fill=0)
    canvas.roundRect(-45 * mm, h * 0.38, 88 * mm, 68 * mm, 34 * mm, stroke=1, fill=0)

    # Setengah lingkaran ungu di kanan atas dan kiri bawah
    canvas.setFillColor(CLR_PURPLE)
    canvas.circle(w * 0.825, h + 1 * mm, 21 * mm, stroke=0, fill=1)
    canvas.circle(w * 0.145, -1 * mm, 21 * mm, stroke=0, fill=1)
    canvas.restoreState()


def _draw_content_page(canvas, doc):
    """Page 2+: putih bersih, outline lengkung kanan atas, lingkaran ungu kanan bawah."""
    canvas.saveState()
    w, h = landscape(A4)
    canvas.setFillColor(colors.white)
    canvas.rect(0, 0, w, h, stroke=0, fill=1)

    # Outline lengkung hitam di pojok kanan atas
    canvas.setStrokeColor(colors.black)
    canvas.setLineWidth(0.9)
    canvas.roundRect(w - 40 * mm, h - 42 * mm, 80 * mm, 80 * mm, 25 * mm, stroke=1, fill=0)
    canvas.roundRect(w - 16 * mm, h - 76 * mm, 80 * mm, 80 * mm, 25 * mm, stroke=1, fill=0)

    # Lingkaran ungu pojok kanan bawah
    canvas.setFillColor(CLR_PURPLE)
    canvas.circle(w - 25 * mm, -2 * mm, 20 * mm, stroke=0, fill=1)
    canvas.restoreState()


def _fetch_active_branch_stores(
    cabang: str,
    periode_spd_monthly: date,
    periode_pnl: date,
) -> list[SimpleNamespace]:
    """Ambil seluruh toko ACTIVE di 1 cabang beserta rata-rata PNL multi-periode (1x scan fact_pnl)."""
    cab_clean = (cabang or "").strip().upper()
    end_curr = periode_pnl
    start_3_curr = end_curr - relativedelta(months=2)
    end_3_prev = start_3_curr - relativedelta(months=1)
    start_3_prev = end_3_prev - relativedelta(months=2)
    start_6_curr = end_curr - relativedelta(months=5)
    start_6_prev = start_6_curr - relativedelta(years=1)
    end_6_prev = end_curr - relativedelta(years=1)

    sql = """
    WITH branch_stores AS (
        SELECT
            TRIM(sp.kdtk) AS kdtk,
            COALESCE(NULLIF(TRIM(sp.store_name), ''), TRIM(sp.kdtk)) AS nama_toko,
            COALESCE(NULLIF(TRIM(sp.domain), ''), 'TIDAK TERDATA') AS domain,
            COALESCE(NULLIF(TRIM(sp.store_type), ''), 'TIDAK TERDATA') AS tipe_toko,
            COALESCE(NULLIF(TRIM(sl.regency), ''), 'TIDAK TERDATA') AS kota,
            sp.spdrab::float8 AS spdrab
        FROM store_profile sp
        JOIN store_location sl ON sp.loc_id = sl.loc_id
        WHERE sl.status = 'ACTIVE'
          AND sp.is_current = TRUE
          AND TRIM(sl.branch_id) = %s
    ),
    pnl_agg AS (
        SELECT
            TRIM(p.kdtk) AS kdtk,
            SUM(p.pnl) FILTER (WHERE p.periode = %s::date)::float8 AS pnl,
            SUM(p.pnl) FILTER (WHERE p.periode BETWEEN %s::date AND %s::date)::float8 AS pnl_prev3,
            SUM(p.pnl) FILTER (WHERE p.periode BETWEEN %s::date AND %s::date)::float8 AS pnl_curr3,
            SUM(p.pnl) FILTER (WHERE p.periode BETWEEN %s::date AND %s::date)::float8 AS pnl_prev6,
            SUM(p.pnl) FILTER (WHERE p.periode BETWEEN %s::date AND %s::date)::float8 AS pnl_curr6
        FROM fact_pnl p
        WHERE p.periode BETWEEN %s::date AND %s::date
          AND TRIM(p.kdtk) IN (SELECT kdtk FROM branch_stores)
        GROUP BY TRIM(p.kdtk)
    )
    SELECT
        bs.kdtk,
        bs.nama_toko,
        bs.domain,
        bs.tipe_toko,
        bs.kota,
        bs.spdrab,
        spd.spd::float8 AS spd,
        pa.pnl,
        pa.pnl_prev3,
        pa.pnl_curr3,
        pa.pnl_prev6,
        pa.pnl_curr6
    FROM branch_stores bs
    LEFT JOIN fact_spd_monthly spd
        ON bs.kdtk = TRIM(spd.kdtk) AND spd.periode = %s::date
    LEFT JOIN pnl_agg pa
        ON bs.kdtk = pa.kdtk
    ORDER BY bs.kdtk;
    """
    params = [
        cab_clean,
        periode_pnl.strftime("%Y-%m-%d"),
        start_3_prev.strftime("%Y-%m-%d"), end_3_prev.strftime("%Y-%m-%d"),
        start_3_curr.strftime("%Y-%m-%d"), end_curr.strftime("%Y-%m-%d"),
        start_6_prev.strftime("%Y-%m-%d"), end_6_prev.strftime("%Y-%m-%d"),
        start_6_curr.strftime("%Y-%m-%d"), end_curr.strftime("%Y-%m-%d"),
        start_6_prev.strftime("%Y-%m-%d"), end_curr.strftime("%Y-%m-%d"),
        periode_spd_monthly.strftime("%Y-%m-%d"),
    ]
    active_stores: list[SimpleNamespace] = []
    with connections["master_toko_db"].cursor() as cursor:
        cursor.execute(sql, params)
        for r in cursor.fetchall():
            active_stores.append(
                SimpleNamespace(
                    kdtk=r[0],
                    nama_toko=r[1],
                    domain=r[2],
                    tipe_toko=r[3],
                    kota=r[4],
                    spdrab=r[5],
                    spd=r[6],
                    pnl=r[7],
                    pnl_prev3=r[8],
                    pnl_curr3=r[9],
                    pnl_prev6=r[10],
                    pnl_curr6=r[11],
                )
            )
    return active_stores

def _fetch_selected_store_extras(
    kdtks: list[str],
    periode_pnl: date,
) -> dict[str, dict]:
    """Ambil investasi, bentuk_awal, harga_sewa, sewa_akhir (fact_lease) dan opr_12_bln (fact_pnl) untuk Page 13+."""
    clean_kdtks = sorted({(k or "").strip().upper() for k in kdtks if (k or "").strip()})
    if not clean_kdtks:
        return {}

    start_12 = periode_pnl - relativedelta(months=11)
    sql = """
    WITH target_kdtk AS (
        SELECT UNNEST(%s::text[]) AS kdtk
    ),
    active_lease AS (
        SELECT DISTINCT ON (TRIM(fl.kdtk))
            TRIM(fl.kdtk) AS kdtk,
            fl.total_investasi_pph_ppn::float8 AS investasi,
            NULLIF(TRIM(fl.jenis_bangunan), '') AS jenis_bangunan,
            fl.sewa_per_tahun::float8 AS harga_sewa,
            fl.akhir_periode_sewa AS sewa_akhir
        FROM fact_lease fl
        WHERE TRIM(fl.kdtk) = ANY(%s)
          AND (fl.is_current = TRUE OR fl.is_current IS NULL)
        ORDER BY TRIM(fl.kdtk), fl.is_current DESC NULLS LAST, fl.awal_periode_sewa DESC
    ),
    pnl_12 AS (
        SELECT
            TRIM(p.kdtk) AS kdtk,
            SUM(p.pnl)::float8 AS opr_12_bln
        FROM fact_pnl p
        WHERE p.periode BETWEEN %s::date AND %s::date
          AND TRIM(p.kdtk) = ANY(%s)
        GROUP BY TRIM(p.kdtk)
    ),
    prof AS (
        SELECT
            TRIM(sp.kdtk) AS kdtk,
            NULLIF(TRIM(sp.bentuk_bangunan), '') AS bentuk_bangunan
        FROM store_profile sp
        WHERE sp.is_current = TRUE
          AND TRIM(sp.kdtk) = ANY(%s)
    )
    SELECT
        tk.kdtk,
        al.investasi,
        COALESCE(al.jenis_bangunan, pr.bentuk_bangunan) AS bentuk_awal,
        al.harga_sewa,
        al.sewa_akhir,
        p12.opr_12_bln
    FROM target_kdtk tk
    LEFT JOIN active_lease al ON tk.kdtk = al.kdtk
    LEFT JOIN prof pr ON tk.kdtk = pr.kdtk
    LEFT JOIN pnl_12 p12 ON tk.kdtk = p12.kdtk;
    """
    extras: dict[str, dict] = {}
    with connections["master_toko_db"].cursor() as cursor:
        cursor.execute(
            sql,
            [
                clean_kdtks,
                clean_kdtks,
                start_12.strftime("%Y-%m-%d"),
                periode_pnl.strftime("%Y-%m-%d"),
                clean_kdtks,
                clean_kdtks,
            ],
        )
        for r in cursor.fetchall():
            extras[r[0]] = {
                "investasi": r[1],
                "bentuk_awal": r[2] or "-",
                "harga_sewa": r[3],
                "sewa_akhir": r[4].strftime("%Y-%m-%d") if r[4] else "-",
                "opr_12_bln": r[5],
            }
    return extras


def _aggregate_loss_profit(stores: list, key_getter, ordered_keys: list[str] | None = None) -> list[dict]:
    buckets = defaultdict(
        lambda: {
            "loss_cnt": 0,
            "loss_pnl": 0.0,
            "profit_cnt": 0,
            "profit_pnl": 0.0,
            "spd_sum": 0.0,
            "spd_cnt": 0,
        }
    )
    for s in stores:
        key = key_getter(s)
        b = buckets[key]
        pnl = float(s.pnl or 0)
        if _is_profit(s):
            b["profit_cnt"] += 1
            b["profit_pnl"] += pnl
        else:
            b["loss_cnt"] += 1
            b["loss_pnl"] += pnl
        if s.spd is not None:
            b["spd_sum"] += float(s.spd)
            b["spd_cnt"] += 1
        for fk in ("prev3", "curr3", "prev6", "curr6"):
            fval = getattr(s, f"pnl_{fk}", None)
            if fval is not None:
                b[f"{fk}_sum"] = b.get(f"{fk}_sum", 0.0) + float(fval)
                b[f"{fk}_cnt"] = b.get(f"{fk}_cnt", 0) + 1

    if ordered_keys:
        keys = list(ordered_keys)
        for k in sorted(buckets.keys()):
            if k not in keys:
                keys.append(k)
    else:
        keys = sorted(buckets.keys())

    rows = []
    for k in keys:
        v = buckets[k]
        total_cnt = v["loss_cnt"] + v["profit_cnt"]
        total_pnl = v["loss_pnl"] + v["profit_pnl"]
        avg_spd = (v["spd_sum"] / v["spd_cnt"]) if v["spd_cnt"] > 0 else None
        rows.append(
            {
                "group": k,
                "loss_cnt": v["loss_cnt"],
                "loss_pnl": v["loss_pnl"],
                "profit_cnt": v["profit_cnt"],
                "profit_pnl": v["profit_pnl"],
                "total_cnt": total_cnt,
                "total_pnl": total_pnl,
                "avg_spd": avg_spd,
                "prev3": v["prev3_sum"] if v.get("prev3_cnt", 0) > 0 else None,
                "curr3": v["curr3_sum"] if v.get("curr3_cnt", 0) > 0 else None,
                "prev6": v["prev6_sum"] if v.get("prev6_cnt", 0) > 0 else None,
                "curr6": v["curr6_sum"] if v.get("curr6_cnt", 0) > 0 else None,
            }
        )
    return rows


def _make_loss_profit_table(
    group_label: str,
    rows: list[dict],
    avail_w: float,
    st_hdr: ParagraphStyle,
    st_cell: ParagraphStyle,
    st_num: ParagraphStyle,
    include_pct: bool = False,
    show_total_spd: bool = False,
    font_size: float = 7.4,
    pad_v: float = 2.6,
) -> Table:
    grand_loss_cnt = sum(r["loss_cnt"] for r in rows)
    grand_loss_pnl = sum(r["loss_pnl"] for r in rows)
    grand_prof_cnt = sum(r["profit_cnt"] for r in rows)
    grand_prof_pnl = sum(r["profit_pnl"] for r in rows)
    grand_tot_cnt = grand_loss_cnt + grand_prof_cnt
    grand_tot_pnl = grand_loss_pnl + grand_prof_pnl
    spd_vals = [r["avg_spd"] for r in rows if r["avg_spd"] is not None]
    grand_spd = (sum(spd_vals) / len(spd_vals)) if (show_total_spd and spd_vals) else None

    if include_pct:
        col_w = [
            avail_w * 0.145,  # Group
            avail_w * 0.068, avail_w * 0.052, avail_w * 0.125,  # LOSS
            avail_w * 0.068, avail_w * 0.052, avail_w * 0.125,  # PROFIT
            avail_w * 0.068, avail_w * 0.052, avail_w * 0.125,  # TOTAL
            avail_w * 0.120,  # SPD
        ]
        data = [
            [
                Paragraph(group_label, st_hdr),
                Paragraph("LOSS", st_hdr), "", "",
                Paragraph("PROFIT", st_hdr), "", "",
                Paragraph("TOTAL", st_hdr), "", "",
                Paragraph("SPD", st_hdr),
            ],
            [
                "",
                Paragraph("JML TOKO", st_hdr), Paragraph("%", st_hdr), Paragraph("PNL OPR", st_hdr),
                Paragraph("JML TOKO", st_hdr), Paragraph("%", st_hdr), Paragraph("PNL OPR", st_hdr),
                Paragraph("JML TOKO", st_hdr), Paragraph("%", st_hdr), Paragraph("PNL OPR", st_hdr),
                "",
            ],
        ]
        spans = [
            ("SPAN", (0, 0), (0, 1)),
            ("SPAN", (1, 0), (3, 0)),
            ("SPAN", (4, 0), (6, 0)),
            ("SPAN", (7, 0), (9, 0)),
            ("SPAN", (10, 0), (10, 1)),
        ]
        for r in rows:
            t_cnt = r["total_cnt"]
            data.append(
                [
                    Paragraph(r["group"], st_cell),
                    Paragraph(_fmt_num(r["loss_cnt"], zero_as_dash=True), st_num),
                    Paragraph(_fmt_pct_int(r["loss_cnt"], t_cnt), st_num),
                    Paragraph(_fmt_num(r["loss_pnl"], html=True), st_num),
                    Paragraph(_fmt_num(r["profit_cnt"], zero_as_dash=True), st_num),
                    Paragraph(_fmt_pct_int(r["profit_cnt"], t_cnt), st_num),
                    Paragraph(_fmt_num(r["profit_pnl"], html=True), st_num),
                    Paragraph(_fmt_num(t_cnt, zero_as_dash=True), st_num),
                    Paragraph(_fmt_pct_int(t_cnt, grand_tot_cnt), st_num),
                    Paragraph(_fmt_num(r["total_pnl"], html=True), st_num),
                    Paragraph(_fmt_num(r["avg_spd"], zero_as_dash=True), st_num),
                ]
            )
        data.append(
            [
                Paragraph("<b>TOTAL</b>", st_hdr),
                Paragraph(f"<b>{grand_loss_cnt:,}</b>", st_num),
                Paragraph(f"<b>{_fmt_pct_int(grand_loss_cnt, grand_tot_cnt)}</b>", st_num),
                Paragraph(f"<b>{_fmt_num(grand_loss_pnl, html=True)}</b>", st_num),
                Paragraph(f"<b>{grand_prof_cnt:,}</b>", st_num),
                Paragraph(f"<b>{_fmt_pct_int(grand_prof_cnt, grand_tot_cnt)}</b>", st_num),
                Paragraph(f"<b>{_fmt_num(grand_prof_pnl, html=True)}</b>", st_num),
                Paragraph(f"<b>{grand_tot_cnt:,}</b>", st_num),
                Paragraph("<b>100%</b>" if grand_tot_cnt else "-", st_num),
                Paragraph(f"<b>{_fmt_num(grand_tot_pnl, html=True)}</b>", st_num),
                Paragraph(f"<b>{_fmt_num(grand_spd)}</b>" if grand_spd is not None else "", st_num),
            ]
        )
    else:
        col_w = [
            avail_w * 0.24,  # Group
            avail_w * 0.08, avail_w * 0.14,  # LOSS
            avail_w * 0.08, avail_w * 0.14,  # PROFIT
            avail_w * 0.08, avail_w * 0.14,  # TOTAL
            avail_w * 0.10,  # SPD
        ]
        data = [
            [
                Paragraph(group_label, st_hdr),
                Paragraph("LOSS", st_hdr), "",
                Paragraph("PROFIT", st_hdr), "",
                Paragraph("TOTAL", st_hdr), "",
                Paragraph("SPD", st_hdr),
            ],
            [
                "",
                Paragraph("JML TOKO", st_hdr), Paragraph("PNL OPR", st_hdr),
                Paragraph("JML TOKO", st_hdr), Paragraph("PNL OPR", st_hdr),
                Paragraph("JML TOKO", st_hdr), Paragraph("PNL OPR", st_hdr),
                "",
            ],
        ]
        spans = [
            ("SPAN", (0, 0), (0, 1)),
            ("SPAN", (1, 0), (2, 0)),
            ("SPAN", (3, 0), (4, 0)),
            ("SPAN", (5, 0), (6, 0)),
            ("SPAN", (7, 0), (7, 1)),
        ]
        for r in rows:
            data.append(
                [
                    Paragraph(r["group"], st_cell),
                    Paragraph(_fmt_num(r["loss_cnt"], zero_as_dash=True), st_num),
                    Paragraph(_fmt_num(r["loss_pnl"], html=True), st_num),
                    Paragraph(_fmt_num(r["profit_cnt"], zero_as_dash=True), st_num),
                    Paragraph(_fmt_num(r["profit_pnl"], html=True), st_num),
                    Paragraph(_fmt_num(r["total_cnt"], zero_as_dash=True), st_num),
                    Paragraph(_fmt_num(r["total_pnl"], html=True), st_num),
                    Paragraph(_fmt_num(r["avg_spd"], zero_as_dash=True), st_num),
                ]
            )
        data.append(
            [
                Paragraph("<b>TOTAL</b>", st_hdr),
                Paragraph(f"<b>{grand_loss_cnt:,}</b>", st_num),
                Paragraph(f"<b>{_fmt_num(grand_loss_pnl, html=True)}</b>", st_num),
                Paragraph(f"<b>{grand_prof_cnt:,}</b>", st_num),
                Paragraph(f"<b>{_fmt_num(grand_prof_pnl, html=True)}</b>", st_num),
                Paragraph(f"<b>{grand_tot_cnt:,}</b>", st_num),
                Paragraph(f"<b>{_fmt_num(grand_tot_pnl, html=True)}</b>", st_num),
                Paragraph(f"<b>{_fmt_num(grand_spd)}</b>" if grand_spd is not None else "", st_num),
            ]
        )

    tbl = Table(data, colWidths=col_w, repeatRows=2)
    style_cmds = [
        *spans,
        ("BACKGROUND", (0, 0), (-1, 1), CLR_HDR),
        ("BACKGROUND", (0, 2), (-1, -2), colors.white),
        ("BACKGROUND", (0, -1), (-1, -1), CLR_TOTAL),
        ("GRID", (0, 0), (-1, -1), 0.7, colors.black),
        ("BOX", (0, 0), (-1, -1), 1.2, colors.black),
        ("LINEBELOW", (0, 1), (-1, 1), 1.1, colors.black),
        ("LINEABOVE", (0, -1), (-1, -1), 1.1, colors.black),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("FONTSIZE", (0, 0), (-1, -1), font_size),
        ("TOPPADDING", (0, 0), (-1, 1), pad_v + 2.0),
        ("BOTTOMPADDING", (0, 0), (-1, 1), pad_v + 2.0),
        ("TOPPADDING", (0, 2), (-1, -1), pad_v + 1.0),
        ("BOTTOMPADDING", (0, 2), (-1, -1), pad_v + 1.0),
        ("LEFTPADDING", (0, 0), (-1, -1), 4),
        ("RIGHTPADDING", (0, 0), (-1, -1), 4),
    ]
    tbl.setStyle(TableStyle(style_cmds))
    return tbl


def _make_perf_table(
    group_label: str,
    rows: list[dict],
    labels: dict[str, str],
    avail_w: float,
    st_hdr: ParagraphStyle,
    st_cell: ParagraphStyle,
    st_num: ParagraphStyle,
    deviasi_yoy_label: str = "DEVIASI YoY",
    font_size: float = 7.4,
    pad_v: float = 2.6,
) -> Table:
    col_w = [
        avail_w * 0.21,  # Group
        avail_w * 0.08,  # Jumlah Toko
        avail_w * 0.12,  # Prev 3
        avail_w * 0.12,  # Curr 3
        avail_w * 0.11,  # Deviasi
        avail_w * 0.12,  # Prev 6
        avail_w * 0.12,  # Curr 6
        avail_w * 0.12,  # Deviasi YoY
    ]
    data = [
        [
            Paragraph(group_label, st_hdr),
            Paragraph("JUMLAH<br/>TOKO", st_hdr),
            Paragraph(labels["prev3"], st_hdr),
            Paragraph(labels["curr3"], st_hdr),
            Paragraph("DEVIASI", st_hdr),
            Paragraph(labels["prev6"], st_hdr),
            Paragraph(labels["curr6"], st_hdr),
            Paragraph(deviasi_yoy_label, st_hdr),
        ]
    ]
    tot_cnt = tot_p3 = tot_c3 = tot_p6 = tot_c6 = 0.0
    for r in rows:
        p3, c3 = r["prev3"], r["curr3"]
        p6, c6 = r["prev6"], r["curr6"]
        dev1 = (c3 - p3) if (c3 is not None and p3 is not None) else None
        dev2 = (c6 - p6) if (c6 is not None and p6 is not None) else None
        tot_cnt += r["total_cnt"]
        tot_p3 += p3 or 0.0
        tot_c3 += c3 or 0.0
        tot_p6 += p6 or 0.0
        tot_c6 += c6 or 0.0
        data.append(
            [
                Paragraph(r["group"], st_cell),
                Paragraph(_fmt_num(r["total_cnt"], zero_as_dash=True), st_num),
                Paragraph(_fmt_num(p3, html=True), st_num),
                Paragraph(_fmt_num(c3, html=True), st_num),
                Paragraph(_fmt_num(dev1, html=True), st_num),
                Paragraph(_fmt_num(p6, html=True), st_num),
                Paragraph(_fmt_num(c6, html=True), st_num),
                Paragraph(_fmt_num(dev2, html=True), st_num),
            ]
        )

    data.append(
        [
            Paragraph("<b>TOTAL</b>", st_hdr),
            Paragraph(f"<b>{int(tot_cnt):,}</b>", st_num),
            Paragraph(f"<b>{_fmt_num(tot_p3, html=True)}</b>", st_num),
            Paragraph(f"<b>{_fmt_num(tot_c3, html=True)}</b>", st_num),
            Paragraph(f"<b>{_fmt_num(tot_c3 - tot_p3, html=True)}</b>", st_num),
            Paragraph(f"<b>{_fmt_num(tot_p6, html=True)}</b>", st_num),
            Paragraph(f"<b>{_fmt_num(tot_c6, html=True)}</b>", st_num),
            Paragraph(f"<b>{_fmt_num(tot_c6 - tot_p6, html=True)}</b>", st_num),
        ]
    )
    tbl = Table(data, colWidths=col_w, repeatRows=1)
    tbl.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), CLR_HDR),
                ("BACKGROUND", (0, 1), (-1, -2), colors.white),
                ("BACKGROUND", (0, -1), (-1, -1), CLR_TOTAL),
                ("GRID", (0, 0), (-1, -1), 0.7, colors.black),
                ("BOX", (0, 0), (-1, -1), 1.2, colors.black),
                ("LINEBELOW", (0, 0), (-1, 0), 1.1, colors.black),
                ("LINEABOVE", (0, -1), (-1, -1), 1.1, colors.black),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("FONTSIZE", (0, 0), (-1, -1), font_size),
                ("TOPPADDING", (0, 0), (-1, 0), pad_v + 2.0),
                ("BOTTOMPADDING", (0, 0), (-1, 0), pad_v + 2.0),
                ("TOPPADDING", (0, 1), (-1, -1), pad_v + 1.0),
                ("BOTTOMPADDING", (0, 1), (-1, -1), pad_v + 1.0),
                ("LEFTPADDING", (0, 0), (-1, -1), 4),
                ("RIGHTPADDING", (0, 0), (-1, -1), 4),
            ]
        )
    )
    return tbl


def _build_loss_profit_pie_png(title: str, loss_c: int, profit_c: int) -> io.BytesIO:
    total = loss_c + profit_c
    fig, ax = plt.subplots(figsize=(4.4, 3.8), dpi=150)

    if total <= 0:
        ax.set_aspect('equal')
        ax.pie([1], colors=["#E2E8F0"], startangle=90)
        ax.text(0, 0, "No Data", ha="center", va="center", fontsize=10, color="#64748B")
    else:
        vals = []
        clrs = []
        if loss_c > 0:
            vals.append(loss_c)
            clrs.append(CLR_PIE_LOSS)
        if profit_c > 0:
            vals.append(profit_c)
            clrs.append(CLR_PIE_PROFIT)

        def _autopct(pct):
            cnt = int(round(pct * total / 100.0))
            return f"{cnt} ({pct:.1f}%)"

        ax.pie(
            vals,
            colors=clrs,
            startangle=90,
            counterclock=False,
            autopct=_autopct,
            pctdistance=0.55,
            textprops={"fontsize": 9.5, "color": "white", "fontweight": "bold"},
        )

    ax.set_title(title, fontsize=11.5, fontweight="bold", color="#0F172A", pad=4)

    # Legend horizontal di bawah pie
    handles = [
        plt.Line2D([0], [0], marker="o", color="w", label="JUMLAH TOKO LOSS", markerfacecolor=CLR_PIE_LOSS, markersize=6),
        plt.Line2D([0], [0], marker="o", color="w", label="JUMLAH TOKO PROFIT", markerfacecolor=CLR_PIE_PROFIT, markersize=6),
    ]
    ax.legend(
        handles=handles,
        loc="upper center",
        bbox_to_anchor=(0.5, 0.02),
        ncol=2,
        frameon=False,
        fontsize=7.8,
        handletextpad=0.2,
        columnspacing=0.6,
    )

    fig.tight_layout()
    buf = io.BytesIO()
    fig.savefig(buf, format="png", bbox_inches="tight")
    plt.close(fig)
    buf.seek(0)
    return buf


def export_war_room_branch_xlsx(branch_session: WarRoomBranchSession) -> tuple[str, bytes]:
    session = branch_session.session
    stores = list(branch_session.stores.using("master_toko_db").order_by("kdtk"))

    wb = Workbook()
    ws = wb.active
    ws.title = f"WR {branch_session.cabang}"

    headers = [
        "REGION",
        "CABANG",
        "KDTK",
        "NAMA TOKO",
        "TGL GO",
        "DOMAIN",
        "TIPE TOKO",
        "KOTA/KAB",
        "SPDRAB",
        "SPD",
        "PNL",
        "STATUS PNL",
        "STATUS INPUT",
        "KOMPETITOR",
        "JARAK (M)",
        "EST SPD KOMPETITOR",
        "EVALUASI",
    ]
    fill_hdr = PatternFill(start_color="9BC2E6", end_color="9BC2E6", fill_type="solid")
    font_hdr = Font(name="Calibri", size=10, bold=True, color="000000")
    thin = Side(style="thin", color="000000")
    border_all = Border(left=thin, right=thin, top=thin, bottom=thin)

    for col_i, h in enumerate(headers, start=1):
        c = ws.cell(row=1, column=col_i, value=h)
        c.fill = fill_hdr
        c.font = font_hdr
        c.alignment = Alignment(horizontal="center")
        c.border = border_all

    for r_i, s in enumerate(stores, start=2):
        vals = [
            session.region,
            branch_session.cabang,
            s.kdtk,
            s.nama_toko,
            s.tgl_go.strftime("%Y-%m-%d") if s.tgl_go else "-",
            _get_upper(s, "domain"),
            _get_upper(s, "tipe_toko", "tipe"),
            _get_upper(s, "kota", "kota_kabupaten", "kabupaten"),
            float(s.spdrab) if s.spdrab is not None else 0,
            float(s.spd) if s.spd is not None else 0,
            float(s.pnl) if s.pnl is not None else 0,
            "PROFIT" if _is_profit(s) else "LOSS",
            s.status,
            s.nama_kompetitor or "-",
            s.jarak_kompetitor_m if s.jarak_kompetitor_m is not None else "-",
            float(s.est_spd_kompetitor) if s.est_spd_kompetitor is not None else "-",
            s.evaluasi or "-",
        ]
        for col_i, v in enumerate(vals, start=1):
            c = ws.cell(row=r_i, column=col_i, value=v)
            c.border = border_all
            if col_i in (9, 10, 11, 16) and isinstance(v, (int, float)):
                c.number_format = "_(#,##0_);[Red](#,##0)"

    out = io.BytesIO()
    wb.save(out)
    filename = f"WarRoom_{session.region}_{branch_session.cabang}_{session.publish_date:%Y%m%d}.xlsx"
    return filename, out.getvalue()


def export_war_room_branch_pdf(branch_session: WarRoomBranchSession) -> tuple[str, bytes]:
    session = branch_session.session
    selected_stores = list(branch_session.stores.using("master_toko_db").order_by("kdtk"))
    store_extras = _fetch_selected_store_extras([s.kdtk for s in selected_stores], session.periode_pnl)
    active_stores = _fetch_active_branch_stores(
        branch_session.cabang,
        session.periode_spd_monthly,
        session.periode_pnl,
    )
    labels = _period_labels(session.periode_pnl)

    buf = io.BytesIO()
    margin = 14 * mm
    page_w, _ = landscape(A4)
    avail_w = page_w - 2 * margin

    doc = SimpleDocTemplate(
        buf,
        pagesize=landscape(A4),
        leftMargin=margin,
        rightMargin=margin,
        topMargin=11 * mm,
        bottomMargin=11 * mm,
        title=f"WORST LR OPR - CABANG {branch_session.cabang}",
    )

    styles = getSampleStyleSheet()
    st_cover_title = ParagraphStyle(
        "WRCoverTitle",
        fontName="Helvetica-Bold",
        fontSize=44,
        leading=50,
        alignment=2,
        textColor=colors.HexColor("#111827"),
        spaceAfter=14,
    )
    st_cover_sub = ParagraphStyle(
        "WRCoverSub",
        fontName="Helvetica-Bold",
        fontSize=24,
        leading=28,
        alignment=2,
        textColor=colors.HexColor("#111827"),
        spaceAfter=30,
    )
    st_cover_by = ParagraphStyle(
        "WRCoverBy",
        fontName="Helvetica-Bold",
        fontSize=12,
        alignment=2,
        textColor=colors.HexColor("#111827"),
    )
    st_page_title = ParagraphStyle(
        "WRPageTitle",
        fontName="Helvetica-Bold",
        fontSize=20,
        leading=24,
        textColor=colors.HexColor("#111827"),
        spaceAfter=8,
    )
    st_page_subtitle = ParagraphStyle(
        "WRPageSubTitle",
        fontName="Helvetica-Bold",
        fontSize=14,
        leading=18,
        textColor=colors.HexColor("#111827"),
        spaceAfter=10,
    )
    st_hdr = ParagraphStyle(
        "WRHdr",
        fontName="Helvetica-Bold",
        fontSize=9.2,
        leading=11,
        alignment=1,
        textColor=colors.black,
    )
    st_cell = ParagraphStyle(
        "WRCell",
        fontName="Helvetica",
        fontSize=9.1,
        leading=10.8,
        alignment=0,
        textColor=colors.black,
    )
    st_num = ParagraphStyle(
        "WRNum",
        fontName="Helvetica",
        fontSize=9.1,
        leading=10.8,
        alignment=2,
        textColor=colors.black,
    )
    st_card_lbl = ParagraphStyle(
        "WRCardLbl",
        fontName="Helvetica-Bold",
        fontSize=8.0,
        alignment=1,
        textColor=colors.black,
    )
    st_card_val = ParagraphStyle(
        "WRCardVal",
        fontName="Helvetica-Bold",
        fontSize=8.0,
        alignment=1,
        textColor=colors.black,
    )
    st_comp_info = ParagraphStyle(
        "WRCompInfo",
        fontName="Helvetica-Bold",
        fontSize=10.5,
        leading=14,
        alignment=1,
        textColor=colors.black,
    )
    st_eval_hdr = ParagraphStyle(
        "WREvalHdr",
        fontName="Helvetica-Bold",
        fontSize=11.0,
        leading=14,
        textColor=colors.black,
        spaceBefore=6,
        spaceAfter=3,
    )
    st_eval_body = ParagraphStyle(
        "WREvalBody",
        fontName="Helvetica-Bold",
        fontSize=10.0,
        leading=14,
        textColor=colors.black,
    )

    story = []

    # 1. PAGE 1: COVER
    story.append(Spacer(1, 72 * mm))
    story.append(Paragraph("WORST LR OPR", st_cover_title))
    story.append(Paragraph(f"CABANG {branch_session.cabang}", st_cover_sub))
    story.append(Spacer(1, 18 * mm))
    story.append(Paragraph("By Location", st_cover_by))

    # 2. PAGE 2: PNL OPR By Domain
    story.append(PageBreak())
    story.append(Paragraph("PNL OPR By Domain", st_page_title))
    domain_rows = _aggregate_loss_profit(active_stores, lambda s: _get_upper(s, "domain"), ordered_keys=DEFAULT_DOMAINS)
    story.append(
        _make_loss_profit_table(
            "DOMAIN",
            domain_rows,
            avail_w,
            st_hdr,
            st_cell,
            st_num,
            include_pct=False,
            show_total_spd=False,
            font_size=6.8,
            pad_v=1.8,
        )
    )

    # 3. PAGE 3: Performance By Domain
    story.append(PageBreak())
    story.append(Paragraph("Performance By Domain", st_page_title))
    story.append(
        _make_perf_table(
            "DOMAIN",
            domain_rows,
            labels,
            avail_w,
            st_hdr,
            st_cell,
            st_num,
            deviasi_yoy_label="DEVIASI YoY",
            font_size=6.8,
            pad_v=1.8,
        )
    )

    # 4. PAGE 4: Performance By Tipe Toko + 4 Pie Charts
    story.append(PageBreak())
    story.append(Paragraph("Performance By Tipe Toko", st_page_title))
    tipe_rows = _aggregate_loss_profit(
        active_stores,
        lambda s: _get_upper(s, "tipe_toko", "tipe"),
        ordered_keys=TARGET_TIPE_TOKO,
    )
    story.append(
        _make_loss_profit_table(
            "TIPE TOKO",
            tipe_rows,
            avail_w,
            st_hdr,
            st_cell,
            st_num,
            include_pct=True,
            show_total_spd=False,
            font_size=7.6,
            pad_v=3.0,
        )
    )
    story.append(Spacer(1, 14 * mm))

    active_pie_rows = [r for r in tipe_rows if r["total_cnt"] > 0]
    if active_pie_rows:
        n_pies = len(active_pie_rows)
        pie_w = avail_w / float(n_pies)
        pie_cells = []
        for r in active_pie_rows:
            p_buf = _build_loss_profit_pie_png(r["group"], r["loss_cnt"], r["profit_cnt"])
            pie_cells.append(RLImage(p_buf, width=min(pie_w - 4 * mm, 64 * mm), height=68 * mm))
        pie_grid = Table([pie_cells], colWidths=[pie_w] * n_pies)
        pie_grid.setStyle(TableStyle([("ALIGN", (0, 0), (-1, -1), "CENTER"), ("VALIGN", (0, 0), (-1, -1), "MIDDLE")]))
        story.append(pie_grid)

    # 5. PAGE 5: PNL OPR By Tipe Toko
    story.append(PageBreak())
    story.append(Paragraph("PNL OPR By Tipe Toko", st_page_title))
    story.append(Spacer(1, 16 * mm))
    story.append(
        _make_perf_table(
            "TIPE TOKO",
            tipe_rows,
            labels,
            avail_w,
            st_hdr,
            st_cell,
            st_num,
            deviasi_yoy_label="DEVIASI",
            font_size=8.0,
            pad_v=4.0,
        )
    )

    # 6. PAGE 6: Performance By Kota
    story.append(PageBreak())
    story.append(Paragraph("Performance By Kota", st_page_title))
    story.append(Spacer(1, 16 * mm))
    kota_rows = _aggregate_loss_profit(active_stores, lambda s: _get_upper(s, "kota", "kota_kabupaten", "kabupaten"))
    story.append(
        _make_loss_profit_table(
            "KOTA / KAB",
            kota_rows,
            avail_w,
            st_hdr,
            st_cell,
            st_num,
            include_pct=False,
            show_total_spd=True,
            font_size=8.0,
            pad_v=4.0,
        )
    )

    # 7. PAGE 7: PNL OPR By Kota
    story.append(PageBreak())
    story.append(Paragraph("PNL OPR By Kota", st_page_title))
    story.append(Spacer(1, 16 * mm))
    story.append(
        _make_perf_table(
            "KOTA / KAB",
            kota_rows,
            labels,
            avail_w,
            st_hdr,
            st_cell,
            st_num,
            deviasi_yoy_label="DEVIASI YoY",
            font_size=8.0,
            pad_v=4.0,
        )
    )

    # 8-12. PAGE 8 s/d 12: Performance By Kota per Tipe Toko
    all_kotas = sorted({r["group"] for r in kota_rows})
    for tipe_lbl in TARGET_TIPE_TOKO:
        story.append(PageBreak())
        story.append(Paragraph("Performance By Kota", st_page_title))
        display_tipe = "Standard" if tipe_lbl == "STANDARD" else tipe_lbl
        story.append(Paragraph(f"Tipe Toko {display_tipe}", st_page_subtitle))
        story.append(Spacer(1, 10 * mm))

        subset = [s for s in active_stores if _get_upper(s, "tipe_toko", "tipe") == tipe_lbl]
        sub_rows = _aggregate_loss_profit(
            subset,
            lambda s: _get_upper(s, "kota", "kota_kabupaten", "kabupaten"),
            ordered_keys=all_kotas,
        )
        story.append(
            _make_loss_profit_table(
                "KOTA / KAB",
                sub_rows,
                avail_w,
                st_hdr,
                st_cell,
                st_num,
                include_pct=False,
                show_total_spd=True,
                font_size=8.0,
                pad_v=4.0,
            )
        )

    # 13+. HASIL INPUTAN CABANG (1 Toko = 1 Halaman)
    left_w = avail_w * 0.55
    right_w = avail_w * 0.45
    gap_w = avail_w * 0.04

    for s in selected_stores:
        story.append(PageBreak())
        story.append(Paragraph(f"{s.kdtk} - {s.nama_toko} ({s.kdtk})", st_page_title))

        toko_bytes = download_war_room_photo(s.foto_toko_path)
        comp_bytes = download_war_room_photo(s.foto_kompetitor_path)

        toko_img = _build_rl_image_from_bytes(toko_bytes, left_w, 108 * mm)
        comp_img = _build_rl_image_from_bytes(comp_bytes, right_w, 64 * mm)

        # Fallback kotak kosong jika foto belum diunggah
        if toko_img is None:
            toko_box = Table(
                [[Paragraph("<font color='#94A3B8'>(Foto Store belum diunggah)</font>", st_card_lbl)]],
                colWidths=[left_w],
                rowHeights=[108 * mm],
            )
            toko_box.setStyle(TableStyle([("BOX", (0, 0), (-1, -1), 0.8, colors.HexColor("#CBD5E1")), ("VALIGN", (0, 0), (-1, -1), "MIDDLE")]))
        else:
            toko_box = Table([[toko_img]], colWidths=[left_w], rowHeights=[108 * mm])
            toko_box.setStyle(TableStyle([("ALIGN", (0, 0), (-1, -1), "CENTER"), ("VALIGN", (0, 0), (-1, -1), "MIDDLE"), ("LEFTPADDING", (0, 0), (-1, -1), 0), ("RIGHTPADDING", (0, 0), (-1, -1), 0), ("TOPPADDING", (0, 0), (-1, -1), 0), ("BOTTOMPADDING", (0, 0), (-1, -1), 0)]))

        # Tabel info 4 kolom (label kuning muda #FFF2CC)
        ext = store_extras.get((s.kdtk or "").strip().upper(), {})
        bentuk_awal = ext.get("bentuk_awal") or _get_str(s, "bentuk_awal", default="-")
        investasi = ext.get("investasi") if ext.get("investasi") is not None else _get_num(s, "investasi")
        harga_sewa = ext.get("harga_sewa") if ext.get("harga_sewa") is not None else _get_num(s, "harga_sewa")
        gps_raw = _get_str(s, "gps", "gps_bulan", default="-")
        gps = f"{gps_raw} BULAN" if gps_raw not in ("-", "") and "BULAN" not in gps_raw.upper() else gps_raw
        sewa_akhir = ext.get("sewa_akhir") or _get_str(s, "sewa_akhir", default="-")
        opr_12_bln = ext.get("opr_12_bln") if ext.get("opr_12_bln") is not None else _get_num(s, "opr_12_bln")

        info_data = [
            [
                Paragraph("LR OPR", st_card_lbl),
                Paragraph(_fmt_num_raw(s.pnl, html=True), st_card_val),
                Paragraph("Bentuk Awal", st_card_lbl),
                Paragraph(bentuk_awal, st_card_val),
            ],
            [
                Paragraph("RAB", st_card_lbl),
                Paragraph(_fmt_num_raw(s.spdrab, html=True), st_card_val),
                Paragraph("SPD", st_card_lbl),
                Paragraph(_fmt_num_raw(s.spd, html=True), st_card_val),
            ],
            [
                Paragraph("Investasi", st_card_lbl),
                Paragraph(_fmt_num_raw(investasi, html=True), st_card_val),
                Paragraph("Harga Sewa", st_card_lbl),
                Paragraph(_fmt_num_raw(harga_sewa, html=True), st_card_val),
            ],
            [
                Paragraph("GPS", st_card_lbl),
                Paragraph(gps, st_card_val),
                Paragraph("Sewa Akhir", st_card_lbl),
                Paragraph(sewa_akhir, st_card_val),
            ],
            [
                Paragraph("OPR 12 BLN", st_card_lbl),
                Paragraph(_fmt_num_raw(opr_12_bln, html=True), st_card_val),
                Paragraph("", st_card_lbl),
                Paragraph("", st_card_val),
            ],
        ]
        info_tbl = Table(info_data, colWidths=[left_w * 0.23, left_w * 0.27, left_w * 0.23, left_w * 0.27])
        info_tbl.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (0, -1), CLR_LBL_YEL),
                    ("BACKGROUND", (2, 0), (2, -1), CLR_LBL_YEL),
                    ("BACKGROUND", (2, 4), (3, 4), colors.white),
                    ("GRID", (0, 0), (-1, -1), 0.8, colors.black),
                    ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                    ("TOPPADDING", (0, 0), (-1, -1), 3.5),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 3.5),
                ]
            )
        )

        left_col = Table([[toko_box], [Spacer(1, 5 * mm)], [info_tbl]], colWidths=[left_w])
        left_col.setStyle(TableStyle([("LEFTPADDING", (0, 0), (-1, -1), 0), ("RIGHTPADDING", (0, 0), (-1, -1), 0), ("TOPPADDING", (0, 0), (-1, -1), 0), ("BOTTOMPADDING", (0, 0), (-1, -1), 0)]))

        # Kolom kanan: Foto kompetitor + teks kompetitor + Evaluasi
        comp_name = (s.nama_kompetitor or "Stand Alone").strip()
        is_stand_alone = comp_name.upper() == "STAND ALONE"

        eval_lines = (s.evaluasi or "-").strip().replace("\n", "<br/>")
        if is_stand_alone:
            blank_box = Table([[""]], colWidths=[right_w], rowHeights=[80 * mm])
            right_col = Table(
                [
                    [blank_box],
                    [Spacer(1, 3 * mm)],
                    [Paragraph("<b><i>STAND ALONE</i></b>", ParagraphStyle("StandAloneTxt", parent=st_comp_info, fontSize=12, leading=16))],
                    [Paragraph("Evaluasi :", st_eval_hdr)],
                    [_make_auto_fit_text_box(s.evaluasi or '-', box_w_pt=right_w, box_h_pt=46 * mm, start_font=8.5, min_font=4.5, bold=True)],
                ],
                colWidths=[right_w],
            )
        else:
            if comp_img is None:
                comp_box = Table(
                    [[Paragraph("<font color='#94A3B8'>(Foto Kompetitor belum diunggah)</font>", st_card_lbl)]],
                    colWidths=[right_w],
                    rowHeights=[80 * mm],
                )
                comp_box.setStyle(TableStyle([("BOX", (0, 0), (-1, -1), 0.8, colors.HexColor("#CBD5E1")), ("VALIGN", (0, 0), (-1, -1), "MIDDLE")]))
            else:
                comp_box = Table([[comp_img]], colWidths=[right_w], rowHeights=[80 * mm])
                comp_box.setStyle(TableStyle([("ALIGN", (0, 0), (-1, -1), "CENTER"), ("VALIGN", (0, 0), (-1, -1), "MIDDLE"), ("LEFTPADDING", (0, 0), (-1, -1), 0), ("RIGHTPADDING", (0, 0), (-1, -1), 0), ("TOPPADDING", (0, 0), (-1, -1), 0), ("BOTTOMPADDING", (0, 0), (-1, -1), 0)]))

            jarak_txt = f"{s.jarak_kompetitor_m} M" if s.jarak_kompetitor_m is not None else "-"
            spd_txt = f"EST SPD {int(round(float(s.est_spd_kompetitor))):,}" if s.est_spd_kompetitor is not None else "EST SPD -"
            comp_text = f"<b>{html.escape(comp_name.upper())}</b><br/>HH100<br/>{jarak_txt}<br/>{spd_txt}"

            right_col = Table(
                [
                    [comp_box],
                    [Spacer(1, 3 * mm)],
                    [Paragraph(comp_text, st_comp_info)],
                    [Paragraph("Evaluasi :", st_eval_hdr)],
                    [_make_auto_fit_text_box(s.evaluasi or '-', box_w_pt=right_w, box_h_pt=46 * mm, start_font=8.5, min_font=4.5, bold=True)],
                ],
                colWidths=[right_w],
            )
        right_col.setStyle(TableStyle([("LEFTPADDING", (0, 0), (-1, -1), 0), ("RIGHTPADDING", (0, 0), (-1, -1), 0), ("TOPPADDING", (0, 0), (-1, -1), 0), ("BOTTOMPADDING", (0, 0), (-1, -1), 0)]))

        layout_tbl = Table([[left_col, "", right_col]], colWidths=[left_w, gap_w, right_w])
        layout_tbl.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("LEFTPADDING", (0, 0), (-1, -1), 0), ("RIGHTPADDING", (0, 0), (-1, -1), 0)]))
        story.append(layout_tbl)

    doc.build(story, onFirstPage=_draw_cover_page, onLaterPages=_draw_content_page)
    filename = f"WarRoom_{session.region}_{branch_session.cabang}_{session.publish_date:%Y%m%d}.pdf"
    return filename, buf.getvalue()