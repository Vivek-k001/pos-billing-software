# IMAGE OFFICE POS - Owner's Product Guide Generator
import os
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.pdfgen import canvas
from reportlab.lib.utils import ImageReader, simpleSplit

BASE = os.path.dirname(os.path.abspath(__file__))
SS   = os.path.join(BASE, "screenshots")
LOGO = os.path.join(BASE, "pdf_preview", "logo_optimized.png")
OUT  = os.path.join(BASE, "Image_Office_POS_Owner_Guide.pdf")

PRIMARY   = colors.HexColor("#c0006e")
SECONDARY = colors.HexColor("#1e1e2e")
ACCENT    = colors.HexColor("#fdf3f8")
RULE      = colors.HexColor("#e8c0d8")
WHITE     = colors.white
GREY_TXT  = colors.HexColor("#555555")
LIGHT_TXT = colors.HexColor("#888888")

W, H    = A4
MARGIN  = 36
TEXT_W  = W - 2 * MARGIN


def rrect(c, x, y, w, h, r=6, fc=None, sc=None, lw=0.5):
    p = c.beginPath()
    p.moveTo(x+r, y); p.lineTo(x+w-r, y)
    p.arcTo(x+w-2*r, y, x+w, y+2*r, 270, 90); p.lineTo(x+w, y+h-r)
    p.arcTo(x+w-2*r, y+h-2*r, x+w, y+h, 0, 90); p.lineTo(x+r, y+h)
    p.arcTo(x, y+h-2*r, x+2*r, y+h, 90, 90); p.lineTo(x, y+r)
    p.arcTo(x, y, x+2*r, y+2*r, 180, 90); p.close()
    if fc: c.setFillColor(fc)
    if sc: c.setStrokeColor(sc); c.setLineWidth(lw)
    if fc and sc: c.drawPath(p, fill=1, stroke=1)
    elif fc: c.drawPath(p, fill=1, stroke=0)
    elif sc: c.drawPath(p, fill=0, stroke=1)


def hdr(c, pg, ttl):
    c.setFillColor(PRIMARY); c.rect(0, H-6, W, 6, fill=1, stroke=0)
    try: c.drawImage(LOGO, MARGIN, H-44, width=28, height=28, preserveAspectRatio=True, mask='auto')
    except: pass
    c.setFillColor(PRIMARY); c.setFont("Helvetica-Bold", 9); c.drawString(MARGIN+32, H-24, "IMAGE OFFICE POS")
    c.setFillColor(GREY_TXT); c.setFont("Helvetica", 7.5); c.drawString(MARGIN+32, H-34, "Point of Sale Billing System")
    c.setFillColor(LIGHT_TXT); c.setFont("Helvetica", 8); c.drawRightString(W-MARGIN, H-24, ttl)
    c.setStrokeColor(RULE); c.setLineWidth(0.5); c.line(MARGIN, H-50, W-MARGIN, H-50)


def ftr(c, pg):
    c.setStrokeColor(RULE); c.setLineWidth(0.5); c.line(MARGIN, 30, W-MARGIN, 30)
    c.setFillColor(LIGHT_TXT); c.setFont("Helvetica", 7)
    c.drawString(MARGIN, 18, "Image Office POS  |  Developed by Vivek & Atul Krishna")
    c.drawRightString(W-MARGIN, 18, "Page {}".format(pg))


def sec_title(c, x, y, text):
    c.setFillColor(PRIMARY); c.setFont("Helvetica-Bold", 14); c.drawString(x, y, text)
    c.setStrokeColor(PRIMARY); c.setLineWidth(1.5); c.line(x, y-4, x+TEXT_W*0.18, y-4)
    return y - 22


def wtext(c, x, y, text, width, sz=9, col=None, lh=13):
    if col is None: col = GREY_TXT
    c.setFillColor(col); c.setFont("Helvetica", sz)
    for line in simpleSplit(text, "Helvetica", sz, width):
        c.drawString(x, y, line); y -= lh
    return y


