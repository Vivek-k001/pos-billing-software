const router = require("express").Router();
const multer = require("multer");
const path = require("path");
const fs = require("fs");

const {
  getSettings,
  updateSettings,
  exportLocalBackup,
  restoreLocalBackup,
  getGoogleAuthUrl,
  googleCallback,
  exportGoogleBackup,
  getGoogleBackupFiles,
  restoreGoogleBackup
} = require("../controllers/backupController");

const { auth, requireRole } = require("../middleware/authMiddleware");

// Ensure upload folder exists in a writable directory
const dbPath = process.env.SQLITE_DB_PATH;
const uploadDir = dbPath
  ? path.join(path.dirname(dbPath), "uploads")
  : path.join(__dirname, "..", "database", "uploads");

if (!fs.existsSync(uploadDir)) {
  fs.mkdirSync(uploadDir, { recursive: true });
}
const upload = multer({ dest: uploadDir });

// ── Settings Routes ──
router.get("/settings", auth, requireRole("owner"), getSettings);
router.put("/settings", auth, requireRole("owner"), updateSettings);

// ── Local Backup Routes ──
router.get("/local/export", auth, requireRole("owner"), exportLocalBackup);
router.post("/local/restore", auth, requireRole("owner"), upload.single("file"), restoreLocalBackup);

// ── Google Drive Cloud Backup Routes ──
router.get("/gdrive/auth-url", auth, requireRole("owner"), getGoogleAuthUrl);
router.get("/gdrive/callback", googleCallback); // Exclude auth middleware for google callback redirect
router.post("/gdrive/export", auth, requireRole("owner"), exportGoogleBackup);
router.get("/gdrive/files", auth, requireRole("owner"), getGoogleBackupFiles);
router.post("/gdrive/restore", auth, requireRole("owner"), restoreGoogleBackup);

module.exports = router;
