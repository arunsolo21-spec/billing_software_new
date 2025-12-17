from datetime import datetime, timedelta
from decimal import Decimal
import json
import csv
from typing import List, Dict, Any
import pandas as pd

class ReportManager:
    def __init__(self, db_manager):
        self.db = db_manager
    
    def generate_sales_report(self, start_date: datetime, end_date: datetime) -> Dict[str, Any]:
        sales = self.db.fetch_all(
            """
            SELECT 
                DATE(i.invoice_date) as sale_date,
                COUNT(*) as transaction_count,
                SUM(i.subtotal) as total_subtotal,
                SUM(i.discount) as total_discount,
                SUM(i.tax_amount) as total_tax,
                SUM(i.grand_total) as total_sales
            FROM invoices i
            WHERE i.invoice_date BETWEEN ? AND ?
            GROUP BY DATE(i.invoice_date)
            ORDER BY sale_date
            """,
            (start_date.strftime("%Y-%m-%d"), end_date.strftime("%Y-%m-%d"))
        )
        
        product_sales = self.db.fetch_all(
            """
            SELECT 
                p.name as product_name,
                SUM(ii.quantity) as total_quantity,
                SUM(ii.total) as total_amount
            FROM invoice_items ii
            JOIN products p ON ii.product_id = p.id
            JOIN invoices i ON ii.invoice_id = i.id
            WHERE i.invoice_date BETWEEN ? AND ?
            GROUP BY p.id
            ORDER BY total_amount DESC
            LIMIT 10
            """,
            (start_date.strftime("%Y-%m-%d"), end_date.strftime("%Y-%m-%d"))
        )
        
        payment_methods = self.db.fetch_all(
            """
            SELECT 
                payment_method,
                COUNT(*) as transaction_count,
                SUM(grand_total) as total_amount
            FROM invoices
            WHERE invoice_date BETWEEN ? AND ?
            GROUP BY payment_method
            """,
            (start_date.strftime("%Y-%m-%d"), end_date.strftime("%Y-%m-%d"))
        )
        
        summary = self.db.fetch_one(
            """
            SELECT 
                COUNT(*) as total_transactions,
                SUM(subtotal) as total_subtotal,
                SUM(discount) as total_discount,
                SUM(tax_amount) as total_tax,
                SUM(grand_total) as total_sales
            FROM invoices
            WHERE invoice_date BETWEEN ? AND ?
            """,
            (start_date.strftime("%Y-%m-%d"), end_date.strftime("%Y-%m-%d"))
        )
        
        return {
            'period': {
                'start': start_date.strftime("%Y-%m-%d"),
                'end': end_date.strftime("%Y-%m-%d")
            },
            'summary': dict(summary) if summary else {},
            'daily_sales': [dict(sale) for sale in sales],
            'top_products': [dict(product) for product in product_sales],
            'payment_methods': [dict(method) for method in payment_methods]
        }
    
    def generate_tax_report(self, start_date: datetime, end_date: datetime) -> Dict[str, Any]:
        tax_details = self.db.fetch_all(
            """
            SELECT 
                ii.tax_rate,
                SUM(ii.quantity) as total_quantity,
                SUM(ii.tax_amount) as total_tax,
                SUM(ii.total) as total_amount
            FROM invoice_items ii
            JOIN invoices i ON ii.invoice_id = i.id
            WHERE i.invoice_date BETWEEN ? AND ?
            GROUP BY ii.tax_rate
            ORDER BY ii.tax_rate
            """,
            (start_date.strftime("%Y-%m-%d"), end_date.strftime("%Y-%m-%d"))
        )
        
        gst_summary = self.db.fetch_one(
            """
            SELECT 
                SUM(ii.cgst) as total_cgst,
                SUM(ii.sgst) as total_sgst
            FROM (
                SELECT 
                    tax_amount / 2 as cgst,
                    tax_amount / 2 as sgst
                FROM invoice_items ii
                JOIN invoices i ON ii.invoice_id = i.id
                WHERE i.invoice_date BETWEEN ? AND ?
            ) ii
            """,
            (start_date.strftime("%Y-%m-%d"), end_date.strftime("%Y-%m-%d"))
        )
        
        return {
            'period': {
                'start': start_date.strftime("%Y-%m-%d"),
                'end': end_date.strftime("%Y-%m-%d")
            },
            'tax_details': [dict(tax) for tax in tax_details],
            'gst_summary': dict(gst_summary) if gst_summary else {'total_cgst': Decimal('0'), 'total_sgst': Decimal('0')}
        }
    
    def generate_inventory_report(self) -> Dict[str, Any]:
        inventory = self.db.fetch_all(
            """
            SELECT 
                p.name,
                p.barcode,
                c.name as category,
                p.stock_quantity,
                p.min_stock,
                p.purchase_price,
                p.selling_price,
                (p.stock_quantity * p.purchase_price) as stock_value_cost,
                (p.stock_quantity * p.selling_price) as stock_value_selling
            FROM products p
            LEFT JOIN categories c ON p.category_id = c.id
            ORDER BY p.stock_quantity ASC
            """
        )
        
        summary = self.db.fetch_one(
            """
            SELECT 
                COUNT(*) as total_products,
                SUM(stock_quantity) as total_stock,
                SUM(stock_quantity * purchase_price) as total_cost_value,
                SUM(stock_quantity * selling_price) as total_selling_value
            FROM products
            """
        )
        
        low_stock = self.db.fetch_all(
            "SELECT COUNT(*) as count FROM products WHERE stock_quantity <= min_stock"
        )
        
        return {
            'inventory': [dict(item) for item in inventory],
            'summary': dict(summary) if summary else {},
            'low_stock_count': low_stock[0]['count'] if low_stock else 0
        }
    
    def export_to_excel(self, report_data: Dict[str, Any], report_type: str) -> str:
        import os
        
        export_dir = "static/exports/reports"
        os.makedirs(export_dir, exist_ok=True)
        
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"{report_type}_{timestamp}.xlsx"
        filepath = os.path.join(export_dir, filename)
        
        with pd.ExcelWriter(filepath, engine='openpyxl') as writer:
            if report_type == 'sales':
                df_summary = pd.DataFrame([report_data['summary']])
                df_summary.to_excel(writer, sheet_name='Summary', index=False)
                
                df_daily = pd.DataFrame(report_data['daily_sales'])
                df_daily.to_excel(writer, sheet_name='Daily Sales', index=False)
                
                df_products = pd.DataFrame(report_data['top_products'])
                df_products.to_excel(writer, sheet_name='Top Products', index=False)
            
            elif report_type == 'tax':
                df_tax = pd.DataFrame(report_data['tax_details'])
                df_tax.to_excel(writer, sheet_name='Tax Details', index=False)
            
            elif report_type == 'inventory':
                df_inv = pd.DataFrame(report_data['inventory'])
                df_inv.to_excel(writer, sheet_name='Inventory', index=False)
        
        return filepath
    
    def export_to_csv(self, report_data: Dict[str, Any], report_type: str) -> str:
        import os
        
        export_dir = "static/exports/reports"
        os.makedirs(export_dir, exist_ok=True)
        
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"{report_type}_{timestamp}.csv"
        filepath = os.path.join(export_dir, filename)
        
        if report_type == 'sales' and 'daily_sales' in report_data:
            with open(filepath, 'w', newline='') as csvfile:
                fieldnames = report_data['daily_sales'][0].keys()
                writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
                writer.writeheader()
                writer.writerows(report_data['daily_sales'])
        
        return filepath