def bul(c, x, y, text, width=None):
    if width is None: width = TEXT_W - 20
    c.setFillColor(PRIMARY); c.circle(x+4, y+3, 2, fill=1, stroke=0)
    c.setFillColor(GREY_TXT); c.setFont("Helvetica", 8.5)
    lines = simpleSplit(text, "Helvetica", 8.5, width-12)
    c.drawString(x+12, y, lines[0]); y -= 13
    for ln in lines[1:]: c.drawString(x+12, y, ln); y -= 13
    return y - 2


def stp(c, x, y, num, text, width=None):
    if width is None: width = TEXT_W - 30
    c.setFillColor(PRIMARY); c.circle(x+9, y+1, 9, fill=1, stroke=0)
    c.setFillColor(WHITE); c.setFont("Helvetica-Bold", 8); c.drawCentredString(x+9, y-2, str(num))
    c.setFillColor(SECONDARY); c.setFont("Helvetica-Bold", 9)
    lines = simpleSplit(text, "Helvetica-Bold", 9, width)
    c.drawString(x+24, y, lines[0]); y -= 12
    for ln in lines[1:]: c.setFont("Helvetica", 9); c.setFillColor(GREY_TXT); c.drawString(x+24, y, ln); y -= 12
    return y - 4


def icard(c, x, y, w, h, lbl, val, sub=""):
    rrect(c, x, y-h, w, h, r=5, fc=ACCENT, sc=RULE)
    c.setFillColor(LIGHT_TXT); c.setFont("Helvetica", 7); c.drawString(x+8, y-14, lbl.upper())
    c.setFillColor(SECONDARY); c.setFont("Helvetica-Bold", 11); c.drawString(x+8, y-28, val)
    if sub: c.setFillColor(GREY_TXT); c.setFont("Helvetica", 7.5); c.drawString(x+8, y-40, sub)


def ssbox(c, path, x, y, w, h, lbl=""):
    rrect(c, x, y-h, w, h, r=4, fc=ACCENT, sc=RULE)
    try:
        img = ImageReader(path); iw, ih = img.getSize()
        tp = 22 if lbl else 8; bp = 8; avh = h - tp - bp
        sc = min((w-8)/iw, avh/ih); dw, dh = iw*sc, ih*sc
        cx = x + (w-dw)/2; cy = y - h + bp + (avh-dh)/2
        c.drawImage(img, cx, cy, width=dw, height=dh, preserveAspectRatio=True, mask='auto')
    except: c.setFillColor(LIGHT_TXT); c.setFont("Helvetica",8); c.drawCentredString(x+w/2, y-h/2, "Screenshot")
    if lbl: c.setFillColor(PRIMARY); c.setFont("Helvetica-Bold",7.5); c.drawCentredString(x+w/2, y-h+10, lbl)


def hrule(c, y):
    c.setStrokeColor(RULE); c.setLineWidth(0.4); c.line(MARGIN, y, W-MARGIN, y); return y-10


def trow(c, x, y, c1, c2, header=False):
    bg = colors.HexColor("#f9eef5") if not header else PRIMARY
    fg = WHITE if header else GREY_TXT; half = TEXT_W/2-2
    c.setFillColor(bg); c.rect(x, y-14, half, 16, fill=1, stroke=0); c.rect(x+half+4, y-14, half, 16, fill=1, stroke=0)
    c.setFillColor(fg); c.setFont("Helvetica-Bold" if header else "Helvetica", 8)
    c.drawString(x+5, y-9, c1); c.drawString(x+half+9, y-9, c2); return y-17


