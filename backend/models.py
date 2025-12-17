from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from typing import List, Optional

@dataclass
class User:
    id: int
    username: str
    full_name: str
    role: str
    is_active: bool
    created_at: datetime
    last_login: Optional[datetime]

@dataclass
class Supplier:
    id: int
    name: str
    contact_person: Optional[str]
    phone: Optional[str]
    email: Optional[str]
    gstin: Optional[str]
    address: Optional[str]
    balance: Decimal
    created_at: datetime

@dataclass
class Category:
    id: int
    name: str
    description: Optional[str]

@dataclass
class Product:
    id: int
    barcode: Optional[str]
    name: str
    category_id: Optional[int]  # Maintain this for relational integrity
    unit: str
    purchase_price: Decimal
    selling_price: Decimal
    gst_rate: Decimal
    stock_quantity: int
    min_stock: int
    supplier_id: Optional[int]
    created_at: datetime
    updated_at: datetime

@dataclass
class Customer:
    id: int
    name: str
    phone: Optional[str]
    email: Optional[str]
    address: Optional[str]
    gstin: Optional[str]
    loyalty_points: int
    total_spent: Decimal
    created_at: datetime

@dataclass
class Invoice:
    id: int
    invoice_number: str
    user_id: int
    customer_id: Optional[int]
    subtotal: Decimal
    discount: Decimal
    tax_amount: Decimal
    grand_total: Decimal
    payment_method: str
    payment_status: str
    cash_received: Optional[Decimal]
    change_amount: Optional[Decimal]
    invoice_date: datetime

@dataclass
class InvoiceItem:
    id: int
    invoice_id: int
    product_id: int
    quantity: int
    unit_price: Decimal
    discount: Decimal
    tax_rate: Decimal
    tax_amount: Decimal
    total: Decimal

@dataclass
class StockTransaction:
    id: int
    product_id: int
    transaction_type: str
    quantity: int
    previous_stock: int
    new_stock: int
    reference_id: Optional[int]
    notes: Optional[str]
    user_id: int
    created_at: datetime

@dataclass
class PurchaseOrder:
    id: int
    po_number: str
    supplier_id: int
    total_amount: Decimal
    status: str
    order_date: datetime
    delivery_date: Optional[datetime]
    notes: Optional[str]

def init_models():
    return {
        'User': User,
        'Supplier': Supplier,
        'Category': Category,
        'Product': Product,
        'Customer': Customer,
        'Invoice': Invoice,
        'InvoiceItem': InvoiceItem,
        'StockTransaction': StockTransaction,
        'PurchaseOrder': PurchaseOrder
    }