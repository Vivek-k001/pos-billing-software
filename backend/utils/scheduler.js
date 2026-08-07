const { db } = require("../config/db");
const fs = require("fs");
const path = require("path");
const os = require("os");

let schedulerInterval = null;

const runAutoBackup = async () => {
  // Logic for OneDrive auto-backup could be added here in the future
  // Currently OneDrive backup relies on local file sync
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
