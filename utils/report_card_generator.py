"""
utils/report_card_generator.py
-------------------------------
Generates a professional, print-ready PDF Report Card for a student.

Layout:
  - Header:  Institute logo (left) | Institute name + subtitle (centre) | Firm tagline (bottom-left)
  - Student Info block
  - Marks table per exam (grouped by exam_type + exam_date)
  - Aggregate / grand total row with grade
  - Signature section
  - Decorative footer rule
"""

import os
import datetime
from utils.pdf_fonts import register_unicode_fonts
register_unicode_fonts()

REPORTS_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "report_cards")
LOGO_PATH   = os.path.join(os.path.dirname(os.path.dirname(__file__)), "assets", "logo.png")

# ── Colour Palette ──────────────────────────────────────────────────────────
ORANGE_HEX  = "#c2410c"
NAVY_HEX    = "#0f172a"
LIGHT_HEX   = "#fff7ed"
BORDER_HEX  = "#e2e8f0"
MUTED_HEX   = "#64748b"
GREEN_HEX   = "#059669"
RED_HEX     = "#dc2626"
GOLD_HEX    = "#b45309"
STRIPE_HEX  = "#f8fafc"





def _ensure_dir():
    os.makedirs(REPORTS_DIR, exist_ok=True)


def generate(student: dict, marks: list, exam_filter: str = None) -> str:
    """
    Generate PDF report card and return file path.

    Args:
        student : dict  — keys: id, name, father_name, course, member_id, phone, gender, academic_year
        marks   : list  — list of dicts from db.get_student_marks()
                          keys: exam_type, exam_date, subject, marks_obtained, total_marks
        exam_filter : str | None — if provided, only include this exam_type in the card

    Returns:
        str : absolute path to the generated PDF
    """
    _ensure_dir()
    return _generate_pdf(student, marks, exam_filter)


# ─────────────────────────────────────────────────────────────────────────────
#  PDF Generation
# ─────────────────────────────────────────────────────────────────────────────