# ======================== PAGE 1 — COVER ========================
def pg_cover(c):
    c.setFillColor(ACCENT); c.rect(0,0,W,H,fill=1,stroke=0)
    c.setFillColor(PRIMARY); c.rect(0,H-8,W,8,fill=1,stroke=0)
    c.setFillColor(PRIMARY); c.rect(0,0,14,H-8,fill=1,stroke=0)
    try: c.drawImage(LOGO,(W-100)/2, H-200, width=100, height=100, preserveAspectRatio=True, mask='auto')
    except: pass
    c.setFillColor(SECONDARY); c.setFont("Helvetica-Bold",32); c.drawCentredString(W/2, H-230, "IMAGE OFFICE POS")
    c.setFillColor(PRIMARY); c.setFont("Helvetica-Bold",13); c.drawCentredString(W/2, H-252, "Point of Sale Billing System")
    c.setStrokeColor(PRIMARY); c.setLineWidth(1.5); c.line(W/2-60, H-264, W/2+60, H-264)
    c.setFillColor(GREY_TXT); c.setFont("Helvetica",10); c.drawCentredString(W/2, H-280, "Owner's Product Guide")
    feats = ["Smart Billing","VAT 5% Invoices","Inventory","Backup","Reports"]
    pw=96; ph=22; tot=len(feats)*pw+(len(feats)-1)*8; sx=(W-tot)/2; py=H-318
    for i,f in enumerate(feats):
        px=sx+i*(pw+8); rrect(c,px,py-ph,pw,ph,r=11,fc=WHITE,sc=PRIMARY,lw=0.8)
        c.setFillColor(PRIMARY); c.setFont("Helvetica-Bold",7.5); c.drawCentredString(px+pw/2, py-ph/2-3, f)
    ssn=["dashboard.png","billing.png","products.png"]; sw=(TEXT_W-20)/3; sh=100; sy=py-36
    for i,n in enumerate(ssn): ssbox(c, os.path.join(SS,n), MARGIN+i*(sw+10), sy, sw, sh)
    by=sy-sh-18; rrect(c,MARGIN,by-52,TEXT_W,52,r=6,fc=WHITE,sc=RULE,lw=0.8)
    c.setFillColor(GREY_TXT); c.setFont("Helvetica",8)
    c.drawCentredString(W/2, by-16, "Desktop Software  |  Windows 10/11  |  Currency: AED  |  VAT 5%")
    c.drawCentredString(W/2, by-30, "Bilingual Tax Invoices  |  OneDrive Backup  |  Offline-Ready")
    c.setFillColor(LIGHT_TXT); c.setFont("Helvetica",7.5); c.drawCentredString(W/2, by-44, "Version 1.0  |  2026")
    c.setFillColor(LIGHT_TXT); c.setFont("Helvetica",7.5); c.drawCentredString(W/2, 38, "Developed by  Vivek & Atul Krishna  |  Image Office Systems")
    c.setStrokeColor(RULE); c.setLineWidth(0.4); c.line(MARGIN,48,W-MARGIN,48)


# ======================== PAGE 2 — GETTING STARTED ========================
def pg_start(c):
    hdr(c,2,"Getting Started"); y=H-70
    y=sec_title(c,MARGIN,y,"Getting Started")
    c.setFillColor(GREY_TXT); c.setFont("Helvetica",9); c.drawString(MARGIN,y,"Follow these steps each time you open Image Office POS."); y-=22
    for i,t in enumerate(["Double-click the Image Office POS icon on your desktop to launch.",
                           "Enter your username and password on the login screen.",
                           "Click  Sign In  — you will land on the Analytics Dashboard.",
                           "The software is ready. Begin billing, managing products, or viewing reports."]):
        y=stp(c,MARGIN,y,i+1,t); y-=4
    y-=10; hrule(c,y); y-=12
    c.setFillColor(SECONDARY); c.setFont("Helvetica-Bold",9.5); c.drawString(MARGIN,y,"Default Login Credentials"); y-=18
    cw=(TEXT_W-10)/2
    icard(c,MARGIN,y,cw,50,"Username","admin","Your administrator account")
    icard(c,MARGIN+cw+10,y,cw,50,"Password","admin123","Change this after first login")
    y-=62; y-=10
    rrect(c,MARGIN,y-44,TEXT_W,44,r=5,fc=colors.HexColor("#fff8fc"),sc=PRIMARY,lw=1)
    c.setFillColor(PRIMARY); c.setFont("Helvetica-Bold",8); c.drawString(MARGIN+10,y-12,"IMPORTANT — Change Your Password")
    c.setFillColor(GREY_TXT); c.setFont("Helvetica",8.5)
    c.drawString(MARGIN+10,y-26,"After first login, go to Settings (gear icon on the dashboard) and update")
    c.drawString(MARGIN+10,y-38,"your password to a private one that only you know.")
    y-=56; y-=14
    ssbox(c,os.path.join(SS,"dashboard.png"),MARGIN,y,TEXT_W,205,"Analytics Dashboard — your daily business overview at a glance"); y-=218
    ftr(c,2)


