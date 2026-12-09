/**
 * pdfBackup.js
 * ──────────────────────────────────────────────────────────────────────────────
 * Automatic A4 PDF backup service for customer invoices.
 *
 * Design:
 *  - One always-up-to-date PDF per year: customers-YYYY.pdf
 *  - Grouped by month with LATEST month and LATEST invoices at the very top.
 *  - Save-First + Atomic Replace:
 *      1. Triggered only AFTER SQLite commits (createInvoice / voidInvoice).
 *      2. Generates the new PDF into a temporary file first (.tmp).
 *      3. Atomically replaces customers-YYYY.pdf so there are never "(2)"
 *         duplicates and existing PDFs are never lost if generation fails.
 *      4. Uses a serialized per-year queue so rapid back-to-back saves never race.
 *  - Triple-write (same destinations as excelBackup.js):
 *      1. Local customer-details/ folder
 *      2. OneDrive folder (if configured in settings)
 *      3. Fail-safe Documents/POS Backup/ folder
 * ──────────────────────────────────────────────────────────────────────────────
 */

"use strict";

const fs = require("fs");
const path = require("path");
const os = require("os");
const PDFDocument = require("pdfkit");
const { db } = require("../config/db");
const {
  getCustomerDetailsDir,
  ensureDir,
  getOnedrivePath,
  atomicReplaceFile,
  atomicWriteText,
} = require("./excelBackup");

const MONTH_SHORT = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
const MONTH_FULL = [
  "January", "February", "March", "April", "May", "June",
  "July", "August", "September", "October", "November", "December"
];

const COLORS = {
  brand: "#c00026",
  brandBg: "#fff1f2",
  brandBorder: "#fecdd3",
  dark: "#0f172a",
  slate800: "#1e293b",
  slate700: "#334155",
  slate600: "#475569",
  slate500: "#64748b",
  slate400: "#94a3b8",
  slate200: "#e2e8f0",
  slate100: "#f1f5f9",
  slate50: "#f8fafc",
  white: "#ffffff",
};

const PAGE_MARGIN_X = 32;
const PAGE_MARGIN_TOP = 32;
const CONTENT_WIDTH = 595.28 - PAGE_MARGIN_X * 2; // 531.28pt on A4
const PAGE_BOTTOM_Y = 790;

const COLUMNS = [
  { key: "idx",     label: "#",            width: 20,  align: "left"   },
  { key: "date",    label: "Date / Time",  width: 86,  align: "left"   },
  { key: "invNo",   label: "Invoice No",   width: 108, align: "left"   },
  { key: "cust",    label: "Customer Name",width: 98,  align: "left"   },
  { key: "phone",   label: "Phone No",     width: 66,  align: "left"   },
  { key: "qty",     label: "Qty",          width: 28,  align: "center" },
  { key: "payment", label: "Payment",      width: 55,  align: "left"   },
  { key: "amount",  label: "Amount (AED)", width: 70,  align: "right"  },
];

function getYearlyPdfFileName(year) {
  return `customers-${year}.pdf`;
}

function formatMoney(val) {
  return Number(val || 0).toLocaleString("en-US", {
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  });
}

function formatDateTime(dateVal) {
  const d = dateVal ? new Date(dateVal) : new Date();
  if (isNaN(d.getTime())) return String(dateVal || "");
  const dd = String(d.getDate()).padStart(2, "0");
  const mm = String(d.getMonth() + 1).padStart(2, "0");
  const yyyy = d.getFullYear();
  let hours = d.getHours();
  const mins = String(d.getMinutes()).padStart(2, "0");
  const ampm = hours >= 12 ? "PM" : "AM";
  hours = hours % 12 || 12;
  const hh = String(hours).padStart(2, "0");
  return `${dd}/${mm}/${yyyy}, ${hh}:${mins} ${ampm}`;
}

