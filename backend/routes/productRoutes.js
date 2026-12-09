const router = require("express").Router();

const {
  createProduct,
  getProducts,
  getSingleProduct,
  updateProduct,
  deleteProduct,
  getProductHistory
} = require("../controllers/productController");

const { auth, requireRole } = require("../middleware/authMiddleware");

// CREATE PRODUCT
router.post("/", auth, requireRole("admin"), createProduct);

// GET PRODUCT & STOCK ADDITION HISTORY (must be before /:id)
router.get("/history", auth, requireRole("admin"), getProductHistory);

// GET ALL PRODUCTS
router.get("/", auth, requireRole("admin"), getProducts);

// GET SINGLE PRODUCT
router.get("/:id", auth, requireRole("admin"), getSingleProduct);

// UPDATE PRODUCT
router.put("/:id", auth, requireRole("admin"), updateProduct);

// DELETE PRODUCT
router.delete("/:id", auth, requireRole("admin"), deleteProduct);

module.exports = router;
