import qrcode
import barcode
from barcode.writer import ImageWriter
import os
from typing import Optional
from PIL import Image
import io
import time

class BarcodeDriver:
    def __init__(self):
        self.barcode_types = {
            'code128': barcode.get_barcode_class('code128'),
            'code39': barcode.get_barcode_class('code39'),
            'ean13': barcode.get_barcode_class('ean13'),
            'ean8': barcode.get_barcode_class('ean8')
        }
    
    def generate_barcode_image(self, data: str, barcode_type: str = 'code128') -> Optional[bytes]:
        if barcode_type not in self.barcode_types:
            barcode_type = 'code128'
        
        try:
            barcode_class = self.barcode_types[barcode_type]
            barcode_obj = barcode_class(data, writer=ImageWriter())
            
            buffer = io.BytesIO()
            barcode_obj.write(buffer)
            buffer.seek(0)
            
            return buffer.getvalue()
        except Exception:
            return None
    
    def generate_qr_code(self, data: str) -> Optional[bytes]:
        try:
            qr = qrcode.QRCode(
                version=1,
                error_correction=qrcode.constants.ERROR_CORRECT_L,
                box_size=10,
                border=4,
            )
            qr.add_data(data)
            qr.make(fit=True)
            
            img = qr.make_image(fill_color="black", back_color="white")
            
            buffer = io.BytesIO()
            img.save(buffer, format='PNG')
            buffer.seek(0)
            
            return buffer.getvalue()
        except Exception:
            return None
    
    def save_barcode_to_file(self, data: str, filename: str, barcode_type: str = 'code128') -> Optional[str]:
        image_data = self.generate_barcode_image(data, barcode_type)
        
        if not image_data:
            return None
        
        export_dir = "exports/barcodes"
        os.makedirs(export_dir, exist_ok=True)
        
        filepath = os.path.join(export_dir, f"{filename}.png")
        
        with open(filepath, 'wb') as f:
            f.write(image_data)
        
        return filepath
    
    def save_qr_to_file(self, data: str, filename: str) -> Optional[str]:
        image_data = self.generate_qr_code(data)
        
        if not image_data:
            return None
        
        export_dir = "exports/barcodes"
        os.makedirs(export_dir, exist_ok=True)
        
        filepath = os.path.join(export_dir, f"{filename}.png")
        
        with open(filepath, 'wb') as f:
            f.write(image_data)
        
        return filepath
    
    def generate_product_barcode(self, product_id: int, product_name: str) -> str:
        import random
        import string
        
        
        timestamp = str(int(time.time()))[-6:] 
        random_part = ''.join(random.choices(string.digits, k=4))
        barcode_data = f"P{product_id:06d}{timestamp}{random_part}"
        
        return barcode_data[:12].ljust(12, '0')