/**
 * excelBackup.js
 * ──────────────────────────────────────────────────────────────────────────────
 * Automatic Excel backup service for customer invoices.
 *
 * Structure:
 *  - One workbook per year: customers-YYYY.xlsx
 *  - One sheet per month inside the workbook: Jan-2026, Feb-2026, …, Dec-2026
 *  - Columns: Date/Time | Invoice No | Customer Name | Phone No | Qty | Amount
 *
 * Dual-write:
 *  - Always writes to the local customer-details/ folder.
 *  - If a OneDrive path is configured in settings, also writes a copy there
 *    and updates last_backup.txt with the current timestamp.
 *
 * Design decisions:
 *  - Works in BOTH Electron (packaged or dev) and plain Node.js environments.
 *  - SQLite save is NEVER blocked. Excel errors are caught and logged.
 * ──────────────────────────────────────────────────────────────────────────────
 */

"use strict";

const fs   = require("fs");
const path = require("path");
const os   = require("os");
const XLSX = require("xlsx");

// ─── 1. Resolve the local base directory ─────────────────────────────────────
function resolveBaseDir() {
  if (process.env.EXCEL_BACKUP_DIR) return process.env.EXCEL_BACKUP_DIR;
  if (process.env.ELECTRON_USER_DATA) return process.env.ELECTRON_USER_DATA;
  try {
    const { app } = require("electron");
    if (app && typeof app.getPath === "function") return app.getPath("userData");
  } catch (_) {}
  return path.join(__dirname, "..", "..");
}

// ─── 2. Local customer-details directory ─────────────────────────────────────
function getCustomerDetailsDir() {
  return path.join(resolveBaseDir(), "customer-details");
}

function ensureDir(dir) {
  if (!fs.existsSync(dir)) fs.mkdirSync(dir, { recursive: true });
  return dir;
}

// ─── 3. Read OneDrive path from settings (non-throwing) ──────────────────────
function getOnedrivePath() {
  try {
    const { db } = require("../config/db");
    const settings = db.prepare("SELECT onedrivePath FROM settings ORDER BY id ASC LIMIT 1").get();
    const p = settings && settings.onedrivePath ? settings.onedrivePath.trim() : "";
    return p;
  } catch (_) {
    return "";
  }
}

// ─── 4. Column headers (no TRN) ──────────────────────────────────────────────
const HEADERS = ["Date/Time", "Invoice No", "Customer Name", "Phone No", "Qty", "Amount"];

