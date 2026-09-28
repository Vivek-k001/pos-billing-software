import os
import sys
import pymupdf
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.pdfgen import canvas
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image, PageBreak
)
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT

# ── Color Palette ─────────────────────────────────────────────────────────────
COLOR_PRIMARY = colors.HexColor("#C00026")       # Brand Crimson Red
COLOR_PRIMARY_DARK = colors.HexColor("#8A001B")  # Deep Crimson
COLOR_PRIMARY_BG = colors.HexColor("#FFF0F2")    # Soft Blush
COLOR_PRIMARY_BORDER = colors.HexColor("#F5C0C8")# Soft Rose Border
COLOR_DARK = colors.HexColor("#1A1D20")          # Dark Charcoal Title
COLOR_BODY = colors.HexColor("#374151")          # Clean Body Text
COLOR_MUTED = colors.HexColor("#6B7280")         # Muted Gray
COLOR_CARD_BG = colors.HexColor("#F9FAFB")       # Subtle Light Gray Card
COLOR_BORDER = colors.HexColor("#E5E7EB")        # Light Slate Border
COLOR_TEAL = colors.HexColor("#0D9488")          # Teal Accent for Backup
COLOR_TEAL_BG = colors.HexColor("#F0FDFA")       # Soft Teal Card
COLOR_TEAL_BORDER = colors.HexColor("#99F6E4")   # Teal Border
COLOR_WHITE = colors.HexColor("#FFFFFF")

PAGE_WIDTH, PAGE_HEIGHT = A4  # 595.27 x 841.89 pt
MARGIN = 40
USABLE_WIDTH = PAGE_WIDTH - (MARGIN * 2)  # 515.27 pt


class HandoverCanvas(canvas.Canvas):
    def __init__(self, *args, **kwargs):
        super(HandoverCanvas, self).__init__(*args, **kwargs)
        self._saved_page_states = []

    def showPage(self):
        self._saved_page_states.append(dict(self.__dict__))
        self._startPage()

    def save(self):
        num_pages = len(self._saved_page_states)
        for state in self._saved_page_states:
            self.__dict__.update(state)
            self.draw_decorations(num_pages)
            super(HandoverCanvas, self).showPage()
        super(HandoverCanvas, self).save()

    def draw_decorations(self, page_count):
        self.saveState()

        # Top Accent Ribbon (Both pages)
        self.setFillColor(COLOR_PRIMARY)
        self.rect(0, PAGE_HEIGHT - 5, PAGE_WIDTH, 5, stroke=0, fill=1)

        # Page 2 running top bar
        if self._pageNumber > 1:
            self.setFont("Helvetica-Bold", 8)
            self.setFillColor(COLOR_PRIMARY)
            self.drawString(MARGIN, PAGE_HEIGHT - 26, "IMAGE OFFICE POS")
            self.setFont("Helvetica", 8)
            self.setFillColor(COLOR_MUTED)
            self.drawString(MARGIN + 92, PAGE_HEIGHT - 26, "|   Software Handover & Operating Reference")
            self.drawRightString(PAGE_WIDTH - MARGIN, PAGE_HEIGHT - 26, "BACKUP & SETTINGS")
            self.setStrokeColor(COLOR_PRIMARY_BORDER)
            self.setLineWidth(0.6)
            self.line(MARGIN, PAGE_HEIGHT - 31, PAGE_WIDTH - MARGIN, PAGE_HEIGHT - 31)

        # Footer (Both pages)
        self.setStrokeColor(COLOR_BORDER)
        self.setLineWidth(0.6)
        self.line(MARGIN, 34, PAGE_WIDTH - MARGIN, 34)

        self.setFont("Helvetica", 8)
        self.setFillColor(COLOR_MUTED)
        if self._pageNumber == page_count:
            # Bottom attribution on last page footer
            self.drawString(MARGIN, 22, "Image Office POS System  *  Overall developers - Vivek and Atul Krishna")
        else:
            self.drawString(MARGIN, 22, "Image Office POS  *  Client Handover & Quick Start Guide")

        page_str = f"Page {self._pageNumber} of {page_count}"
        self.drawRightString(PAGE_WIDTH - MARGIN, 22, page_str)

        self.restoreState()