def _generate_pdf(student: dict, marks: list, exam_filter: str = None) -> str:
    from reportlab.lib.pagesizes import A4
    from reportlab.lib import colors
    from reportlab.lib.units import cm, mm
    from reportlab.platypus import (SimpleDocTemplate, Paragraph, Spacer,
                                    Table, TableStyle, HRFlowable, Image,
                                    KeepTogether)
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT

    # ── File path ──
    safe_name = (student.get("name") or "student").replace(" ", "_")
    exam_tag  = f"_{exam_filter.replace(' ', '_')}" if exam_filter else "_AllExams"
    fname     = f"ReportCard_{student.get('member_id', student['id'])}_{safe_name}{exam_tag}.pdf"
    fpath     = os.path.join(REPORTS_DIR, fname)

    doc = SimpleDocTemplate(
        fpath, pagesize=A4,
        leftMargin=1.8*cm, rightMargin=1.8*cm,
        topMargin=1.5*cm, bottomMargin=1.8*cm
    )

    # ── Colour objects ──
    ORANGE = colors.HexColor(ORANGE_HEX)
    NAVY   = colors.HexColor(NAVY_HEX)
    LIGHT  = colors.HexColor(LIGHT_HEX)
    MUTED  = colors.HexColor(MUTED_HEX)
    GREEN  = colors.HexColor(GREEN_HEX)
    RED    = colors.HexColor(RED_HEX)
    GOLD   = colors.HexColor(GOLD_HEX)
    STRIPE = colors.HexColor(STRIPE_HEX)
    BORDER = colors.HexColor(BORDER_HEX)
    WHITE  = colors.white

    # ── Styles ──
    inst_name_style = ParagraphStyle("inst", fontSize=26, fontName="Helvetica-Bold",
                                     textColor=NAVY, alignment=TA_CENTER, spaceAfter=2, leading=30)
    sub_style       = ParagraphStyle("sub",  fontSize=12, fontName="Helvetica-Bold",
                                     textColor=ORANGE, alignment=TA_CENTER, spaceAfter=2, leading=16)
    tagline_style   = ParagraphStyle("tag",  fontSize=8,  fontName="Helvetica-Bold",
                                     textColor=MUTED, alignment=TA_CENTER, spaceAfter=0)
    rc_title_style  = ParagraphStyle("rct",  fontSize=15, fontName="Helvetica-Bold",
                                     textColor=WHITE, alignment=TA_CENTER)
    section_style   = ParagraphStyle("sec",  fontSize=11, fontName="Helvetica-Bold",
                                     textColor=NAVY,   spaceBefore=10, spaceAfter=4)
    body_style      = ParagraphStyle("body", fontSize=9,  fontName="Helvetica",
                                     textColor=NAVY, leading=14)
    small_style     = ParagraphStyle("sml",  fontSize=8,  fontName="Helvetica",
                                     textColor=MUTED, alignment=TA_CENTER)
    footer_style    = ParagraphStyle("ftr",  fontSize=7.5, fontName="Helvetica",
                                     textColor=MUTED, alignment=TA_CENTER, spaceBefore=4)
    sig_label_style = ParagraphStyle("sig",  fontSize=8.5, fontName="Helvetica",
                                     textColor=MUTED, alignment=TA_CENTER)
    sig_line_style  = ParagraphStyle("sigl", fontSize=10,  fontName="Helvetica",
                                     textColor=NAVY, alignment=TA_CENTER)

    PAGE_W = A4[0] - 3.6*cm   # usable width

    story = []

    # ═══════════════════════════════════════════════════════════════
    #  HEADER — Logo (left) | Institute Info (centre)
    # ═══════════════════════════════════════════════════════════════
    logo_cell = ""
    if os.path.exists(LOGO_PATH):
        try:
            logo_cell = Image(LOGO_PATH, width=2.8*cm, height=1.9*cm)
        except Exception:
            logo_cell = Paragraph("", body_style)
    else:
        logo_cell = Paragraph("", body_style)

    centre_cell = [
        Paragraph("Srijan Institute", inst_name_style),
        Paragraph("IIT \u2022 NEET \u2022 FOUNDATION", sub_style),
        Paragraph("A Unit of SRJN Education Pvt. Ltd.", tagline_style),
    ]

    header_data = [[logo_cell, centre_cell, ""]]
    header_table = Table(header_data, colWidths=[3.2*cm, PAGE_W - 3.2*cm - 1*cm, 1*cm])
    header_table.setStyle(TableStyle([
        ("VALIGN",         (0,0), (-1,-1), "MIDDLE"),
        ("ALIGN",          (1,0), (1,0),   "CENTER"),
        ("BOTTOMPADDING",  (0,0), (-1,-1), 6),
        ("TOPPADDING",     (0,0), (-1,-1), 2),
    ]))
    story.append(header_table)

    # ── Orange divider ──
    story.append(HRFlowable(width="100%", thickness=3, color=ORANGE, spaceAfter=6, spaceBefore=6))

    # ── "REPORT CARD" Banner ──
    banner_data = [[Paragraph("REPORT CARD", rc_title_style)]]
    banner = Table(banner_data, colWidths=[PAGE_W])
    banner.setStyle(TableStyle([
        ("BACKGROUND",    (0,0), (-1,-1), NAVY),
        ("TOPPADDING",    (0,0), (-1,-1), 8),
        ("BOTTOMPADDING", (0,0), (-1,-1), 8),
        ("ROUNDEDCORNERS",[4]),
    ]))
    story.append(banner)
    story.append(Spacer(1, 8))

    # ═══════════════════════════════════════════════════════════════
    #  STUDENT INFORMATION BLOCK
    # ═══════════════════════════════════════════════════════════════
    story.append(Paragraph("Student Information", section_style))
    story.append(HRFlowable(width="100%", thickness=1, color=BORDER, spaceAfter=6))

    ay   = student.get("academic_year") or "—"
    mid  = student.get("member_id")     or f"#{student.get('id', '—'):04}"
    dob  = student.get("dob")           or "—"
    gen  = student.get("gender")        or "—"
    cat  = student.get("category")      or "—"

    info_data = [
        ["Student Name",   student.get("name", "—"),
         "Guardian Name",  student.get("father_name", "—")],
        ["Member ID",      mid,
         "Course",         student.get("course", "—")],
        ["Phone",          student.get("phone", "—"),
         "Academic Year",  ay],
        ["Gender",         gen,
         "Category",       cat],
    ]

    # Build style for info table: 4 cols — label | value | label | value
    col_w = [3.2*cm, (PAGE_W/2 - 3.2*cm), 3.2*cm, (PAGE_W/2 - 3.2*cm)]
    info_table = Table(info_data, colWidths=col_w)
    info_table.setStyle(TableStyle([
        ("BACKGROUND",    (0,0), (0,-1), LIGHT),
        ("BACKGROUND",    (2,0), (2,-1), LIGHT),
        ("FONTNAME",      (0,0), (0,-1), "Helvetica-Bold"),
        ("FONTNAME",      (2,0), (2,-1), "Helvetica-Bold"),
        ("FONTSIZE",      (0,0), (-1,-1), 9),
        ("TEXTCOLOR",     (0,0), (0,-1), ORANGE),
        ("TEXTCOLOR",     (2,0), (2,-1), ORANGE),
        ("TEXTCOLOR",     (1,0), (1,-1), NAVY),
        ("TEXTCOLOR",     (3,0), (3,-1), NAVY),
        ("GRID",          (0,0), (-1,-1), 0.5, BORDER),
        ("ROWBACKGROUNDS",(0,0), (-1,-1), [WHITE, colors.HexColor("#fafafa")]),
        ("TOPPADDING",    (0,0), (-1,-1), 6),
        ("BOTTOMPADDING", (0,0), (-1,-1), 6),
        ("LEFTPADDING",   (0,0), (-1,-1), 8),
        ("RIGHTPADDING",  (0,0), (-1,-1), 8),
    ]))
    story.append(info_table)
    story.append(Spacer(1, 10))

    # ═══════════════════════════════════════════════════════════════
    #  MARKS SECTION — grouped by (exam_type, exam_date)
    # ═══════════════════════════════════════════════════════════════
    from collections import defaultdict

    # Filter marks
    filtered = [m for m in marks if not exam_filter or m["exam_type"] == exam_filter]
    if not filtered:
        story.append(Paragraph("No academic records found.", 
                               ParagraphStyle("nm", fontSize=11, textColor=MUTED, 
                                              alignment=TA_CENTER, spaceBefore=20)))
    else:
        grouped = defaultdict(list)
        for m in filtered:
            grouped[(m["exam_type"], str(m["exam_date"]))].append(m)
        sorted_keys = sorted(grouped.keys(), key=lambda x: x[1], reverse=True)

        grand_obt = 0.0
        grand_tot = 0.0

        for (etype, edate) in sorted_keys:
            rows_data = grouped[(etype, edate)]

            # Exam block header
            exam_banner_data = [[
                Paragraph(f"  {etype}", ParagraphStyle("eh", fontSize=10, fontName="Helvetica-Bold",
                                                        textColor=WHITE, leading=14)),
                Paragraph(f"Date: {edate}  ", ParagraphStyle("ed", fontSize=9, fontName="Helvetica",
                                                               textColor=colors.HexColor("#ffedd5"),
                                                               alignment=TA_RIGHT, leading=14)),
            ]]
            exam_banner = Table(exam_banner_data, colWidths=[PAGE_W*0.65, PAGE_W*0.35])
            exam_banner.setStyle(TableStyle([
                ("BACKGROUND",    (0,0), (-1,-1), ORANGE),
                ("TOPPADDING",    (0,0), (-1,-1), 7),
                ("BOTTOMPADDING", (0,0), (-1,-1), 7),
                ("VALIGN",        (0,0), (-1,-1), "MIDDLE"),
            ]))
            story.append(KeepTogether([
                exam_banner,
                _build_marks_table(rows_data, PAGE_W, NAVY, ORANGE, MUTED,
                                   GREEN, RED, WHITE, STRIPE, BORDER,
                                   grand_obt, grand_tot)
            ]))

            # Accumulate grand totals
            for m in rows_data:
                grand_obt += float(m["marks_obtained"])
                grand_tot += float(m["total_marks"])

            story.append(Spacer(1, 10))

        # ── Grand Total Summary Box ──
        if len(sorted_keys) > 1 and grand_tot > 0:
            g_pct   = grand_obt / grand_tot * 100
            g_color = GREEN if g_pct >= 33 else RED

            summary_data = [
                ["OVERALL RESULT",
                 f"{grand_obt:g} / {grand_tot:g}",
                 f"{g_pct:.1f}%"]
            ]
            sum_table = Table(summary_data,
                              colWidths=[PAGE_W*0.45, PAGE_W*0.30, PAGE_W*0.25])
            sum_table.setStyle(TableStyle([
                ("BACKGROUND",    (0,0), (-1,-1), NAVY),
                ("TEXTCOLOR",     (0,0), (0,-1),  WHITE),
                ("TEXTCOLOR",     (1,0), (-1,-1),  colors.HexColor("#fcd34d")),
                ("FONTNAME",      (0,0), (-1,-1),  "Helvetica-Bold"),
                ("FONTSIZE",      (0,0), (-1,-1),  10),
                ("ALIGN",         (0,0), (0,-1),   "LEFT"),
                ("ALIGN",         (1,0), (-1,-1),  "CENTER"),
                ("TOPPADDING",    (0,0), (-1,-1),  9),
                ("BOTTOMPADDING", (0,0), (-1,-1),  9),
                ("LEFTPADDING",   (0,0), (0,-1),   12),
            ]))
            story.append(sum_table)

    # ═══════════════════════════════════════════════════════════════
    #  SIGNATURE SECTION
    # ═══════════════════════════════════════════════════════════════
    story.append(Spacer(1, 1.4*cm))
    story.append(HRFlowable(width="100%", thickness=1, color=BORDER,
                             spaceAfter=12, spaceBefore=0))

    sig_data = [
        [Paragraph("_______________________", sig_line_style),
         Paragraph("_______________________", sig_line_style),
         Paragraph("_______________________", sig_line_style)],
        [Paragraph("Student Signature", sig_label_style),
         Paragraph("Class Teacher", sig_label_style),
         Paragraph("Director / Principal", sig_label_style)],
    ]
    sig_table = Table(sig_data, colWidths=[PAGE_W/3, PAGE_W/3, PAGE_W/3])
    sig_table.setStyle(TableStyle([
        ("ALIGN",         (0,0), (-1,-1), "CENTER"),
        ("VALIGN",        (0,0), (-1,-1), "BOTTOM"),
        ("TOPPADDING",    (0,0), (-1,-1), 4),
        ("BOTTOMPADDING", (0,0), (-1,-1), 4),
    ]))
    story.append(sig_table)

    # ── Stamp space hint ──
    story.append(Spacer(1, 6))
    stamp_data = [[
        Paragraph("", body_style),
        Paragraph("[ Institute Seal / Stamp ]",
                  ParagraphStyle("stamp", fontSize=8, fontName="Helvetica",
                                 textColor=BORDER, alignment=TA_CENTER)),
        Paragraph("", body_style),
    ]]
    stamp_table = Table(stamp_data, colWidths=[PAGE_W*0.3, PAGE_W*0.4, PAGE_W*0.3])
    stamp_table.setStyle(TableStyle([
        ("BOX",           (1,0), (1,0), 1, BORDER),
        ("TOPPADDING",    (0,0), (-1,-1), 22),
        ("BOTTOMPADDING", (0,0), (-1,-1), 22),
    ]))
    story.append(stamp_table)

    # ═══════════════════════════════════════════════════════════════
    #  FOOTER
    # ═══════════════════════════════════════════════════════════════
    story.append(Spacer(1, 8))
    story.append(HRFlowable(width="100%", thickness=2, color=ORANGE, spaceAfter=4))
    story.append(Paragraph(
        f"Generated on {datetime.datetime.now().strftime('%d-%m-%Y %H:%M')}  |  "
        "Srijan Institute  |  A Unit of SRJN Education Pvt. Ltd.",
        footer_style
    ))

    doc.build(story)
    return fpath


