"""
Database Schemas

Define your MongoDB collection schemas here using Pydantic models.
These schemas are used for data validation in your application.

Each Pydantic model represents a collection in your database.
Model name is converted to lowercase for the collection name:
- User -> "user" collection
- Product -> "product" collection
- BlogPost -> "blogs" collection
"""

from pydantic import BaseModel, Field
from typing import Optional

# Example schemas (replace with your own):

class User(BaseModel):
    """
    Users collection schema
    Collection name: "user" (lowercase of class name)
    """
    name: str = Field(..., description="Full name")
    email: str = Field(..., description="Email address")
    address: str = Field(..., description="Address")
    age: Optional[int] = Field(None, ge=0, le=120, description="Age in years")
    is_active: bool = Field(True, description="Whether user is active")

class Product(BaseModel):
    """
    Products collection schema
    Collection name: "product" (lowercase of class name)
    """
    title: str = Field(..., description="Product title")
    description: Optional[str] = Field(None, description="Product description")
    price: float = Field(..., ge=0, description="Price in dollars")
    category: str = Field(..., description="Product category")
    in_stock: bool = Field(True, description="Whether product is in stock")

# Add your own schemas here:
# --------------------------------------------------

class Invoice(BaseModel):
    """
    Invoices collection schema
    Collection name: "invoice"
    """
    no_inv: str = Field(..., description="Nomor Invoice (unik, primary key)")
    item_name: str = Field(..., description="Nama Item")
    qty: int = Field(..., ge=1, description="Kuantitas")
    harga: float = Field(..., ge=0, description="Harga per item")
    ppn_percent: float = Field(..., ge=0, description="PPN dalam persen, misal 11 untuk 11%")

class InvoiceOut(Invoice):
    subtotal: float = Field(..., ge=0, description="qty * harga")
    ppn_amount: float = Field(..., ge=0, description="Jumlah PPN dalam rupiah")
    total: float = Field(..., ge=0, description="Total akhir (subtotal + ppn_amount)")