# ======================== PAGE 3 — STORE SETUP ========================
def pg_setup(c):
    hdr(c,3,"Store Setup"); y=H-70
    y=sec_title(c,MARGIN,y,"Store Setup")
    c.setFillColor(GREY_TXT); c.setFont("Helvetica",9); c.drawString(MARGIN,y,"Configure your store details once — they appear on every printed invoice."); y-=20
    c.setFillColor(SECONDARY); c.setFont("Helvetica-Bold",9); c.drawString(MARGIN,y,"Where to find it:"); y-=13
    c.setFillColor(GREY_TXT); c.setFont("Helvetica",9); c.drawString(MARGIN,y,"Dashboard  →  Gear icon (top right)  →  Settings panel"); y-=24
    settings = [("Company Name","Your registered trade name — shown on every invoice header."),
                ("Address & Phone","Your shop address and contact number — printed on invoices."),
                ("Tax Registration Number (TRN)","Your 15-digit UAE Federal Tax Authority number."),
                ("VAT Rate (%)","Default 5%. Applied automatically to all taxable products."),
                ("OneDrive Folder Path","Paste your OneDrive path to activate automatic cloud backup.")]
    for lbl,desc in settings:
        c.setFillColor(SECONDARY); c.setFont("Helvetica-Bold",8.5); c.drawString(MARGIN+4,y,lbl); y-=13
        c.setFillColor(GREY_TXT); c.setFont("Helvetica",8.5); c.drawString(MARGIN+14,y,desc); y-=16
    y-=8; hrule(c,y); y-=14
    rrect(c,MARGIN,y-54,TEXT_W,54,r=5,fc=ACCENT,sc=RULE)
    c.setFillColor(PRIMARY); c.setFont("Helvetica-Bold",8); c.drawString(MARGIN+10,y-12,"Automatic Backup via OneDrive")
    c.setFillColor(GREY_TXT); c.setFont("Helvetica",8.5)
    c.drawString(MARGIN+10,y-26,"Once the OneDrive path is configured, every invoice you save is automatically written")
    c.drawString(MARGIN+10,y-38,"to an Excel file in your cloud folder — organised by year and month. No manual action")
    c.drawString(MARGIN+10,y-50,"needed. The Dashboard shows the last backup time so you can verify it is working.")
    y-=66; y-=6
    ssbox(c,os.path.join(SS,"dashboard_backup.png"),MARGIN,y,TEXT_W,200,"Dashboard — OneDrive backup status indicator (top right)"); y-=212
    ftr(c,3)


