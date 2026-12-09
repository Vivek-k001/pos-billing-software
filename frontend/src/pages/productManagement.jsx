import React, { useEffect, useState, useMemo } from "react";
import Sidebar from "../components/sidebar";
import { createApi, readSession } from "../api/client";
import "./productManagement.css";
import { Plus, Edit2, Trash2, X, Search, Package, AlertTriangle, XCircle, Wallet, ChevronLeft, ChevronRight, History } from "lucide-react";

const parseSqliteDate = (dateValue) => {
  if (!dateValue) return null;
  let parsedString = dateValue;
  if (typeof dateValue === "string" && !dateValue.includes("Z") && !dateValue.includes("T")) {
    // SQLite CURRENT_TIMESTAMP returns "YYYY-MM-DD HH:MM:SS" in UTC.
    parsedString = dateValue.replace(" ", "T") + "Z";
  }
  const d = new Date(parsedString);
  return isNaN(d.getTime()) ? null : d;
};

const toLocalDateKey = (dateObj) => {
  if (!dateObj || isNaN(dateObj.getTime())) return "";
  return `${dateObj.getFullYear()}-${String(dateObj.getMonth() + 1).padStart(2, "0")}-${String(dateObj.getDate()).padStart(2, "0")}`;
};

const ProductManagement = ({ onRefresh }) => {
  const session = readSession();
  const api = useMemo(() => (session ? createApi(session) : null), [session?.token]);
  
  const [products, setProducts] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [showModal, setShowModal] = useState(false);
  const [editingId, setEditingId] = useState(null);
  const [deleteConfirm, setDeleteConfirm] = useState(null);
  const [searchTerm, setSearchTerm] = useState("");
  const [showCategorySuggestions, setShowCategorySuggestions] = useState(false);
  const [currentPage, setCurrentPage] = useState(1);
  const PAGE_SIZE = 20;

  const [showHistoryModal, setShowHistoryModal] = useState(false);
  const [historyItems, setHistoryItems] = useState([]);
  const [historyLoading, setHistoryLoading] = useState(false);
  const [historyError, setHistoryError] = useState("");
  const [historySearch, setHistorySearch] = useState("");
  const [historyDate, setHistoryDate] = useState("");
  const [historyPage, setHistoryPage] = useState(1);

  const [formData, setFormData] = useState({
    name: "",
    sku: "",
    category: "",
    price: "",
    stock: "0",
    maxStock: "0",
    vat: "5"
  });

  const timeAgo = (dateValue) => {
    if (!dateValue) return "Just now";
    const d = parseSqliteDate(dateValue);
    if (!d) return "Unknown";

    const seconds = Math.floor((new Date() - d) / 1000);
    // If it's a tiny bit negative due to clock skew, say Just now
    if (seconds < 5) return "Just now";
    
    let interval = seconds / 31536000;
    if (interval >= 1) return Math.floor(interval) + (Math.floor(interval) === 1 ? " yr ago" : " yrs ago");
    interval = seconds / 2592000;
    if (interval >= 1) return Math.floor(interval) + (Math.floor(interval) === 1 ? " mo ago" : " mos ago");
    interval = seconds / 86400;
    if (interval >= 1) return Math.floor(interval) + (Math.floor(interval) === 1 ? " day ago" : " days ago");
    interval = seconds / 3600;
    if (interval >= 1) return Math.floor(interval) + (Math.floor(interval) === 1 ? " hr ago" : " hrs ago");
    interval = seconds / 60;
    if (interval >= 1) return Math.floor(interval) + (Math.floor(interval) === 1 ? " min ago" : " mins ago");
    return "Just now";
  };

  // Derived Stats with clamped non-negative stock
  const stats = useMemo(() => {
    let total = products.length;
    let lowStock = 0;
    let outOfStock = 0;
    let inventoryValue = 0;

    products.forEach(p => {
      const s = Math.max(0, Number(p.stock) || 0);
      if (s <= 0) outOfStock++;
      else if (s < 10) lowStock++;
      inventoryValue += s * (parseFloat(p.price) || 0);
    });

    return { total, lowStock, outOfStock, inventoryValue };
  }, [products]);

  // Reset page to 1 whenever search term changes
  useEffect(() => {
    setCurrentPage(1);
  }, [searchTerm]);

  // Filtered Products
  const filteredProducts = useMemo(() => {
    if (!searchTerm) return products;
    const lowerSearch = searchTerm.toLowerCase();
    return products.filter(p => 
      p.name.toLowerCase().includes(lowerSearch) || 
      (p.sku && p.sku.toLowerCase().includes(lowerSearch))
    );
  }, [products, searchTerm]);

  // Unique Categories for suggestions
  const uniqueCategories = useMemo(() => {
    const categories = new Set();
    products.forEach(p => {
      if (p.category) {
        categories.add(p.category);
      }
    });
    return Array.from(categories).sort();
  }, [products]);

  const categorySuggestions = useMemo(() => {
    const query = formData.category.trim().toLowerCase();
    if (!query) return uniqueCategories;
    return uniqueCategories.filter((c) => c.toLowerCase().includes(query));
  }, [uniqueCategories, formData.category]);

  const selectCategory = (categoryName) => {
    setFormData((prev) => ({ ...prev, category: categoryName }));
    setShowCategorySuggestions(false);
  };

  // Load products
  const loadProducts = async () => {
    if (!api) return;
    setLoading(true);
    setError("");
    try {
      const data = await api.getProducts();
      setProducts(data);
    } catch (err) {
      setError(err.message || "Failed to load products");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadProducts();
  }, []);

  useEffect(() => {
    setHistoryPage(1);
  }, [historySearch, historyDate]);

  const openHistoryModal = async () => {
    setShowHistoryModal(true);
    setHistoryError("");
    setHistoryPage(1);
    if (!api) return;
    setHistoryLoading(true);
    try {
      const data = await api.getProductHistory();
      setHistoryItems(Array.isArray(data) ? data : []);
    } catch (err) {
      setHistoryError(err.message || "Failed to load product history");
    } finally {
      setHistoryLoading(false);
    }
  };

  const filteredHistory = useMemo(() => {
    const q = historySearch.trim().toLowerCase();
    return historyItems.filter((item) => {
      const matchesSearch =
        !q ||
        (item.productName && item.productName.toLowerCase().includes(q)) ||
        (item.sku && item.sku.toLowerCase().includes(q));
      const d = parseSqliteDate(item.createdAt);
      const matchesDate = !historyDate || (d && toLocalDateKey(d) === historyDate);
      return matchesSearch && matchesDate;
    });
  }, [historyItems, historySearch, historyDate]);

  const historySummary = useMemo(() => {
    let newProducts = 0;
    let totalQtyAdded = 0;
    filteredHistory.forEach((item) => {
      if (item.action === "New Product") newProducts += 1;
      if ((item.action === "New Product" || item.action === "Stock Added") && Number(item.qtyAdded) > 0) {
        totalQtyAdded += Number(item.qtyAdded);
      }
    });
    return { totalEntries: filteredHistory.length, newProducts, totalQtyAdded };
  }, [filteredHistory]);

  const historyTotalPages = Math.ceil(filteredHistory.length / PAGE_SIZE) || 1;
  const safeHistoryPage = Math.min(Math.max(1, historyPage), historyTotalPages);
  const historyStartIdx = (safeHistoryPage - 1) * PAGE_SIZE;
  const paginatedHistory = filteredHistory.slice(historyStartIdx, historyStartIdx + PAGE_SIZE);
  const historyStartCount = filteredHistory.length === 0 ? 0 : historyStartIdx + 1;
  const historyEndCount = Math.min(safeHistoryPage * PAGE_SIZE, filteredHistory.length);

  const formatHistoryDate = (dateValue) => {
    const d = parseSqliteDate(dateValue);
    if (!d) return { dateStr: "Unknown", timeStr: "—" };
    return {
      dateStr: d.toLocaleDateString("en-GB", { day: "2-digit", month: "short", year: "numeric" }),
      timeStr: d.toLocaleTimeString("en-US", { hour: "2-digit", minute: "2-digit", hour12: true }),
    };
  };

  // Handle form input
  const handleInputChange = (e) => {
    const { name, value } = e.target;
    setFormData(prev => ({ ...prev, [name]: value }));
  };

  // Handle save (create or update)
  const handleSave = async (e) => {
    e.preventDefault();
    if (!api) return;

    const { name, sku, category, price, stock, maxStock, vat } = formData;
    if (!name || !sku || !category || !price) {
      setError("All required fields must be filled");
      return;
    }

    const parsedStock = parseInt(stock) || 0;
    const parsedMax = parseInt(maxStock) || 0;
    
    // Only check if maxStock was explicitly set to a value > 0
    if (parsedMax > 0 && parsedStock > parsedMax) {
      setError("Current stock cannot exceed max stock capacity.");
      return;
    }

    setLoading(true);
    setError("");
    try {
      const payload = {
        name,
        sku,
        category,
        price: parseFloat(price),
        stock: parsedStock,
        maxStock: parsedMax || parsedStock,
        vat: parseFloat(vat)
      };

      if (editingId) {
        // Update
        await api.updateProduct(editingId, payload);
      } else {
        // Create
        await api.createProduct(payload);
      }
      resetForm();
      setShowModal(false);
      await loadProducts();
      await onRefresh?.();
    } catch (err) {
      setError(err.message || "Failed to save product");
    } finally {
      setLoading(false);
    }
  };

  // Handle edit
  const handleEdit = (product) => {
    setFormData({
      name: product.name,
      sku: product.sku,
      category: product.category,
      price: product.price,
      stock: product.stock || 0,
      maxStock: product.maxStock || product.stock || 0,
      vat: product.vat || "5"
    });
    setEditingId(product.id);
    setShowModal(true);
  };

  // Handle delete
  const handleDelete = async (id) => {
    if (!api) return;
    setLoading(true);
    setError("");
    try {
      await api.deleteProduct(id);
      setDeleteConfirm(null);
      await loadProducts();
      await onRefresh?.();
    } catch (err) {
      setError(err.message || "Failed to delete product");
    } finally {
      setLoading(false);
    }
  };

  // Reset form
  const resetForm = () => {
    setFormData({ name: "", sku: "", category: "", price: "", stock: "0", maxStock: "0", vat: "5" });
    setEditingId(null);
    setError("");
  };

  // Open add modal
  const handleAddNew = () => {
    resetForm();
    setShowModal(true);
  };
  
  // Render stock bar indicator
  const renderStockBar = (stock, maxStock) => {
    const rawStock = stock != null ? Number(stock) : 0;
    const s = Math.max(0, rawStock);
    const m = maxStock && Number(maxStock) > 0 ? Number(maxStock) : (s > 10 ? s : 10); // default to 10 if not set or just for visual
    
    let colorClass = "stock-bar-green";
    let statusId = "In Stock";
    let percentage = Math.min((s / m) * 100, 100);
    
    if (s <= 0) {
      colorClass = "stock-bar-red";
      percentage = 5; // tiny blip
      statusId = "Out of Stock";
    } else {
      // If maxStock is set, use 75% threshold (as requested, e.g., 7/10 is yellow). Otherwise, use absolute < 10 fallback.
      const isLowStock = maxStock && Number(maxStock) > 0 ? (s <= Number(maxStock) * 0.75) : (s < 10);
      if (isLowStock) {
        colorClass = "stock-bar-yellow";
        statusId = "Low Stock";
      }
    }

    // Display string: e.g. "9/10" if maxStock is set, else just "9"
    const displayText = maxStock && Number(maxStock) > 0 ? `${s}/${maxStock}` : `${s}`;

    return (
      <div className="stock-indicator-wrapper">
        <div className="stock-count-text">
          <span className="current-stock">{displayText}</span>
          <span className="stock-status-label" style={{ color: s <= 0 ? "#c00026" : undefined }}>{statusId}</span>
        </div>
        <div className="stock-bar-bg">
          <div className={`stock-bar-fill ${colorClass}`} style={{ width: `${percentage}%` }}></div>
        </div>
      </div>
    );
  };

  const totalPages = Math.ceil(filteredProducts.length / PAGE_SIZE) || 1;
  const safePage = Math.min(Math.max(1, currentPage), totalPages);
  const startIdx = (safePage - 1) * PAGE_SIZE;
  const paginatedProducts = filteredProducts.slice(startIdx, startIdx + PAGE_SIZE);
  const startCount = filteredProducts.length === 0 ? 0 : startIdx + 1;
  const endCount = Math.min(safePage * PAGE_SIZE, filteredProducts.length);

  return (
    <div className="page-layout">
      <Sidebar />
      <div className="page-main">
        <div className="page-header slim-header">
          <div>
            <h2 className="page-title">Product Management</h2>
            <p className="page-subtitle">Track and manage your inventory</p>
          </div>
          <div style={{ display: "flex", gap: "16px", alignItems: "center" }}>
            <div className="search-box" style={{ width: "260px" }}>
              <Search className="search-icon" size={18} />
              <input 
                type="text" 
                placeholder="Search products or SKU..." 
                value={searchTerm}
                onChange={(e) => setSearchTerm(e.target.value)}
              />
            </div>
            <button className="add-btn premium-btn" onClick={handleAddNew}>
              <Plus size={18} /> Add Product
            </button>
          </div>
        </div>

        {error && (
          <div className="error-banner animate-fade-in">
            <span>{error}</span>
            <button onClick={() => setError("")}><X size={16} /></button>
          </div>
        )}

        {/* 4 KPI Boxes */}
        <div className="kpi-grid">
          <div className="kpi-card">
            <div className="kpi-icon-wrapper" style={{ background: "#fef0f4", color: "#c00026" }}>
              <Package size={22} />
            </div>
            <div className="kpi-info">
              <span className="kpi-label">Total Products</span>
              <span className="kpi-value">{stats.total}</span>
              <span className="kpi-sub">All active products</span>
            </div>
          </div>
          <div className="kpi-card">
            <div className="kpi-icon-wrapper" style={{ background: "#fff9e6", color: "#e6a23c" }}>
              <AlertTriangle size={22} />
            </div>
            <div className="kpi-info">
              <span className="kpi-label">Low Stock</span>
              <span className="kpi-value">{stats.lowStock}</span>
              <span className="kpi-sub">Need restocking</span>
            </div>
          </div>
          <div className="kpi-card">
            <div className="kpi-icon-wrapper" style={{ background: "#fdeced", color: "#e02424" }}>
              <XCircle size={22} />
            </div>
            <div className="kpi-info">
              <span className="kpi-label">Out of Stock</span>
              <span className="kpi-value">{stats.outOfStock}</span>
              <span className="kpi-sub">Currently unavailable</span>
            </div>
          </div>
          <div className="kpi-card">
            <div className="kpi-icon-wrapper" style={{ background: "#ebf5f0", color: "#2a7d4f" }}>
              <Wallet size={22} />
            </div>
            <div className="kpi-info">
              <span className="kpi-label">Inventory Value</span>
              <span className="kpi-value">AED {stats.inventoryValue.toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 })}</span>
              <span className="kpi-sub">Total stock value</span>
            </div>
          </div>
        </div>

        {loading && <div className="loading-bar">Loading...</div>}

        <div className="card glass-card">
          <div className="table-header-toolbar">
            <div className="table-header-title">
              <span>All Products ({filteredProducts.length})</span>
            </div>
            <div className="table-pagination-top">
              <span className="pagination-text">
                Page {safePage} of {totalPages} ({startCount}–{endCount})
              </span>
              <div className="pagination-btn-group">
                <button 
                  type="button"
                  className="pagination-btn" 
                  onClick={() => setCurrentPage((p) => Math.max(1, p - 1))}
                  disabled={safePage <= 1}
                  title="Previous page"
                  aria-label="Previous page"
                >
                  <ChevronLeft size={16} />
                </button>
                <button 
                  type="button"
                  className="pagination-btn" 
                  onClick={() => setCurrentPage((p) => Math.min(totalPages, p + 1))}
                  disabled={safePage >= totalPages}
                  title="Next page"
                  aria-label="Next page"
                >
                  <ChevronRight size={16} />
                </button>
                <span className="toolbar-divider" aria-hidden="true" />
                <button
                  type="button"
                  className="pagination-btn history-trigger-btn"
                  onClick={openHistoryModal}
                  title="Product & Stock Addition History"
                  aria-label="Product & Stock Addition History"
                >
                  <History size={16} />
                </button>
              </div>
            </div>
          </div>

          <div className="table-scroll">
            <table className="products-table premium-table">
              <thead>
                <tr>
                  <th>Product Name</th>
                  <th>SKU</th>
                  <th>Category</th>
                  <th>Price (AED)</th>
                  <th style={{ width: "160px" }}>Status</th>
                  <th>Updated</th>
                  <th>VAT (%)</th>
                  <th className="text-right">Actions</th>
                </tr>
              </thead>
              <tbody>
                {paginatedProducts.length === 0 ? (
                  <tr>
                    <td colSpan="8" style={{ textAlign: "center", padding: "40px", color: "#999" }}>
                      {searchTerm ? "No products found matching your search." : "No products yet. Click 'Add Product' to create one."}
                    </td>
                  </tr>
                ) : (
                  paginatedProducts.map(product => (
                    <tr key={product.id} className="table-row-hover">
                      <td style={{ fontWeight: 600, color: "#111" }}>{product.name}</td>
                      <td><span className="sku-badge">{product.sku}</span></td>
                      <td>{product.category}</td>
                      <td style={{ fontWeight: 500 }}>{parseFloat(product.price).toFixed(2)}</td>
                      <td>
                        {renderStockBar(product.stock, product.maxStock)}
                      </td>
                      <td style={{ color: "#777", fontSize: "13px" }}>{timeAgo(product.updatedAt)}</td>
                      <td>{product.vat || 5}%</td>
                      <td className="text-right">
                        <div className="action-buttons-overlay">
                          <button 
                            className="action-btn edit-btn"
                            onClick={() => handleEdit(product)}
                            title="Edit product">
                            <Edit2 size={16} />
                          </button>
                          <button 
                            className="action-btn delete-btn"
                            onClick={() => setDeleteConfirm(product.id)}
                            title="Delete product">
                            <Trash2 size={16} />
                          </button>
                        </div>
                      </td>
                    </tr>
                  ))
                )}
              </tbody>
            </table>
          </div>

          {totalPages > 1 && (
            <div className="table-pagination-footer">
              <span className="pagination-text">
                Showing {startCount} to {endCount} of {filteredProducts.length} items
              </span>
              <div className="pagination-btn-group">
                <button 
                  type="button"
                  className="pagination-btn" 
                  onClick={() => setCurrentPage((p) => Math.max(1, p - 1))}
                  disabled={safePage <= 1}
                  title="Previous page"
                  aria-label="Previous page"
                >
                  <ChevronLeft size={16} />
                </button>
                <button 
                  type="button"
                  className="pagination-btn" 
                  onClick={() => setCurrentPage((p) => Math.min(totalPages, p + 1))}
                  disabled={safePage >= totalPages}
                  title="Next page"
                  aria-label="Next page"
                >
                  <ChevronRight size={16} />
                </button>
              </div>
            </div>
          )}
        </div>
      </div>

      {/* Add/Edit Modal */}
      {showModal && (
        <div className="modal-overlay" onClick={() => !loading && setShowModal(false)}>
          <div className="modal" onClick={e => e.stopPropagation()}>
            <div className="modal-header">
              <h3>{editingId ? "Edit Product" : "Add New Product"}</h3>
              <button className="modal-close" onClick={() => !loading && setShowModal(false)}>
                <X size={20} />
              </button>
            </div>

            {error && (
              <div className="error-banner animate-fade-in" style={{ margin: "20px 20px 0 20px" }}>
                <span>{error}</span>
                <button type="button" onClick={() => setError("")}><X size={16} /></button>
              </div>
            )}

            <form onSubmit={handleSave} className="modal-form">
              <div className="form-group">
                <label htmlFor="name">Product Name *</label>
                <input
                  id="name"
                  type="text"
                  name="name"
                  placeholder="e.g., Laptop, Keyboard"
                  value={formData.name}
                  onChange={handleInputChange}
                  required
                />
              </div>

              <div className="form-group">
                <label htmlFor="sku">SKU *</label>
                <input
                  id="sku"
                  type="text"
                  name="sku"
                  placeholder="e.g., LAP-001"
                  value={formData.sku}
                  onChange={handleInputChange}
                  required
                />
              </div>

              <div className="form-group" style={{ position: "relative" }}>
                <label htmlFor="category">Category *</label>
                <input
                  id="category"
                  type="text"
                  name="category"
                  placeholder="e.g., Electronics"
                  value={formData.category}
                  onChange={handleInputChange}
                  onFocus={() => setShowCategorySuggestions(true)}
                  onBlur={() => setTimeout(() => setShowCategorySuggestions(false), 200)}
                  autoComplete="off"
                  required
                />
                {showCategorySuggestions && categorySuggestions.length > 0 && (
                  <ul className="suggestions-dropdown" style={{ position: "absolute", zIndex: 10, width: "100%", background: "#fff", border: "1px solid #ccc", top: "100%", left: 0, marginTop: "4px", borderRadius: "6px", boxShadow: "0 4px 12px rgba(0,0,0,0.1)", listStyle: "none", padding: 0, maxHeight: "200px", overflowY: "auto" }}>
                    {categorySuggestions.map((cat, idx) => (
                      <li key={idx} onMouseDown={() => selectCategory(cat)} style={{ padding: "10px 12px", cursor: "pointer", borderBottom: idx < categorySuggestions.length - 1 ? "1px solid #eee" : "none", color: "#333", fontSize: "14px" }} className="suggestion-item">
                        {cat}
                      </li>
                    ))}
                  </ul>
                )}
              </div>

              <div className="form-row">
                <div className="form-group">
                  <label htmlFor="price">Price (AED) *</label>
                  <input
                    id="price"
                    type="number"
                    name="price"
                    placeholder="0.00"
                    step="0.01"
                    min="0"
                    value={formData.price}
                    onChange={handleInputChange}
                    required
                  />
                </div>

                <div className="form-group">
                  <label htmlFor="vat">VAT (%)</label>
                  <input
                    id="vat"
                    type="number"
                    name="vat"
                    placeholder="5"
                    step="0.1"
                    min="0"
                    max="100"
                    value={formData.vat}
                    onChange={handleInputChange}
                  />
                </div>
              </div>

              <div className="form-row">
                <div className="form-group">
                  <label htmlFor="stock">Current Stock</label>
                  <input
                    id="stock"
                    type="number"
                    name="stock"
                    placeholder="0"
                    step="1"
                    min="0"
                    value={formData.stock}
                    onChange={handleInputChange}
                  />
                </div>

                <div className="form-group">
                  <label htmlFor="maxStock">Max Stock Capacity</label>
                  <input
                    id="maxStock"
                    type="number"
                    name="maxStock"
                    placeholder="0"
                    step="1"
                    min="0"
                    value={formData.maxStock}
                    onChange={handleInputChange}
                  />
                </div>
              </div>

              <div className="modal-actions">
                <button
                  type="button"
                  className="btn-secondary"
                  onClick={() => setShowModal(false)}
                  disabled={loading}>
                  Cancel
                </button>
                <button
                  type="submit"
                  className="btn-primary"
                  disabled={loading}>
                  {loading ? "Saving..." : editingId ? "Update Product" : "Add Product"}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* Product & Stock Addition History Modal */}
      {showHistoryModal && (
        <div className="modal-overlay" onClick={() => setShowHistoryModal(false)}>
          <div className="modal history-modal" onClick={(e) => e.stopPropagation()}>
            <div className="modal-header history-modal-header">
              <div className="history-title-group">
                <div className="history-title-icon">
                  <History size={20} />
                </div>
                <div>
                  <h3>Product &amp; Stock Addition History</h3>
                  <p className="history-subtitle">Track exact date, time, and quantity added to inventory</p>
                </div>
              </div>
              <button type="button" className="modal-close" onClick={() => setShowHistoryModal(false)} aria-label="Close history">
                <X size={20} />
              </button>
            </div>

            <div className="history-modal-body">
              {/* Summary Strip */}
              <div className="history-summary-grid">
                <div className="history-summary-card">
                  <span className="history-summary-label">Total Entries</span>
                  <span className="history-summary-value">{historySummary.totalEntries}</span>
                </div>
                <div className="history-summary-card">
                  <span className="history-summary-label">New Products</span>
                  <span className="history-summary-value crimson">{historySummary.newProducts}</span>
                </div>
                <div className="history-summary-card">
                  <span className="history-summary-label">Total Qty Added</span>
                  <span className="history-summary-value emerald">+{historySummary.totalQtyAdded}</span>
                </div>
              </div>

              {/* Search & Date Filter Bar */}
              <div className="history-filters-row">
                <div className="search-box history-search-box">
                  <Search className="search-icon" size={16} />
                  <input
                    type="text"
                    placeholder="Filter by product name or SKU..."
                    value={historySearch}
                    onChange={(e) => setHistorySearch(e.target.value)}
                  />
                </div>
                <div className="history-date-controls">
                  <input
                    type="date"
                    value={historyDate}
                    onChange={(e) => setHistoryDate(e.target.value)}
                    className="history-date-input"
                    aria-label="Filter by date"
                  />
                  <button
                    type="button"
                    className={`history-chip-btn ${historyDate === toLocalDateKey(new Date()) ? "active" : ""}`}
                    onClick={() => {
                      const today = toLocalDateKey(new Date());
                      setHistoryDate((prev) => (prev === today ? "" : today));
                    }}
                  >
                    Today
                  </button>
                  {(historySearch || historyDate) && (
                    <button
                      type="button"
                      className="history-chip-btn clear"
                      onClick={() => { setHistorySearch(""); setHistoryDate(""); }}
                    >
                      Clear
                    </button>
                  )}
                </div>
              </div>

              {historyError && (
                <div className="error-banner" style={{ marginBottom: "14px" }}>
                  <span>{historyError}</span>
                  <button type="button" onClick={() => setHistoryError("")}><X size={16} /></button>
                </div>
              )}

              {/* History Table */}
              <div className="history-table-wrap">
                {historyLoading ? (
                  <div className="history-empty-state">Loading product history...</div>
                ) : filteredHistory.length === 0 ? (
                  <div className="history-empty-state">
                    <History size={28} style={{ color: "#ccc", marginBottom: "8px" }} />
                    <div>
                      {historyItems.length === 0
                        ? "No product or stock additions logged yet."
                        : "No history entries match your selected filters."}
                    </div>
                  </div>
                ) : (
                  <table className="products-table history-table">
                    <thead>
                      <tr>
                        <th>Date &amp; Time</th>
                        <th>Product</th>
                        <th>Activity</th>
                        <th className="text-right">Qty Added</th>
                        <th className="text-right">Stock Change</th>
                      </tr>
                    </thead>
                    <tbody>
                      {paginatedHistory.map((item) => {
                        const { dateStr, timeStr } = formatHistoryDate(item.createdAt);
                        const qty = Number(item.qtyAdded) || 0;
                        const isNew = item.action === "New Product";
                        const isMaxStock = item.action === "Max Stock Updated";
                        const isReduced = qty < 0;

                        return (
                          <tr key={item.id}>
                            <td>
                              <div className="history-date-cell">
                                <span className="history-date-main">{dateStr}</span>
                                <span className="history-time-sub">{timeStr}</span>
                              </div>
                            </td>
                            <td>
                              <div className="history-product-cell">
                                <span className="history-product-name">{item.productName}</span>
                                {item.sku && <span className="sku-badge">{item.sku}</span>}
                              </div>
                            </td>
                            <td>
                              <span className={`history-action-badge ${isNew ? "new-product" : isMaxStock ? "max-stock" : isReduced ? "reduced" : "restock"}`}>
                                {item.action}
                              </span>
                            </td>
                            <td className="text-right">
                              <span className={`history-qty-pill ${qty > 0 ? "positive" : qty < 0 ? "negative" : "neutral"}`}>
                                {qty > 0 ? `+${qty}` : qty}
                              </span>
                            </td>
                            <td className="text-right">
                              <span className="history-stock-flow">
                                {item.previousStock} → <strong>{item.newStock}</strong>
                              </span>
                            </td>
                          </tr>
                        );
                      })}
                    </tbody>
                  </table>
                )}
              </div>
            </div>

            <div className="modal-actions history-modal-footer">
              <span className="history-footer-count">
                Showing {historyStartCount}–{historyEndCount} of {filteredHistory.length} record{filteredHistory.length === 1 ? "" : "s"}
              </span>
              <div className="history-footer-actions">
                <div className="table-pagination-top">
                  <span className="pagination-text">
                    Page {safeHistoryPage} of {historyTotalPages}
                  </span>
                  <div className="pagination-btn-group">
                    <button
                      type="button"
                      className="pagination-btn"
                      onClick={() => setHistoryPage((p) => Math.max(1, p - 1))}
                      disabled={safeHistoryPage <= 1}
                      title="Previous page"
                      aria-label="Previous history page"
                    >
                      <ChevronLeft size={16} />
                    </button>
                    <button
                      type="button"
                      className="pagination-btn"
                      onClick={() => setHistoryPage((p) => Math.min(historyTotalPages, p + 1))}
                      disabled={safeHistoryPage >= historyTotalPages}
                      title="Next page"
                      aria-label="Next history page"
                    >
                      <ChevronRight size={16} />
                    </button>
                  </div>
                </div>
                <button
                  type="button"
                  className="btn-secondary history-close-btn"
                  onClick={() => setShowHistoryModal(false)}
                >
                  Close
                </button>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Delete Confirmation */}
      {deleteConfirm && (
        <div className="modal-overlay" onClick={() => setDeleteConfirm(null)}>
          <div className="modal confirm-modal" onClick={e => e.stopPropagation()}>
            <div className="modal-header">
              <h3>Delete Product</h3>
            </div>
            <p className="confirm-text">Are you sure you want to delete this product? This action cannot be undone.</p>
            <div className="modal-actions">
              <button
                className="btn-secondary"
                onClick={() => setDeleteConfirm(null)}
                disabled={loading}>
                Cancel
              </button>
              <button
                className="btn-danger"
                onClick={() => handleDelete(deleteConfirm)}
                disabled={loading}>
                {loading ? "Deleting..." : "Delete"}
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};

export default ProductManagement;
