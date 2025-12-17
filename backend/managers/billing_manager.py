from decimal import Decimal
from datetime import datetime
import random
import string
from typing import List, Dict, Any, Optional
from ..tax.gst_calculator import GSTCalculator

class BillingManager:
    def __init__(self, db_manager):
        self.db = db_manager
        self.gst_calc = GSTCalculator()
    
    def generate_invoice_number(self) -> str:
        date_prefix = datetime.now().strftime("%Y%m%d")
        random_suffix = ''.join(random.choices(string.digits, k=4))
        return f"INV-{date_prefix}-{random_suffix}"
    
    def create_invoice(self, user_id: int, items: List[Dict[str, Any]], 
                      customer_data: Optional[Dict[str, Any]] = None,
                      payment_method: str = "cash",
                      cash_received: Optional[Decimal] = None,
                      invoice_discount: Decimal = Decimal('0')) -> Dict[str, Any]:
        
        if not items:
            raise ValueError("Invoice must have at least one item")
        
        calculated_items = []
        for item in items:
            product_id = item['product_id']
            quantity = item['quantity']
            discount = item.get('discount_percent', Decimal('0'))
            
            product = self.db.fetch_one(
                "SELECT id, selling_price, gst_rate, stock_quantity FROM products WHERE id = ?",
                (product_id,)
            )
            
            if not product:
                raise ValueError(f"Product {product_id} not found")
            
            if product['stock_quantity'] < quantity:
                raise ValueError(f"Insufficient stock for product {product_id}")
            
            item_calc = self.gst_calc.calculate_item_total(
                unit_price=Decimal(str(product['selling_price'])),
                quantity=quantity,
                discount_percent=Decimal(str(discount)),
                gst_rate=Decimal(str(product['gst_rate']))
            )
            
            calculated_items.append({
                'product_id': product_id,
                'quantity': quantity,
                'unit_price': Decimal(str(product['selling_price'])),
                'discount_percent': Decimal(str(discount)),
                'discount_amount': item_calc['discount_amount'],
                'gst_rate': Decimal(str(product['gst_rate'])),
                'tax_amount': item_calc['tax_amount'],
                'total': item_calc['total'],
                'cgst': item_calc['cgst'],
                'sgst': item_calc['sgst']
            })
        
        invoice_totals = self.gst_calc.calculate_invoice_totals(calculated_items)
        
        if invoice_discount > 0:
            discount_amount = (invoice_totals['grand_total'] * invoice_discount) / 100
            discount_amount = discount_amount.quantize(Decimal('0.01'))
            invoice_totals['grand_total'] -= discount_amount
            invoice_totals['discount_total'] += discount_amount
        
        customer_id = None
        if customer_data and customer_data.get('phone'):
            customer = self.db.fetch_one(
                "SELECT id FROM customers WHERE phone = ?",
                (customer_data['phone'],)
            )
            
            if customer:
                customer_id = customer['id']
                self.db.execute_query(
                    "UPDATE customers SET total_spent = total_spent + ? WHERE id = ?",
                    (float(invoice_totals['grand_total']), customer_id)
                )
            else:
                customer_id = self.db.insert_and_get_id('customers', {
                    'name': customer_data.get('name', 'Walk-in Customer'),
                    'phone': customer_data['phone'],
                    'email': customer_data.get('email', ''),
                    'address': customer_data.get('address', ''),
                    'gstin': customer_data.get('gstin', '')
                })
        
        # FIXED: Convert invoice_totals['grand_total'] to float before subtraction
        grand_total_float = float(invoice_totals['grand_total'])
        cash_rec = float(cash_received) if cash_received else grand_total_float
        
        # FIXED: Use the float values for calculation
        if cash_received and cash_rec > grand_total_float:
            change = cash_rec - grand_total_float
        else:
            change = 0.0
        
        invoice_data = {
            'invoice_number': self.generate_invoice_number(),
            'user_id': user_id,
            'customer_id': customer_id,
            'subtotal': float(invoice_totals['subtotal']),
            'discount': float(invoice_totals['discount_total']),
            'tax_amount': float(invoice_totals['tax_total']),
            'grand_total': grand_total_float,  # Use the float value
            'payment_method': payment_method,
            'payment_status': 'paid',
            'cash_received': cash_rec,
            'change_amount': change
        }
        
        invoice_id = self.db.insert_and_get_id('invoices', invoice_data)
        
        for item in calculated_items:
            item_data = {
                'invoice_id': invoice_id,
                'product_id': item['product_id'],
                'quantity': item['quantity'],
                'unit_price': float(item['unit_price']),
                'discount': float(item['discount_amount']),
                'tax_rate': float(item['gst_rate']),
                'tax_amount': float(item['tax_amount']),
                'total': float(item['total'])
            }
            
            self.db.insert_and_get_id('invoice_items', item_data)
            
            self.db.execute_query(
                "UPDATE products SET stock_quantity = stock_quantity - ? WHERE id = ?",
                (item['quantity'], item['product_id'])
            )
            
            current_stock = self.db.fetch_one(
                "SELECT stock_quantity FROM products WHERE id = ?",
                (item['product_id'],)
            )
            
            self.db.insert_and_get_id('stock_transactions', {
                'product_id': item['product_id'],
                'transaction_type': 'sale',
                'quantity': item['quantity'],
                'previous_stock': int(current_stock['stock_quantity'] + item['quantity']),
                'new_stock': int(current_stock['stock_quantity']),
                'reference_id': invoice_id,
                'notes': f'Sold in invoice {invoice_data["invoice_number"]}',
                'user_id': user_id
            })
        
        return {
            'invoice_id': invoice_id,
            'invoice_number': invoice_data['invoice_number'],
            'subtotal': float(invoice_totals['subtotal']),
            'discount_total': float(invoice_totals['discount_total']),
            'tax_total': float(invoice_totals['tax_total']),
            'grand_total': grand_total_float,
            'change_amount': float(change)
        }
    
    def get_invoice_details(self, invoice_id: int) -> Optional[Dict[str, Any]]:
        invoice = self.db.fetch_one(
            """
            SELECT i.*, u.full_name as cashier_name, c.name as customer_name, c.phone as customer_phone
            FROM invoices i
            LEFT JOIN users u ON i.user_id = u.id
            LEFT JOIN customers c ON i.customer_id = c.id
            WHERE i.id = ?
            """,
            (invoice_id,)
        )
        
        if not invoice:
            return None
        
        items = self.db.fetch_all(
            """
            SELECT ii.*, p.name as product_name, p.barcode, p.gst_rate
            FROM invoice_items ii
            JOIN products p ON ii.product_id = p.id
            WHERE ii.invoice_id = ?
            """,
            (invoice_id,)
        )
        
        return {
            'invoice': dict(invoice),
            'items': [dict(item) for item in items]
        }
    
    def get_daily_sales(self, date: datetime = None) -> Dict[str, Any]:
        if not date:
            date = datetime.now()
        
        date_str = date.strftime("%Y-%m-%d")
        
        result = self.db.fetch_one(
            """
            SELECT 
                COUNT(*) as total_transactions,
                SUM(grand_total) as total_sales,
                SUM(tax_amount) as total_tax,
                SUM(discount) as total_discount
            FROM invoices 
            WHERE DATE(invoice_date) = ?
            """,
            (date_str,)
        )
        
        return dict(result) if result else {
            'total_transactions': 0,
            'total_sales': 0.0,
            'total_tax': 0.0,
            'total_discount': 0.0
        }