def get_styles():
    styles = getSampleStyleSheet()

    styles.add(ParagraphStyle(
        name='MainTitle',
        fontName='Helvetica-Bold',
        fontSize=21,
        leading=25,
        textColor=COLOR_PRIMARY
    ))

    styles.add(ParagraphStyle(
        name='MainSubtitle',
        fontName='Helvetica',
        fontSize=10.5,
        leading=15,
        textColor=COLOR_DARK
    ))

    styles.add(ParagraphStyle(
        name='SectionHeader',
        fontName='Helvetica-Bold',
        fontSize=11,
        leading=14,
        textColor=COLOR_PRIMARY
    ))

    styles.add(ParagraphStyle(
        name='CardHeading',
        fontName='Helvetica-Bold',
        fontSize=9.5,
        leading=13,
        textColor=COLOR_PRIMARY_DARK
    ))

    styles.add(ParagraphStyle(
        name='TealCardHeading',
        fontName='Helvetica-Bold',
        fontSize=11.5,
        leading=15,
        textColor=COLOR_TEAL
    ))

    styles.add(ParagraphStyle(
        name='CardBody',
        fontName='Helvetica',
        fontSize=8.8,
        leading=13,
        textColor=COLOR_BODY
    ))

    styles.add(ParagraphStyle(
        name='CardBodySmall',
        fontName='Helvetica',
        fontSize=8.2,
        leading=12,
        textColor=COLOR_BODY
    ))

    styles.add(ParagraphStyle(
        name='StepNum',
        fontName='Helvetica-Bold',
        fontSize=14,
        leading=16,
        textColor=COLOR_PRIMARY,
        alignment=TA_CENTER
    ))

    styles.add(ParagraphStyle(
        name='StepTitle',
        fontName='Helvetica-Bold',
        fontSize=9,
        leading=12,
        textColor=COLOR_DARK,
        alignment=TA_CENTER
    ))

    styles.add(ParagraphStyle(
        name='StepDesc',
        fontName='Helvetica',
        fontSize=8,
        leading=11,
        textColor=COLOR_BODY,
        alignment=TA_CENTER
    ))

    styles.add(ParagraphStyle(
        name='BottomDevTitle',
        fontName='Helvetica-Bold',
        fontSize=13,
        leading=17,
        textColor=COLOR_PRIMARY,
        alignment=TA_CENTER
    ))

    styles.add(ParagraphStyle(
        name='BottomDevSub',
        fontName='Helvetica',
        fontSize=9,
        leading=13,
        textColor=COLOR_DARK,
        alignment=TA_CENTER
    ))

    styles.add(ParagraphStyle(
        name='BottomDevMeta',
        fontName='Helvetica',
        fontSize=8,
        leading=11,
        textColor=COLOR_MUTED,
        alignment=TA_CENTER
    ))

    return styles


def create_feature_card(title, description, icon_num, styles, width):
    content = [
        Paragraph(f"<b><font color='{COLOR_PRIMARY.hexval()}'>[{icon_num}]</font>  {title}</b>", styles['CardHeading']),
        Spacer(1, 3),
        Paragraph(description, styles['CardBodySmall'])
    ]
    t = Table([[content]], colWidths=[width])
    t.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,-1), COLOR_CARD_BG),
        ('BOX', (0,0), (-1,-1), 0.6, COLOR_BORDER),
        ('LINEBEFORE', (0,0), (0,-1), 3, COLOR_PRIMARY),
        ('TOPPADDING', (0,0), (-1,-1), 8),
        ('BOTTOMPADDING', (0,0), (-1,-1), 8),
        ('LEFTPADDING', (0,0), (-1,-1), 10),
        ('RIGHTPADDING', (0,0), (-1,-1), 10),
    ]))
    return t


