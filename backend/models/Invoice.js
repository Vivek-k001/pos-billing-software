const mongoose = require("mongoose");

const invoiceSchema = new mongoose.Schema({
  invoiceNumber: String,
  date: Date,

  customer: {
    name: String,
    location: String,
    contact: String,
    trn: String
  },

	  items: [
	    {
	      productId: {
	        type: mongoose.Schema.Types.ObjectId,
	        ref: "Product"
	      },
		      name: String,
		      qty: Number,
		      rate: Number,
		      serialNumber: String,
		      warrantyMonths: Number,
		      warrantyUntil: Date,
	      vat: Number,
	      total: Number
	    }
  ],

  subtotal: Number,
  vatTotal: Number,
  discount: Number,
  discountType: {
    type: String,
    enum: ["flat", "percentage"],
    default: "flat"
  },
  grandTotal: Number,
  paymentMethod: String,
  status: {
    type: String,
    enum: ["Active", "Voided"],
    default: "Active"
  },
  details: {
    brandName: String,
    model: String,
    totalCntr: String,
    contract: String,
    dnNo: String,
    dnDate: String,
    srNo: String,
    srDate: String,
    lpoNo: String,
    lpoDate: String,
    note: String
  }
}, { timestamps: true });

module.exports = mongoose.model("Invoice", invoiceSchema);