function formatUpdatedStamp(dateVal) {
  const d = dateVal ? new Date(dateVal) : new Date();
  const dd = String(d.getDate()).padStart(2, "0");
  const mon = MONTH_SHORT[d.getMonth()];
  const yyyy = d.getFullYear();
  let hours = d.getHours();
  const mins = String(d.getMinutes()).padStart(2, "0");
  const ampm = hours >= 12 ? "PM" : "AM";
  hours = hours % 12 || 12;
  const hh = String(hours).padStart(2, "0");
  return `${dd} ${mon} ${yyyy}, ${hh}:${mins} ${ampm}`;
}

function loadReportData(year) {
  const settings = db.prepare("SELECT companyName, address, phone, trn FROM settings ORDER BY id ASC LIMIT 1").get() || {};

  const rows = db.prepare(`
    SELECT
      i.id,
      i.invoiceNumber,
      i.date,
      i.customerName,
      i.customerContact,
      i.vatTotal,
      i.grandTotal,
      i.paymentMethod,
      i.status,
      COALESCE(SUM(ii.qty), 0) AS totalQty
    FROM invoices i
    LEFT JOIN invoice_items ii ON ii.invoiceId = i.id
    GROUP BY i.id
    ORDER BY i.date DESC, i.id DESC
  `).all();

  const yearInvoices = rows.filter((row) => {
    const d = new Date(row.date);
    return !isNaN(d.getTime()) && d.getFullYear() === year;
  });

  // Group by month index (0..11) and keep newest month first
  const monthBuckets = new Map();
  let activeInvoices = 0;
  let totalQty = 0;
  let totalVat = 0;
  let totalGrand = 0;

  for (const inv of yearInvoices) {
    const d = new Date(inv.date);
    const m = d.getMonth();
    const isVoid = inv.status === "Voided";
    const qty = Number(inv.totalQty) || 0;
    const vat = Number(inv.vatTotal) || 0;
    const grand = Number(inv.grandTotal) || 0;

    if (!monthBuckets.has(m)) {
      monthBuckets.set(m, {
        monthIndex: m,
        invoices: [],
        activeCount: 0,
        activeQty: 0,
        activeGrand: 0,
      });
    }

    const bucket = monthBuckets.get(m);
    bucket.invoices.push({
      id: inv.id,
      invoiceNumber: inv.invoiceNumber || "",
      date: inv.date,
      customerName: inv.customerName || "Cash Customer",
      phone: inv.customerContact || "",
      qty,
      paymentMethod: inv.paymentMethod || "Cash",
      grandTotal: grand,
      isVoid,
    });

    if (!isVoid) {
      bucket.activeCount += 1;
      bucket.activeQty += qty;
      bucket.activeGrand += grand;

      activeInvoices += 1;
      totalQty += qty;
      totalVat += vat;
      totalGrand += grand;
    }
  }

  // Sort months descending (Dec -> Jan) so latest month is always at the top
  const months = Array.from(monthBuckets.values()).sort((a, b) => b.monthIndex - a.monthIndex);

  return {
    settings,
    year,
    summary: { activeInvoices, totalQty, totalVat, totalGrand },
    months,
  };
}

