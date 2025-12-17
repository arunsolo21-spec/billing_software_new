from decimal import Decimal
from datetime import datetime

class ReceiptGenerator:
    def __init__(self, shop_name="Retail Pro Store", address="123 Main Street, Chennai - 600001",
                 phone="+91 9876543210", gstin="33ABCDE1234F1Z5", state_code="33", state_name="Tamil Nadu"):
        self.shop_name = shop_name
        self.address = address
        self.phone = phone
        self.gstin = gstin
        self.state_code = state_code
        self.state_name = state_name
    
    def generate_receipt(self, invoice_data, items_data, payment_data):
        """
        Generate a formatted receipt string matching the exact format requested
        """
        invoice = invoice_data
        items = items_data
        payment = payment_data
        
        # Calculate GST breakdown
        gst_breakdown = self._calculate_gst_breakdown(items)
        
        # Format date
        invoice_date = datetime.fromisoformat(invoice['invoice_date'].replace('Z', '+00:00'))
        date_str = invoice_date.strftime("%d-%m-%Y %H:%M")
        
        # Build receipt
        receipt = []
        receipt.append("=" * 40)
        receipt.append(f"{self.shop_name:^40}")
        receipt.append(f"{self.address:^40}")
        receipt.append(f"{'Phone: ' + self.phone:^40}")
        receipt.append(f"{'GSTIN: ' + self.gstin:^40}")
        receipt.append(f"{'State: ' + self.state_name + ' (' + self.state_code + ')':^40}")
        receipt.append("-" * 40)
        receipt.append(f"{'Invoice No : ' + invoice['invoice_number']:<40}")
        receipt.append(f"{'Date       : ' + date_str:<40}")
        receipt.append("-" * 40)
        receipt.append(f"{'Item Name':<20}{'HSN':>6}{'Qty':>5}{'Rate':>7}{'Amt':>7}")
        receipt.append("-" * 40)
        
        # Add items
        for item in items:
            name = item.get('product_name', f"Product #{item['product_id']}")
            if len(name) > 20:
                name = name[:17] + "..."
            hsn = item.get('hsn_code', '')[:6]
            qty = str(item['quantity'])
            rate = f"{float(item['unit_price']):.2f}"
            amount = f"{float(item['total']):.2f}"
            receipt.append(f"{name:<20}{hsn:>6}{qty:>5}{rate:>7}{amount:>7}")
        
        receipt.append("-" * 40)
        
        # Taxable value
        taxable = float(invoice['subtotal'])
        receipt.append(f"{'Taxable Value':<30}{taxable:>10.2f}")
        receipt.append("-" * 40)
        
        # GST Breakdown
        for gst_rate, data in gst_breakdown.items():
            rate = float(gst_rate.replace('%', ''))
            if rate > 0:
                cgst_rate = rate / 2
                sgst_rate = rate / 2
                receipt.append(f"{'CGST @' + f'{cgst_rate:.1f}%':<20}({rate}%){'':<10}{data['cgst']:>10.2f}")
                receipt.append(f"{'SGST @' + f'{sgst_rate:.1f}%':<20}({rate}%){'':<10}{data['sgst']:>10.2f}")
        
        receipt.append("-" * 40)
        
        # Total GST
        total_gst = float(invoice['tax_amount'])
        receipt.append(f"{'Total GST':<30}{total_gst:>10.2f}")
        receipt.append("-" * 40)
        
        # Grand Total
        grand_total = float(invoice['grand_total'])
        receipt.append(f"{'Grand Total':<30}{grand_total:>10.2f}")
        receipt.append("-" * 40)
        
        # Payment Info
        payment_method = invoice['payment_method'].upper()
        receipt.append(f"{'Payment Mode : ' + payment_method:<40}")
        
        cash_received = float(payment.get('cash_received', 0))
        if cash_received > 0:
            receipt.append(f"{'Cash Received':<30}{cash_received:>10.2f}")
            change_due = cash_received - grand_total
            if change_due > 0:
                receipt.append(f"{'Change Due':<30}{change_due:>10.2f}")
        
        receipt.append("=" * 40)
        receipt.append(f"{'Thank you! Visit Again 😊':^40}")
        receipt.append("=" * 40)
        
        return "\n".join(receipt)
    
    def _calculate_gst_breakdown(self, items):
        """Calculate GST breakdown by rate"""
        gst_breakdown = {}
        
        for item in items:
            gst_rate = float(item.get('tax_rate', 0))
            if gst_rate == 0:
                continue
                
            rate_key = f"{gst_rate:.1f}%"
            if rate_key not in gst_breakdown:
                gst_breakdown[rate_key] = {
                    'taxable': Decimal('0'),
                    'tax': Decimal('0'),
                    'cgst': Decimal('0'),
                    'sgst': Decimal('0')
                }
            
            taxable = Decimal(str(item['total'])) - Decimal(str(item.get('tax_amount', 0)))
            tax = Decimal(str(item.get('tax_amount', 0)))
            
            gst_breakdown[rate_key]['taxable'] += taxable
            gst_breakdown[rate_key]['tax'] += tax
            gst_breakdown[rate_key]['cgst'] += tax / Decimal('2')
            gst_breakdown[rate_key]['sgst'] += tax / Decimal('2')
        
        # Convert to float for formatting
        for rate in gst_breakdown:
            for key in ['taxable', 'tax', 'cgst', 'sgst']:
                gst_breakdown[rate][key] = float(gst_breakdown[rate][key])
        
        return gst_breakdown
    
    def generate_html_receipt(self, invoice_data, items_data, payment_data):
        """Generate HTML version of receipt for web display"""
        invoice = invoice_data
        items = items_data
        payment = payment_data
        
        gst_breakdown = self._calculate_gst_breakdown(items)
        invoice_date = datetime.fromisoformat(invoice['invoice_date'].replace('Z', '+00:00'))
        date_str = invoice_date.strftime("%d-%m-%Y %H:%M")
        
        html = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <meta charset="UTF-8">
            <meta name="viewport" content="width=device-width, initial-scale=1.0">
            <title>Invoice {invoice['invoice_number']}</title>
            <style>
                body {{ font-family: 'Courier New', monospace; margin: 0; padding: 20px; background: white; }}
                .receipt {{ max-width: 400px; margin: 0 auto; }}
                .text-center {{ text-align: center; }}
                .text-right {{ text-align: right; }}
                .border-bottom {{ border-bottom: 1px dashed #000; }}
                .mono {{ font-family: 'Courier New', monospace; }}
                .bold {{ font-weight: bold; }}
                .mt-1 {{ margin-top: 4px; }}
                .mt-2 {{ margin-top: 8px; }}
                .mt-3 {{ margin-top: 12px; }}
                .pt-2 {{ padding-top: 8px; }}
                .pb-1 {{ padding-bottom: 4px; }}
            </style>
        </head>
        <body>
            <div class="receipt">
                <div class="text-center bold mt-2">{self.shop_name}</div>
                <div class="text-center mt-1">{self.address}</div>
                <div class="text-center mt-1">Phone: {self.phone}</div>
                <div class="text-center mt-1">GSTIN: {self.gstin}</div>
                <div class="text-center mt-1">State: {self.state_name} ({self.state_code})</div>
                <div class="border-bottom mt-2 pb-1"></div>
                
                <div class="mt-2">
                    <div>Invoice No : {invoice['invoice_number']}</div>
                    <div>Date       : {date_str}</div>
                </div>
                <div class="border-bottom mt-2 pb-1"></div>
                
                <div class="mt-2">
                    <div class="bold">
                        <span style="display: inline-block; width: 50%;">Item Name</span>
                        <span style="display: inline-block; width: 15%; text-align: right;">Qty</span>
                        <span style="display: inline-block; width: 17%; text-align: right;">Rate</span>
                        <span style="display: inline-block; width: 18%; text-align: right;">Amt</span>
                    </div>
                    <div class="border-bottom mt-1 pb-1"></div>
        """
        
        # Add items
        for item in items:
            name = item.get('product_name', f"Product #{item['product_id']}")
            if len(name) > 20:
                name = name[:17] + "..."
            html += f"""
                    <div class="mt-1">
                        <span style="display: inline-block; width: 50%;">{name}</span>
                        <span style="display: inline-block; width: 15%; text-align: right;">{item['quantity']}</span>
                        <span style="display: inline-block; width: 17%; text-align: right;" class="mono">₹{float(item['unit_price']):.2f}</span>
                        <span style="display: inline-block; width: 18%; text-align: right;" class="mono">₹{float(item['total']):.2f}</span>
                    </div>
            """
        
        html += f"""
                    <div class="border-bottom mt-2 pb-1"></div>
                    
                    <div class="mt-2">
                        <span style="display: inline-block; width: 70%;">Taxable Value</span>
                        <span style="display: inline-block; width: 30%; text-align: right;" class="mono">₹{float(invoice['subtotal']):.2f}</span>
                    </div>
                    
                    <div class="border-bottom mt-2 pb-1"></div>
        """
        
        # GST Breakdown
        for gst_rate, data in gst_breakdown.items():
            rate = float(gst_rate.replace('%', ''))
            if rate > 0:
                cgst_rate = rate / 2
                sgst_rate = rate / 2
                html += f"""
                    <div class="mt-1">
                        <span style="display: inline-block; width: 70%;">CGST @{cgst_rate:.1f}% ({rate}%)</span>
                        <span style="display: inline-block; width: 30%; text-align: right;" class="mono">₹{data['cgst']:.2f}</span>
                    </div>
                    <div class="mt-1">
                        <span style="display: inline-block; width: 70%;">SGST @{sgst_rate:.1f}% ({rate}%)</span>
                        <span style="display: inline-block; width: 30%; text-align: right;" class="mono">₹{data['sgst']:.2f}</span>
                    </div>
                """
        
        html += f"""
                    <div class="border-bottom mt-2 pb-1"></div>
                    
                    <div class="mt-2">
                        <span style="display: inline-block; width: 70%;">Total GST</span>
                        <span style="display: inline-block; width: 30%; text-align: right;" class="mono">₹{float(invoice['tax_amount']):.2f}</span>
                    </div>
                    
                    <div class="border-bottom mt-2 pb-1"></div>
                    
                    <div class="mt-2 bold">
                        <span style="display: inline-block; width: 70%;">Grand Total</span>
                        <span style="display: inline-block; width: 30%; text-align: right;" class="mono">₹{float(invoice['grand_total']):.2f}</span>
                    </div>
                    
                    <div class="border-bottom mt-2 pb-1"></div>
                    
                    <div class="mt-2">Payment Mode : {invoice['payment_method'].upper()}</div>
        """
        
        cash_received = float(payment.get('cash_received', 0))
        if cash_received > 0:
            html += f"""
                    <div class="mt-1">
                        <span style="display: inline-block; width: 70%;">Cash Received</span>
                        <span style="display: inline-block; width: 30%; text-align: right;" class="mono">₹{cash_received:.2f}</span>
                    </div>
            """
            change_due = cash_received - float(invoice['grand_total'])
            if change_due > 0:
                html += f"""
                    <div class="mt-1 bold">
                        <span style="display: inline-block; width: 70%;">Change Due</span>
                        <span style="display: inline-block; width: 30%; text-align: right;" class="mono">₹{change_due:.2f}</span>
                    </div>
                """
        
        html += f"""
                    <div class="border-bottom mt-2 pb-1"></div>
                    
                    <div class="text-center bold mt-3">Thank you! Visit Again 😊</div>
                </div>
            </div>
            
            <script>
                window.onload = function() {{
                    window.print();
                }};
            </script>
        </body>
        </html>
        """
        
        return html