const MONTH_NAMES = ["Jan", "Feb", "Mar", "Apr", "May", "Jun",
                     "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];

// ─── 5. Derive names from a date ─────────────────────────────────────────────
function getYearlyFileName(dateRef) {
  const d = dateRef ? new Date(dateRef) : new Date();
  return `customers-${d.getFullYear()}.xlsx`;
}

function getSheetName(dateRef) {
  const d = dateRef ? new Date(dateRef) : new Date();
  return `${MONTH_NAMES[d.getMonth()]}-${d.getFullYear()}`;
}

function atomicReplaceFile(tempPath, finalPath) {
  try {
    fs.renameSync(tempPath, finalPath);
  } catch (err) {
    // If OneDrive briefly locked the file, attempt to force overwrite
    try {
      fs.copyFileSync(tempPath, finalPath);
    } finally {
      if (fs.existsSync(tempPath)) fs.unlinkSync(tempPath);
    }
  }
}

function applyAutoColumnWidthsToWorkbook(wb) {
  for (const name of wb.SheetNames || []) {
    if (wb.Sheets[name]) {
      applyAutoColumnWidths(wb.Sheets[name]);
    }
  }
}

function atomicWriteXLSX(wb, finalPath) {
  applyAutoColumnWidthsToWorkbook(wb);
  const tempPath = finalPath + ".tmp";
  XLSX.writeFile(wb, tempPath, { bookType: "xlsx" });
  atomicReplaceFile(tempPath, finalPath);
}

function atomicWriteText(content, finalPath) {
  const tempPath = finalPath + ".tmp";
  fs.writeFileSync(tempPath, content, "utf8");
  atomicReplaceFile(tempPath, finalPath);
}

// ─── 6. Load or create the yearly workbook ───────────────────────────────────
function loadOrCreateWorkbook(filePath) {
  if (fs.existsSync(filePath)) {
    return XLSX.readFile(filePath);
  }
  const wb = XLSX.utils.book_new();
  console.log(`[ExcelBackup] Created new yearly workbook: ${path.basename(filePath)}`);
  return wb;
}

// ─── 7. Ensure a monthly sheet exists & auto-fit column widths ───────────────
const MIN_COL_WIDTHS = [26, 26, 32, 18, 10, 16];

function applyAutoColumnWidths(ws) {
  const rows = XLSX.utils.sheet_to_json(ws, { header: 1 });
  ws["!cols"] = MIN_COL_WIDTHS.map((minW, colIdx) => {
    let maxLen = minW;
    for (const row of rows) {
      if (Array.isArray(row) && row[colIdx] != null) {
        const len = String(row[colIdx]).length + 3;
        if (len > maxLen) maxLen = len;
      }
    }
    return { wch: Math.min(maxLen, 60) };
  });
}

function ensureMonthSheet(wb, sheetName) {
  if (wb.Sheets[sheetName]) {
    applyAutoColumnWidths(wb.Sheets[sheetName]);
    return wb.Sheets[sheetName];
  }

  const ws = XLSX.utils.aoa_to_sheet([HEADERS]);
  applyAutoColumnWidths(ws);
  XLSX.utils.book_append_sheet(wb, ws, sheetName);
  console.log(`[ExcelBackup] Created sheet: ${sheetName}`);
  return wb.Sheets[sheetName];
}

// ─── 8. Core append + dual-write ─────────────────────────────────────────────
/**
 * @param {object} invoiceData
 * @param {string|Date} invoiceData.date
 * @param {string}      invoiceData.invoiceNumber
 * @param {string}      [invoiceData.customerName]
 * @param {string}      [invoiceData.phoneNumber]
 * @param {number}      [invoiceData.qty]         – total units sold on this invoice
 * @param {number}      invoiceData.grandTotal
 */
function appendInvoiceRow(invoiceData) {
  const {
    date,
    invoiceNumber,
    customerName = "",
    phoneNumber  = "",
    qty          = 0,
    grandTotal   = 0,
  } = invoiceData;

  const dateTime = date
    ? new Date(date).toLocaleString("en-AE", { hour12: true })
    : new Date().toLocaleString("en-AE", { hour12: true });

  const newRow = [
    dateTime,
    invoiceNumber || "",
    customerName  || "",
    phoneNumber   || "",
    Number(qty)   || 0,
    Number(Number(grandTotal).toFixed(2)),
  ];

  const fileName  = getYearlyFileName(date);
  const sheetName = getSheetName(date);

  // ── Write to local customer-details/ dir ──
  const localDir  = ensureDir(getCustomerDetailsDir());
  const localPath = path.join(localDir, fileName);
  const localWb   = loadOrCreateWorkbook(localPath);
  const localWs   = ensureMonthSheet(localWb, sheetName);
  XLSX.utils.sheet_add_aoa(localWs, [newRow], { origin: -1 });
  applyAutoColumnWidths(localWs);
  atomicWriteXLSX(localWb, localPath);
  console.log(`[ExcelBackup] Row appended (local) → ${fileName} [${sheetName}]`);

  // ── Write to OneDrive folder (if configured) ──
  const onedrivePath = getOnedrivePath();
  if (onedrivePath) {
    try {
      ensureDir(onedrivePath);
      const odPath = path.join(onedrivePath, fileName);

      // Load or create an independent copy in the OneDrive folder
      const odWb = loadOrCreateWorkbook(odPath);
      const odWs = ensureMonthSheet(odWb, sheetName);
      XLSX.utils.sheet_add_aoa(odWs, [newRow], { origin: -1 });
      applyAutoColumnWidths(odWs);
      atomicWriteXLSX(odWb, odPath);
      console.log(`[ExcelBackup] Row appended (OneDrive) → ${odPath}`);

      // Update last_backup.txt
      const backupTxtPath = path.join(onedrivePath, "last_backup.txt");
      atomicWriteText(new Date().toISOString(), backupTxtPath);
      console.log(`[ExcelBackup] last_backup.txt updated`);
    } catch (odErr) {
      console.error("[ExcelBackup] OneDrive write failed (local copy still saved):", odErr.message);
    }
  }

  // ── Write to permanent external Documents folder (Fail-safe 3rd copy) ──
  try {
    const externalDocsDir = path.join(os.homedir(), "Documents", "POS Backup");
    ensureDir(externalDocsDir);
    const extPath = path.join(externalDocsDir, fileName);
    const extWb = loadOrCreateWorkbook(extPath);
    const extWs = ensureMonthSheet(extWb, sheetName);
    XLSX.utils.sheet_add_aoa(extWs, [newRow], { origin: -1 });
    applyAutoColumnWidths(extWs);
    atomicWriteXLSX(extWb, extPath);
    console.log(`[ExcelBackup] Row appended (External Docs) → ${extPath}`);
  } catch (extErr) {
    console.error("[ExcelBackup] External Documents write failed:", extErr.message);
  }
}

// ─── 9. Mark an existing invoice row as VOID in all Excel copies ──────────────
function updateVoidRowInFile(filePath, sheetName, invoiceNumber) {
  if (!fs.existsSync(filePath)) return false;
  const wb = XLSX.readFile(filePath);
  const ws = wb.Sheets[sheetName];
  if (!ws) return false;

  const rows = XLSX.utils.sheet_to_json(ws, { header: 1 });
  let updated = false;

  for (let i = 1; i < rows.length; i++) {
    const row = rows[i];
    if (!Array.isArray(row)) continue;
    const cellInv = String(row[1] || "").trim();
    if (cellInv === invoiceNumber) {
      const origAmount = Number(row[5] || 0).toFixed(2);
      row[1] = `${invoiceNumber} (VOID)`;
      row[2] = `${row[2] || "Customer"} [VOIDED - orig AED ${origAmount}]`;
      row[4] = 0; // Qty = 0 so Excel SUM() excludes voided units
      row[5] = 0; // Amount = 0 so Excel SUM() excludes voided revenue
      updated = true;
      break;
    }
  }

  if (!updated) return false;

  const nextWs = XLSX.utils.aoa_to_sheet(rows);
  applyAutoColumnWidths(nextWs);
  wb.Sheets[sheetName] = nextWs;
  atomicWriteXLSX(wb, filePath);
  return true;
}

function markInvoiceVoidedInExcel(invoiceData) {
  try {
    const { date, invoiceNumber } = invoiceData || {};
    if (!invoiceNumber) return;

    const fileName = getYearlyFileName(date);
    const sheetName = getSheetName(date);

    // 1. Local customer-details/
    const localPath = path.join(getCustomerDetailsDir(), fileName);
    if (updateVoidRowInFile(localPath, sheetName, invoiceNumber)) {
      console.log(`[ExcelBackup] Marked VOID (local) → ${invoiceNumber}`);
    }

    // 2. OneDrive folder
    const onedrivePath = getOnedrivePath();
    if (onedrivePath) {
      try {
        const odPath = path.join(onedrivePath, fileName);
        if (updateVoidRowInFile(odPath, sheetName, invoiceNumber)) {
          console.log(`[ExcelBackup] Marked VOID (OneDrive) → ${invoiceNumber}`);
          atomicWriteText(new Date().toISOString(), path.join(onedrivePath, "last_backup.txt"));
        }
      } catch (odErr) {
        console.error("[ExcelBackup] OneDrive void update failed:", odErr.message);
      }
    }

    // 3. Fail-safe Documents/POS Backup/
    try {
      const extPath = path.join(os.homedir(), "Documents", "POS Backup", fileName);
      if (updateVoidRowInFile(extPath, sheetName, invoiceNumber)) {
        console.log(`[ExcelBackup] Marked VOID (External Docs) → ${invoiceNumber}`);
      }
    } catch (extErr) {
      console.error("[ExcelBackup] External Docs void update failed:", extErr.message);
    }
  } catch (err) {
    console.error("[ExcelBackup] ERROR — Void update failed:", err.message);
  }
}

// ─── 10. Public API ───────────────────────────────────────────────────────────
function backupInvoiceToExcel(invoiceData) {
  try {
    appendInvoiceRow(invoiceData);
  } catch (err) {
    console.error("[ExcelBackup] ERROR — Excel backup failed (SQLite save still succeeded):", err.message);
  }
}

module.exports = {
  backupInvoiceToExcel,
  markInvoiceVoidedInExcel,
  // Exposed for shared services / unit tests:
  getCustomerDetailsDir,
  getYearlyFileName,
  getSheetName,
  ensureDir,
  getOnedrivePath,
  atomicReplaceFile,
  atomicWriteText,
};
