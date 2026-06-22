import React, { useEffect, useState, useMemo } from "react";
import Sidebar from "../components/sidebar";
import { createApi, readSession } from "../api/client";
import "./productManagement.css";
import { Plus, Edit2, Trash2, X } from "lucide-react";

const ProductManagement = () => {
  const session = readSession();
  const api = useMemo(() => (session ? createApi(session) : null), [session?.token]);
  
  const [products, setProducts] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [showModal, setShowModal] = useState(false);
  const [editingId, setEditingId] = useState(null);
  const [deleteConfirm, setDeleteConfirm] = useState(null);

  const [formData, setFormData] = useState({
    name: "",
    sku: "",
    category: "",
    price: "",
    stock: "0",
    vat: "5"
  });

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

  // Handle form input
  const handleInputChange = (e) => {
    const { name, value } = e.target;
    setFormData(prev => ({ ...prev, [name]: value }));
  };

  // Handle save (create or update)
  const handleSave = async (e) => {
    e.preventDefault();
    if (!api) return;

    const { name, sku, category, price, stock, vat } = formData;
    if (!name || !sku || !category || !price) {
      setError("All required fields must be filled");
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
        stock: parseInt(stock) || 0,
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
      vat: product.vat || "5"
    });
    setEditingId(product._id || product.id);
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
    } catch (err) {
      setError(err.message || "Failed to delete product");
    } finally {
      setLoading(false);
    }
  };

  // Reset form
  const resetForm = () => {
    setFormData({ name: "", sku: "", category: "", price: "", stock: "0", vat: "5" });
    setEditingId(null);
    setError("");
  };

  // Open add modal
  const handleAddNew = () => {
    resetForm();
    setShowModal(true);
  };

  return (
    <div className="page-layout">
      <Sidebar />
      <div className="page-main">
        <div className="page-header">
          <div>
            <h2 className="page-title">Product Management</h2>
            <p className="page-subtitle">Add, edit, or remove products from your inventory</p>
          </div>
          <button className="add-btn" onClick={handleAddNew}>
            <Plus size={18} /> Add Product
          </button>
        </div>

        {error && (
          <div className="error-banner">
            <span>{error}</span>
            <button onClick={() => setError("")}><X size={16} /></button>
          </div>
        )}

        {loading && <div className="loading-bar">Loading...</div>}

        <div className="card">
          <div className="table-scroll">
            <table className="products-table">
              <thead>
                <tr>
                  <th>Product Name</th>
                  <th>SKU</th>
                  <th>Category</th>
                  <th>Price (AED)</th>
                  <th>Stock</th>
                  <th>VAT (%)</th>
                  <th>Actions</th>
                </tr>
              </thead>
              <tbody>
                {products.length === 0 ? (
                  <tr>
                    <td colSpan="7" style={{ textAlign: "center", padding: "30px", color: "#999" }}>
                      No products yet. Click "Add Product" to create one.
                    </td>
                  </tr>
                ) : (
                  products.map(product => (
                    <tr key={product._id || product.id}>
                      <td style={{ fontWeight: 600 }}>{product.name}</td>
                      <td>{product.sku}</td>
                      <td>{product.category}</td>
                      <td>{parseFloat(product.price).toFixed(2)}</td>
                      <td style={{ fontWeight: 600, color: product.stock < 10 ? "#c00026" : "#2a7d4f" }}>
                        {product.stock || 0}
                      </td>
                      <td>{product.vat || 5}%</td>
                      <td>
                        <div className="action-buttons">
                          <button 
                            className="action-btn edit-btn"
                            onClick={() => handleEdit(product)}
                            title="Edit product">
                            <Edit2 size={16} />
                          </button>
                          <button 
                            className="action-btn delete-btn"
                            onClick={() => setDeleteConfirm(product._id || product.id)}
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

              <div className="form-group">
                <label htmlFor="category">Category *</label>
                <input
                  id="category"
                  type="text"
                  name="category"
                  placeholder="e.g., Electronics"
                  value={formData.category}
                  onChange={handleInputChange}
                  required
                />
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
                  <label htmlFor="stock">Stock Quantity</label>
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
              </div>

              <div className="form-row">
                <div className="form-group" style={{ gridColumn: "1" }}>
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