# ======================== PAGE 4 — CREATING AN INVOICE ========================
def pg_billing(c):
    hdr(c,4,"Creating an Invoice"); y=H-70
    y=sec_title(c,MARGIN,y,"Creating an Invoice")
    c.setFillColor(GREY_TXT); c.setFont("Helvetica",9); c.drawString(MARGIN,y,"Go to  Invoice Entry  in the left sidebar to create a new sale and print a tax invoice."); y-=24
    for i,t in enumerate(["Type the customer name — past customers are suggested automatically.",
                           "Fill in area, phone number and customer TRN if applicable.",
                           "In the Products section, type or select items from your catalog.",
                           "Quantities and prices fill in automatically. Adjust if needed.",
                           "Add a discount (flat AED amount or percentage) if required.",
                           "Select the payment method: Cash, Card, or Cheque.",
                           "Click  Print Invoice  — the A4 VAT invoice prints immediately."]):
        y=stp(c,MARGIN,y,i+1,t); y-=2
    y-=10
    rrect(c,MARGIN,y-44,TEXT_W,44,r=5,fc=ACCENT,sc=RULE)
    c.setFillColor(PRIMARY); c.setFont("Helvetica-Bold",8); c.drawString(MARGIN+10,y-12,"Commercial / Corporate Orders")
    c.setFillColor(GREY_TXT); c.setFont("Helvetica",8.5)
    c.drawString(MARGIN+10,y-26,"For business customers: fill Delivery Note No, Service Report No, LPO No, Contract,")
    c.drawString(MARGIN+10,y-38,"Brand, Model and Machine Counter for a full commercial invoice.")
    y-=56; y-=8
    ssbox(c,os.path.join(SS,"billing.png"),MARGIN,y,TEXT_W,190,"Invoice Entry — type-ahead autocomplete for customers and products"); y-=202
    ftr(c,4)


# ======================== PAGE 5 — PRODUCTS ========================
def pg_products(c):
    hdr(c,5,"Product Management"); y=H-70
    y=sec_title(c,MARGIN,y,"Managing Your Products")
    c.setFillColor(GREY_TXT); c.setFont("Helvetica",9); c.drawString(MARGIN,y,"Go to  Products  in the sidebar to view your catalog and manage stock levels."); y-=22
    cw=TEXT_W/2-6; lx=MARGIN; ly=y
    for ttl,desc in [("Add Products","Click  + Add Product  — enter name, SKU, category, price and stock."),
                     ("Stock Levels","Each product shows its stock with a colour-coded progress bar."),
                     ("Low Stock Alert","Products with 3 or fewer units are flagged automatically."),
                     ("Edit / Delete","Pencil icon to update. Bin icon to remove a product."),
                     ("VAT Setting","Mark each product as 5% VAT or tax-exempt."),
                     ("Inventory Value","Total stock value shown at the top of the page.")]:
        c.setFillColor(SECONDARY); c.setFont("Helvetica-Bold",8.5); c.drawString(lx,ly,ttl); ly-=13
        c.setFillColor(GREY_TXT); c.setFont("Helvetica",8.5)
        ly=wtext(c,lx+8,ly,desc,cw-10); ly-=8
    ssbox(c,os.path.join(SS,"products.png"),MARGIN+cw+12,y+6,cw,235,"Product Management Screen")
    y=min(ly, y-244)-12; hrule(c,y); y-=14
    c.setFillColor(SECONDARY); c.setFont("Helvetica-Bold",9.5); c.drawString(MARGIN,y,"Automatic Stock Tracking"); y-=16
    for t in ["When an invoice is saved, stock reduces by the exact quantity sold — instantly.",
              "If an invoice is voided, all stock quantities are returned automatically.",
              "An  Out of Stock  warning appears if a product reaches zero units."]:
        y=bul(c,MARGIN,y,t)
    ftr(c,5)


