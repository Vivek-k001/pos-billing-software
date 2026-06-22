const mongoose = require("mongoose");

const productSchema = new mongoose.Schema({
  name: {
    type: String,
    required: true,
    trim: true
  },

  sku: {
    type: String,
    trim: true,
    default: ""
  },

  price: {
    type: Number,
    required: true,
    min: 0
  },

  stock: {
    type: Number,
    default: 0,
    min: 0
  },

  category: {
    type: String,
    default: "General"
  },

  vat: {
    type: Number,
    default: 5,
    min: 0,
    max: 100
  },

  serialNumber: {
    type: String,
    trim: true,
    default: ""
  },

  warrantyMonths: {
    type: Number,
    default: 0,
    min: 0
  },

  vatApplicable: {
    type: Boolean,
    default: true
  }

}, { timestamps: true });

module.exports = mongoose.model("Product", productSchema);