function drawReportHeader(doc, data) {
  const { settings, year } = data;
  const rawName = (settings.companyName || "").trim();
  const companyTitle = !rawName || rawName.toUpperCase() === "IMAGE OFFICE"
    ? "IMAGE OFFICE SOLUTIONS"
    : rawName.toUpperCase();
  const addressLine = (settings.address || "").trim() ||
    "Photocopier Maint. & Stationery Est. • Industrial Area, Al Ain, U.A.E.";
  const phoneLine = (settings.phone || "").trim() || "050-3251793 / 050-7432431";
  const trnLine = (settings.trn || "").trim() || "100335760300003";

  const topY = PAGE_MARGIN_TOP;

  // Left: Company details
  doc.fillColor(COLORS.brand).font("Helvetica-Bold").fontSize(15)
    .text(companyTitle, PAGE_MARGIN_X, topY, { width: 320, lineBreak: false });
  doc.fillColor(COLORS.slate600).font("Helvetica").fontSize(7.5)
    .text(addressLine, PAGE_MARGIN_X, topY + 19, { width: 330, ellipsis: true, lineBreak: false });
  doc.fillColor(COLORS.slate500).font("Helvetica").fontSize(7.5)
    .text(`Tel: ${phoneLine} • TRN: ${trnLine}`, PAGE_MARGIN_X, topY + 30, { width: 330, ellipsis: true, lineBreak: false });

  // Right: Report title & timestamp
  const rightX = PAGE_MARGIN_X + 335;
  const rightW = CONTENT_WIDTH - 335;
  doc.fillColor(COLORS.dark).font("Helvetica-Bold").fontSize(10.5)
    .text("CUSTOMER SALES REPORT", rightX, topY + 1, { width: rightW, align: "right", lineBreak: false });
  doc.fillColor(COLORS.slate700).font("Helvetica-Bold").fontSize(8)
    .text(`Year: ${year}`, rightX, topY + 16, { width: rightW, align: "right", lineBreak: false });
  doc.fillColor(COLORS.slate500).font("Helvetica").fontSize(7.5)
    .text(`Updated: ${formatUpdatedStamp(new Date())}`, rightX, topY + 28, { width: rightW, align: "right", lineBreak: false });

  // Bottom 2pt brand divider
  const lineY = topY + 46;
  doc.moveTo(PAGE_MARGIN_X, lineY).lineTo(PAGE_MARGIN_X + CONTENT_WIDTH, lineY)
    .lineWidth(2).strokeColor(COLORS.brand).stroke();

  return lineY + 12;
}

function drawSummaryCards(doc, summary, startY) {
  const gap = 8;
  const cardW = (CONTENT_WIDTH - gap * 3) / 4;
  const cardH = 42;

  const cards = [
    { label: "Total Invoices",     value: String(summary.activeInvoices),        highlight: false },
    { label: "Total Qty Sold",     value: String(summary.totalQty),              highlight: false },
    { label: "VAT Collected (5%)", value: `AED ${formatMoney(summary.totalVat)}`,  highlight: false },
    { label: "Grand Total",        value: `AED ${formatMoney(summary.totalGrand)}`,highlight: true  },
  ];

  cards.forEach((card, i) => {
    const x = PAGE_MARGIN_X + i * (cardW + gap);
    doc.roundedRect(x, startY, cardW, cardH, 4)
      .fillAndStroke(card.highlight ? COLORS.brandBg : COLORS.slate50, card.highlight ? COLORS.brandBorder : COLORS.slate200);

    doc.fillColor(card.highlight ? COLORS.brand : COLORS.slate500)
      .font(card.highlight ? "Helvetica-Bold" : "Helvetica")
      .fontSize(7.5)
      .text(card.label, x + 9, startY + 7, { width: cardW - 18, lineBreak: false });

    doc.fillColor(card.highlight ? COLORS.brand : COLORS.dark)
      .font("Helvetica-Bold")
      .fontSize(11)
      .text(card.value, x + 9, startY + 20, { width: cardW - 18, ellipsis: true, lineBreak: false });
  });

  return startY + cardH + 16;
}

function drawMonthBanner(doc, bucket, year, isLatestMonth, y) {
  const h = 21;
  doc.rect(PAGE_MARGIN_X, y, CONTENT_WIDTH, h).fill(COLORS.slate100);
  doc.rect(PAGE_MARGIN_X, y, 3.5, h).fill(isLatestMonth ? COLORS.brand : COLORS.slate400);

  const monthTitle = `${MONTH_FULL[bucket.monthIndex]} ${year} (${MONTH_SHORT[bucket.monthIndex]}-${year})`;
  const rightMeta = `${bucket.activeCount} Invoice${bucket.activeCount === 1 ? "" : "s"} • AED ${formatMoney(bucket.activeGrand)}`;

  doc.fillColor(COLORS.slate800).font("Helvetica-Bold").fontSize(8.5)
    .text(monthTitle, PAGE_MARGIN_X + 10, y + 6, { width: 260, lineBreak: false });

  doc.fillColor(COLORS.slate600).font("Helvetica-Bold").fontSize(8)
    .text(rightMeta, PAGE_MARGIN_X + 270, y + 6, { width: CONTENT_WIDTH - 278, align: "right", lineBreak: false });

  return y + h + 4;
}

