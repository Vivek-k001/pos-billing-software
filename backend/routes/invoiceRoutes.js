const router = require("express").Router();
const { createInvoice, getInvoices, voidInvoice, getPdfHistory, getPdfPath } = require("../controllers/invoiceController");
const { auth, requireRole } = require("../middleware/authMiddleware");

router.post("/", auth, requireRole("admin"), createInvoice);
router.get("/", auth, requireRole("admin"), getInvoices);
router.get("/pdfs", auth, requireRole("admin"), getPdfHistory);
router.get("/pdf-path/:invoiceNumber", auth, requireRole("admin"), getPdfPath);
router.put("/:id/void", auth, requireRole("admin"), voidInvoice);

module.exports = router;
