import io
from collections import Counter

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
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


def _fmt_num(val) -> str:
    if val is None:
        return "-"
    return f"{int(round(float(val))):,}".replace(",", ".")


def _build_pie_chart_png(title: str, counts: dict[str, int]) -> io.BytesIO:
    """Render 1 Pie Chart high-DPI menggunakan Matplotlib ke buffer PNG."""
    labels = list(counts.keys()) or ["No Data"]
    sizes = list(counts.values()) or [1]
    palette = ["#0066B3", "#E73F1E", "#F9B637", "#10B981", "#6366F1", "#64748B"]

    fig, ax = plt.subplots(figsize=(4.4, 3.0), dpi=150)
    ax.pie(
        sizes,
        labels=labels,
        autopct="%1.1f%%",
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
    """Generate 1-sheet XLSX raw data untuk 1 WarRoomBranchSession."""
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
        vals = [
            session.region,
            branch_session.cabang,
            s.kdtk,
            s.nama_toko,
            s.tgl_go.strftime("%Y-%m-%d") if s.tgl_go else "-",
            float(s.spdrab) if s.spdrab is not None else 0,
            float(s.spd) if s.spd is not None else 0,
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
            if col_i in (6, 7, 8, 12) and isinstance(v, (int, float)):
                c.number_format = "#,##0"

    out = io.BytesIO()
    wb.save(out)
    filename = f"WarRoom_{session.region}_{branch_session.cabang}_{session.publish_date:%Y%m%d}.xlsx"
    return filename, out.getvalue()


def export_war_room_branch_pdf(branch_session: WarRoomBranchSession) -> tuple[str, bytes]:
    """
    Generate PDF ReportLab: 1 Slide = 1 Halaman A4 Landscape.
    - Slide 1: Cover
    - Slide 2: Ringkasan Store List & P&L Cabang
    - Slide 3: Pie Chart Distribusi Status Input (Matplotlib)
    - Slide 4+: Lampiran per Toko (3 row x 2 grid: Info/Metrik + Evaluasi & Kompetitor)
    """
    session = branch_session.session
    stores = list(branch_session.stores.using("master_toko_db").order_by("kdtk"))

    buf = io.BytesIO()
    margin = 12 * mm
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
    st_cover = ParagraphStyle(
        "WRCover",
        parent=styles["Heading1"],
        fontName="Helvetica-Bold",
        fontSize=24,
        textColor=colors.HexColor("#0066B3"),
        alignment=1,
        spaceAfter=8,
    )
    st_sub = ParagraphStyle(
        "WRSub",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=12,
        textColor=colors.HexColor("#334155"),
        alignment=1,
        spaceAfter=4,
    )
    st_title = ParagraphStyle(
        "WRTitle",
        parent=styles["Heading2"],
        fontName="Helvetica-Bold",
        fontSize=14,
        textColor=colors.HexColor("#0F172A"),
        spaceAfter=6,
    )
    st_body = ParagraphStyle(
        "WRBody",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=9,
        textColor=colors.HexColor("#1E293B"),
        leading=13,
    )

    story = []

    # Slide 1: Cover (A4 Landscape)
    story.append(Spacer(1, 55 * mm))
    story.append(Paragraph(f"WAR ROOM — {session.region} | CABANG {branch_session.cabang}", st_cover))
    story.append(
        Paragraph(
            f"Tanggal Publish: {session.publish_date:%d %b %Y} &nbsp;|&nbsp; "
            f"SPD: {session.periode_spd_monthly:%b %Y} &nbsp;|&nbsp; "
            f"PNL: {session.periode_pnl:%b %Y}",
            st_sub,
        )
    )
    story.append(Paragraph(f"Jumlah Toko: {len(stores)} &nbsp;|&nbsp; Status Sesi: {branch_session.status}", st_sub))

    # Slide 2: Ringkasan Store List
    story.append(PageBreak())
    story.append(Paragraph(f"RINGKASAN WAR ROOM STORE LIST — {branch_session.cabang}", st_title))
    tbl_data = [["No", "KDTK", "Nama Toko", "Tgl GO", "SPDRAB", "SPD", "PNL", "Status"]]
    for idx, s in enumerate(stores, start=1):
        tbl_data.append(
            [
                str(idx),
                s.kdtk,
                s.nama_toko,
                s.tgl_go.strftime("%d %b %Y") if s.tgl_go else "-",
                _fmt_num(s.spdrab),
                _fmt_num(s.spd),
                _fmt_num(s.pnl),
                s.status,
            ]
        )
    tbl = Table(
        tbl_data,
        colWidths=[12 * mm, 24 * mm, 76 * mm, 26 * mm, 30 * mm, 30 * mm, 30 * mm, 35 * mm],
        repeatRows=1,
    )
    tbl.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0066B3")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 8.5),
                ("ALIGN", (4, 1), (6, -1), "RIGHT"),
                ("ALIGN", (0, 0), (1, -1), "CENTER"),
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
    story.append(RLImage(pie_buf, width=140 * mm, height=95 * mm))

    # Slide 4+: 1 Toko = 1 Halaman A4 Landscape
    for idx, s in enumerate(stores, start=1):
        story.append(PageBreak())
        story.append(
            Paragraph(
                f"LAMPIRAN {idx}: {s.kdtk} — {s.nama_toko} ({branch_session.cabang})",
                st_title,
            )
        )
        grid_data = [
            [
                Paragraph("<b>Informasi & Metrik Toko</b>", st_body),
                Paragraph("<b>Kompetitor Terdekat</b>", st_body),
            ],
            [
                Paragraph(
                    f"Tgl GO: {s.tgl_go or '-'}<br/>"
                    f"SPDRAB: {_fmt_num(s.spdrab)}<br/>"
                    f"SPD: {_fmt_num(s.spd)}<br/>"
                    f"PNL: {_fmt_num(s.pnl)}<br/>"
                    f"Status Input: {s.status}",
                    st_body,
                ),
                Paragraph(
                    f"Nama: {s.nama_kompetitor or '-'}<br/>"
                    f"Jarak: {s.jarak_kompetitor_m or '-'} m<br/>"
                    f"Est. SPD: {_fmt_num(s.est_spd_kompetitor)}",
                    st_body,
                ),
            ],
            [
                Paragraph(f"<b>Foto Toko:</b> {s.foto_toko_path or '(belum diunggah)'}", st_body),
                Paragraph(f"<b>Foto Kompetitor:</b> {s.foto_kompetitor_path or '(opsional)'}", st_body),
            ],
            [
                Paragraph("<b>Evaluasi & Action Plan Cabang</b>", st_body),
                Paragraph(s.evaluasi or "-", st_body),
            ],
        ]
        gtbl = Table(grid_data, colWidths=[132 * mm, 132 * mm])
        gtbl.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#E2E8F0")),
                    ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ("TOPPADDING", (0, 0), (-1, -1), 8),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
                    ("LEFTPADDING", (0, 0), (-1, -1), 8),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 8),
                ]
            )
        )
        story.append(gtbl)

    doc.build(story)
    filename = f"WarRoom_{session.region}_{branch_session.cabang}_{session.publish_date:%Y%m%d}.pdf"
    return filename, buf.getvalue()
