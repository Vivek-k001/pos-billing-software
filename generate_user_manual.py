import os
import sys
import pymupdf  # for rendering verification
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.pdfgen import canvas
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image, KeepTogether, PageBreak
)
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT, TA_JUSTIFY

# ══════════════════════════════════════════════════════════════════════════════
# COLOR PALETTE SPECIFICATION
# Primary: Crimson Red (#C00026) - matches app theme, buttons, titles & badges
# Secondary: Slate Charcoal (#1E293B) - dark, readable, elegant headings
# Accent / Soft Backgrounds: #FFF0F2, #F8FAFC, #F0FDFA, #FFFBEB
# Borders: #F5C0C8, #E2E8F0
# ══════════════════════════════════════════════════════════════════════════════
COLOR_PRIMARY = colors.HexColor("#C00026")
COLOR_PRIMARY_DARK = colors.HexColor("#8E001C")
COLOR_PRIMARY_LIGHT = colors.HexColor("#FFF0F2")
COLOR_PRIMARY_BORDER = colors.HexColor("#F5C0C8")
COLOR_DARK = colors.HexColor("#1E293B")
COLOR_BODY = colors.HexColor("#334155")
COLOR_MUTED = colors.HexColor("#64748B")
COLOR_LIGHT_BG = colors.HexColor("#F8FAFC")
COLOR_BORDER = colors.HexColor("#E2E8F0")
COLOR_SUCCESS = colors.HexColor("#0F766E")
COLOR_SUCCESS_BG = colors.HexColor("#F0FDFA")
COLOR_SUCCESS_BORDER = colors.HexColor("#99F6E4")
COLOR_WARNING = colors.HexColor("#B45309")
COLOR_WARNING_BG = colors.HexColor("#FFFBEB")
COLOR_WARNING_BORDER = colors.HexColor("#FDE68A")
COLOR_WHITE = colors.HexColor("#FFFFFF")

PAGE_WIDTH, PAGE_HEIGHT = A4  # 595.27 x 841.89 pt
MARGIN = 48  # 48 pt margin = ~0.67 in
USABLE_WIDTH = PAGE_WIDTH - (MARGIN * 2)  # 499.27 pt


class NumberedCanvas(canvas.Canvas):
    def __init__(self, *args, **kwargs):
        super(NumberedCanvas, self).__init__(*args, **kwargs)
        self._saved_page_states = []

    def showPage(self):
        self._saved_page_states.append(dict(self.__dict__))
        self._startPage()

    def save(self):
        num_pages = len(self._saved_page_states)
        for state in self._saved_page_states:
            self.__dict__.update(state)
            self.draw_page_decorations(num_pages)
            super(NumberedCanvas, self).showPage()
        super(NumberedCanvas, self).save()

    def draw_page_decorations(self, page_count):
        self.saveState()
        if self._pageNumber == 1:
            # Minimal top brand ribbon on cover
            self.setFillColor(COLOR_PRIMARY)
            self.rect(0, PAGE_HEIGHT - 6, PAGE_WIDTH, 6, stroke=0, fill=1)
            self.restoreState()
            return

        # Running Header (Pages 2+)
        self.setFont("Helvetica-Bold", 8)
        self.setFillColor(COLOR_PRIMARY)
        self.drawString(MARGIN, PAGE_HEIGHT - 34, "IMAGE OFFICE POS")

        self.setFont("Helvetica", 8)
        self.setFillColor(COLOR_MUTED)
        self.drawString(MARGIN + 88, PAGE_HEIGHT - 34, "|   Official User Manual & Operating Guide")

        self.setFont("Helvetica-Bold", 7.5)
        self.setFillColor(COLOR_DARK)
        self.drawRightString(PAGE_WIDTH - MARGIN, PAGE_HEIGHT - 34, "DESKTOP EDITION  v1.0")

        self.setStrokeColor(COLOR_PRIMARY_BORDER)
        self.setLineWidth(0.6)
        self.line(MARGIN, PAGE_HEIGHT - 40, PAGE_WIDTH - MARGIN, PAGE_HEIGHT - 40)

        # Running Footer (Pages 2+)
        self.setStrokeColor(COLOR_BORDER)
        self.setLineWidth(0.6)
        self.line(MARGIN, 40, PAGE_WIDTH - MARGIN, 40)

        self.setFont("Helvetica", 7.5)
        self.setFillColor(COLOR_MUTED)
        if self._pageNumber == page_count:
            # Final page footer attribution
            self.drawString(MARGIN, 28, "Image Office POS System  *  Overall developers - Vivek and Atul Krishna")
        else:
            self.drawString(MARGIN, 28, "Image Office POS Billing & Inventory  *  Confidential & Proprietary")

        page_str = f"Page {self._pageNumber} of {page_count}"
        self.drawRightString(PAGE_WIDTH - MARGIN, 28, page_str)

        self.restoreState()


def get_styles():
    styles = getSampleStyleSheet()

    styles.add(ParagraphStyle(
        name='DocTitle',
        fontName='Helvetica-Bold',
        fontSize=24,
        leading=28,
        textColor=COLOR_PRIMARY
    ))

    styles.add(ParagraphStyle(
        name='DocSubtitle',
        fontName='Helvetica',
        fontSize=12,
        leading=16,
        textColor=COLOR_DARK
    ))

    styles.add(ParagraphStyle(
        name='CoverBadge',
        fontName='Helvetica-Bold',
        fontSize=8.5,
        leading=11,
        textColor=COLOR_PRIMARY_DARK
    ))

    styles.add(ParagraphStyle(
        name='ChapterTitle',
        fontName='Helvetica-Bold',
        fontSize=13.5,
        leading=17,
        textColor=COLOR_PRIMARY,
        spaceBefore=0,
        spaceAfter=3,
        keepWithNext=True
    ))

    styles.add(ParagraphStyle(
        name='ChapterSubtitle',
        fontName='Helvetica',
        fontSize=8.5,
        leading=12,
        textColor=COLOR_MUTED,
        spaceAfter=8,
        keepWithNext=True
    ))

    styles.add(ParagraphStyle(
        name='SectionHeading',
        fontName='Helvetica-Bold',
        fontSize=10,
        leading=13.5,
        textColor=COLOR_DARK,
        spaceBefore=7,
        spaceAfter=3,
        keepWithNext=True
    ))

    styles.add(ParagraphStyle(
        name='SubSectionHeading',
        fontName='Helvetica-Bold',
        fontSize=8.5,
        leading=12,
        textColor=COLOR_PRIMARY_DARK,
        spaceBefore=5,
        spaceAfter=2,
        keepWithNext=True
    ))

    styles.add(ParagraphStyle(
        name='ManualBody',
        fontName='Helvetica',
        fontSize=8.3,
        leading=12,
        textColor=COLOR_BODY,
        spaceAfter=5
    ))

    styles.add(ParagraphStyle(
        name='ManualBodyJustified',
        fontName='Helvetica',
        fontSize=8.3,
        leading=12,
        textColor=COLOR_BODY,
        spaceAfter=5,
        alignment=TA_JUSTIFY
    ))

    styles.add(ParagraphStyle(
        name='BulletItem',
        fontName='Helvetica',
        fontSize=8.2,
        leading=11.8,
        textColor=COLOR_BODY,
        leftIndent=12,
        firstLineIndent=-9,
        spaceAfter=2.5
    ))

    styles.add(ParagraphStyle(
        name='TableHeader',
        fontName='Helvetica-Bold',
        fontSize=7.8,
        leading=10,
        textColor=COLOR_WHITE
    ))

    styles.add(ParagraphStyle(
        name='TableCell',
        fontName='Helvetica',
        fontSize=7.6,
        leading=10.2,
        textColor=COLOR_BODY
    ))

    styles.add(ParagraphStyle(
        name='TableCellBold',
        fontName='Helvetica-Bold',
        fontSize=7.6,
        leading=10.2,
        textColor=COLOR_DARK
    ))

    styles.add(ParagraphStyle(
        name='CalloutTitle',
        fontName='Helvetica-Bold',
        fontSize=8.2,
        leading=11
    ))

    styles.add(ParagraphStyle(
        name='CalloutText',
        fontName='Helvetica',
        fontSize=7.8,
        leading=11,
        textColor=COLOR_DARK
    ))

    styles.add(ParagraphStyle(
        name='DeveloperTitle',
        fontName='Helvetica-Bold',
        fontSize=12,
        leading=16,
        textColor=COLOR_PRIMARY,
        alignment=TA_CENTER
    ))

    styles.add(ParagraphStyle(
        name='DeveloperSub',
        fontName='Helvetica',
        fontSize=8.2,
        leading=12,
        textColor=COLOR_DARK,
        alignment=TA_CENTER
    ))

    styles.add(ParagraphStyle(
        name='DeveloperSmall',
        fontName='Helvetica',
        fontSize=7.5,
        leading=10.5,
        textColor=COLOR_MUTED,
        alignment=TA_CENTER
    ))

    return styles


