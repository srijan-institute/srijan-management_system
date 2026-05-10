"""
utils/invoice_pdf_generator.py
------------------------------
Generates a professional PDF invoice for Srijan Institute.
Includes: Payment QR code, member_id, academic_year, subjects, status footer.
"""

import os
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.units import cm
from reportlab.platypus import (SimpleDocTemplate, Paragraph, Spacer,
                                Table, TableStyle, HRFlowable, Image)
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT
from utils.path_utils import resource_path
from utils.pdf_fonts import register_unicode_fonts
register_unicode_fonts()

INVOICES_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "invoices")
ASSETS_DIR   = resource_path("assets")


def _ensure_dir():
    os.makedirs(INVOICES_DIR, exist_ok=True)


def generate_invoice(invoice_data: dict, save_path: str = None) -> str:
    """
    Generate a modern PDF invoice with QR code.
    invoice_data keys:
      student_name, student_id, member_id, course, subjects,
      address, phone, academic_year,
      invoice_no, invoice_date, due_date, received_mode,
      base_amount, discount, gst_pct, amount_paid, amount_due
    """
    if not save_path:
        _ensure_dir()
        safe = invoice_data.get('invoice_no', '001').replace('/', '-').replace('\\', '-')
        fname = f"Invoice_{safe}_{invoice_data.get('student_id', '0')}.pdf"
        save_path = os.path.join(INVOICES_DIR, fname)

    doc = SimpleDocTemplate(
        save_path, pagesize=A4,
        leftMargin=1.2*cm, rightMargin=1.2*cm,
        topMargin=1.0*cm, bottomMargin=1.0*cm
    )

    # ── Color Palette ──────────────────────────────────────────────────────
    NAVY       = colors.HexColor("#1e293b")
    PRIMARY    = colors.HexColor("#ea580c")
    TEXT_DARK  = colors.HexColor("#334155")
    TEXT_MUTED = colors.HexColor("#64748b")
    BORDER     = colors.HexColor("#e2e8f0")
    GREEN      = colors.HexColor("#059669")

    # ── Typography ─────────────────────────────────────────────────────────
    title_st = ParagraphStyle("title",  fontSize=28, fontName="Helvetica-Bold",  textColor=NAVY,        alignment=TA_RIGHT)
    inst_nm  = ParagraphStyle("inst",   fontSize=18, fontName="Helvetica-Bold",  textColor=NAVY,        spaceAfter=3, leading=22)
    inst_sub = ParagraphStyle("isub",   fontSize=10, fontName="Helvetica-Bold",  textColor=PRIMARY,     spaceAfter=4, leading=14)
    tagline_st = ParagraphStyle("tagline", fontSize=13, fontName="Helvetica-Bold", textColor=PRIMARY, alignment=TA_LEFT, spaceBefore=4, spaceAfter=8)
    lbl_st   = ParagraphStyle("lbl",    fontSize=9,  fontName="Helvetica-Bold",  textColor=TEXT_MUTED,  spaceAfter=2)
    val_st   = ParagraphStyle("val",    fontSize=10, fontName="UniSans",         textColor=TEXT_DARK,   spaceAfter=6)
    val_bold = ParagraphStyle("valb",   fontSize=10, fontName="UniSans-Bold",    textColor=TEXT_DARK,   spaceAfter=6)
    th_st    = ParagraphStyle("th",     fontSize=10, fontName="UniSans-Bold",    textColor=colors.white, alignment=TA_CENTER)
    tc_st    = ParagraphStyle("tc",     fontSize=10, fontName="UniSans",         textColor=TEXT_DARK,   alignment=TA_CENTER)
    td_st    = ParagraphStyle("td",     fontSize=10, fontName="UniSans",         textColor=TEXT_DARK,   alignment=TA_LEFT)
    qr_lbl   = ParagraphStyle("qrlbl",  fontSize=9,  fontName="UniSans-Bold",    textColor=NAVY,        alignment=TA_CENTER, spaceAfter=4)
    qr_sub   = ParagraphStyle("qrsub",  fontSize=7,  fontName="UniSans",         textColor=TEXT_MUTED,  alignment=TA_CENTER)

    story = []

    # ── 1. HEADER ──────────────────────────────────────────────────────────
    logo_path = os.path.join(ASSETS_DIR, "logo.png")
    inst_block = []
    if os.path.exists(logo_path):
        img = Image(logo_path, width=4*cm, height=4*cm, kind='proportional')
        img.hAlign = 'LEFT'
        inst_block.append(img)
        inst_block.append(Paragraph("SRIJAN INSTITUTE", inst_nm))
        inst_block.append(Paragraph("IIT \u2022 NEET \u2022 FOUNDATION", inst_sub))
    else:
        inst_block.append(Paragraph("SRIJAN INSTITUTE", inst_nm))
        inst_block.append(Paragraph("IIT \u2022 NEET \u2022 FOUNDATION", inst_sub))

    hdr_tbl = Table([[inst_block, Paragraph("TAX INVOICE", title_st)]], colWidths=[9*cm, 9*cm])
    hdr_tbl.setStyle(TableStyle([
        ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
        ('ALIGN',  (1,0), (1,0),  'RIGHT'),
    ]))
    story.append(hdr_tbl)

    # HIGHLIGHTED COMPANY TAGLINE
    story.append(Paragraph("A UNIT OF SRJN EDUCATION PVT. LTD.", tagline_st))
    
    story.append(Spacer(1, 0.2*cm))
    story.append(HRFlowable(width="100%", thickness=2, color=PRIMARY, spaceAfter=8))

    # ── 2. INSTITUTE INFO & INVOICE META ───────────────────────────────────
    academic_year = invoice_data.get('academic_year', '')

    inst_info = [
        Paragraph("<b>SRIJAN INSTITUTE</b>", inst_nm),
        Paragraph("Banaras Rd, near Jayka Hotel, Cseb Chowk", val_st),
        Paragraph("Ambikapur, Chhattisgarh — 497001", val_st),
        Paragraph("Phone: 098898 07321", val_st)
    ]

    inv_rows = [
        [Paragraph("Invoice No:",   lbl_st), Paragraph(invoice_data.get('invoice_no',   '-'), val_bold)],
        [Paragraph("Invoice Date:", lbl_st), Paragraph(invoice_data.get('invoice_date', '-'), val_st)],
        [Paragraph("Due Date:",     lbl_st), Paragraph(invoice_data.get('due_date',     '-'), val_st)],
    ]
    if academic_year:
        inv_rows.append([Paragraph("Academic Year:", lbl_st), Paragraph(academic_year, val_st)])

    inv_tbl = Table(inv_rows, colWidths=[3.2*cm, 4.8*cm])
    inv_tbl.setStyle(TableStyle([
        ('ALIGN',  (0,0), (-1,-1), 'LEFT'),
        ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
    ]))

    meta_tbl = Table([[inst_info, inv_tbl]], colWidths=[10*cm, 8*cm])
    meta_tbl.setStyle(TableStyle([('VALIGN', (0,0), (-1,-1), 'TOP')]))
    story.append(meta_tbl)
    story.append(Spacer(1, 0.4*cm))

    # ── 3. BILL TO ─────────────────────────────────────────────────────────
    member_id = invoice_data.get('member_id') or f"#{invoice_data.get('student_id', 0):04d}"
    subjects  = invoice_data.get('subjects', 'N/A') or 'N/A'

    def _block(title, lines):
        b = [
            Paragraph(title, ParagraphStyle("bh", fontSize=11, fontName="Helvetica-Bold", textColor=NAVY, spaceAfter=6)),
            HRFlowable(width="100%", thickness=1, color=BORDER, spaceAfter=8)
        ]
        for L in lines:
            b.append(Paragraph(L, val_st))
        return b

    bill_lines = [
        f"<b>{invoice_data.get('student_name', '')}</b>",
        f"Member ID: {member_id}",
        f"Course: {invoice_data.get('course', '')}",
        f"Subjects: {subjects}",
        f"Address: {invoice_data.get('address', 'N/A')}",
        f"Phone: {invoice_data.get('phone', 'N/A')}",
    ]
    if academic_year:
        bill_lines.insert(3, f"Academic Year: {academic_year}")

    bill_tbl = Table([[_block("BILL TO", bill_lines), ""]], colWidths=[9*cm, 9*cm])
    story.append(bill_tbl)
    story.append(Spacer(1, 0.4*cm))

    # ── 4. ITEMIZED TABLE ─────────────────────────────────────────────────
    base_amt = float(invoice_data.get('base_amount', 0))
    fee_freq = invoice_data.get('fee_frequency', 'Monthly')

    item_data = [
        [Paragraph("DESCRIPTION", th_st), Paragraph("QTY", th_st),
         Paragraph("RATE (\u20b9)", th_st),    Paragraph("AMOUNT (\u20b9)", th_st)],
        [Paragraph(f"{invoice_data.get('description', 'Course Fee')} \u2014 {invoice_data.get('course', '')}", td_st),
         Paragraph("1", tc_st),
         Paragraph(f"\u20b9 {base_amt:,.2f}", tc_st),
         Paragraph(f"\u20b9 {base_amt:,.2f}", tc_st)],
        ["", "", "", ""],
    ]
    item_tbl = Table(item_data, colWidths=[9.5*cm, 2*cm, 3.25*cm, 3.25*cm])
    item_tbl.setStyle(TableStyle([
        ('BACKGROUND',    (0,0), (-1,0), NAVY),
        ('ALIGN',         (0,0), (-1,0), 'CENTER'),
        ('VALIGN',        (0,0), (-1,-1), 'MIDDLE'),
        ('TOPPADDING',    (0,0), (-1,-1), 10),
        ('BOTTOMPADDING', (0,0), (-1,-1), 10),
        ('LINEBELOW',     (0,1), (-1,-1), 1, BORDER),
    ]))
    story.append(item_tbl)
    story.append(Spacer(1, 0.2*cm))

    # ── 5. TOTALS + PAYMENT INFO + QR CODE ────────────────────────────────
    discount = float(invoice_data.get('discount', 0))
    gst_pct  = float(invoice_data.get('gst_pct', 0))
    subtotal = base_amt - discount
    tax      = (subtotal * gst_pct) / 100
    total    = subtotal + tax
    paid     = float(invoice_data.get('amount_paid', 0))
    due      = float(invoice_data.get('amount_due', 0))
    mode     = invoice_data.get('received_mode', 'Pending')

    def _tot_row(lbl, val, bold=False, highlight=False):
        c_lbl = NAVY if bold else TEXT_MUTED
        c_val = PRIMARY if highlight else (NAVY if bold else TEXT_DARK)
        f_lbl = "UniSans-Bold" if bold else "UniSans"
        return [
            Paragraph(lbl, ParagraphStyle("tl", fontSize=10, fontName=f_lbl, textColor=c_lbl)),
            Paragraph(f"\u20b9 {val:,.2f}", ParagraphStyle("tv",
                fontSize=11 if bold else 10, fontName="UniSans-Bold",
                textColor=c_val, alignment=TA_RIGHT))
        ]

    tot_data = [
        _tot_row("Subtotal",              subtotal),
        _tot_row("Discount",              discount),
        _tot_row(f"Tax ({gst_pct}% GST)", tax),
        _tot_row("Total Amount",          total,   bold=True),
        _tot_row("Amount Paid",           paid),
        _tot_row("AMOUNT DUE",            due,     bold=True, highlight=True),
    ]
    tot_tbl = Table(tot_data, colWidths=[4*cm, 3.5*cm])
    tot_tbl.setStyle(TableStyle([
        ('ALIGN',         (0,0), (0,-1), 'LEFT'),
        ('ALIGN',         (1,0), (1,-1), 'RIGHT'),
        ('TOPPADDING',    (0,0), (-1,-1), 6),
        ('BOTTOMPADDING', (0,0), (-1,-1), 6),
        ('LINEABOVE',     (0,3), (-1,3), 1,   BORDER),
        ('LINEABOVE',     (0,5), (-1,5), 0.2, NAVY),   # Thin elegant divider above AMOUNT DUE
    ]))

    # Payment notes
    notes = [
        Paragraph("<b>Payment Information:</b>",
                  ParagraphStyle("n1", fontSize=10, fontName="Helvetica-Bold", textColor=NAVY, spaceAfter=4)),
        Paragraph(f"Payment Method: <b>{mode}</b>", val_st),
        Spacer(1, 6),
        Paragraph("<b>UPI / Bank Transfer:</b>",
                  ParagraphStyle("n2", fontSize=10, fontName="Helvetica-Bold", textColor=NAVY, spaceAfter=4)),
        Paragraph("UPI ID: eazypay.2000038051@icici", val_st),
        Paragraph("Bank: ICICI Bank", val_st),
    ]

    # QR code
    qr_path = os.path.join(ASSETS_DIR, "qr.jpeg")
    if os.path.exists(qr_path):
        qr_img = Image(qr_path, width=3.5*cm, height=3.5*cm)
        qr_img.hAlign = 'CENTER'
        qr_block = [
            Paragraph("Scan to Pay", qr_lbl),
            qr_img,
            Paragraph("UPI / PhonePe / GPay / Paytm", qr_sub),
        ]
    else:
        qr_block = [Paragraph("(QR unavailable)", qr_sub)]

    bottom = Table([[notes, tot_tbl, qr_block]], colWidths=[7*cm, 7.5*cm, 3.5*cm])
    bottom.setStyle(TableStyle([
        ('VALIGN', (0,0), (-1,-1), 'TOP'),
        ('ALIGN',  (1,0), (1,0),  'RIGHT'),
        ('ALIGN',  (2,0), (2,0),  'CENTER'),
    ]))
    story.append(bottom)
    story.append(Spacer(1, 0.6*cm))

    # ── 6. FOOTER ──────────────────────────────────────────────────────────
    story.append(HRFlowable(width="100%", thickness=1, color=BORDER, spaceAfter=8))

    status_color = GREEN if due <= 0.01 else PRIMARY
    status_text  = "\u2713  FULLY PAID" if due <= 0.01 else f"BALANCE DUE: \u20b9 {due:,.2f}"
    story.append(Paragraph(
        f"<b>{status_text}</b>",
        ParagraphStyle("st", fontSize=11, fontName="UniSans-Bold",
                       textColor=status_color, alignment=TA_LEFT)
    ))
    story.append(Spacer(1, 0.2*cm))

    sig_tbl = Table([[
        Paragraph(
            "Thank you for choosing Srijan Institute!<br/>"
            "<b>A UNIT OF SRJN EDUCATION PVT. LTD.</b>",
            ParagraphStyle("ty", fontSize=9, fontName="Helvetica-Oblique", textColor=TEXT_MUTED)
        ),
        Paragraph(
            "Authorized Signatory",
            ParagraphStyle("sig", fontSize=10, fontName="Helvetica-Bold",
                           textColor=NAVY, alignment=TA_RIGHT)
        )
    ]], colWidths=[9*cm, 9*cm])
    story.append(sig_tbl)

    doc.build(story)
    return save_path


def open_invoice(fpath: str):
    try:
        os.startfile(fpath)
    except AttributeError:
        import subprocess
        subprocess.Popen(["xdg-open", fpath])
    except Exception as e:
        print(f"[Invoice] Could not open file: {e}")
