import os
from typing import List, Optional
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from datetime import datetime

from database import db
from schemas import Invoice, InvoiceOut

app = FastAPI(title="Invoice API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


def compute_invoice_fields(invoice: Invoice) -> InvoiceOut:
    subtotal = float(invoice.qty) * float(invoice.harga)
    ppn_amount = subtotal * (float(invoice.ppn_percent) / 100.0)
    total = subtotal + ppn_amount
    return InvoiceOut(
        **invoice.model_dump(),
        subtotal=round(subtotal, 2),
        ppn_amount=round(ppn_amount, 2),
        total=round(total, 2),
    )


def serialize(doc: dict) -> dict:
    if not doc:
        return doc
    doc = {**doc}
    _id = doc.pop("_id", None)
    if _id is not None:
        doc["id"] = str(_id)
    # Convert datetimes to isoformat
    for k, v in list(doc.items()):
        if hasattr(v, "isoformat"):
            doc[k] = v.isoformat()
    return doc


@app.get("/")
def read_root():
    return {"message": "Invoice API running"}


@app.get("/test")
def test_database():
    response = {
        "backend": "✅ Running",
        "database": "❌ Not Available",
        "database_url": None,
        "database_name": None,
        "connection_status": "Not Connected",
        "collections": [],
    }
    try:
        if db is not None:
            response["database"] = "✅ Available"
            response["database_url"] = "✅ Set" if os.getenv("DATABASE_URL") else "❌ Not Set"
            response["database_name"] = db.name if hasattr(db, "name") else "Unknown"
            collections = db.list_collection_names()
            response["collections"] = collections[:10]
            response["connection_status"] = "Connected"
            response["database"] = "✅ Connected & Working"
        else:
            response["database"] = "⚠️  Available but not initialized"
    except Exception as e:
        response["database"] = f"❌ Error: {str(e)[:80]}"
    return response


# Collection name derived from schema class name: "invoice"
COLLECTION = "invoice"


@app.get("/invoices", response_model=List[InvoiceOut])
def list_invoices(limit: Optional[int] = 100):
    docs = db[COLLECTION].find({}).limit(limit)
    results: List[InvoiceOut] = []
    for d in docs:
        inv = Invoice(
            no_inv=d.get("no_inv"),
            item_name=d.get("item_name"),
            qty=int(d.get("qty", 0)),
            harga=float(d.get("harga", 0)),
            ppn_percent=float(d.get("ppn_percent", 0)),
        )
        out = compute_invoice_fields(inv).model_dump()
        results.append(out)
    return results


@app.get("/invoices/{no_inv}", response_model=InvoiceOut)
def get_invoice(no_inv: str):
    d = db[COLLECTION].find_one({"no_inv": no_inv})
    if not d:
        raise HTTPException(status_code=404, detail="Invoice tidak ditemukan")
    inv = Invoice(
        no_inv=d.get("no_inv"),
        item_name=d.get("item_name"),
        qty=int(d.get("qty", 0)),
        harga=float(d.get("harga", 0)),
        ppn_percent=float(d.get("ppn_percent", 0)),
    )
    return compute_invoice_fields(inv)


@app.post("/invoices", response_model=InvoiceOut, status_code=201)
def create_invoice(payload: Invoice):
    # Enforce uniqueness of no_inv
    exists = db[COLLECTION].find_one({"no_inv": payload.no_inv})
    if exists:
        raise HTTPException(status_code=400, detail="No invoice sudah ada, gunakan yang lain atau edit yang ada")

    data = payload.model_dump()
    now = datetime.utcnow()
    data.update({"created_at": now, "updated_at": now})
    db[COLLECTION].insert_one(data)
    return compute_invoice_fields(payload)


class InvoiceUpdate(BaseModel):
    # no_inv bisa diedit, tetap wajib unik
    no_inv: Optional[str] = Field(None, description="Nomor invoice baru (opsional)")
    item_name: Optional[str] = None
    qty: Optional[int] = Field(None, ge=1)
    harga: Optional[float] = Field(None, ge=0)
    ppn_percent: Optional[float] = Field(None, ge=0)


@app.put("/invoices/{no_inv}", response_model=InvoiceOut)
def update_invoice(no_inv: str, payload: InvoiceUpdate):
    current = db[COLLECTION].find_one({"no_inv": no_inv})
    if not current:
        raise HTTPException(status_code=404, detail="Invoice tidak ditemukan")

    new_no = payload.no_inv if payload.no_inv is not None else current["no_inv"]
    if new_no != current["no_inv"]:
        # Pastikan unik
        clash = db[COLLECTION].find_one({"no_inv": new_no})
        if clash:
            raise HTTPException(status_code=400, detail="No invoice baru sudah digunakan")

    updated = {
        "no_inv": new_no,
        "item_name": payload.item_name if payload.item_name is not None else current.get("item_name"),
        "qty": int(payload.qty) if payload.qty is not None else int(current.get("qty", 0)),
        "harga": float(payload.harga) if payload.harga is not None else float(current.get("harga", 0.0)),
        "ppn_percent": float(payload.ppn_percent) if payload.ppn_percent is not None else float(current.get("ppn_percent", 0.0)),
        "updated_at": datetime.utcnow(),
    }

    db[COLLECTION].update_one({"_id": current["_id"]}, {"$set": updated})

    inv = Invoice(**{k: updated[k] for k in ["no_inv", "item_name", "qty", "harga", "ppn_percent"]})
    return compute_invoice_fields(inv)


@app.delete("/invoices/{no_inv}")
def delete_invoice(no_inv: str):
    res = db[COLLECTION].delete_one({"no_inv": no_inv})
    if res.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Invoice tidak ditemukan")
    return {"message": "Invoice terhapus"}


if __name__ == "__main__":
    import uvicorn
    port = int(os.getenv("PORT", 8000))
    uvicorn.run(app, host="0.0.0.0", port=port)