function drawTableHeader(doc, isLatestMonth, y) {
  const h = 19;
  doc.rect(PAGE_MARGIN_X, y, CONTENT_WIDTH, h).fill(isLatestMonth ? COLORS.brand : COLORS.slate700);

  let x = PAGE_MARGIN_X;
  for (const col of COLUMNS) {
    doc.fillColor(COLORS.white).font("Helvetica-Bold").fontSize(7.5)
      .text(col.label, x + 4, y + 6, {
        width: col.width - 8,
        align: col.align,
        lineBreak: false,
      });
    x += col.width;
  }

  return y + h;
}

function drawInvoiceRow(doc, inv, rowNum, y) {
  const h = 18;
  const bg = inv.isVoid ? COLORS.slate50 : (rowNum % 2 === 0 ? COLORS.slate50 : COLORS.white);
  doc.rect(PAGE_MARGIN_X, y, CONTENT_WIDTH, h).fill(bg);

  // Subtle bottom row divider
  doc.moveTo(PAGE_MARGIN_X, y + h).lineTo(PAGE_MARGIN_X + CONTENT_WIDTH, y + h)
    .lineWidth(0.5).strokeColor(COLORS.slate200).stroke();

  const values = {
    idx: String(rowNum),
    date: formatDateTime(inv.date),
    invNo: inv.isVoid ? `${inv.invoiceNumber} (VOID)` : inv.invoiceNumber,
    cust: inv.customerName || "Cash Customer",
    phone: inv.phone || "—",
    qty: String(inv.qty),
    payment: inv.paymentMethod || "Cash",
    amount: formatMoney(inv.grandTotal),
  };

  let x = PAGE_MARGIN_X;
  for (const col of COLUMNS) {
    let color = COLORS.dark;
    let font = "Helvetica";

    if (inv.isVoid) {
      color = COLORS.slate400;
    } else if (col.key === "idx") {
      color = COLORS.slate500;
    } else if (col.key === "invNo") {
      color = COLORS.brand;
      font = "Helvetica-Bold";
    } else if (col.key === "cust" || col.key === "amount") {
      font = "Helvetica-Bold";
    } else if (col.key === "phone" && values.phone === "—") {
      color = COLORS.slate400;
    } else if (col.key === "phone" || col.key === "payment") {
      color = COLORS.slate700;
    }

    doc.fillColor(color).font(font).fontSize(inv.isVoid && col.key === "invNo" ? 6.8 : 7.5)
      .text(values[col.key], x + 4, y + 5.5, {
        width: col.width - 8,
        height: 11,
        align: col.align,
        ellipsis: true,
        lineBreak: false,
      });

    x += col.width;
  }

  if (inv.isVoid) {
    const strikeY = y + h / 2;
    doc.moveTo(PAGE_MARGIN_X + 6, strikeY).lineTo(PAGE_MARGIN_X + CONTENT_WIDTH - 6, strikeY)
      .lineWidth(0.6).strokeColor(COLORS.slate400).stroke();
  }

  return y + h;
}

function drawMonthSubtotal(doc, bucket, year, y) {
  const h = 20;
  doc.rect(PAGE_MARGIN_X, y, CONTENT_WIDTH, h).fill(COLORS.brandBg);

  doc.moveTo(PAGE_MARGIN_X, y).lineTo(PAGE_MARGIN_X + CONTENT_WIDTH, y)
    .lineWidth(0.8).strokeColor(COLORS.brandBorder).stroke();
  doc.moveTo(PAGE_MARGIN_X, y + h).lineTo(PAGE_MARGIN_X + CONTENT_WIDTH, y + h)
    .lineWidth(0.8).strokeColor(COLORS.brandBorder).stroke();

  const labelWidth = COLUMNS[0].width + COLUMNS[1].width + COLUMNS[2].width + COLUMNS[3].width + COLUMNS[4].width;
  const qtyX = PAGE_MARGIN_X + labelWidth;
  const amountX = PAGE_MARGIN_X + CONTENT_WIDTH - COLUMNS[7].width;

  doc.fillColor(COLORS.dark).font("Helvetica-Bold").fontSize(8)
    .text(`${MONTH_FULL[bucket.monthIndex]} ${year} Subtotal`, PAGE_MARGIN_X + 4, y + 6, {
      width: labelWidth - 8,
      align: "right",
      lineBreak: false,
    });

  doc.fillColor(COLORS.dark).font("Helvetica-Bold").fontSize(8)
    .text(String(bucket.activeQty), qtyX + 4, y + 6, {
      width: COLUMNS[5].width - 8,
      align: "center",
      lineBreak: false,
    });

  doc.fillColor(COLORS.brand).font("Helvetica-Bold").fontSize(8)
    .text(formatMoney(bucket.activeGrand), amountX + 4, y + 6, {
      width: COLUMNS[7].width - 8,
      align: "right",
      lineBreak: false,
    });

  return y + h + 14;
}

