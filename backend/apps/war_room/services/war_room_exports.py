import io
from collections import Counter

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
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

from apps.war_room.models import WarRoomBranchSession
from apps.war_room.services.war_room_storage import download_war_room_photo


def _fmt_num(val, html: bool = False) -> str:
    if val is None:
        return "-"
    rounded = int(round(float(val)))
    formatted = f"{abs(rounded):,}"
    if rounded < 0:
        return f'<font color="#DC2626">({formatted})</font>' if html else f"({formatted})"
    return formatted


def _fmt_pct(spd, spdrab) -> str:
    if spd is None or spdrab is None or float(spdrab) == 0:
        return "-"
    return f"{(float(spd) / float(spdrab)) * 100:.2f}%"


def _build_rl_image_from_bytes(img_bytes: bytes | None, max_w_pt: float, max_h_pt: float):
    """Konversi bytes JPEG/PNG menjadi ReportLab Image proporsional (anti gepeng)."""
    if not img_bytes:
        return None
    try:
        pil_img = PILImage.open(io.BytesIO(img_bytes))
        w, h = pil_img.size
        if w <= 0 or h <= 0:
            return None
        scale = min(max_w_pt / float(w), max_h_pt / float(h))
        return RLImage(io.BytesIO(img_bytes), width=w * scale, height=h * scale)
    except Exception:
        return None


def _draw_cover_bg(canvas, doc):
    """Render latar dark navy khusus halaman 1 (Cover) A4 Landscape."""
    if doc.page == 1:
        canvas.saveState()
        w, h = landscape(A4)
        canvas.setFillColor(colors.HexColor("#0F172A"))
        canvas.rect(0, 0, w, h, stroke=0, fill=1)
        canvas.setFillColor(colors.HexColor("#38BDF8"))
        canvas.rect(0, h - 6 * mm, w, 6 * mm, stroke=0, fill=1)
        canvas.setFillColor(colors.HexColor("#004E8A"))
        canvas.rect(0, 0, w, 18 * mm, stroke=0, fill=1)
        canvas.restoreState()


def _build_pie_chart_png(title: str, counts: dict[str, int]) -> io.BytesIO:
    labels = list(counts.keys()) or ["No Data"]
    sizes = list(counts.values()) or [1]
    palette = ["#0066B3", "#E73F1E", "#F9B637", "#10B981", "#6366F1", "#64748B"]

    fig, ax = plt.subplots(figsize=(4.4, 3.0), dpi=150)
    ax.pie(
        sizes,
        labels=labels,
        autopct="%1.2f%%",
        startangle=140,
        colors=palette[: len(labels)],
        textprops={"fontsize": 8},
    )
    ax.set_title(title, fontsize=10, fontweight="bold", color="#0F172A")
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
        "SPDRAB",
        "SPD",
        "% ACH",
        "PNL",
        "STATUS INPUT",
        "KOMPETITOR",
        "JARAK (M)",
        "EST SPD KOMPETITOR",
        "EVALUASI",
    ]
    fill_hdr = PatternFill(start_color="0066B3", end_color="0066B3", fill_type="solid")
    font_hdr = Font(name="Calibri", size=10, bold=True, color="FFFFFF")
    thin = Side(style="thin", color="CBD5E1")
    border_all = Border(left=thin, right=thin, top=thin, bottom=thin)

    for col_i, h in enumerate(headers, start=1):
        c = ws.cell(row=1, column=col_i, value=h)
        c.fill = fill_hdr
        c.font = font_hdr
        c.alignment = Alignment(horizontal="center")
        c.border = border_all

    for r_i, s in enumerate(stores, start=2):
        pct_val = (
            float(s.spd) / float(s.spdrab)
            if s.spd is not None and s.spdrab not in (None, 0)
            else None
        )
        vals = [
            session.region,
            branch_session.cabang,
            s.kdtk,
            s.nama_toko,
            s.tgl_go.strftime("%Y-%m-%d") if s.tgl_go else "-",
            float(s.spdrab) if s.spdrab is not None else 0,
            float(s.spd) if s.spd is not None else 0,
            pct_val if pct_val is not None else "-",
            float(s.pnl) if s.pnl is not None else 0,
            s.status,
            s.nama_kompetitor or "-",
            s.jarak_kompetitor_m if s.jarak_kompetitor_m is not None else "-",
            float(s.est_spd_kompetitor) if s.est_spd_kompetitor is not None else "-",
            s.evaluasi or "-",
        ]
        for col_i, v in enumerate(vals, start=1):
            c = ws.cell(row=r_i, column=col_i, value=v)
            c.border = border_all
            if col_i in (6, 7, 9, 13) and isinstance(v, (int, float)):
                c.number_format = "_(#,##0_);[Red](#,##0)"
            elif col_i == 8 and isinstance(v, (int, float)):
                c.number_format = "0.00%"

    out = io.BytesIO()
    wb.save(out)
    filename = f"WarRoom_{session.region}_{branch_session.cabang}_{session.publish_date:%Y%m%d}.xlsx"
    return filename, out.getvalue()


