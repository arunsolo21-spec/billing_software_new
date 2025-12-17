from decimal import Decimal
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional

class InventoryManager:
    def __init__(self, db_manager):
        self.db = db_manager
    
    def add_product(self, product_data: Dict[str, Any], user_id: int) -> int:
        required_fields = ['name', 'purchase_price', 'selling_price', 'gst_rate']
        
        for field in required_fields:
            if field not in product_data:
                raise ValueError(f"Missing required field: {field}")
        
        if not product_data.get('barcode'):
            product_data['barcode'] = self.generate_barcode()
        
        product_id = self.db.insert_and_get_id('products', product_data)
        
        if product_data.get('stock_quantity', 0) > 0:
            self.db.insert_and_get_id('stock_transactions', {
                'product_id': product_id,
                'transaction_type': 'adjustment',
                'quantity': product_data['stock_quantity'],
                'previous_stock': 0,
                'new_stock': product_data['stock_quantity'],
                'reference_id': None,
                'notes': 'Initial stock',
                'user_id': user_id
            })
        
        return product_id
    
    def generate_barcode(self) -> str:
        import random
        import string
        
        timestamp = datetime.now().strftime("%Y%m%d%H%M%S")
        random_part = ''.join(random.choices(string.digits, k=6))
        return f"PROD-{timestamp}-{random_part}"
    
    def update_stock(self, product_id: int, quantity: int, 
                    transaction_type: str, user_id: int,
                    notes: str = "", reference_id: Optional[int] = None) -> bool:
        
        product = self.db.fetch_one(
            "SELECT stock_quantity FROM products WHERE id = ?",
            (product_id,)
        )
        
        if not product:
            return False
        
        previous_stock = product['stock_quantity']
        
        if transaction_type == 'sale':
            if previous_stock < quantity:
                return False
            new_stock = previous_stock - quantity
        elif transaction_type in ['purchase', 'adjustment', 'return']:
            new_stock = previous_stock + quantity
        else:
            return False
        
        self.db.execute_query(
            "UPDATE products SET stock_quantity = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ?",
            (new_stock, product_id)
        )
        
        self.db.insert_and_get_id('stock_transactions', {
            'product_id': product_id,
            'transaction_type': transaction_type,
            'quantity': quantity,
            'previous_stock': previous_stock,
            'new_stock': new_stock,
            'reference_id': reference_id,
            'notes': notes,
            'user_id': user_id
        })
        
        return True
    
    def get_low_stock_products(self, threshold: Optional[int] = None) -> List[Dict[str, Any]]:
        if not threshold:
            setting = self.db.fetch_one(
                "SELECT value FROM settings WHERE key = 'low_stock_threshold'"
            )
            threshold = int(setting['value']) if setting else 10
        
        products = self.db.fetch_all(
            """
            SELECT p.*, c.name as category_name, s.name as supplier_name
            FROM products p
            LEFT JOIN categories c ON p.category_id = c.id
            LEFT JOIN suppliers s ON p.supplier_id = s.id
            WHERE p.stock_quantity <= p.min_stock OR p.stock_quantity <= ?
            ORDER BY p.stock_quantity ASC
            """,
            (threshold,)
        )
        
        return [dict(product) for product in products]
    
    def search_products(self, query: str, limit: int = 20) -> List[Dict[str, Any]]:
        products = self.db.fetch_all(
            """
            SELECT p.*, c.name as category_name
            FROM products p
            LEFT JOIN categories c ON p.category_id = c.id
            WHERE p.name LIKE ? OR p.barcode LIKE ? OR c.name LIKE ?
            LIMIT ?
            """,
            (f"%{query}%", f"%{query}%", f"%{query}%", limit)
        )
        
        return [dict(product) for product in products]
    
    def get_product_by_barcode(self, barcode: str) -> Optional[Dict[str, Any]]:
        product = self.db.fetch_one(
            """
            SELECT p.*, c.name as category_name, s.name as supplier_name
            FROM products p
            LEFT JOIN categories c ON p.category_id = c.id
            LEFT JOIN suppliers s ON p.supplier_id = s.id
            WHERE p.barcode = ?
            """,
            (barcode,)
        )
        
        return dict(product) if product else None
    
    def get_stock_history(self, product_id: int, days: int = 30) -> List[Dict[str, Any]]:
        start_date = datetime.now() - timedelta(days=days)
        
        transactions = self.db.fetch_all(
            """
            SELECT st.*, u.full_name as user_name
            FROM stock_transactions st
            JOIN users u ON st.user_id = u.id
            WHERE st.product_id = ? AND st.created_at >= ?
            ORDER BY st.created_at DESC
            """,
            (product_id, start_date.strftime("%Y-%m-%d"))
        )
        
        return [dict(trans) for trans in transactions]
    
    def bulk_update_prices(self, products: List[Dict[str, Any]], user_id: int) -> int:
        updated_count = 0
        
        for product in products:
            product_id = product['id']
            new_price = product['selling_price']
            
            current = self.db.fetch_one(
                "SELECT selling_price FROM products WHERE id = ?",
                (product_id,)
            )
            
            if current and Decimal(str(current['selling_price'])) != Decimal(str(new_price)):
                self.db.execute_query(
                    "UPDATE products SET selling_price = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ?",
                    (new_price, product_id)
                )
                
                self.db.insert_and_get_id('stock_transactions', {
                    'product_id': product_id,
                    'transaction_type': 'adjustment',
                    'quantity': 0,
                    'previous_stock': 0,
                    'new_stock': 0,
                    'reference_id': None,
                    'notes': f'Price changed from {current["selling_price"]} to {new_price}',
                    'user_id': user_id
                })
                
                updated_count += 1
        
        return updated_count