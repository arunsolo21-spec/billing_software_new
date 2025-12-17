from decimal import Decimal
from datetime import datetime
from typing import List, Dict, Any, Optional
import random
import string

class SupplierManager:
    def __init__(self, db_manager):
        self.db = db_manager
    
    def add_supplier(self, supplier_data: Dict[str, Any]) -> int:
        required_fields = ['name']
        
        for field in required_fields:
            if field not in supplier_data:
                raise ValueError(f"Missing required field: {field}")
        
        return self.db.insert_and_get_id('suppliers', supplier_data)
    
    def update_supplier(self, supplier_id: int, supplier_data: Dict[str, Any]) -> bool:
        if not supplier_data:
            return False
        
        set_clause = ', '.join([f"{key} = ?" for key in supplier_data.keys()])
        values = list(supplier_data.values())
        values.append(supplier_id)
        
        query = f"UPDATE suppliers SET {set_clause} WHERE id = ?"
        
        self.db.execute_query(query, tuple(values))
        return True
    
    def get_suppliers(self, active_only: bool = True) -> List[Dict[str, Any]]:
        query = "SELECT * FROM suppliers"
        if active_only:
            query += " WHERE balance >= 0"
        query += " ORDER BY name"
        
        suppliers = self.db.fetch_all(query)
        return [dict(supplier) for supplier in suppliers]
    
    def get_supplier_purchases(self, supplier_id: int) -> List[Dict[str, Any]]:
        purchases = self.db.fetch_all(
            """
            SELECT po.*, 
                   (SELECT COUNT(*) FROM purchase_order_items WHERE po_id = po.id) as item_count
            FROM purchase_orders po
            WHERE po.supplier_id = ?
            ORDER BY po.order_date DESC
            """,
            (supplier_id,)
        )
        
        return [dict(purchase) for purchase in purchases]
    
    def create_purchase_order(self, supplier_id: int, items: List[Dict[str, Any]], 
                            user_id: int, notes: str = "") -> Dict[str, Any]:
        
        po_number = self.generate_po_number()
        
        total_amount = Decimal('0')
        for item in items:
            product = self.db.fetch_one(
                "SELECT purchase_price FROM products WHERE id = ?",
                (item['product_id'],)
            )
            
            if product:
                item_total = Decimal(str(product['purchase_price'])) * item['quantity']
                total_amount += item_total
        
        po_data = {
            'po_number': po_number,
            'supplier_id': supplier_id,
            'total_amount': total_amount,
            'status': 'pending',
            'notes': notes
        }
        
        po_id = self.db.insert_and_get_id('purchase_orders', po_data)
        
        for item in items:
            self.db.insert_and_get_id('purchase_order_items', {
                'po_id': po_id,
                'product_id': item['product_id'],
                'quantity': item['quantity'],
                'unit_price': item.get('unit_price', 0),
                'total': item.get('total', 0)
            })
        
        return {
            'po_id': po_id,
            'po_number': po_number,
            'total_amount': total_amount,
            'status': 'pending'
        }
    
    def generate_po_number(self) -> str:
        date_prefix = datetime.now().strftime("%Y%m%d")
        random_suffix = ''.join(random.choices(string.digits, k=4))
        return f"PO-{date_prefix}-{random_suffix}"
    
    def update_supplier_balance(self, supplier_id: int, amount: Decimal) -> bool:
        current = self.db.fetch_one(
            "SELECT balance FROM suppliers WHERE id = ?",
            (supplier_id,)
        )
        
        if not current:
            return False
        
        new_balance = Decimal(str(current['balance'])) + amount
        
        self.db.execute_query(
            "UPDATE suppliers SET balance = ? WHERE id = ?",
            (new_balance, supplier_id)
        )
        
        return True
    
    def get_supplier_statistics(self) -> Dict[str, Any]:
        stats = self.db.fetch_one(
            """
            SELECT 
                COUNT(*) as total_suppliers,
                SUM(balance) as total_balance,
                AVG(balance) as avg_balance
            FROM suppliers
            """
        )
        
        return dict(stats) if stats else {
            'total_suppliers': 0,
            'total_balance': Decimal('0'),
            'avg_balance': Decimal('0')
        }