import os
from datetime import datetime
from decimal import Decimal
from typing import Dict, Any, Optional
import jinja2

class PrinterDriver:
    def __init__(self, db_manager):
        self.db = db_manager
        self.template_env = jinja2.Environment(
            loader=jinja2.FileSystemLoader('templates'),
            autoescape=True
        )
    
    def print_invoice(self, invoice_id: int, printer_type: str = 'virtual') -> str:
        invoice_data = self._get_invoice_data(invoice_id)
        
        if not invoice_data:
            raise ValueError("Invoice not found")
        
        if printer_type == 'thermal':
            return self._print_thermal(invoice_data)
        elif printer_type == 'pdf':
            return self._print_pdf(invoice_data)
        else:
            return self._print_virtual(invoice_data)
    
    def _get_invoice_data(self, invoice_id: int) -> Optional[Dict[str, Any]]:
        invoice = self.db.fetch_one(
            """
            SELECT 
                i.*,
                u.full_name as cashier_name,
                c.name as customer_name,
                c.phone as customer_phone,
                c.gstin as customer_gstin,
                s.value as shop_name,
                s2.value as shop_address,
                s3.value as shop_phone,
                s4.value as shop_gstin
            FROM invoices i
            JOIN users u ON i.user_id = u.id
            LEFT JOIN customers c ON i.customer_id = c.id
            LEFT JOIN settings s ON s.key = 'shop_name'
            LEFT JOIN settings s2 ON s2.key = 'shop_address'
            LEFT JOIN settings s3 ON s3.key = 'shop_phone'
            LEFT JOIN settings s4 ON s4.key = 'shop_gstin'
            WHERE i.id = ?
            """,
            (invoice_id,)
        )
        
        if not invoice:
            return None
        
        items = self.db.fetch_all(
            """
            SELECT 
                ii.quantity,
                ii.unit_price,
                ii.discount,
                ii.tax_rate,
                ii.tax_amount,
                ii.total,
                p.name as product_name,
                p.barcode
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
    
    def _print_thermal(self, invoice_data: Dict[str, Any]) -> str:
        try:
            from escpos.printer import Serial
            
            printer = Serial(devfile='/dev/ttyUSB0', baudrate=9600)
            
            invoice = invoice_data['invoice']
            
            printer.set(align='center')
            printer.text(f"{invoice['shop_name']}\n")
            printer.text(f"{invoice['shop_address']}\n")
            printer.text(f"Phone: {invoice['shop_phone']}\n")
            printer.text(f"GSTIN: {invoice['shop_gstin']}\n")
            printer.text("=" * 32 + "\n")
            
            printer.set(align='left')
            printer.text(f"Invoice: {invoice['invoice_number']}\n")
            printer.text(f"Date: {invoice['invoice_date']}\n")
            printer.text(f"Cashier: {invoice['cashier_name']}\n")
            
            if invoice['customer_name']:
                printer.text(f"Customer: {invoice['customer_name']}\n")
            
            printer.text("-" * 32 + "\n")
            
            for item in invoice_data['items']:
                printer.text(f"{item['product_name'][:20]}\n")
                printer.text(f"  {item['quantity']} x {item['unit_price']} = {item['quantity'] * item['unit_price']}\n")
                if item['discount'] > 0:
                    printer.text(f"  Discount: -{item['discount']}\n")
                printer.text(f"  Total: {item['total']}\n")
            
            printer.text("-" * 32 + "\n")
            printer.set(align='right')
            printer.text(f"Subtotal: {invoice['subtotal']}\n")
            if invoice['discount'] > 0:
                printer.text(f"Discount: -{invoice['discount']}\n")
            printer.text(f"Tax: {invoice['tax_amount']}\n")
            printer.text(f"Total: {invoice['grand_total']}\n")
            printer.text(f"Payment: {invoice['payment_method']}\n")
            
            if invoice['payment_method'] == 'cash':
                printer.text(f"Received: {invoice['cash_received']}\n")
                printer.text(f"Change: {invoice['change_amount']}\n")
            
            printer.text("=" * 32 + "\n")
            printer.text("Thank you for your business!\n")
            printer.cut()
            
            return "Printed successfully"
        except ImportError:
            return "Thermal printer not available"
        except Exception as e:
            return f"Print error: {str(e)}"
    
    def _print_pdf(self, invoice_data: Dict[str, Any]) -> str:
        import os
        from weasyprint import HTML
        
        template = self.template_env.get_template('invoice_template.html')
        html_content = template.render(**invoice_data)
        
        # FIXED: Changed from "exports/invoices" to "static/exports/invoices"
        export_dir = "static/exports/invoices"
        os.makedirs(export_dir, exist_ok=True)
        
        filename = f"invoice_{invoice_data['invoice']['invoice_number']}.pdf"
        filepath = os.path.join(export_dir, filename)
        
        HTML(string=html_content).write_pdf(filepath)
        
        return filepath

    def _print_virtual(self, invoice_data: Dict[str, Any]) -> str:
        template = self.template_env.get_template('invoice_template.html')
        html_content = template.render(**invoice_data)
        
        # FIXED: Changed from "exports/invoices" to "static/exports/invoices"
        export_dir = "static/exports/invoices"
        os.makedirs(export_dir, exist_ok=True)
        
        filename = f"invoice_{invoice_data['invoice']['invoice_number']}.html"
        filepath = os.path.join(export_dir, filename)
        
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(html_content)
        
        return filepath
    
    def save_receipt_as_txt(self, invoice_data: Dict[str, Any]) -> str:
        invoice = invoice_data['invoice']
        
        receipt_lines = [
            "=" * 40,
            f"{invoice.get('shop_name', 'Retail Store')}",
            f"{invoice.get('shop_address', '')}",
            f"Phone: {invoice.get('shop_phone', '')}",
            f"GSTIN: {invoice.get('shop_gstin', '')}",
            "=" * 40,
            f"Invoice: {invoice['invoice_number']}",
            f"Date: {invoice['invoice_date']}",
            f"Cashier: {invoice['cashier_name']}",
            ""
        ]
        
        if invoice.get('customer_name'):
            receipt_lines.append(f"Customer: {invoice['customer_name']}")
            if invoice.get('customer_phone'):
                receipt_lines.append(f"Phone: {invoice['customer_phone']}")
            if invoice.get('customer_gstin'):
                receipt_lines.append(f"GSTIN: {invoice['customer_gstin']}")
            receipt_lines.append("")
        
        receipt_lines.append("-" * 40)
        receipt_lines.append(f"{'Item':<20} {'Qty':>5} {'Price':>8} {'Total':>8}")
        receipt_lines.append("-" * 40)
        
        for item in invoice_data['items']:
            product_name = item['product_name'][:18]
            line_total = item['quantity'] * item['unit_price']
            receipt_lines.append(
                f"{product_name:<20} {item['quantity']:>5} {item['unit_price']:>8.2f} {line_total:>8.2f}"
            )
            if item['discount'] > 0:
                receipt_lines.append(f"  Discount: -{item['discount']:.2f}")
            if item['tax_rate'] > 0:
                receipt_lines.append(f"  GST ({item['tax_rate']}%): +{item['tax_amount']:.2f}")
        
        receipt_lines.append("-" * 40)
        receipt_lines.append(f"{'Subtotal:':<30} {invoice['subtotal']:>10.2f}")
        
        if invoice['discount'] > 0:
            receipt_lines.append(f"{'Discount:':<30} -{invoice['discount']:>9.2f}")
        
        receipt_lines.append(f"{'Tax:':<30} {invoice['tax_amount']:>10.2f}")
        receipt_lines.append(f"{'Total:':<30} {invoice['grand_total']:>10.2f}")
        receipt_lines.append("")
        receipt_lines.append(f"Payment Method: {invoice['payment_method']}")
        
        if invoice['payment_method'] == 'cash':
            receipt_lines.append(f"Cash Received: {invoice['cash_received']}")
            if invoice['change_amount'] > 0:
                receipt_lines.append(f"Change: {invoice['change_amount']}")
        
        receipt_lines.append("=" * 40)
        receipt_lines.append("Thank you for your business!")
        receipt_lines.append("=" * 40)
        
        receipt_text = '\n'.join(receipt_lines)
        
        export_dir = "exports/invoices"
        os.makedirs(export_dir, exist_ok=True)
        
        filename = f"invoice_{invoice['invoice_number']}.txt"
        filepath = os.path.join(export_dir, filename)
        
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(receipt_text)
        
        return filepath