def export_war_room_branch_pdf(branch_session: WarRoomBranchSession) -> tuple[str, bytes]:
    session = branch_session.session
    stores = list(branch_session.stores.using("master_toko_db").order_by("kdtk"))

    buf = io.BytesIO()
    margin = 12 * mm
    page_w, _ = landscape(A4)
    avail_w = page_w - 2 * margin

    doc = SimpleDocTemplate(
        buf,
        pagesize=landscape(A4),
        leftMargin=margin,
        rightMargin=margin,
        topMargin=margin,
        bottomMargin=margin,
        title=f"War Room {session.region} - {branch_session.cabang}",
    )

    styles = getSampleStyleSheet()
    st_cover_kicker = ParagraphStyle(
        "WRCoverKicker",
        fontName="Helvetica-Bold",
        fontSize=11,
        textColor=colors.HexColor("#7DD3FC"),
        spaceAfter=10,
    )
    st_cover_title = ParagraphStyle(
        "WRCoverTitle",
        fontName="Helvetica-Bold",
        fontSize=30,
        textColor=colors.white,
        leading=36,
        spaceAfter=10,
    )
    st_cover_sub = ParagraphStyle(
        "WRCoverSub",
        fontName="Helvetica",
        fontSize=13,
        textColor=colors.HexColor("#E2E8F0"),
        leading=19,
    )
    st_title = ParagraphStyle(
        "WRTitle",
        parent=styles["Heading2"],
        fontName="Helvetica-Bold",
        fontSize=13,
        textColor=colors.HexColor("#0F172A"),
        spaceAfter=4,
    )
    st_meta = ParagraphStyle(
        "WRMeta",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=8.5,
        textColor=colors.HexColor("#475569"),
        spaceAfter=6,
    )
    st_body = ParagraphStyle(
        "WRBody",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=8.5,
        textColor=colors.HexColor("#1E293B"),
        leading=12.5,
    )
    st_num = ParagraphStyle("WRNum", parent=st_body, fontSize=8.2, alignment=2)
    st_kpi_lbl = ParagraphStyle(
        "WRKpiLbl", fontName="Helvetica-Bold", fontSize=7, textColor=colors.HexColor("#64748B"), alignment=1
    )
    st_kpi_val = ParagraphStyle(
        "WRKpiVal", fontName="Helvetica-Bold", fontSize=11, textColor=colors.HexColor("#0F172A"), alignment=1
    )

    story = []

    # Slide 1: Cover Deck A4 Landscape
    story.append(Spacer(1, 38 * mm))
    story.append(Paragraph(f"LOCATION INTELLIGENCE  •  WEEKLY WAR ROOM  •  {session.region}", st_cover_kicker))
    story.append(Paragraph(f"CABANG {branch_session.cabang}", st_cover_title))
    story.append(
        Paragraph(
            f"Tanggal Publish: <b>{session.publish_date:%d %b %Y}</b><br/>"
            f"Periode SPD: <b>{session.periode_spd_monthly:%b %Y}</b>  &nbsp;|&nbsp;  "
            f"Periode PNL: <b>{session.periode_pnl:%b %Y}</b><br/>"
            f"Jumlah Toko Lampiran: <b>{len(stores)} Toko</b>  &nbsp;|&nbsp;  "
            f"Status Sesi: <b>{branch_session.status}</b>",
            st_cover_sub,
        )
    )

    # Slide 2: Ringkasan Store List
    story.append(PageBreak())
    story.append(Paragraph(f"RINGKASAN WAR ROOM STORE LIST — {branch_session.cabang}", st_title))
    story.append(
        Paragraph(
            f"Region: {session.region}  |  SPD: {session.periode_spd_monthly:%b %Y}  |  PNL: {session.periode_pnl:%b %Y}",
            st_meta,
        )
    )
    tbl_data = [["No", "KDTK", "Nama Toko", "Tgl GO", "SPDRAB", "SPD", "% ACH", "PNL", "Status"]]
    for idx, s in enumerate(stores, start=1):
        tbl_data.append(
            [
                str(idx),
                s.kdtk,
                s.nama_toko,
                s.tgl_go.strftime("%d %b %Y") if s.tgl_go else "-",
                Paragraph(_fmt_num(s.spdrab, html=True), st_num),
                Paragraph(_fmt_num(s.spd, html=True), st_num),
                Paragraph(_fmt_pct(s.spd, s.spdrab), st_num),
                Paragraph(_fmt_num(s.pnl, html=True), st_num),
                s.status,
            ]
        )
    tbl = Table(
        tbl_data,
        colWidths=[11 * mm, 22 * mm, 68 * mm, 24 * mm, 29 * mm, 29 * mm, 22 * mm, 31 * mm, 34 * mm],
        repeatRows=1,
    )
    tbl.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0066B3")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 8.2),
                ("ALIGN", (0, 0), (1, -1), "CENTER"),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#CBD5E1")),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F8FAFC")]),
                ("TOPPADDING", (0, 0), (-1, -1), 4),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ]
        )
    )
    story.append(tbl)

    # Slide 3: Pie Chart Distribusi Status Input
    story.append(PageBreak())
    story.append(Paragraph(f"ANALITIK PROGRES INPUT CABANG — {branch_session.cabang}", st_title))
    status_counts = dict(Counter(s.status for s in stores))
    pie_buf = _build_pie_chart_png(f"Status Input ({len(stores)} Toko)", status_counts)
    story.append(Spacer(1, 10 * mm))
    story.append(RLImage(pie_buf, width=145 * mm, height=98 * mm))

    # Slide 4+: Lampiran per Toko (1 Toko = 1 Halaman A4 Landscape) dengan Foto Asli Supabase
    photo_box_w = (avail_w - 6 * mm) / 2.0
    photo_box_h = 84 * mm

    for idx, s in enumerate(stores, start=1):
        story.append(PageBreak())
        story.append(
            Paragraph(
                f"LAMPIRAN {idx}: {s.kdtk} — {s.nama_toko}  ({branch_session.cabang})",
                st_title,
            )
        )
        story.append(
            Paragraph(
                f"Region: <b>{session.region}</b>  |  Tgl GO: <b>{s.tgl_go.strftime('%d %b %Y') if s.tgl_go else '-'}</b>  |  "
                f"Kompetitor: <b>{s.nama_kompetitor or '-'}</b> "
                f"({s.jarak_kompetitor_m or '-'} m, Est. SPD: {_fmt_num(s.est_spd_kompetitor, html=True)})",
                st_meta,
            )
        )

        # Strip 5 Metrik KPI
        kpi_data = [
            [
                Paragraph("SPD RAB", st_kpi_lbl),
                Paragraph("SPD ACTUAL", st_kpi_lbl),
                Paragraph("% ACHIEVEMENT", st_kpi_lbl),
                Paragraph("PNL", st_kpi_lbl),
                Paragraph("STATUS INPUT", st_kpi_lbl),
            ],
            [
                Paragraph(_fmt_num(s.spdrab, html=True), st_kpi_val),
                Paragraph(_fmt_num(s.spd, html=True), st_kpi_val),
                Paragraph(_fmt_pct(s.spd, s.spdrab), st_kpi_val),
                Paragraph(_fmt_num(s.pnl, html=True), st_kpi_val),
                Paragraph(s.status, st_kpi_val),
            ],
        ]
        kpi_tbl = Table(kpi_data, colWidths=[avail_w / 5.0] * 5)
        kpi_tbl.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#F8FAFC")),
                    ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
                    ("TOPPADDING", (0, 0), (-1, -1), 4),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
                ]
            )
        )
        story.append(kpi_tbl)
        story.append(Spacer(1, 4 * mm))

        # Dual Photo Asli: KIRI Kompetitor (blank jika kosong), KANAN Foto Toko
        comp_bytes = download_war_room_photo(s.foto_kompetitor_path)
        toko_bytes = download_war_room_photo(s.foto_toko_path)
        comp_img = _build_rl_image_from_bytes(comp_bytes, photo_box_w - 8, photo_box_h - 8)
        toko_img = _build_rl_image_from_bytes(toko_bytes, photo_box_w - 8, photo_box_h - 8)

        left_cell = comp_img if comp_img is not None else Paragraph(
            "<font color='#94A3B8'>(Tidak ada foto kompetitor)</font>",
            ParagraphStyle("EmptyPic", parent=st_body, alignment=1),
        )
        right_cell = toko_img if toko_img is not None else Paragraph(
            "<font color='#94A3B8'>(Foto toko belum diunggah)</font>",
            ParagraphStyle("EmptyPic2", parent=st_body, alignment=1),
        )

        photo_tbl = Table(
            [
                [
                    Paragraph("<b>FOTO KOMPETITOR (KIRI)</b>", st_kpi_lbl),
                    Paragraph("<b>FOTO TOKO (KANAN)</b>", st_kpi_lbl),
                ],
                [left_cell, right_cell],
            ],
            colWidths=[photo_box_w, photo_box_w],
            rowHeights=[7 * mm, photo_box_h],
        )
        photo_tbl.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (0, 0), colors.HexColor("#F1F5F9")),
                    ("BACKGROUND", (1, 0), (1, 0), colors.HexColor("#EFF6FF")),
                    ("GRID", (0, 0), (-1, -1), 0.6, colors.HexColor("#CBD5E1")),
                    ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                    ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                    ("TOPPADDING", (0, 1), (-1, 1), 3),
                    ("BOTTOMPADDING", (0, 1), (-1, 1), 3),
                ]
            )
        )
        story.append(photo_tbl)
        story.append(Spacer(1, 4 * mm))

        # Kotak Evaluasi & Action Plan Cabang
        eval_text = (s.evaluasi or "-").replace("\n", "<br/>")
        eval_tbl = Table(
            [
                [Paragraph("<b>ANALISA PERMASALAHAN &amp; ACTION PLAN CABANG</b>", st_body)],
                [Paragraph(eval_text, st_body)],
            ],
            colWidths=[avail_w],
        )
        eval_tbl.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#E2E8F0")),
                    ("BACKGROUND", (0, 1), (-1, 1), colors.white),
                    ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ("TOPPADDING", (0, 0), (-1, -1), 6),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
                    ("LEFTPADDING", (0, 0), (-1, -1), 8),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 8),
                ]
            )
        )
        story.append(eval_tbl)

    doc.build(story, onFirstPage=_draw_cover_bg)
    filename = f"WarRoom_{session.region}_{branch_session.cabang}_{session.publish_date:%Y%m%d}.pdf"
    return filename, buf.getvalue()
