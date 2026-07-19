const Database = require("better-sqlite3");
const path = require("path");
const fs = require("fs");
const os = require("os");
const { google } = require("googleapis");
const { db } = require("../config/db");

// Dynamically construct Google OAuth2 client from credentials stored in settings table
const getOAuth2Client = () => {
  const settings = db.prepare("SELECT * FROM settings ORDER BY id ASC LIMIT 1").get();
  if (!settings || !settings.googleClientId || !settings.googleClientSecret) {
    throw new Error("Google API Credentials (Client ID & Client Secret) are not configured in settings");
  }

  // Local loopback URL.
  // Express runs on localhost:5000, so we redirect back to this callback endpoint.
  const redirectUri = "http://localhost:5000/api/backup/gdrive/callback";

  const oauth2Client = new google.auth.OAuth2(
    settings.googleClientId,
    settings.googleClientSecret,
    redirectUri
  );

  if (settings.googleRefreshToken) {
    oauth2Client.setCredentials({
      refresh_token: settings.googleRefreshToken
    });
  }

  return oauth2Client;
};

// ── Settings Endpoints ──

exports.getSettings = async (req, res) => {
  try {
    const settings = db.prepare("SELECT * FROM settings ORDER BY id ASC LIMIT 1").get();
    res.json({
      ...settings,
      googleConnected: !!settings?.googleRefreshToken,
      autoBackupEnabled: Boolean(settings?.autoBackupEnabled)
    });
  } catch (err) {
    res.status(500).json({ message: err.message });
  }
};

exports.updateSettings = async (req, res) => {
  try {
    const existing = db.prepare("SELECT * FROM settings ORDER BY id ASC LIMIT 1").get();
    if (!existing) {
      return res.status(404).json({ message: "Settings not initialized" });
    }

    const {
      companyName,
      address,
      phone,
      trn,
      vatRate,
      autoBackupEnabled,
      autoBackupFrequency,
      googleClientId,
      googleClientSecret,
      onedrivePath
    } = req.body;

    db.prepare(`
      UPDATE settings
      SET companyName = ?, address = ?, phone = ?, trn = ?, vatRate = ?,
          autoBackupEnabled = ?, autoBackupFrequency = ?, googleClientId = ?, googleClientSecret = ?,
          onedrivePath = ?,
          updatedAt = CURRENT_TIMESTAMP
      WHERE id = ?
    `).run(
      companyName !== undefined ? companyName : existing.companyName,
      address !== undefined ? address : existing.address,
      phone !== undefined ? phone : existing.phone,
      trn !== undefined ? trn : existing.trn,
      vatRate !== undefined ? Number(vatRate) : existing.vatRate,
      autoBackupEnabled !== undefined ? (autoBackupEnabled ? 1 : 0) : existing.autoBackupEnabled,
      autoBackupFrequency !== undefined ? autoBackupFrequency : existing.autoBackupFrequency,
      googleClientId !== undefined ? googleClientId : existing.googleClientId,
      googleClientSecret !== undefined ? googleClientSecret : existing.googleClientSecret,
      onedrivePath !== undefined ? onedrivePath : (existing.onedrivePath || ""),
      existing.id
    );

    const updated = db.prepare("SELECT * FROM settings WHERE id = ?").get(existing.id);
    res.json({
      ...updated,
      googleConnected: !!updated.googleRefreshToken,
      autoBackupEnabled: Boolean(updated.autoBackupEnabled)
    });
  } catch (err) {
    res.status(500).json({ message: err.message });
  }
};

// ── Local Backup Endpoints ──

exports.exportLocalBackup = async (req, res) => {
  try {
    const tempDir = os.tmpdir();
    const tempFile = path.join(tempDir, `pos-backup-${Date.now()}.db`);

    // Perform an active, non-corrupted hot backup using SQLite
    await db.backup(tempFile);

    res.download(tempFile, "pos-backup.db", (err) => {
      // Clean up the temp file after download completes or aborts
      if (fs.existsSync(tempFile)) {
        fs.unlinkSync(tempFile);
      }
    });
  } catch (err) {
    res.status(500).json({ message: err.message });
  }
};