def build_handover_pdf(output_path):
    doc = SimpleDocTemplate(
        output_path,
        pagesize=A4,
        leftMargin=MARGIN,
        rightMargin=MARGIN,
        topMargin=MARGIN,
        bottomMargin=MARGIN
    )

    styles = get_styles()
    story = []

    # ═════════════════════════════════════════════════════════════════════════
    # PAGE 1: HEADER + LOGIN + CORE FEATURES + WORKFLOW + QUICK LOOKUP
    # ═════════════════════════════════════════════════════════════════════════
    story.append(Spacer(1, 4))

    # Top Brand Header
    logo_path = os.path.abspath("pdf_preview/logo_optimized.png")
    if not os.path.exists(logo_path):
        logo_path = os.path.abspath("frontend/public/logo1.png")

    if os.path.exists(logo_path):
        logo_img = Image(logo_path, width=58, height=58)
    else:
        logo_img = Paragraph("<b>IMAGE OFFICE</b>", styles['MainTitle'])

    header_tbl = Table([
        [
            logo_img,
            [
                Paragraph("IMAGE OFFICE POS", styles['MainTitle']),
                Spacer(1, 2),
                Paragraph("Desktop Billing & Inventory System — Client Handover Guide", styles['MainSubtitle']),
                Spacer(1, 2),
                Paragraph("<font color='#6B7280' size='8'>UAE VAT COMPLIANT  *  OFFLINE-FIRST  *  AUTOMATIC CLOUD & EXCEL BACKUP</font>", styles['CardBody'])
            ]
        ]
    ], colWidths=[68, USABLE_WIDTH - 68])
    header_tbl.setStyle(TableStyle([
        ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
        ('LEFTPADDING', (0,0), (-1,-1), 0),
        ('RIGHTPADDING', (0,0), (-1,-1), 0),
        ('TOPPADDING', (0,0), (-1,-1), 0),
        ('BOTTOMPADDING', (0,0), (-1,-1), 0),
    ]))
    story.append(header_tbl)

    story.append(Spacer(1, 14))

    # 1. Quick Launch & Login Card (Clean 2-column layout with header span)
    w_half = USABLE_WIDTH / 2
    login_card_data = [
        [
            Paragraph("<b>QUICK LAUNCH & LOGIN</b>  &nbsp;&nbsp;&nbsp;<font color='#6B7280' size='8'>Double-click the desktop shortcut icon to launch</font>", styles['SectionHeader']),
            ""
        ],
        [
            Paragraph("<b>SIGN-IN USERNAME:</b><br/><font color='#C00026' size='12'><b>admin</b></font>  &nbsp;<font color='#6B7280' size='8'>(or admin@pos.com)</font>", styles['CardBody']),
            Paragraph("<b>DEFAULT PASSWORD:</b><br/><font color='#C00026' size='12'><b>admin123</b></font>  &nbsp;<font color='#6B7280' size='8'>(Changeable in Settings)</font>", styles['CardBody'])
        ]
    ]
    t_login = Table(login_card_data, colWidths=[w_half, w_half])
    t_login.setStyle(TableStyle([
        ('SPAN', (0,0), (1,0)),
        ('BACKGROUND', (0,0), (-1,-1), COLOR_PRIMARY_BG),
        ('BOX', (0,0), (-1,-1), 0.8, COLOR_PRIMARY_BORDER),
        ('LINEBEFORE', (0,0), (0,-1), 3.5, COLOR_PRIMARY),
        ('TOPPADDING', (0,0), (-1,0), 6),
        ('BOTTOMPADDING', (0,0), (-1,0), 6),
        ('TOPPADDING', (0,1), (-1,1), 4),
        ('BOTTOMPADDING', (0,1), (-1,1), 8),
        ('LEFTPADDING', (0,0), (-1,-1), 12),
        ('RIGHTPADDING', (0,0), (-1,-1), 12),
    ]))
    story.append(t_login)

    story.append(Spacer(1, 14))

    # 2. What this Software Does (4 Clean Cards in 2x2 Grid)
    story.append(Paragraph("<b>CORE FEATURES AT A GLANCE</b>", styles['SectionHeader']))
    story.append(Spacer(1, 6))

    col_w = (USABLE_WIDTH - 10) / 2  # ~252 pt each

    card1 = create_feature_card(
        "Instant Point of Sale Billing",
        "Search customers or type phone numbers to auto-fill details. Add products with live barcode/name search, auto-calculate 5% VAT, and print clean A4 invoices.",
        "1", styles, col_w
    )
    card2 = create_feature_card(
        "Real-Time Stock Tracking",
        "Stock quantity automatically deducts upon checkout. Visual warnings notify you on low stock. If an invoice is voided, stock is restored instantly.",
        "2", styles, col_w
    )
    card3 = create_feature_card(
        "Official Bilingual A4 Invoices",
        "Prints clean UAE-compliant A4 tax invoices with Arabic & English headers, company logo, phone, address, and your official 15-digit TRN.",
        "3", styles, col_w
    )
    card4 = create_feature_card(
        "Daily & Monthly Tax Reports",
        "Check today's sales total, cash vs. card breakdown, and generate monthly tax figures ready for your accountant's VAT 201 filing.",
        "4", styles, col_w
    )

    grid_tbl = Table([
        [card1, card2],
        [card3, card4]
    ], colWidths=[col_w + 5, col_w + 5])
    grid_tbl.setStyle(TableStyle([
        ('VALIGN', (0,0), (-1,-1), 'TOP'),
        ('LEFTPADDING', (0,0), (-1,-1), 0),
        ('RIGHTPADDING', (0,0), (-1,-1), 0),
        ('TOPPADDING', (0,0), (-1,-1), 3),
        ('BOTTOMPADDING', (0,0), (-1,-1), 3),
    ]))
    story.append(grid_tbl)

    story.append(Spacer(1, 14))

    # 3. How to Make a Sale (4 Simple Steps)
    story.append(Paragraph("<b>HOW TO MAKE A SALE (SIMPLE 4 STEPS)</b>", styles['SectionHeader']))
    story.append(Spacer(1, 6))

    step_w = (USABLE_WIDTH - 15) / 4
    steps_data = [
        [
            Paragraph("1", styles['StepNum']),
            Paragraph("2", styles['StepNum']),
            Paragraph("3", styles['StepNum']),
            Paragraph("4", styles['StepNum'])
        ],
        [
            Paragraph("Select Customer", styles['StepTitle']),
            Paragraph("Add Products", styles['StepTitle']),
            Paragraph("Discount & Pay", styles['StepTitle']),
            Paragraph("Save & Print", styles['StepTitle'])
        ],
        [
            Paragraph("Type name or contact. Returning clients auto-complete.", styles['StepDesc']),
            Paragraph("Search item by name/SKU. Quantity & VAT auto-calculate.", styles['StepDesc']),
            Paragraph("Choose Cash, Card or Bank. Apply discount if needed.", styles['StepDesc']),
            Paragraph("Click Save & Print. The A4 print dialog opens instantly!", styles['StepDesc'])
        ]
    ]
    t_steps = Table(steps_data, colWidths=[step_w, step_w, step_w, step_w])
    t_steps.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,-1), COLOR_CARD_BG),
        ('BOX', (0,0), (-1,-1), 0.6, COLOR_BORDER),
        ('INNERGRID', (0,0), (-1,-1), 0.35, COLOR_BORDER),
        ('ALIGN', (0,0), (-1,-1), 'CENTER'),
        ('VALIGN', (0,0), (-1,-1), 'TOP'),
        ('TOPPADDING', (0,0), (-1,-1), 6),
        ('BOTTOMPADDING', (0,0), (-1,-1), 8),
        ('LEFTPADDING', (0,0), (-1,-1), 6),
        ('RIGHTPADDING', (0,0), (-1,-1), 6),
    ]))
    story.append(t_steps)

    story.append(Spacer(1, 14))

    # 4. Quick Key Controls Panel
    ctrl_data = [
        [
            Paragraph("<b>KEYBOARD SPEED TIPS</b>", styles['CardHeading']),
            Paragraph("Use the <b>Tab</b> key to navigate quickly between Customer, Product, Quantity, and Discount fields without reaching for the mouse.", styles['CardBodySmall'])
        ],
        [
            Paragraph("<b>SEARCH & REPRINTS</b>", styles['CardHeading']),
            Paragraph("Need to reprint a past bill? Click <b>Invoices History</b> in the sidebar, search the customer or bill number, and click <b>Print</b>.", styles['CardBodySmall'])
        ]
    ]
    t_ctrl = Table(ctrl_data, colWidths=[130, USABLE_WIDTH - 130])
    t_ctrl.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,-1), COLOR_WHITE),
        ('BOX', (0,0), (-1,-1), 0.6, COLOR_BORDER),
        ('INNERGRID', (0,0), (-1,-1), 0.35, COLOR_BORDER),
        ('TOPPADDING', (0,0), (-1,-1), 6),
        ('BOTTOMPADDING', (0,0), (-1,-1), 6),
        ('LEFTPADDING', (0,0), (-1,-1), 8),
        ('RIGHTPADDING', (0,0), (-1,-1), 8),
    ]))
    story.append(t_ctrl)

    story.append(PageBreak())

    # ═════════════════════════════════════════════════════════════════════════
    # PAGE 2: BACKUP SYSTEM + SETTINGS + TIPS + DEVELOPER ATTRIBUTION
    # ═════════════════════════════════════════════════════════════════════════
    story.append(Spacer(1, 6))

    # 1. The Backup Feature (Hero Highlight!)
    story.append(Paragraph("<b>AUTOMATIC CLOUD & EXCEL BACKUP (YOUR DATA IS SAFE)</b>", styles['TealCardHeading']))
    story.append(Spacer(1, 5))

    backup_content = [
        [
            Paragraph(
                "<b>1. Live OneDrive Excel Sync (Automatic):</b><br/>"
                "Every single invoice you create is immediately written into an Excel spreadsheet in your OneDrive folder: "
                "<code>customers-2026.xlsx</code>. Inside the workbook, sales are organized into monthly sheets (<i>Jan-2026, Feb-2026</i>, etc.). "
                "You can open and view all your sales on your mobile phone or laptop via OneDrive anytime!",
                styles['CardBody']
            )
        ],
        [
            Paragraph(
                "<b>2. 1-Click Database Export (Local Backup):</b><br/>"
                "Open <b>Settings</b> (gear icon in sidebar) and click <b>Export Backup</b>. The app downloads a complete snapshot of your entire database: "
                "<code>pos-backup.db</code>. Copy this file to a USB flash drive once a week for total peace of mind.",
                styles['CardBody']
            )
        ],
        [
            Paragraph(
                "<b>3. 1-Minute Computer Migration (Restore Backup):</b><br/>"
                "Bought a new shop laptop? Simply install Image Office POS, go to <b>Settings > Restore Database</b>, select your "
                "<code>pos-backup.db</code> file, and all your products, customers, and invoice history are back instantly!",
                styles['CardBody']
            )
        ]
    ]
    t_backup = Table(backup_content, colWidths=[USABLE_WIDTH])
    t_backup.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,-1), COLOR_TEAL_BG),
        ('BOX', (0,0), (-1,-1), 0.8, COLOR_TEAL_BORDER),
        ('LINEBEFORE', (0,0), (0,-1), 3.5, COLOR_TEAL),
        ('TOPPADDING', (0,0), (-1,-1), 7),
        ('BOTTOMPADDING', (0,0), (-1,-1), 7),
        ('LEFTPADDING', (0,0), (-1,-1), 12),
        ('RIGHTPADDING', (0,0), (-1,-1), 12),
        ('INNERGRID', (0,0), (-1,-1), 0.35, COLOR_TEAL_BORDER),
    ]))
    story.append(t_backup)

    story.append(Spacer(1, 14))

    # 2. Store Profile & Settings (UAE TRN & VAT)
    story.append(Paragraph("<b>STORE SETUP & TAX CONFIGURATION</b>", styles['SectionHeader']))
    story.append(Spacer(1, 5))

    settings_summary = [
        [
            Paragraph("<b>Store Trade Name:</b> IMAGE OFFICE", styles['CardBody']),
            Paragraph("<b>Tax Number (TRN):</b> 100335760300003", styles['CardBody'])
        ],
        [
            Paragraph("<b>Standard VAT Rate:</b> 5.0% (Auto-applied)", styles['CardBody']),
            Paragraph("<b>OneDrive Sync Folder:</b> User configured path", styles['CardBody'])
        ],
        [
            Paragraph("<b>Store Location & Phone:</b> Printed on bill header", styles['CardBody']),
            Paragraph("<b>Configuration Access:</b> Settings icon in sidebar", styles['CardBody'])
        ]
    ]
    t_settings = Table(settings_summary, colWidths=[USABLE_WIDTH/2, USABLE_WIDTH/2])
    t_settings.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,-1), COLOR_CARD_BG),
        ('BOX', (0,0), (-1,-1), 0.6, COLOR_BORDER),
        ('INNERGRID', (0,0), (-1,-1), 0.35, COLOR_BORDER),
        ('TOPPADDING', (0,0), (-1,-1), 6),
        ('BOTTOMPADDING', (0,0), (-1,-1), 6),
        ('LEFTPADDING', (0,0), (-1,-1), 10),
        ('RIGHTPADDING', (0,0), (-1,-1), 10),
    ]))
    story.append(t_settings)

    story.append(Spacer(1, 14))

    # 3. Quick Tips for Daily Use
    story.append(Paragraph("<b>QUICK OPERATIONAL TIPS</b>", styles['SectionHeader']))
    story.append(Spacer(1, 5))

    tips = [
        "<b>Printer Setup:</b> In the Windows Print window, set Margins to <i>'None'</i> or <i>'Minimum'</i> and check <i>'Background Graphics'</i> so the vertical brand strip prints beautifully.",
        "<b>Voiding an Invoice:</b> Made a mistake on a sale? Go to <b>Invoices History</b> and click <b>Void</b>. The items will automatically be added back to your stock.",
        "<b>Keep OneDrive Open:</b> Ensure the Microsoft OneDrive cloud icon in your Windows taskbar is running so Excel backups sync in real-time."
    ]
    tips_content = [[Paragraph(f"* {tip}", styles['CardBody'])] for tip in tips]
    t_tips = Table(tips_content, colWidths=[USABLE_WIDTH])
    t_tips.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,-1), COLOR_WHITE),
        ('BOX', (0,0), (-1,-1), 0.6, COLOR_BORDER),
        ('TOPPADDING', (0,0), (-1,-1), 6),
        ('BOTTOMPADDING', (0,0), (-1,-1), 6),
        ('LEFTPADDING', (0,0), (-1,-1), 10),
        ('RIGHTPADDING', (0,0), (-1,-1), 10),
    ]))
    story.append(t_tips)

    story.append(Spacer(1, 20))

    # ═════════════════════════════════════════════════════════════════════════
    # 4. DEVELOPER ATTRIBUTION AT THE VERY BOTTOM
    # Mention at the very bottom: Overall developers - Vivek and Atul Krishna
    # ═════════════════════════════════════════════════════════════════════════
    final_dev_box = [
        [Paragraph("SYSTEM DEVELOPMENT & ENGINEERING", styles['CardHeading'])],
        [Spacer(1, 4)],
        [Paragraph("Overall developers - Vivek and Atul Krishna", styles['BottomDevTitle'])],
        [Spacer(1, 3)],
        [Paragraph("Image Office POS Billing & Inventory Software  *  Tailored Desktop Handover Edition", styles['BottomDevSub'])],
        [Spacer(1, 3)],
        [Paragraph("All software files, database schema, and automated cloud sync are fully deployed and ready for operation.", styles['BottomDevMeta'])]
    ]
    t_dev_final = Table(final_dev_box, colWidths=[USABLE_WIDTH])
    t_dev_final.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,-1), COLOR_PRIMARY_BG),
        ('BOX', (0,0), (-1,-1), 1.2, COLOR_PRIMARY),
        ('ALIGN', (0,0), (-1,-1), 'CENTER'),
        ('TOPPADDING', (0,0), (-1,-1), 12),
        ('BOTTOMPADDING', (0,0), (-1,-1), 12),
        ('LEFTPADDING', (0,0), (-1,-1), 12),
        ('RIGHTPADDING', (0,0), (-1,-1), 12),
    ]))
    story.append(t_dev_final)

    doc.build(story, canvasmaker=HandoverCanvas)
    print(f"Generated clean handover PDF successfully: {output_path}")


if __name__ == "__main__":
    out_file = os.path.abspath("Image_Office_POS_Handover.pdf")
    build_handover_pdf(out_file)