# ─────────────────────────────────────────────────────────────────────────────
#  Helper: build marks table for one exam
# ─────────────────────────────────────────────────────────────────────────────

def _build_marks_table(rows_data, PAGE_W,
                        NAVY, ORANGE, MUTED, GREEN, RED, WHITE, STRIPE, BORDER,
                        _unused_g_obt=0, _unused_g_tot=0):
    from reportlab.lib import colors
    from reportlab.platypus import Table, TableStyle, Paragraph
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.lib.enums import TA_CENTER

    col_w = [PAGE_W*0.42, PAGE_W*0.20, PAGE_W*0.18, PAGE_W*0.20]

    # Table column headers
    hdr_style = ParagraphStyle("th", fontSize=9, fontName="Helvetica-Bold",
                                textColor=NAVY, alignment=TA_CENTER)
    body_c    = ParagraphStyle("bc", fontSize=9, fontName="Helvetica",
                                textColor=NAVY)
    body_r    = ParagraphStyle("br", fontSize=9, fontName="Helvetica",
                                textColor=NAVY, alignment=TA_CENTER)

    table_rows = [[
        Paragraph("Subject", hdr_style),
        Paragraph("Obtained", hdr_style),
        Paragraph("Total", hdr_style),
        Paragraph("%", hdr_style),
    ]]

    row_colors = []
    exam_obt = 0.0
    exam_tot = 0.0

    for i, m in enumerate(rows_data):
        obt = float(m["marks_obtained"])
        tot = float(m["total_marks"])
        pct = (obt / tot * 100) if tot > 0 else 0
        exam_obt += obt
        exam_tot += tot

        pct_color = colors.HexColor(GREEN_HEX) if pct >= 33 else colors.HexColor(RED_HEX)

        table_rows.append([
            Paragraph(m["subject"], body_c),
            Paragraph(f"{obt:g}", body_r),
            Paragraph(f"{tot:g}", body_r),
            Paragraph(f"{pct:.1f}%", ParagraphStyle("pct", fontSize=9, fontName="Helvetica-Bold",
                                                      textColor=pct_color, alignment=TA_CENTER)),
        ])

    # Total row
    if exam_tot > 0:
        t_pct = exam_obt / exam_tot * 100
        t_color = colors.HexColor(GREEN_HEX) if t_pct >= 33 else colors.HexColor(RED_HEX)
        table_rows.append([
            Paragraph("TOTAL", ParagraphStyle("tot", fontSize=9, fontName="Helvetica-Bold",
                                               textColor=NAVY)),
            Paragraph(f"{exam_obt:g}", ParagraphStyle("totv", fontSize=9, fontName="Helvetica-Bold",
                                                        textColor=NAVY, alignment=TA_CENTER)),
            Paragraph(f"{exam_tot:g}", ParagraphStyle("totv2", fontSize=9, fontName="Helvetica-Bold",
                                                        textColor=MUTED, alignment=TA_CENTER)),
            Paragraph(f"{t_pct:.1f}%", ParagraphStyle("totp", fontSize=9, fontName="Helvetica-Bold",
                                                         textColor=t_color, alignment=TA_CENTER)),
        ])

    marks_table = Table(table_rows, colWidths=col_w)
    n = len(table_rows)

    ts = TableStyle([
        # Header row
        ("BACKGROUND",    (0,0), (-1,0),  colors.HexColor("#fff7ed")),
        ("FONTNAME",      (0,0), (-1,0),  "Helvetica-Bold"),
        ("TEXTCOLOR",     (0,0), (-1,0),  ORANGE),
        ("ALIGN",         (0,0), (-1,0),  "CENTER"),
        # Data rows alternate stripe
        ("ROWBACKGROUNDS",(0,1), (-1, n-2 if exam_tot>0 else -1),
                          [WHITE, colors.HexColor("#f8fafc")]),
        # Total row
        ("BACKGROUND",    (0, n-1), (-1, n-1), colors.HexColor("#f1f5f9")),
        ("FONTNAME",      (0, n-1), (-1, n-1), "Helvetica-Bold"),
        # Grid
        ("GRID",          (0,0), (-1,-1), 0.4, BORDER),
        ("TOPPADDING",    (0,0), (-1,-1), 6),
        ("BOTTOMPADDING", (0,0), (-1,-1), 6),
        ("LEFTPADDING",   (0,0), (0,-1),  8),
        ("ALIGN",         (1,1), (-1,-1), "CENTER"),
        ("VALIGN",        (0,0), (-1,-1), "MIDDLE"),
    ])
    marks_table.setStyle(ts)
    return marks_table


def open_report(fpath: str):
    """Open the generated PDF with the default system viewer."""
    try:
        os.startfile(fpath)
    except AttributeError:
        import subprocess
        subprocess.Popen(["xdg-open", fpath])
    except Exception as e:
        print(f"[ReportCard] Could not open: {e}")