def create_callout(title, text, callout_type="info", styles=None):
    if callout_type == "tip":
        border_col = COLOR_SUCCESS
        bg_col = COLOR_SUCCESS_BG
        title_col = COLOR_SUCCESS
        prefix = "PRO TIP: "
    elif callout_type == "warning":
        border_col = COLOR_WARNING
        bg_col = COLOR_WARNING_BG
        title_col = COLOR_WARNING
        prefix = "IMPORTANT NOTICE: "
    else:
        border_col = COLOR_PRIMARY
        bg_col = COLOR_PRIMARY_LIGHT
        title_col = COLOR_PRIMARY
        prefix = "SYSTEM DIRECTIVE: "

    content = [
        Paragraph(f"<b><font color='{title_col.hexval()}'>{prefix}{title}</font></b>", styles['CalloutTitle']),
        Spacer(1, 2),
        Paragraph(text, styles['CalloutText'])
    ]

    t = Table([[content]], colWidths=[USABLE_WIDTH])
    t.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,-1), bg_col),
        ('BOX', (0,0), (-1,-1), 0.5, border_col),
        ('LINEBEFORE', (0,0), (0,-1), 3.5, border_col),
        ('TOPPADDING', (0,0), (-1,-1), 5),
        ('BOTTOMPADDING', (0,0), (-1,-1), 5),
        ('LEFTPADDING', (0,0), (-1,-1), 10),
        ('RIGHTPADDING', (0,0), (-1,-1), 10),
    ]))
    return t


def create_table(header_data, rows_data, col_widths, styles):
    data = []
    # Header
    hdr_row = [Paragraph(f"<b>{h}</b>", styles['TableHeader']) for h in header_data]
    data.append(hdr_row)

    # Rows
    for r_idx, r in enumerate(rows_data):
        row_cells = []
        for c_idx, cell in enumerate(r):
            if c_idx == 0:
                row_cells.append(Paragraph(str(cell), styles['TableCellBold']))
            else:
                row_cells.append(Paragraph(str(cell), styles['TableCell']))
        data.append(row_cells)

    t = Table(data, colWidths=col_widths)
    t_style = [
        ('BACKGROUND', (0,0), (-1,0), COLOR_PRIMARY),
        ('ALIGN', (0,0), (-1,-1), 'LEFT'),
        ('VALIGN', (0,0), (-1,-1), 'TOP'),
        ('TOPPADDING', (0,0), (-1,-1), 4),
        ('BOTTOMPADDING', (0,0), (-1,-1), 4),
        ('LEFTPADDING', (0,0), (-1,-1), 5),
        ('RIGHTPADDING', (0,0), (-1,-1), 5),
        ('BOX', (0,0), (-1,-1), 0.5, COLOR_BORDER),
        ('INNERGRID', (0,0), (-1,-1), 0.35, COLOR_BORDER),
    ]

    for i in range(1, len(data)):
        if i % 2 == 0:
            t_style.append(('BACKGROUND', (0, i), (-1, i), COLOR_LIGHT_BG))
        else:
            t_style.append(('BACKGROUND', (0, i), (-1, i), COLOR_WHITE))

    t.setStyle(TableStyle(t_style))
    return t


