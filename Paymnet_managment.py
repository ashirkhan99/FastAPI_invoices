from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
from typing import List, Dict
from datetime import datetime
import uuid

app = FastAPI(title="Simple Invoice API (Aashir5)")

class ItemModel(BaseModel):
    description: str
    qty: int = Field(default=1, ge=1)
    price: float = Field(default=0.0, ge=0.0)

class CreateInvoiceModel(BaseModel):
    customer: str
    items: List[ItemModel]

class CreateReceiptModel(BaseModel):
    invoice_id: str
    amount_paid: float = Field(..., gt=0)

# in-memory storage
invoices: Dict[str, dict] = {}
receipts: Dict[str, dict] = {}

@app.post("/create_invoice")
def create_invoice(payload: CreateInvoiceModel):
    invoice_id = str(uuid.uuid4())
    total = sum(item.qty * item.price for item in payload.items)
    invoice = {
        "invoice_id": invoice_id,
        "customer": payload.customer,
        "items": [item.dict() for item in payload.items],
        "total": total,
        "balance": total,
        "date": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
    }
    invoices[invoice_id] = invoice
    return {"status": "ok", "invoice": invoice}

@app.post("/create_receipt")
def create_receipt(payload: CreateReceiptModel):
    inv = invoices.get(payload.invoice_id)
    if not inv:
        raise HTTPException(status_code=404, detail="Invoice not found")

    # ✅ Validate overpayment
    if payload.amount_paid > inv["balance"]:
        raise HTTPException(
            status_code=400,
            detail=f"Payment exceeds outstanding balance. Current balance: {inv['balance']}"
        )

    inv["balance"] = round(inv["balance"] - payload.amount_paid, 2)
    receipt_id = str(uuid.uuid4())
    receipt = {
        "receipt_id": receipt_id,
        "invoice_id": payload.invoice_id,
        "amount_paid": payload.amount_paid,
        "date": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
    }
    receipts[receipt_id] = receipt
    return {"status": "ok", "receipt": receipt, "new_balance": inv["balance"]}

@app.get("/get_ledger")
def get_ledger():
    total_invoices = len(invoices)
    total_receipts = len(receipts)
    total_billed = sum(i["total"] for i in invoices.values())
    total_received = sum(r["amount_paid"] for r in receipts.values())
    outstanding = total_billed - total_received
    return {
        "status": "ok",
        "summary": {
            "total_invoices": total_invoices,
            "total_receipts": total_receipts,
            "total_billed": total_billed,
            "total_received": total_received,
            "outstanding": outstanding,
        },
        "invoices": list(invoices.values()),
        "receipts": list(receipts.values()),
    }

@app.get("/")
def root():
    return {"status": "running"}
