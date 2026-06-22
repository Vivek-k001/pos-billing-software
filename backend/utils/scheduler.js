const { db } = require("../config/db");
const { google } = require("googleapis");
const fs = require("fs");
const path = require("path");
const os = require("os");

let schedulerInterval = null;

const getOAuth2Client = (settings) => {
  if (!settings || !settings.googleClientId || !settings.googleClientSecret || !settings.googleRefreshToken) {
    return null;
  }
  const oauth2Client = new google.auth.OAuth2(
    settings.googleClientId,
    settings.googleClientSecret,
    "http://localhost:5000/api/backup/gdrive/callback"
  );
  oauth2Client.setCredentials({ refresh_token: settings.googleRefreshToken });
  return oauth2Client;
};

const runAutoBackup = async () => {
  try {
    const settings = db.prepare("SELECT * FROM settings ORDER BY id ASC LIMIT 1").get();
    if (!settings || !settings.autoBackupEnabled || !settings.googleRefreshToken) {
      return; // Scheduler disabled or not configured
    }

    const oauth2Client = getOAuth2Client(settings);
    if (!oauth2Client) return;

    const drive = google.drive({ version: "v3", auth: oauth2Client });

    // 1. Search for backups folder and check latest file
    let folderId = "";
    const folderSearch = await drive.files.list({
      q: "mimeType='application/vnd.google-apps.folder' and name='POS_Billing_Backups' and trashed=false",
      fields: "files(id)"
    });

    if (folderSearch.data.files.length > 0) {
      folderId = folderSearch.data.files[0].id;
    }

    if (folderId) {
      // List the latest backup file
      const filesResponse = await drive.files.list({
        q: `'${folderId}' in parents and trashed=false`,
        fields: "files(id, name, createdTime)",
        orderBy: "createdTime desc",
        pageSize: 1
      });

      const files = filesResponse.data.files || [];
      if (files.length > 0) {
        const latestFile = files[0];
        const createdDate = new Date(latestFile.createdTime);
        const now = new Date();
        const diffMs = now - createdDate;
        const diffDays = diffMs / (1000 * 60 * 60 * 24);

        // Check if backup is due
        let isDue = false;
        if (settings.autoBackupFrequency === "daily" && diffDays < 1) {
          isDue = false;
        } else if (settings.autoBackupFrequency === "weekly" && diffDays < 7) {
          isDue = false;
        } else if (settings.autoBackupFrequency === "monthly" && diffDays < 30) {
          isDue = false;
        } else {
          isDue = true;
        }

        if (!isDue) {
          console.log(`Auto-backup scheduler: Backup is not due yet (last backup created ${diffDays.toFixed(2)} days ago).`);
          return;
        }
      }
    }

    // 2. If due (or no previous backup exists), proceed with upload
    console.log("Auto-backup scheduler: Triggering automatic cloud backup...");
    const tempDir = os.tmpdir();
    const tempFile = path.join(tempDir, `auto-backup-${Date.now()}.db`);
    await db.backup(tempFile);

    const dateStr = new Date().toISOString().replace(/T/, "_").replace(/\..+/, "").replace(/:/g, "-");
    const fileName = `POS_Backup_${dateStr}_AUTO.db`;

    // Ensure backups folder exists
    if (!folderId) {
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

    const fileMetadata = {
      name: fileName,
      parents: [folderId]
    };
    const media = {
      mimeType: "application/octet-stream",
      body: fs.createReadStream(tempFile)
    };

    await drive.files.create({
      resource: fileMetadata,
      media: media,
      fields: "id"
    });

    if (fs.existsSync(tempFile)) {
      fs.unlinkSync(tempFile);
    }
    console.log("Auto-backup scheduler: Database successfully backed up to Google Drive.");
  } catch (err) {
    console.error("Auto-backup scheduler warning: Could not run cloud backup (offline or connection refused):", err.message);
  }
};

const startScheduler = () => {
  if (schedulerInterval) return;

  // Run on startup (with 10 seconds delay so that server can boot comfortably)
  setTimeout(runAutoBackup, 10000);

  // Check hourly
  schedulerInterval = setInterval(runAutoBackup, 1000 * 60 * 60);
  console.log("Auto-backup background scheduler initialized.");
};

const stopScheduler = () => {
  if (schedulerInterval) {
    clearInterval(schedulerInterval);
    schedulerInterval = null;
    console.log("Auto-backup background scheduler stopped.");
  }
};

module.exports = {
  startScheduler,
  stopScheduler,
  runAutoBackup
};