def build_manual_pdf(pdf_path):
    doc = SimpleDocTemplate(
        pdf_path,
        pagesize=A4,
        leftMargin=MARGIN,
        rightMargin=MARGIN,
        topMargin=MARGIN,
        bottomMargin=MARGIN
    )

    styles = get_styles()
    story = []

    # ═════════════════════════════════════════════════════════════════════════
    # PAGE 1: COVER PAGE
    # ═════════════════════════════════════════════════════════════════════════
    story.append(Spacer(1, 15))

    opt_logo = os.path.abspath("pdf_preview/logo_optimized.png")
    raw_logo = os.path.abspath("frontend/public/logo1.png")
    if os.path.exists(opt_logo):
        logo_img = Image(opt_logo, width=74, height=74)
    elif os.path.exists(raw_logo):
        logo_img = Image(raw_logo, width=74, height=74)
    else:
        logo_img = Paragraph("<b>IMAGE OFFICE</b>", styles['DocTitle'])

    cover_hdr_tbl = Table([
        [
            logo_img,
            [
                Paragraph("IMAGE OFFICE POS", styles['DocTitle']),
                Spacer(1, 2),
                Paragraph("Enterprise Point of Sale & Inventory Billing System", styles['DocSubtitle']),
                Spacer(1, 3),
                Paragraph("<font color='#C00026'><b>DESKTOP USER MANUAL & SYSTEM GUIDE</b></font>  *  RELEASE v1.0", styles['CoverBadge'])
            ]
        ]
    ], colWidths=[84, USABLE_WIDTH - 84])
    cover_hdr_tbl.setStyle(TableStyle([
        ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
        ('LEFTPADDING', (0,0), (-1,-1), 0),
        ('RIGHTPADDING', (0,0), (-1,-1), 0),
        ('TOPPADDING', (0,0), (-1,-1), 0),
        ('BOTTOMPADDING', (0,0), (-1,-1), 0),
    ]))
    story.append(cover_hdr_tbl)

    story.append(Spacer(1, 10))

    # Crimson Brand Line
    brand_bar = Table([[""]], colWidths=[USABLE_WIDTH], rowHeights=[2.5])
    brand_bar.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,-1), COLOR_PRIMARY),
        ('TOPPADDING', (0,0), (-1,-1), 0),
        ('BOTTOMPADDING', (0,0), (-1,-1), 0),
    ]))
    story.append(brand_bar)

    story.append(Spacer(1, 12))

    # Executive Summary Callout
    exec_summary = (
        "This official User Manual provides complete operational instructions for configuring, operating, and maintaining "
        "the <b>Image Office POS Desktop System</b>. Engineered as an offline-first desktop solution powered by an embedded "
        "Node.js Express backend and zero-latency SQLite database, Image Office POS delivers instant A4 tax invoice printing, "
        "customer autocompletion, real-time inventory management, and automated dual-write synchronization with Microsoft OneDrive Excel."
    )
    story.append(create_callout("PUBLICATION SCOPE & OBJECTIVE", exec_summary, "tip", styles))

    story.append(Spacer(1, 12))

    # System Architecture Highlights Table
    arch_hdr = ["CORE ATTRIBUTE", "IMPLEMENTATION ARCHITECTURE", "OPERATIONAL BENEFIT"]
    arch_rows = [
        ["Desktop Architecture", "Electron Desktop Container + React 18 + Embedded Express", "100% offline autonomy; no external cloud dependency"],
        ["Database Engine", "SQLite3 via better-sqlite3 with WAL (Write-Ahead Logging)", "Atomic transactions, zero network latency, instant queries"],
        ["Tax Compliance", "UAE Federal Tax Authority (FTA) 15-digit TRN & 5% VAT rate", "Legally compliant A4 bilingual tax invoices (English/Arabic)"],
        ["Cloud Sync Engine", "Automated dual-write to Microsoft OneDrive (customers-YYYY.xlsx)", "Real-time Excel backup by month without halting checkout"],
        ["Inventory Lifecycle", "Real-time stock deduction, low stock alerts & auto-restitution", "Prevents stockouts; restores stock automatically on void"],
        ["Disaster Recovery", "Hot SQLite snapshot export + verified PRAGMA integrity restore", "Rapid migration to new POS terminals in under 5 minutes"]
    ]
    story.append(create_table(arch_hdr, arch_rows, [105, 205, USABLE_WIDTH - 310], styles))

    story.append(Spacer(1, 12))

    # Environment & Deployment Metadata Grid
    env_data = [
        [
            Paragraph("<b>Target Operating System:</b> Microsoft Windows 10/11 (64-bit)", styles['TableCellBold']),
            Paragraph("<b>Default Currency:</b> AED (United Arab Emirates Dirham)", styles['TableCell'])
        ],
        [
            Paragraph("<b>Primary Database Location:</b> %AppData%/Roaming/pos-system/pos.db", styles['TableCellBold']),
            Paragraph("<b>Standard VAT Setting:</b> 5.0% (Configurable in Settings)", styles['TableCell'])
        ],
        [
            Paragraph("<b>Default Server Port:</b> localhost:5000 (Internal Loopback)", styles['TableCellBold']),
            Paragraph("<b>Print Engine:</b> Native Windows Print Spooler (A4 Format)", styles['TableCell'])
        ]
    ]
    t_env = Table(env_data, colWidths=[USABLE_WIDTH/2, USABLE_WIDTH/2])
    t_env.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,-1), COLOR_LIGHT_BG),
        ('BOX', (0,0), (-1,-1), 0.5, COLOR_BORDER),
        ('INNERGRID', (0,0), (-1,-1), 0.35, COLOR_BORDER),
        ('TOPPADDING', (0,0), (-1,-1), 5),
        ('BOTTOMPADDING', (0,0), (-1,-1), 5),
        ('LEFTPADDING', (0,0), (-1,-1), 8),
        ('RIGHTPADDING', (0,0), (-1,-1), 8),
    ]))
    story.append(t_env)

    story.append(Spacer(1, 16))

    # Cover Page Developer Attribution
    cover_dev = [
        [Paragraph("ENGINEERED & DEVELOPED BY", styles['CoverBadge'])],
        [Spacer(1, 2)],
        [Paragraph("Overall developers - Vivek and Atul Krishna", styles['DeveloperTitle'])],
        [Paragraph("Image Office Systems  *  Architecture, Desktop Shell, Database & Dual-Sync Engine", styles['DeveloperSub'])]
    ]
    t_cdev = Table(cover_dev, colWidths=[USABLE_WIDTH])
    t_cdev.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,-1), COLOR_PRIMARY_LIGHT),
        ('BOX', (0,0), (-1,-1), 1, COLOR_PRIMARY_BORDER),
        ('ALIGN', (0,0), (-1,-1), 'CENTER'),
        ('TOPPADDING', (0,0), (-1,-1), 8),
        ('BOTTOMPADDING', (0,0), (-1,-1), 8),
    ]))
    story.append(t_cdev)

    story.append(PageBreak())

    # ═════════════════════════════════════════════════════════════════════════
    # PAGE 2: CHAPTER 1 — SYSTEM ARCHITECTURE & REQUIREMENTS
    # ═════════════════════════════════════════════════════════════════════════
    story.append(Paragraph("1. SYSTEM ARCHITECTURE & PREREQUISITES", styles['ChapterTitle']))
    story.append(Paragraph("Understanding the core architectural foundation, data flow, and hardware requirements.", styles['ChapterSubtitle']))

    story.append(Paragraph("1.1 Offline-First Architecture & Technology Stack", styles['SectionHeading']))
    story.append(Paragraph(
        "Image Office POS is engineered to eliminate point-of-sale vulnerabilities associated with network disruptions. "
        "Retail stores, wholesale warehouses, and counter staff cannot afford checkout delays caused by internet latencies. "
        "The system executes entirely on the host Windows computer using an embedded multi-process model:",
        styles['ManualBodyJustified']
    ))

    tech_bullets = [
        "<b>Electron Desktop Shell (main.js):</b> Launches the native desktop application window, configures secure inter-process communication (IPC), assigns the writable AppData database directory, and boots the hidden backend server.",
        "<b>Express API Backend (backend/server.js):</b> Runs locally on <code>localhost:5000</code>. Provides clean REST endpoints for authentication, products, customers, billing, and automated backup operations.",
        "<b>SQLite Relational Engine (backend/config/db.js):</b> Uses <code>better-sqlite3</code> running with <code>PRAGMA journal_mode = WAL</code> (Write-Ahead Logging). This allows cashiers to create invoices while analytics queries read data simultaneously with zero lock friction.",
        "<b>React 18 & Vite Frontend (frontend/):</b> A fast, highly responsive user interface featuring custom keyboard shortcuts, instant customer and product autocomplete, real-time total calculations, and an A4 print preview engine.",
        "<b>Asynchronous Excel Dual-Write (backend/services/excelBackup.js):</b> Automatically appends completed sales to an annual Excel workbook (<code>customers-YYYY.xlsx</code>) split into monthly sheets, writing simultaneously to local storage and Microsoft OneDrive."
    ]
    for b in tech_bullets:
        story.append(Paragraph(f"* {b}", styles['BulletItem']))

    story.append(Spacer(1, 6))

    story.append(Paragraph("1.2 Hardware & Environmental Specifications", styles['SectionHeading']))
    story.append(Paragraph(
        "To ensure continuous, high-performance billing and smooth invoice rendering, the billing terminal should meet the following specifications:",
        styles['ManualBody']
    ))

    hw_hdr = ["COMPONENT", "MINIMUM SPECIFICATION", "RECOMMENDED SPECIFICATION"]
    hw_rows = [
        ["Processor (CPU)", "Intel Core i3 / AMD Ryzen 3 (2.0 GHz Dual-Core)", "Intel Core i5 / AMD Ryzen 5 (Quad-Core 2.5 GHz+)"],
        ["System Memory (RAM)", "4 GB DDR4", "8 GB DDR4 or higher"],
        ["Storage Drive", "500 MB free SSD storage space", "SSD NVMe with Microsoft OneDrive sync enabled"],
        ["Display Monitor", "1280 x 720 resolution (HD)", "1920 x 1080 (Full HD) 16:9 for optimal POS grid view"],
        ["Printer Support", "Standard Windows Print Spooler (USB / Network)", "A4 Laser Printer or High-Speed Tank Printer (e.g. Epson/Canon)"],
        ["Operating System", "Microsoft Windows 10 (64-bit, Version 19041+)", "Microsoft Windows 11 (64-bit Professional Edition)"]
    ]
    story.append(create_table(hw_hdr, hw_rows, [110, 185, USABLE_WIDTH - 295], styles))

    story.append(Spacer(1, 8))
    story.append(create_callout(
        "NETWORK INDEPENDENCE",
        "Image Office POS requires NO constant internet connection for billing or printing. Internet access is only utilized when syncing database snapshots to Google Drive or uploading Excel records to Microsoft OneDrive.",
        "info",
        styles
    ))

    story.append(PageBreak())

    # ═════════════════════════════════════════════════════════════════════════
    # PAGE 3: TABLE OF CONTENTS & CHAPTER 2 (INSTALLATION & SETUP)
    # ═════════════════════════════════════════════════════════════════════════
    story.append(Paragraph("DOCUMENT TABLE OF CONTENTS", styles['ChapterTitle']))
    story.append(Paragraph("Quick reference roadmap to all chapters, configuration procedures, and workflows.", styles['ChapterSubtitle']))

    toc_hdr = ["CHAPTER", "TITLE & FUNCTIONAL COVERAGE", "PAGE"]
    toc_rows = [
        ["CHAPTER 1", "System Architecture & Hardware Specifications (Offline Model, SQLite WAL, Express)", "Page 2"],
        ["CHAPTER 2", "Installation & First-Time Setup (Windows Executable, AppData DB, Default Credentials)", "Page 3"],
        ["CHAPTER 3", "System Configuration & Store Profile (Company Profile, UAE TRN, 5% VAT, OneDrive Path)", "Page 4"],
        ["CHAPTER 4", "Inventory & Catalog Management (SKUs, Serials, Warranties, Low Stock, Restitution Cycle)", "Page 5"],
        ["CHAPTER 5", "Point of Sale & Invoicing Workflow (Autocomplete, Discounts, Payment, Bilingual A4 Print)", "Page 6"],
        ["CHAPTER 6", "Invoice History, Auditing & Voiding (Search, Reprinting, Voiding, Inventory Reversal)", "Page 7"],
        ["CHAPTER 7", "Sales Analytics & Business Reports (Executive Dashboard, Daily Register, Monthly Tax Ledger)", "Page 8"],
        ["CHAPTER 8", "Data Backup & Disaster Recovery (OneDrive Excel Sync, Hot DB Export, Verified Restore)", "Page 9"],
        ["CHAPTER 9", "Troubleshooting Matrix, Security Hardening & Maintenance FAQ", "Page 10"],
        ["CHAPTER 10", "System Engineering Credits & Maintenance Sign-off (Vivek and Atul Krishna)", "Page 10"]
    ]
    story.append(create_table(toc_hdr, toc_rows, [70, USABLE_WIDTH - 120, 50], styles))

    story.append(Spacer(1, 10))

    # Crimson Line Separator
    story.append(brand_bar)
    story.append(Spacer(1, 10))

    story.append(Paragraph("2. INSTALLATION & FIRST-TIME SETUP", styles['ChapterTitle']))
    story.append(Paragraph("Step-by-step procedure to provision and launch Image Office POS on Windows terminals.", styles['ChapterSubtitle']))

    story.append(Paragraph("2.1 Windows Installation Walkthrough", styles['SectionHeading']))
    inst_steps = [
        "<b>Transfer the Installer:</b> Copy the installation executable (<code>Image-Office-POS-Setup-1.0.0.exe</code>) to your terminal desktop or downloads folder.",
        "<b>Execute Installer:</b> Double-click the installer. If Microsoft SmartScreen appears, click <i>'More Info'</i> followed by <i>'Run Anyway'</i>.",
        "<b>Automated Extraction:</b> The installer installs all application binaries into <code>Program Files</code> and registers desktop and Start Menu shortcuts.",
        "<b>Data Path Provisioning:</b> During initial boot, Electron checks for writable storage and provisions the SQLite database inside <code>%AppData%/Roaming/pos-system/pos.db</code>. This ensures the database is never locked inside read-only Program Files directories.",
        "<b>Firewall Authorization:</b> When Windows prompts for loopback firewall access, allow access for <i>'Private Networks'</i> to enable the UI to speak with the internal Express backend."
    ]
    for s in inst_steps:
        story.append(Paragraph(f"* {s}", styles['BulletItem']))

    story.append(Spacer(1, 5))

    story.append(Paragraph("2.2 Default System Credentials", styles['SectionHeading']))
    cred_hdr = ["ROLE", "DEFAULT USERNAME", "DEFAULT PASSWORD", "ACCESS SCOPE"]
    cred_rows = [
        ["Administrator (Admin)", "admin  or  admin@pos.com", "admin123", "Full Access: Billing, Inventory, Reports, Settings, Cloud Backup"],
        ["Billing Staff (Staff)", "staff  or  staff@pos.com", "staff123", "Standard Access: Invoice Creation, History Lookup & Printing"]
    ]
    story.append(create_table(cred_hdr, cred_rows, [95, 125, 95, USABLE_WIDTH - 315], styles))

    story.append(Spacer(1, 6))
    story.append(create_callout(
        "MANDATORY SECURITY ACTION",
        "Upon initial sign-in, the store administrator must navigate to Settings to change the default password from 'admin123' to a robust, private passphrase.",
        "warning",
        styles
    ))

    story.append(PageBreak())

    # ═════════════════════════════════════════════════════════════════════════
    # PAGE 4: CHAPTER 3 — SYSTEM CONFIGURATION & STORE PROFILE
    # ═════════════════════════════════════════════════════════════════════════
    story.append(Paragraph("3. SYSTEM CONFIGURATION & STORE PROFILE", styles['ChapterTitle']))
    story.append(Paragraph("Configuring business legal identity, FTA tax registration, VAT defaults, and cloud storage.", styles['ChapterSubtitle']))

    story.append(Paragraph("3.1 Store Identity & UAE Tax Compliance Setup", styles['SectionHeading']))
    story.append(Paragraph(
        "Commercial invoices printed by Image Office POS are legally binding documents under UAE Federal Tax Authority (FTA) "
        "regulations. Before issuing sales invoices, configure your corporate identity via the <b>Settings</b> modal (click the gear icon in the sidebar):",
        styles['ManualBodyJustified']
    ))

    conf_items = [
        "<b>Company Name:</b> Set your registered corporate trade name (Default: <code>IMAGE OFFICE</code>). This title is prominently displayed on invoice headers and financial reports.",
        "<b>Address & Telephone:</b> Specify the storefront location, postal address, and contact numbers. Printed on the customer invoice header for customer reference and verification.",
        "<b>Tax Registration Number (TRN):</b> Enter your mandatory 15-digit FTA Tax Registration Number (Default: <code>100335760300003</code>). This number is printed prominently on both English and Arabic invoice headers.",
        "<b>Standard VAT Rate (%):</b> Default is established at <code>5.0%</code>. When cashiers add products marked as taxable, the system automatically applies 5% VAT across line totals.",
        "<b>Microsoft OneDrive Folder Path:</b> Enter the absolute file system path to your active OneDrive folder (e.g. <code>C:\\Users\\User\\OneDrive\\POS-Backup</code>). This activates real-time dual-write Excel synchronization."
    ]
    for ci in conf_items:
        story.append(Paragraph(f"* {ci}", styles['BulletItem']))

    story.append(Spacer(1, 6))

    story.append(Paragraph("3.2 Configuration Parameters Schema Table", styles['SectionHeading']))
    conf_tbl_hdr = ["CONFIGURATION PARAMETER", "DATABASE FIELD", "DEFAULT VALUE", "SYSTEM BEHAVIOR"]
    conf_tbl_rows = [
        ["Company Legal Name", "companyName", "IMAGE OFFICE", "Invoice header title and analytical reports branding"],
        ["Tax Registration (TRN)", "trn", "100335760300003", "Mandatory UAE FTA tax compliance header number"],
        ["Standard VAT Percentage", "vatRate", "5.0", "Auto-applied during product line item VAT calculations"],
        ["OneDrive Directory Path", "onedrivePath", "[Empty String]", "Triggers live dual-write customer workbook sync"],
        ["Automated DB Snapshot", "autoBackupEnabled", "0 (Disabled)", "Activates periodic local SQLite hot snapshot generation"]
    ]
    story.append(create_table(conf_tbl_hdr, conf_tbl_rows, [125, 95, 105, USABLE_WIDTH - 325], styles))

    story.append(Spacer(1, 8))

    story.append(Paragraph("3.3 Managing VAT Exemption & Zero-Rated Goods", styles['SectionHeading']))
    story.append(Paragraph(
        "While standard retail items in the UAE carry a 5% VAT rate, certain goods or international export transactions "
        "qualify for zero-rating or tax exemption. In Image Office POS, tax applicability can be controlled on both the product "
        "catalog level and the individual invoice item row:",
        styles['ManualBodyJustified']
    ))

    vat_points = [
        "<b>Catalog-Level Default:</b> Set <code>vatApplicable = 1</code> and <code>vat = 5</code> for standard items, or <code>vatApplicable = 0</code> for exempt medical, export, or government-certified supplies.",
        "<b>Line-Item Override:</b> Cashiers can toggle the VAT checkbox directly on any line item row during checkout if an exempt customer or bulk commercial export order requires zero tax calculation."
    ]
    for vp in vat_points:
        story.append(Paragraph(f"* {vp}", styles['BulletItem']))

    story.append(Spacer(1, 6))
    story.append(create_callout(
        "AUTOMATIC VAT CALCULATION FORMULA",
        "Line Total = (Quantity * Rate). Taxable VAT = Line Total * (VAT Rate / 100). "
        "Subtotal = Sum of all line totals. Net Grand Total = (Subtotal - Discount) + Total VAT Liability.",
        "tip",
        styles
    ))

    story.append(PageBreak())

    # ═════════════════════════════════════════════════════════════════════════
    # PAGE 5: CHAPTER 4 — INVENTORY & CATALOG MANAGEMENT
    # ═════════════════════════════════════════════════════════════════════════
    story.append(Paragraph("4. INVENTORY & CATALOG MANAGEMENT", styles['ChapterTitle']))
    story.append(Paragraph("Adding products, monitoring stock levels, serial numbers, warranties, and stock deduction.", styles['ChapterSubtitle']))

    story.append(Paragraph("4.1 Product Catalog Architecture", styles['SectionHeading']))
    story.append(Paragraph(
        "Accessed via <b>Product Management</b> in the sidebar, the inventory module enables comprehensive tracking "
        "of physical goods, consumables, serialized hardware, and services. Each product record maintains the following attributes:",
        styles['ManualBodyJustified']
    ))

    prod_attrs = [
        "<b>Product Name & Category:</b> Comprehensive descriptive name (e.g. 'HP LaserJet Pro M404dn Toner') and category. The category field features auto-suggestion as you type.",
        "<b>SKU (Stock Keeping Unit) & Barcode:</b> Unique alphanumeric identifier. Cashiers can scan barcodes or type SKUs on the POS screen for instant item population.",
        "<b>Sales Unit Price (AED):</b> Base retail price. The billing screen automatically calculates 5% VAT based on this unit price.",
        "<b>Stock On Hand & Maximum Stock:</b> Current inventory units available in the shop. Setting a Maximum Stock value enables visual inventory capacity monitoring in the analytics dashboard.",
        "<b>Serial Number Tracking:</b> Store hardware serial numbers for serialized electronics, printers, or appliances. Flows directly into the printable invoice.",
        "<b>Warranty Terms (Months):</b> Specify warranty coverage duration (e.g. 12 or 24 months). The system automatically prints warranty periods on the customer's invoice."
    ]
    for pa in prod_attrs:
        story.append(Paragraph(f"* {pa}", styles['BulletItem']))

    story.append(Spacer(1, 6))

    story.append(Paragraph("4.2 Inventory Automation & Restitution Cycle", styles['SectionHeading']))
    story.append(Paragraph(
        "Image Office POS manages inventory with atomic database transactions to guarantee stock consistency:",
        styles['ManualBody']
    ))

    inv_cycle_hdr = ["STAGE", "SYSTEM ACTION", "DATABASE MECHANISM"]
    inv_cycle_rows = [
        ["1. Sale Committed", "Invoice finalized and saved on POS screen", "SQLite transaction decrements product.stock by exact quantity purchased"],
        ["2. Low Stock Warning", "Stock quantity drops below safe threshold (<= 3 units)", "Visual warning pill displayed in Product Management and POS dropdown"],
        ["3. Out of Stock", "Stock quantity reaches 0 units", "System alerts cashier of stock depletion prior to checkout"],
        ["4. Transaction Void", "Invoice voided by admin in Invoices History", "Atomic SQL transaction adds exact quantities back to product.stock immediately"]
    ]
    story.append(create_table(inv_cycle_hdr, inv_cycle_rows, [95, 185, USABLE_WIDTH - 280], styles))

    story.append(Spacer(1, 8))

    story.append(Paragraph("4.3 Category Autocomplete & Rapid Catalog Entry", styles['SectionHeading']))
    story.append(Paragraph(
        "When entering new products, typing into the Category field filters previously registered categories in real-time. "
        "This maintains consistent classification across reports (e.g. 'Stationery', 'Printers', 'Toners', 'Maintenance') "
        "without generating duplicate or misspelled category groups.",
        styles['ManualBodyJustified']
    ))

    story.append(Spacer(1, 6))
    story.append(create_callout(
        "ACID TRANSACTION SAFETY",
        "All stock adjustments occur within atomic SQLite transactions (<code>BEGIN TRANSACTION ... COMMIT</code>). If a hardware crash or sudden power cut occurs during checkout, uncommitted changes roll back safely, preventing inventory corruption.",
        "info",
        styles
    ))

    story.append(PageBreak())

    # ═════════════════════════════════════════════════════════════════════════
    # PAGE 6: CHAPTER 5 — POINT OF SALE & INVOICING WORKFLOW
    # ═════════════════════════════════════════════════════════════════════════
    story.append(Paragraph("5. POINT OF SALE & INVOICING WORKFLOW", styles['ChapterTitle']))
    story.append(Paragraph("Cashier billing operations, customer lookup, line items, discounts, and payment methods.", styles['ChapterSubtitle']))

    story.append(Paragraph("5.1 Point of Sale Terminal Overview", styles['SectionHeading']))
    story.append(Paragraph(
        "The Point of Sale billing screen (accessed via <b>Invoice</b> in the left navigation sidebar) is engineered "
        "for maximum speed and accuracy. It eliminates unnecessary mouse clicks by providing smart autocompletion for both customers and items.",
        styles['ManualBodyJustified']
    ))

    story.append(Paragraph("5.2 Step-by-Step Billing Procedure", styles['SectionHeading']))
    billing_walkthrough = [
        "<b>Step 1: Customer Identification:</b> Begin typing the customer's name or contact number in the Customer Name field. A suggestions dropdown immediately appears showing matching past clients. Clicking a suggestion auto-fills their Location, Phone Contact, and Tax TRN.",
        "<b>Step 2: Adding Product Line Items:</b> In the item row, type the product name or SKU. A smart suggestion dropdown filters your inventory catalog in real-time. Click to select the item.",
        "<b>Step 3: Quantity & Rate Verification:</b> Enter the quantity sold. The system calculates the item subtotal, 5% VAT liability, and line total instantly. Cashiers can adjust unit rates if authorized for wholesale discounts.",
        "<b>Step 4: Serial Numbers & Warranty:</b> For serialized items, enter the hardware serial number and warranty duration in months. These values print cleanly on the customer's tax invoice for after-sales support.",
        "<b>Step 5: Supplementary Commercial Fields (B2B):</b> For corporate or wholesale orders, fill in supplementary details including Delivery Note (DN No & Date), Local Purchase Order (LPO No & Date), Service Report (SR No & Date), Equipment Brand, Model, and Machine Counter readings.",
        "<b>Step 6: Applying Discounts:</b> Enter any agreed discount and select the discount type: <b>Flat (AED)</b> or <b>Percentage (%)</b>. The net subtotal, VAT liability, and grand total recalculate dynamically.",
        "<b>Step 7: Selecting Payment Method:</b> Choose the transaction payment channel: <b>Cash</b>, <b>Card</b>, or <b>Bank Transfer</b>.",
        "<b>Step 8: Finalizing & Printing:</b> Click <b>Save & Print</b>. The system commits the invoice to SQLite, updates stock, dual-writes to the Excel ledger, and launches the Windows print dialog formatted for A4 paper."
    ]
    for bw in billing_walkthrough:
        story.append(Paragraph(f"* {bw}", styles['BulletItem']))

    story.append(Spacer(1, 6))

    # Invoice Data Fields Summary Table
    inv_fields_hdr = ["FIELD GROUP", "DATA ATTRIBUTES CAPTURED", "INVOICE IMPACT"]
    inv_fields_rows = [
        ["Invoice Header", "Invoice Number (INV-YYYYMMDD-00X), Current Date, TRN", "Unique sequence identifier & tax compliance"],
        ["Customer Info", "Customer Name, Location / City, Phone, Customer TRN", "Bilingual 'Bill To' customer declaration block"],
        ["Item Line Details", "Product Name, SKU, Serial No, Warranty, Qty, Rate, VAT", "Itemized sales grid with individual tax calculation"],
        ["B2B Project Meta", "Brand, Model, Total Counter, Contract No, DN No, LPO No", "Commercial documentation for B2B / wholesale accounts"],
        ["Financial Totals", "Gross Subtotal, Total VAT (5%), Net Discount, Grand Total", "Bottom financial totals box in AED currency"]
    ]
    story.append(create_table(inv_fields_hdr, inv_fields_rows, [100, 245, USABLE_WIDTH - 345], styles))

    story.append(Spacer(1, 6))
    story.append(create_callout(
        "HIGH-SPEED KEYBOARD WORKFLOW",
        "Cashiers can navigate between Customer Name, Product Search, Quantity, and Discount fields using the Tab key, enabling completely mouse-free checkout during peak store hours.",
        "tip",
        styles
    ))

    story.append(PageBreak())

    # ═════════════════════════════════════════════════════════════════════════
    # PAGE 7: BILINGUAL A4 INVOICE & CHAPTER 6 (INVOICE HISTORY & VOIDING)
    # ═════════════════════════════════════════════════════════════════════════
    story.append(Paragraph("5.3 The Bilingual A4 Tax Invoice Layout", styles['ChapterTitle']))
    story.append(Paragraph("Official UAE Federal Tax Authority compliant A4 invoice structure and print engine.", styles['ChapterSubtitle']))

    story.append(Paragraph(
        "Image Office POS features a purpose-built, high-resolution A4 tax invoice template styled to match "
        "commercial standards across the UAE and GCC:",
        styles['ManualBodyJustified']
    ))

    inv_layout_points = [
        "<b>Vertical Brand Strip (brand.jpg):</b> A modern left-side decorative brand banner adding commercial sophistication to every printed document.",
        "<b>Dual-Language Tax Headers:</b> Features bilingual English and Arabic column headers (Description / Item Name, Quantity, Rate / Unit Price, and Amount / Total) required for legal tax audits in the UAE.",
        "<b>Company Header & Tax TRN:</b> Bold company trading name, phone numbers, location address, and official 15-digit TRN clearly stated at the top.",
        "<b>Print Optimization (@media print):</b> Suppresses all screen elements (sidebars, search fields, buttons), ensuring only the clean invoice prints without margins or page bleed."
    ]
    for ilp in inv_layout_points:
        story.append(Paragraph(f"* {ilp}", styles['BulletItem']))

    story.append(Spacer(1, 8))
    story.append(brand_bar)
    story.append(Spacer(1, 8))

    story.append(Paragraph("6. INVOICE HISTORY, AUDITING & VOIDING", styles['ChapterTitle']))
    story.append(Paragraph("Searching sales records, reprinting past invoices, and handling transaction voiding.", styles['ChapterSubtitle']))

    story.append(Paragraph("6.1 Searching and Auditing Sales Invoices", styles['SectionHeading']))
    story.append(Paragraph(
        "Accessed via <b>Invoices History</b> in the sidebar, this screen maintains the permanent sales register. "
        "Store managers can review all past transactions, verify payment channels, and audit customer purchase histories:",
        styles['ManualBodyJustified']
    ))

    audit_features = [
        "<b>Real-Time Search Bar:</b> Instantly filter transactions by Invoice Number (e.g. 'INV-20260926-001'), Customer Name, or Phone Number.",
        "<b>Status Indicators:</b> Invoices display an active badge (<code>Active</code> in green) or a void badge (<code>Voided</code> in red) to prevent accidental double-auditing.",
        "<b>Instant Reprinting:</b> Clicking the <b>Print</b> button on any invoice row immediately reopens the printable A4 invoice template for duplicate receipt generation."
    ]
    for af in audit_features:
        story.append(Paragraph(f"* {af}", styles['BulletItem']))

    story.append(Spacer(1, 6))

    story.append(Paragraph("6.2 Voiding an Invoice & Reversing Inventory", styles['SectionHeading']))
    story.append(Paragraph(
        "If a sales order is cancelled or entered incorrectly, administrators can safely void the transaction:",
        styles['ManualBody']
    ))

    void_steps = [
        "Locate the specific invoice in the Invoices History table.",
        "Click the <b>Void</b> button. A confirmation dialogue will appear to prevent accidental cancellations.",
        "Confirming the void triggers <code>invoiceController.voidInvoice</code> on the backend, updating status to <code>Voided</code>.",
        "The system executes an atomic SQL transaction that immediately credits all line item quantities back into <code>products.stock</code>.",
        "Voided invoices remain permanently in the audit register with zeroed net revenue to preserve audit compliance."
    ]
    for vs in void_steps:
        story.append(Paragraph(f"* {vs}", styles['BulletItem']))

    story.append(Spacer(1, 6))
    story.append(create_callout(
        "AUDIT TRAIL PRESERVATION",
        "Voided invoices are NEVER deleted from the SQLite database. They remain in the permanent history table with a 'Voided' status, ensuring complete forensic transparency during annual financial audits.",
        "warning",
        styles
    ))

    story.append(PageBreak())

    # ═════════════════════════════════════════════════════════════════════════
    # PAGE 8: CHAPTER 7 — SALES ANALYTICS & BUSINESS REPORTS
    # ═════════════════════════════════════════════════════════════════════════
    story.append(Paragraph("7. SALES ANALYTICS & BUSINESS REPORTS", styles['ChapterTitle']))
    story.append(Paragraph("Executive dashboard, daily sales register, and monthly tax reports for FTA filing.", styles['ChapterSubtitle']))

    story.append(Paragraph("7.1 Executive Dashboard Analytics", styles['SectionHeading']))
    story.append(Paragraph(
        "The primary <b>Dashboard</b> provides business owners with instant, visual operational metrics updated in real-time:",
        styles['ManualBody']
    ))

    dash_metrics = [
        "<b>Daily Revenue Total (AED):</b> Instant monetary calculation of all completed sales for the current trading day.",
        "<b>Today's Completed Invoices:</b> Count of all finalized transactions processed through the till today.",
        "<b>Payment Channel Donut:</b> Visual breakdown displaying percentage distribution between Cash, Card, and Bank Transfer payments to facilitate evening cash drawer reconciliation.",
        "<b>Weekly Sales Trajectory:</b> Bar chart illustrating daily revenue performance across the preceding seven days.",
        "<b>OneDrive Backup Health Widget:</b> Real-time status indicator confirming whether the OneDrive Excel sync is active, with the exact timestamp of the last recorded backup."
    ]
    for dm in dash_metrics:
        story.append(Paragraph(f"* {dm}", styles['BulletItem']))

    story.append(Spacer(1, 6))

    story.append(Paragraph("7.2 Daily Sales Breakdown Report", styles['SectionHeading']))
    story.append(Paragraph(
        "Accessed via <b>Daily Report</b>, this module generates a chronological register of all transactions finalized "
        "on a chosen calendar day. It provides store managers with:",
        styles['ManualBodyJustified']
    ))

    daily_points = [
        "<b>Calendar Date Picker:</b> Quickly select any trading day in the past or present to view itemized receipts.",
        "<b>Cash vs Card Reconciliation:</b> Displays separate sub-totals for Cash and Card intake, simplifying evening cash count and credit card terminal batch balancing.",
        "<b>Customer TRN Verification:</b> Displays customer tax numbers to confirm commercial invoice compliance."
    ]
    for dp in daily_points:
        story.append(Paragraph(f"* {dp}", styles['BulletItem']))

    story.append(Spacer(1, 6))

    story.append(Paragraph("7.3 Monthly Tax Ledger & VAT Return Filing", styles['SectionHeading']))
    story.append(Paragraph(
        "Accessed via <b>Monthly Report</b>, this module aggregates thirty-day financial totals specifically structured "
        "to assist accountants in filing the quarterly UAE FTA VAT 201 Return:",
        styles['ManualBodyJustified']
    ))

    monthly_table_hdr = ["ACCOUNTING METRIC", "REPORT CALCULATION", "TAX / FTA SIGNIFICANCE"]
    monthly_table_rows = [
        ["Total Taxable Sales (AED)", "Sum of all standard-rated line items before tax", "Box 1a of UAE FTA VAT 201 Return"],
        ["Total VAT Collected (5%)", "Sum of all 5% tax calculated across the month", "Output Tax payable to the Federal Tax Authority"],
        ["Total Gross Revenue", "Net taxable sales + VAT collected - Net discounts", "Gross commercial revenue for corporate accounting"],
        ["Payment Method Split", "Aggregate totals by Cash, Card, and Bank Transfer", "Bank account and payment gateway reconciliation"]
    ]
    story.append(create_table(monthly_table_hdr, monthly_table_rows, [115, 195, USABLE_WIDTH - 310], styles))

    story.append(Spacer(1, 8))
    story.append(create_callout(
        "AUDIT-READY EXPORT",
        "All data compiled in the Monthly Report mirrors the records synced to your Microsoft OneDrive Excel ledger (<code>customers-YYYY.xlsx</code>). Accountants can use both sources interchangeably for statutory tax filing.",
        "tip",
        styles
    ))

    story.append(PageBreak())

    # ═════════════════════════════════════════════════════════════════════════
    # PAGE 9: CHAPTER 8 — DATA BACKUP & DISASTER RECOVERY
    # ═════════════════════════════════════════════════════════════════════════
    story.append(Paragraph("8. DATA BACKUP & DISASTER RECOVERY", styles['ChapterTitle']))
    story.append(Paragraph("Three-tier data protection, OneDrive Excel sync, SQLite hot export, and verified restore.", styles['ChapterSubtitle']))

    story.append(Paragraph("8.1 The Three-Tier Data Protection Architecture", styles['SectionHeading']))
    story.append(Paragraph(
        "Commercial and accounting data is protected through a robust, three-tier backup strategy designed to prevent data loss "
        "from operating system failure, hardware breakdown, or physical terminal damage:",
        styles['ManualBodyJustified']
    ))

    tiers_hdr = ["TIER LEVEL", "BACKUP MECHANISM", "STORAGE FORMAT", "PRIMARY USE CASE"]
    tiers_rows = [
        ["Tier 1: Live Dual-Write", "Real-time sync on every sale via exceljs", "Microsoft Excel (.xlsx)", "Human-readable workbook, accounting audits, spreadsheet analysis"],
        ["Tier 2: Hot DB Snapshot", "Active SQLite hot export via db.backup()", "SQLite Database (.db)", "Full system migration, hardware replacement, disaster recovery"],
        ["Tier 3: Google Drive Sync", "Periodic encrypted cloud DB snapshot", "Cloud DB Archive (.db)", "Off-site disaster recovery against terminal theft or shop damage"]
    ]
    story.append(create_table(tiers_hdr, tiers_rows, [95, 155, 105, USABLE_WIDTH - 355], styles))

    story.append(Spacer(1, 6))

    story.append(Paragraph("8.2 Automated Dual-Write OneDrive Excel Synchronization", styles['SectionHeading']))
    story.append(Paragraph(
        "Whenever a cashier completes an invoice, the background service (<code>backend/services/excelBackup.js</code>) executes an automated sync:",
        styles['ManualBody']
    ))

    onedrive_details = [
        "<b>Annual Workbook Partitioning:</b> Invoices are logged into an annual file named <code>customers-YYYY.xlsx</code> (e.g. <code>customers-2026.xlsx</code>).",
        "<b>Monthly Sheets:</b> Within the annual workbook, records are separated into monthly tabs (e.g. <code>Jan-2026</code>, <code>Feb-2026</code>, <code>Mar-2026</code>).",
        "<b>Complete Sales Record:</b> Logs Date & Time, Invoice Number, Customer Name, Phone Number, Total Quantity, and Gross Amount in AED.",
        "<b>Dual-Directory Storage:</b> Simultaneously writes to the local <code>customer-details/</code> directory and the configured Microsoft OneDrive sync folder.",
        "<b>Sync Heartbeat:</b> Updates <code>last_backup.txt</code> with ISO timestamps, verified in real-time by the dashboard backup widget.",
        "<b>Non-Blocking Error Handling:</b> If Microsoft OneDrive is actively syncing when an invoice is saved, the service catches file locks gracefully without stalling cashier billing."
    ]
    for od in onedrive_details:
        story.append(Paragraph(f"* {od}", styles['BulletItem']))

    story.append(Spacer(1, 6))

    story.append(Paragraph("8.3 Hot Database Export & Verified System Restoration", styles['SectionHeading']))
    story.append(Paragraph(
        "Store managers can generate a complete snapshot of all products, customers, tax settings, and invoice records at any time:",
        styles['ManualBodyJustified']
    ))

    db_steps = [
        "<b>Exporting a Hot Snapshot:</b> Open <b>Settings</b> and click <b>Export Backup</b>. The backend executes <code>db.backup()</code> using SQLite's online backup API, generating a clean <code>pos-backup.db</code> file. Save this to a secure external USB drive or cloud drive.",
        "<b>Restoring to a New Computer:</b> On a replacement computer, install Image Office POS, open Settings, click <b>Restore Database</b>, and select your saved <code>pos-backup.db</code> file.",
        "<b>Automated PRAGMA Integrity Check:</b> The server inspects the uploaded file by running <code>PRAGMA integrity_check</code>. Corrupt or unverified files are rejected before touching the active database.",
        "<b>Instant System Rehydration:</b> Upon verified restoration, all catalog items, customers, settings, and historical invoices are instantly restored."
    ]
    for dbs in db_steps:
        story.append(Paragraph(f"* {dbs}", styles['BulletItem']))

    story.append(Spacer(1, 5))
    story.append(create_callout(
        "DISASTER RECOVERY PLAYBOOK",
        "In the event of complete PC failure: (1) Install Image Office POS on any Windows 10/11 laptop. (2) Connect your backup USB drive. (3) Click 'Restore Database' in Settings. Total recovery time is under 5 minutes.",
        "tip",
        styles
    ))

    story.append(PageBreak())

    # ═════════════════════════════════════════════════════════════════════════
    # PAGE 10: CHAPTER 9 (TROUBLESHOOTING) & CHAPTER 10 (DEVELOPER ATTRIBUTION)
    # ═════════════════════════════════════════════════════════════════════════
    story.append(Paragraph("9. TROUBLESHOOTING & SYSTEM MAINTENANCE", styles['ChapterTitle']))
    story.append(Paragraph("Diagnosing and resolving common operational scenarios on POS terminals.", styles['ChapterSubtitle']))

    faq_hdr = ["OPERATIONAL SCENARIO", "PROBABLE CAUSE", "STEP-BY-STEP RESOLUTION PROCEDURE"]
    faq_rows = [
        [
            "Invoice print dialog does not appear",
            "Windows Print Spooler halted or printer disconnected",
            "Verify the default Windows printer is switched on and online. Test 'Print to PDF' in Windows. Restart the POS app."
        ],
        [
            "OneDrive backup status shows 'Not Configured'",
            "OneDrive path has not been set in application Settings",
            "Open Settings (gear icon in sidebar), enter the absolute folder path to your OneDrive sync folder, and click Save."
        ],
        [
            "Stock quantity does not decrease after checkout",
            "Product was typed manually without picking from catalog",
            "Always select the item from the suggestions dropdown so the invoice line is linked to the catalog Product ID."
        ],
        [
            "Port 5000 conflict during desktop launch",
            "Another local service or AirPlay receiver has bound port 5000",
            "In Windows Task Manager, terminate conflicting services or restart the computer to release port 5000."
        ],
        [
            "Database indicates 'File is Locked' warning",
            "Another process or antivirus is scanning pos.db directly",
            "Ensure the pos-system directory in %AppData%/Roaming is added to your antivirus exclusion list."
        ]
    ]
    story.append(create_table(faq_hdr, faq_rows, [110, 140, USABLE_WIDTH - 250], styles))

    story.append(Spacer(1, 8))

    story.append(Paragraph("9.2 Security Hardening & Maintenance Checklist", styles['SectionHeading']))
    sec_points = [
        "<b>Monthly Database Snapshots:</b> Export a <code>pos-backup.db</code> file at the conclusion of each calendar month and store it on an encrypted external drive.",
        "<b>Windows Print Margins:</b> In the Windows print dialog, set Margins to <i>'None'</i> or <i>'Minimum'</i> and check <i>'Background Graphics'</i> to ensure the brand strip renders cleanly.",
        "<b>User Role Separation:</b> Use <code>staff</code> role for standard cashiers to prevent unauthorized changes to product prices, VAT rates, or company settings."
    ]
    for sp in sec_points:
        story.append(Paragraph(f"* {sp}", styles['BulletItem']))

    story.append(Spacer(1, 10))

    # Crimson Line Separator
    story.append(brand_bar)
    story.append(Spacer(1, 10))

    story.append(Paragraph("10. ENGINEERING CREDITS & SYSTEM MAINTENANCE", styles['ChapterTitle']))
    story.append(Paragraph("Official publication acknowledgment, engineering credits, and system support.", styles['ChapterSubtitle']))

    story.append(Paragraph(
        "Image Office POS was engineered with a dedicated focus on zero-latency desktop billing, "
        "rock-solid SQLite transactional reliability, and seamless automated cloud synchronization. "
        "For architectural inquiries, custom enhancements, or technical support, refer to the engineering attribution below:",
        styles['ManualBodyJustified']
    ))

    story.append(Spacer(1, 12))

    # ═════════════════════════════════════════════════════════════════════════
    # FINAL DEVELOPER ATTRIBUTION BOX - PROMINENTLY AT THE VERY BOTTOM
    # Mention at the very bottom: Overall developers - Vivek and Atul Krishna
    # ═════════════════════════════════════════════════════════════════════════
    final_credit_box = [
        [Paragraph("OFFICIAL SYSTEM ENGINEERING & ARCHITECTURE", styles['CoverBadge'])],
        [Spacer(1, 4)],
        [Paragraph("Overall developers - Vivek and Atul Krishna", styles['DeveloperTitle'])],
        [Spacer(1, 3)],
        [Paragraph("Image Office Systems  *  Core Architecture, Desktop Integration, SQLite & Sync Engine", styles['DeveloperSub'])],
        [Spacer(1, 3)],
        [Paragraph("<font color='#64748B' size='7.5'>Engineered for high-volume retail and commercial billing operations  *  All Rights Reserved</font>", styles['DeveloperSmall'])]
    ]
    t_final = Table(final_credit_box, colWidths=[USABLE_WIDTH])
    t_final.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,-1), COLOR_PRIMARY_LIGHT),
        ('BOX', (0,0), (-1,-1), 1.2, COLOR_PRIMARY),
        ('ALIGN', (0,0), (-1,-1), 'CENTER'),
        ('TOPPADDING', (0,0), (-1,-1), 10),
        ('BOTTOMPADDING', (0,0), (-1,-1), 10),
        ('LEFTPADDING', (0,0), (-1,-1), 12),
        ('RIGHTPADDING', (0,0), (-1,-1), 12),
    ]))
    story.append(t_final)

    doc.build(story, canvasmaker=NumberedCanvas)
    print(f"Generated user manual successfully: {pdf_path}")


if __name__ == "__main__":
    out_file = os.path.abspath("Image_Office_POS_User_Manual.pdf")
    build_manual_pdf(out_file)