# ======================== PAGE 6 — HISTORY ========================
def pg_history(c):
    hdr(c,6,"Invoice History"); y=H-70
    y=sec_title(c,MARGIN,y,"Invoice History")
    c.setFillColor(GREY_TXT); c.setFont("Helvetica",9); c.drawString(MARGIN,y,"Go to  Invoice History  to search, view, reprint, or void any past invoice."); y-=18
    ssbox(c,os.path.join(SS,"history.png"),MARGIN,y,TEXT_W,190,"Invoice Registry — filter by customer, invoice number, phone or date range"); y-=202
    c.setFillColor(SECONDARY); c.setFont("Helvetica-Bold",9.5); c.drawString(MARGIN,y,"What You Can Do"); y-=16
    for i,(c1,c2) in enumerate([("Action","What It Does"),
                                 ("Search","Find any invoice by name, number, phone, or TRN."),
                                 ("Filter by Date","View invoices for any date range."),
                                 ("Reprint","Click  View / Print  to reopen and reprint any invoice."),
                                 ("Void","Cancel an incorrect sale — stock is restored automatically."),
                                 ("Audit Trail","Voided invoices stay permanently with a  Voided  badge.")]):
        y=trow(c,MARGIN,y,c1,c2,header=(i==0))
    y-=14
    rrect(c,MARGIN,y-40,TEXT_W,40,r=5,fc=colors.HexColor("#fff8fc"),sc=PRIMARY,lw=1)
    c.setFillColor(PRIMARY); c.setFont("Helvetica-Bold",8); c.drawString(MARGIN+10,y-12,"Note about Voiding")
    c.setFillColor(GREY_TXT); c.setFont("Helvetica",8.5)
    c.drawString(MARGIN+10,y-26,"Voided invoices are never deleted. They stay in the register permanently with a  Voided")
    c.drawString(MARGIN+10,y-38,"status, keeping your records complete and accurate for audits.")
    ftr(c,6)


# ======================== PAGE 7 — REPORTS ========================
def pg_reports(c):
    hdr(c,7,"Reports"); y=H-70
    y=sec_title(c,MARGIN,y,"Sales Reports")
    c.setFillColor(GREY_TXT); c.setFont("Helvetica",9); c.drawString(MARGIN,y,"Track your daily and monthly business performance from the left sidebar."); y-=22
    half=(TEXT_W-10)/2
    # daily
    rrect(c,MARGIN,y-218,half,218,r=6,fc=ACCENT,sc=RULE)
    c.setFillColor(PRIMARY); c.setFont("Helvetica-Bold",10); c.drawString(MARGIN+10,y-16,"Daily Report")
    c.setFillColor(GREY_TXT); c.setFont("Helvetica",8.5); c.drawString(MARGIN+10,y-30,"All invoices for any single day.")
    iy=y-48
    for pt in ["Pick any date to view that day's sales","Total invoices, revenue, and VAT",
               "Full itemised transaction list","Cash vs card vs cheque breakdown","Use for daily cash reconciliation"]:
        iy=bul(c,MARGIN+10,iy,pt,width=half-24)
    ssbox(c,os.path.join(SS,"daily_report.png"),MARGIN+8,iy-4,half-16,88)
    # monthly
    rx2=MARGIN+half+10; rrect(c,rx2,y-218,half,218,r=6,fc=ACCENT,sc=RULE)
    c.setFillColor(PRIMARY); c.setFont("Helvetica-Bold",10); c.drawString(rx2+10,y-16,"Monthly Report")
    c.setFillColor(GREY_TXT); c.setFont("Helvetica",8.5); c.drawString(rx2+10,y-30,"Full-month financial summary.")
    my=y-48
    for pt in ["Select month and year from dropdown","Weekly revenue breakdown table",
               "Total VAT collected for the month","Total invoices and gross revenue","Useful for VAT return filing"]:
        my=bul(c,rx2+10,my,pt,width=half-24)
    ssbox(c,os.path.join(SS,"monthly_report.png"),rx2+8,my-4,half-16,88)
    y-=230; hrule(c,y); y-=14
    c.setFillColor(SECONDARY); c.setFont("Helvetica-Bold",9.5); c.drawString(MARGIN,y,"Dashboard Analytics — Always Visible"); y-=16
    for t in ["Today's total revenue and number of invoices — updated live as you bill.",
              "Payment split chart showing Cash, Cheque and Card percentages for the day.",
              "Weekly and monthly revenue charts for quick business trend visibility.",
              "OneDrive backup status with the time of your last successful backup."]:
        y=bul(c,MARGIN,y,t)
    ftr(c,7)