function stampPageFooters(doc) {
  const range = doc.bufferedPageRange();
  for (let i = 0; i < range.count; i++) {
    doc.switchToPage(range.start + i);
    // Clear bottom margin temporarily so writing the footer never triggers a blank overflow page
    const prevBottom = doc.page.margins.bottom;
    doc.page.margins.bottom = 0;

    const ruleY = 804;
    const textY = 810;

    doc.moveTo(PAGE_MARGIN_X, ruleY).lineTo(PAGE_MARGIN_X + CONTENT_WIDTH, ruleY)
      .lineWidth(0.6).strokeColor(COLORS.slate200).stroke();

    doc.fillColor(COLORS.slate400).font("Helvetica").fontSize(7.5)
      .text("Image Office POS • Automatic Backup Report (Active invoices included in totals)", PAGE_MARGIN_X, textY, {
        width: 390,
        lineBreak: false,
      });

    doc.fillColor(COLORS.slate400).font("Helvetica").fontSize(7.5)
      .text(`Page ${i + 1} of ${range.count}`, PAGE_MARGIN_X + 390, textY, {
        width: CONTENT_WIDTH - 390,
        align: "right",
        lineBreak: false,
      });

    doc.page.margins.bottom = prevBottom;
  }
}

function renderPdfToFile(data, outPath) {
  return new Promise((resolve, reject) => {
    const doc = new PDFDocument({
      size: "A4",
      margins: { top: PAGE_MARGIN_TOP, bottom: 48, left: PAGE_MARGIN_X, right: PAGE_MARGIN_X },
      bufferPages: true,
    });

    const stream = fs.createWriteStream(outPath);
    doc.on("error", reject);
    stream.on("error", reject);
    stream.on("finish", resolve);
    doc.pipe(stream);

    let y = drawReportHeader(doc, data);
    y = drawSummaryCards(doc, data.summary, y);

    if (data.months.length === 0) {
      doc.roundedRect(PAGE_MARGIN_X, y, CONTENT_WIDTH, 44, 4)
        .fillAndStroke(COLORS.slate50, COLORS.slate200);
      doc.fillColor(COLORS.slate500).font("Helvetica").fontSize(9)
        .text(`No invoices recorded for ${data.year} yet.`, PAGE_MARGIN_X, y + 17, {
          width: CONTENT_WIDTH,
          align: "center",
        });
    } else {
      data.months.forEach((bucket, idx) => {
        const isLatestMonth = idx === 0;

        // Ensure banner + header + at least 1 row fit before starting month section
        if (y + 62 > PAGE_BOTTOM_Y) {
          doc.addPage();
          y = PAGE_MARGIN_TOP;
        }

        y = drawMonthBanner(doc, bucket, data.year, isLatestMonth, y);
        y = drawTableHeader(doc, isLatestMonth, y);

        bucket.invoices.forEach((inv, rowIdx) => {
          if (y + 18 > PAGE_BOTTOM_Y) {
            doc.addPage();
            y = PAGE_MARGIN_TOP;
            y = drawTableHeader(doc, isLatestMonth, y);
          }
          y = drawInvoiceRow(doc, inv, rowIdx + 1, y);
        });

        if (y + 24 > PAGE_BOTTOM_Y) {
          doc.addPage();
          y = PAGE_MARGIN_TOP;
        }
        y = drawMonthSubtotal(doc, bucket, data.year, y);
      });
    }

    stampPageFooters(doc);
    doc.end();
  });
}