exports.restoreLocalBackup = async (req, res) => {
  try {
    if (!req.file) {
      return res.status(400).json({ message: "No database file uploaded" });
    }

    const uploadedPath = req.file.path;
    const dbPath = process.env.SQLITE_DB_PATH || path.join(__dirname, "..", "database", "pos.db");

    let tempDb;
    try {
      // Validate that the uploaded file is indeed a valid SQLite database
      tempDb = new Database(uploadedPath);
      // Run a simple PRAGMA to test file integrity
      tempDb.pragma("integrity_check");
    } catch (dbErr) {
      if (fs.existsSync(uploadedPath)) {
        fs.unlinkSync(uploadedPath);
      }
      return res.status(400).json({ message: "Invalid SQLite database file. Restoration failed." });
    }

    // Overwrite the active database file safely using better-sqlite3 backup feature
    await tempDb.backup(dbPath);
    tempDb.close();

    // Clean up temporary upload file
    if (fs.existsSync(uploadedPath)) {
      fs.unlinkSync(uploadedPath);
    }

    res.json({ message: "Database successfully restored from local file!" });
  } catch (err) {
    res.status(500).json({ message: err.message });
  }
};

// ── Google Drive Cloud Backup Endpoints ──

exports.getGoogleAuthUrl = async (req, res) => {
  try {
    const oauth2Client = getOAuth2Client();
    const url = oauth2Client.generateAuthUrl({
      access_type: "offline",
      scope: ["https://www.googleapis.com/auth/drive.file"],
      prompt: "consent"
    });
    res.json({ url });
  } catch (err) {
    res.status(400).json({ message: err.message });
  }
};

exports.googleCallback = async (req, res) => {
  try {
    const { code } = req.query;
    if (!code) {
      return res.status(400).send("<h1>Authentication failed</h1><p>Auth code missing from query</p>");
    }

    const oauth2Client = getOAuth2Client();
    const { tokens } = await oauth2Client.getToken(code);

    if (tokens.refresh_token) {
      const settings = db.prepare("SELECT id FROM settings ORDER BY id ASC LIMIT 1").get();
      db.prepare("UPDATE settings SET googleRefreshToken = ? WHERE id = ?").run(tokens.refresh_token, settings.id);
      res.send("<h1>Google Drive Connected Successfully!</h1><p>You can close this tab and return to the POS application settings.</p>");
    } else {
      res.send("<h1>Connection Failed</h1><p>No OAuth refresh token returned. If you connected this app before, disconnect it from your Google Account settings first.</p>");
    }
  } catch (err) {
    res.status(500).send(`<h1>Authentication Error</h1><p>${err.message}</p>`);
  }
};

exports.exportGoogleBackup = async (req, res) => {
  try {
    const oauth2Client = getOAuth2Client();
    const drive = google.drive({ version: "v3", auth: oauth2Client });

    // 1. Create a safe temporary backup file
    const tempDir = os.tmpdir();
    const tempFile = path.join(tempDir, `gdrive-backup-${Date.now()}.db`);
    await db.backup(tempFile);

    // Format backup file name as POS_Backup_YYYY-MM-DD_HH-MM.db
    const dateStr = new Date().toISOString().replace(/T/, "_").replace(/\..+/, "").replace(/:/g, "-");
    const fileName = `POS_Backup_${dateStr}.db`;

    // 2. Search for the "POS_Billing_Backups" folder in user's Drive
    let folderId = "";
    const folderSearch = await drive.files.list({
      q: "mimeType='application/vnd.google-apps.folder' and name='POS_Billing_Backups' and trashed=false",
      fields: "files(id)"
    });

    if (folderSearch.data.files.length > 0) {
      folderId = folderSearch.data.files[0].id;
    } else {
      // Create folder if not found
      const folderMetadata = {
        name: "POS_Billing_Backups",
        mimeType: "application/vnd.google-apps.folder"
      };
      const folder = await drive.files.create({
        resource: folderMetadata,
        fields: "id"
      });
      folderId = folder.data.id;
    }

    // 3. Upload file to Google Drive
    const fileMetadata = {
      name: fileName,
      parents: [folderId]
    };
    const media = {
      mimeType: "application/octet-stream",
      body: fs.createReadStream(tempFile)
    };

    const file = await drive.files.create({
      resource: fileMetadata,
      media: media,
      fields: "id, name"
    });

    // Clean up temporary local backup file
    if (fs.existsSync(tempFile)) {
      fs.unlinkSync(tempFile);
    }

    res.json({
      message: "Backup successfully uploaded to Google Drive!",
      fileId: file.data.id,
      fileName: file.data.name
    });
  } catch (err) {
    res.status(500).json({ message: err.message });
  }
};