# ======================== PAGE 8 — BACKUP & CREDITS ========================
def pg_backup(c):
    hdr(c,8,"Backup & Data Safety"); y=H-70
    y=sec_title(c,MARGIN,y,"Backup & Data Safety")
    c.setFillColor(GREY_TXT); c.setFont("Helvetica",9); c.drawString(MARGIN,y,"Your data is protected in multiple ways — automatically and on demand."); y-=24
    tiers=[("Automatic Excel\nBackup","Every invoice is saved to an Excel file in your OneDrive folder instantly — no action needed."),
           ("Local Copy","A copy is also saved to your computer's Documents folder as a local safety net."),
           ("Full Backup\nExport","Go to Settings and click  Export Backup  to save a complete snapshot of all your data.")]
    tw=(TEXT_W-16)/3
    for i,(ttl,desc) in enumerate(tiers):
        tx=MARGIN+i*(tw+8); rrect(c,tx,y-84,tw,84,r=6,fc=WHITE,sc=PRIMARY,lw=0.8)
        c.setFillColor(PRIMARY); c.setFont("Helvetica-Bold",20); c.drawCentredString(tx+tw/2, y-26, str(i+1))
        c.setFillColor(SECONDARY); c.setFont("Helvetica-Bold",7.5)
        for j,ln in enumerate(ttl.split("\n")): c.drawCentredString(tx+tw/2, y-40-j*11, ln)
        c.setFillColor(GREY_TXT); c.setFont("Helvetica",7.5)
        ty=y-62
        for ln in simpleSplit(desc,"Helvetica",7.5,tw-14): c.drawCentredString(tx+tw/2, ty, ln); ty-=11
    y-=96; hrule(c,y); y-=14
    c.setFillColor(SECONDARY); c.setFont("Helvetica-Bold",9.5); c.drawString(MARGIN,y,"Restoring Your Data (New Computer)"); y-=16
    for i,t in enumerate(["Install Image Office POS on the new computer.",
                           "Open the software and log in.",
                           "Go to Settings and click  Restore Database .",
                           "Select your saved backup file — all data restores instantly."]):
        y=stp(c,MARGIN,y,i+1,t); y-=2
    y-=16; hrule(c,y); y-=14
    c.setFillColor(SECONDARY); c.setFont("Helvetica-Bold",9.5); c.drawString(MARGIN,y,"Good Practices"); y-=16
    for t in ["Export a database backup at end of each month and store it on a USB drive.",
              "Print the Daily Report at end-of-day for paper records.",
              "Check the backup status indicator on the dashboard regularly."]:
        y=bul(c,MARGIN,y,t)
    y-=20
    rrect(c,MARGIN,y-72,TEXT_W,72,r=8,fc=SECONDARY,sc=SECONDARY)
    try: c.drawImage(LOGO,MARGIN+16,y-58,width=44,height=44,preserveAspectRatio=True,mask='auto')
    except: pass
    c.setFillColor(WHITE); c.setFont("Helvetica-Bold",12); c.drawString(MARGIN+70,y-22,"Image Office POS")
    c.setFillColor(colors.HexColor("#e8b0d0")); c.setFont("Helvetica",9); c.drawString(MARGIN+70,y-36,"Point of Sale Billing System  |  Version 1.0")
    c.setFillColor(LIGHT_TXT); c.setFont("Helvetica",8); c.drawString(MARGIN+70,y-50,"Overall Developers:")
    c.setFillColor(colors.HexColor("#ff8cd4")); c.setFont("Helvetica-Bold",11); c.drawString(MARGIN+70,y-64,"Vivek  &  Atul Krishna")
    ftr(c,8)


def build():
    cv = canvas.Canvas(OUT, pagesize=A4)
    cv.setTitle("Image Office POS - Owner's Product Guide")
    cv.setAuthor("Vivek & Atul Krishna")
    pg_cover(cv); cv.showPage()
    pg_start(cv); cv.showPage()
    pg_setup(cv); cv.showPage()
    pg_billing(cv); cv.showPage()
    pg_products(cv); cv.showPage()
    pg_history(cv); cv.showPage()
    pg_reports(cv); cv.showPage()
    pg_backup(cv); cv.showPage()
    cv.save()
    print("PDF saved:", OUT)

if __name__ == "__main__":
    build()