function distributePdfToTarget(sourcePdfPath, targetDir, fileName, label) {
  try {
    ensureDir(targetDir);
    const finalPath = path.join(targetDir, fileName);
    const tempPath = finalPath + ".tmp";
    fs.copyFileSync(sourcePdfPath, tempPath);
    atomicReplaceFile(tempPath, finalPath);
    console.log(`[PdfBackup] Updated (${label}) → ${finalPath}`);
    return true;
  } catch (err) {
    console.error(`[PdfBackup] Write failed (${label}):`, err.message);
    return false;
  }
}

async function generateYearlyPdfBackup(yearInput, options = {}) {
  const { updateTimestamp = true } = options;
  const year = Number(yearInput) || new Date().getFullYear();
  const data = loadReportData(year);
  const fileName = getYearlyPdfFileName(year);
  const stagingPath = path.join(os.tmpdir(), `pos-pdf-${year}-${Date.now()}.tmp`);

  try {
    await renderPdfToFile(data, stagingPath);
    const stat = fs.statSync(stagingPath);
    if (!stat || stat.size === 0) {
      throw new Error("Generated temporary PDF was empty");
    }

    // 1. Local customer-details/ folder
    distributePdfToTarget(stagingPath, getCustomerDetailsDir(), fileName, "local");

    // 2. OneDrive folder (if configured)
    const onedrivePath = getOnedrivePath();
    if (onedrivePath) {
      const ok = distributePdfToTarget(stagingPath, onedrivePath, fileName, "OneDrive");
      if (ok && updateTimestamp) {
        try {
          atomicWriteText(new Date().toISOString(), path.join(onedrivePath, "last_backup.txt"));
        } catch (txtErr) {
          console.error("[PdfBackup] Could not update last_backup.txt:", txtErr.message);
        }
      }
    }

    // 3. Fail-safe Documents/POS Backup/ folder
    const externalDocsDir = path.join(os.homedir(), "Documents", "POS Backup");
    distributePdfToTarget(stagingPath, externalDocsDir, fileName, "External Docs");
  } finally {
    if (fs.existsSync(stagingPath)) {
      try {
        fs.unlinkSync(stagingPath);
      } catch (_) {}
    }
  }
}

// ─── Serialized queue to prevent rapid back-to-back saves from racing ────────
const pendingJobs = new Map();
let queuePromise = null;

function processQueue() {
  if (queuePromise) return queuePromise;

  queuePromise = (async () => {
    while (pendingJobs.size > 0) {
      const nextEntry = pendingJobs.entries().next().value;
      const [nextYear, options] = nextEntry;
      pendingJobs.delete(nextYear);
      try {
        await generateYearlyPdfBackup(nextYear, options);
      } catch (err) {
        console.error(`[PdfBackup] Failed generating PDF for ${nextYear}:`, err.message);
      }
    }
  })().finally(() => {
    queuePromise = null;
    if (pendingJobs.size > 0) {
      processQueue();
    }
  });

  return queuePromise;
}

/**
 * Queues a non-blocking PDF regeneration for the year of `dateRef`.
 * Safe to call after any SQLite invoice create/void or settings change.
 */
function queuePdfBackup(dateRef, options = {}) {
  const d = dateRef ? new Date(dateRef) : new Date();
  const year = isNaN(d.getTime()) ? new Date().getFullYear() : d.getFullYear();
  const existing = pendingJobs.get(year);
  pendingJobs.set(year, {
    updateTimestamp: Boolean(existing?.updateTimestamp || options.updateTimestamp !== false),
  });
  return processQueue();
}

module.exports = {
  queuePdfBackup,
  generateYearlyPdfBackup,
  getYearlyPdfFileName,
  renderPdfToFile,
};