exports.getGoogleBackupFiles = async (req, res) => {
  try {
    const oauth2Client = getOAuth2Client();
    const drive = google.drive({ version: "v3", auth: oauth2Client });

    // Search for the backups folder
    let folderId = "";
    const folderSearch = await drive.files.list({
      q: "mimeType='application/vnd.google-apps.folder' and name='POS_Billing_Backups' and trashed=false",
      fields: "files(id)"
    });

    if (folderSearch.data.files.length > 0) {
      folderId = folderSearch.data.files[0].id;
    }

    if (!folderId) {
      return res.json([]); // No backup files available because backups folder doesn't exist
    }

    const filesResponse = await drive.files.list({
      q: `'${folderId}' in parents and trashed=false`,
      fields: "files(id, name, createdTime, size)",
      orderBy: "createdTime desc"
    });

    res.json(filesResponse.data.files || []);
  } catch (err) {
    res.status(500).json({ message: err.message });
  }
};

exports.restoreGoogleBackup = async (req, res) => {
  try {
    const { fileId } = req.body;
    if (!fileId) {
      return res.status(400).json({ message: "fileId is required" });
    }

    const oauth2Client = getOAuth2Client();
    const drive = google.drive({ version: "v3", auth: oauth2Client });

    const tempDir = os.tmpdir();
    const downloadPath = path.join(tempDir, `gdrive-download-${Date.now()}.db`);
    const destStream = fs.createWriteStream(downloadPath);

    // Download stream from Google Drive API
    const driveResponse = await drive.files.get(
      { fileId: fileId, alt: "media" },
      { responseType: "stream" }
    );

    await new Promise((resolve, reject) => {
      driveResponse.data
        .on("error", reject)
        .pipe(destStream)
        .on("error", reject)
        .on("finish", resolve);
    });

    const dbPath = process.env.SQLITE_DB_PATH || path.join(__dirname, "..", "database", "pos.db");
    let tempDb;
    try {
      tempDb = new Database(downloadPath);
      tempDb.pragma("integrity_check");
    } catch (dbErr) {
      if (fs.existsSync(downloadPath)) {
        fs.unlinkSync(downloadPath);
      }
      return res.status(400).json({ message: "Downloaded file is not a valid SQLite database" });
    }

    // Overwrite database safely using SQLite backup API
    await tempDb.backup(dbPath);
    tempDb.close();

    // Clean up temporary download file
    if (fs.existsSync(downloadPath)) {
      fs.unlinkSync(downloadPath);
    }

    res.json({ message: "Database successfully restored from Google Drive!" });
  } catch (err) {
    res.status(500).json({ message: err.message });
  }
};

// ── OneDrive / Excel Backup Status ──

exports.getExcelBackupStatus = async (req, res) => {
  try {
    const settings = db.prepare("SELECT onedrivePath FROM settings ORDER BY id ASC LIMIT 1").get();
    const onedrivePath = settings && settings.onedrivePath ? settings.onedrivePath.trim() : "";

    if (!onedrivePath) {
      return res.json({ configured: false, lastBackup: null, onedrivePath: "" });
    }

    const backupTxtPath = require("path").join(onedrivePath, "last_backup.txt");
    if (!require("fs").existsSync(backupTxtPath)) {
      return res.json({ configured: true, lastBackup: null, onedrivePath });
    }

    const raw = require("fs").readFileSync(backupTxtPath, "utf8").trim();
    const ts = new Date(raw);
    if (isNaN(ts.getTime())) {
      return res.json({ configured: true, lastBackup: null, onedrivePath });
    }

    res.json({ configured: true, lastBackup: ts.toISOString(), onedrivePath });
  } catch (err) {
    res.status(500).json({ message: err.message });
  }
};
