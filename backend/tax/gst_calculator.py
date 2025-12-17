from decimal import Decimal, ROUND_HALF_UP
import json

class GSTCalculator:
    def __init__(self):
        self.tax_rates = {
            'exempt': Decimal('0'),
            '5': Decimal('5'),
            '12': Decimal('12'),
            '18': Decimal('18'),
            '28': Decimal('28')
        }
    
    def calculate_gst(self, amount: Decimal, gst_rate: Decimal, 
                     is_composite: bool = False, state_code: str = '29') -> dict:
        if gst_rate == 0:
            return {
                'cgst': Decimal('0'),
                'sgst': Decimal('0'),
                'igst': Decimal('0'),
                'total_tax': Decimal('0'),
                'total_with_tax': amount
            }
        
        if is_composite:
            tax_amount = (amount * gst_rate) / (100 + gst_rate)
            tax_amount = tax_amount.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
            
            cgst = tax_amount / 2
            sgst = tax_amount / 2
            
            return {
                'cgst': cgst.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP),
                'sgst': sgst.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP),
                'igst': Decimal('0'),
                'total_tax': tax_amount,
                'total_with_tax': amount
            }
        else:
            tax_amount = (amount * gst_rate) / 100
            tax_amount = tax_amount.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
            
            cgst = tax_amount / 2
            sgst = tax_amount / 2
            
            total_with_tax = amount + tax_amount
            
            return {
                'cgst': cgst.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP),
                'sgst': sgst.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP),
                'igst': Decimal('0'),
                'total_tax': tax_amount,
                'total_with_tax': total_with_tax.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
            }
    
    def calculate_item_total(self, unit_price: Decimal, quantity: int, 
                           discount_percent: Decimal = Decimal('0'), 
                           gst_rate: Decimal = Decimal('0')) -> dict:
        subtotal = unit_price * quantity
        
        if discount_percent > 0:
            discount_amount = (subtotal * discount_percent) / 100
            discount_amount = discount_amount.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
            taxable_amount = subtotal - discount_amount
        else:
            discount_amount = Decimal('0')
            taxable_amount = subtotal
        
        tax_details = self.calculate_gst(taxable_amount, gst_rate)
        
        return {
            'subtotal': subtotal.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP),
            'discount_amount': discount_amount,
            'taxable_amount': taxable_amount.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP),
            'tax_amount': tax_details['total_tax'],
            'total': tax_details['total_with_tax'],
            'cgst': tax_details['cgst'],
            'sgst': tax_details['sgst']
        }
    
    def calculate_invoice_totals(self, items: list) -> dict:
        invoice_subtotal = Decimal('0')
        invoice_discount = Decimal('0')
        invoice_taxable = Decimal('0')
        invoice_tax = Decimal('0')
        invoice_total = Decimal('0')
        invoice_cgst = Decimal('0')
        invoice_sgst = Decimal('0')
        
        for item in items:
            invoice_subtotal += item.get('subtotal', Decimal('0'))
            invoice_discount += item.get('discount_amount', Decimal('0'))
            invoice_taxable += item.get('taxable_amount', Decimal('0'))
            invoice_tax += item.get('tax_amount', Decimal('0'))
            invoice_total += item.get('total', Decimal('0'))
            invoice_cgst += item.get('cgst', Decimal('0'))
            invoice_sgst += item.get('sgst', Decimal('0'))
        
        return {
            'subtotal': invoice_subtotal.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP),
            'discount_total': invoice_discount.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP),
            'taxable_total': invoice_taxable.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP),
            'tax_total': invoice_tax.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP),
            'grand_total': invoice_total.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP),
            'cgst_total': invoice_cgst.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP),
            'sgst_total': invoice_sgst.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
        }