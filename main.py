import os
import logging
import json
from datetime import datetime
from decimal import Decimal
from flask import Flask, jsonify, request, send_from_directory, redirect
from flask_cors import CORS
from flask.json.provider import DefaultJSONProvider

# --- IMPORT BACKEND MODULES  ---
from backend.database import DatabaseManager
from backend.auth import AuthManager
from backend.managers.inventory_manager import InventoryManager
from backend.managers.billing_manager import BillingManager
from backend.managers.user_manager import UserManager
from backend.managers.supplier_manager import SupplierManager
from backend.managers.report_manager import ReportManager
from backend.managers.dashboard_manager import DashboardManager
from backend.utils.receipt_generator import ReceiptGenerator

# --- CONFIGURATION ---
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger("RetailPro")

app = Flask(__name__, static_folder='web')
app.config['SECRET_KEY'] = "retailpro_production_key"
CORS(app)

# --- HELPER: JSON PROVIDER (FIXED)  ---
class CustomJSONProvider(DefaultJSONProvider):
    def default(self, obj):
        if isinstance(obj, Decimal):
            return float(obj)
        if isinstance(obj, datetime):
            return obj.isoformat()
        return super().default(obj)

app.json = CustomJSONProvider(app)

# --- INITIALIZE SYSTEM WITH ABSOLUTE PATH  ---
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
db_path = os.path.join(BASE_DIR, "data", "retailpro.db")
db = DatabaseManager(db_path)

# Initialize Managers
receipt_gen = ReceiptGenerator()
auth_mgr = AuthManager(db)
user_mgr = UserManager(db, auth_mgr)
inventory_mgr = InventoryManager(db)
billing_mgr = BillingManager(db)
supplier_mgr = SupplierManager(db)
report_mgr = ReportManager(db)
dashboard_mgr = DashboardManager(db)

# Ensure Export Directory exists 
EXPORT_DIR = os.path.join(BASE_DIR, "static", "exports", "invoices")
os.makedirs(EXPORT_DIR, exist_ok=True)

# --- 🌐 FRONTEND ROUTING (Fixes 404s and redirects)  ---

@app.route('/')
def index():
    return send_from_directory('web', 'index.html')

@app.route('/admin')
@app.route('/admin/')
def admin_root():
    return redirect('/admin/dashboard.html')

@app.route('/cashier')
@app.route('/cashier/')
def cashier_root():
    return redirect('/cashier/pos.html')

@app.route('/admin/<path:filename>')
def serve_admin_files(filename):
    return send_from_directory('web/admin', filename)

@app.route('/cashier/<path:filename>')
def serve_cashier_files(filename):
    return send_from_directory('web/cashier', filename)

@app.route('/js/<path:filename>')
def serve_js(filename):
    return send_from_directory('web/js', filename)

@app.route('/css/<path:filename>')
def serve_css(filename):
    return send_from_directory('web/css', filename)

@app.route('/shared/<path:filename>')
def serve_shared(filename):
    return send_from_directory('web/shared', filename)

# --- 🚀 API ROUTES (FIXED FOR FRONTEND COMPATIBILITY) ---

# 1. AUTHENTICATION [cite: 17, 28]
@app.route('/api/login', methods=['POST'])
def api_login():
    data = request.json
    result = auth_mgr.login(data.get('username'), data.get('password'))
    if result:
        return jsonify({"status": "success", "success": True, "user": result, "token": result.get('token')})
    return jsonify({"status": "error", "success": False, "error": "Invalid credentials"}), 401

# 2. DASHBOARD [cite: 17, 30]
@app.route('/api/dashboard/stats', methods=['GET'])
def api_dashboard_stats():
    stats = dashboard_mgr.get_dashboard_data()
    return jsonify({"status": "success", "success": True, "data": stats})

# 3. PRODUCTS (FIXED: Added POST for Add Product and aligned Search) [cite: 17, 31]
@app.route('/api/products', methods=['GET', 'POST'])
def api_products():
    if request.method == 'GET':
        products = inventory_mgr.search_products("", limit=100)
        return jsonify({"status": "success", "success": True, "data": products, "products": products})
    
    elif request.method == 'POST':
        try:
            # Matches AdminInventory.saveProduct in admin-inventory.js
            inventory_mgr.add_product(request.json, user_id=1)
            return jsonify({"status": "success", "success": True, "message": "Product saved successfully"})
        except Exception as e:
            return jsonify({"status": "error", "success": False, "message": str(e)}), 400

@app.route('/api/products/search', methods=['GET'])
def api_product_search():
    # Matches Auth.fetch(`/api/products/search?q=${query}`) in pos-core.js
    query = request.args.get('q', '')
    results = inventory_mgr.search_products(query)
    return jsonify({"status": "success", "success": True, "data": results, "products": results})

# 4. INVOICES & BILLING [cite: 17, 34]
@app.route('/api/invoices/create', methods=['POST'])
def api_create_invoice():
    try:
        data = request.json
        if not data:
            return jsonify({"success": False, "error": "No data received"}), 400
            
        # Cleanly extract and convert values
        items = data.get('items', [])
        pay_method = data.get('payment_method', 'cash')
        cash = Decimal(str(data.get('cash_received', 0) or 0))
        discount = Decimal(str(data.get('discount', 0) or 0))
        
        # DEBUG: Print the items to see what's being sent
        print(f"=== INVOICE CREATION REQUEST ===")
        print(f"Items: {items}")
        print(f"Payment method: {pay_method}")
        print(f"Cash received: {cash}")
        print(f"Discount: {discount}")
        
        result = billing_mgr.create_invoice(
            user_id=1, 
            items=items,
            payment_method=pay_method,
            cash_received=cash,
            invoice_discount=discount
        )
        
        return jsonify({
            "success": True,
            "status": "success",
            "data": result
        })
    except Exception as e:
        # Check your terminal for this line to find the exact bug
        print(f"!!! BILLING ERROR: {str(e)}")
        import traceback
        traceback.print_exc()  # This will show the full traceback
        return jsonify({"success": False, "error": str(e)}), 400

# 5. USERS [cite: 17, 26]
@app.route('/api/users', methods=['GET', 'POST'])
def api_users():
    if request.method == 'GET':
        users = user_mgr.get_all_users()
        return jsonify({"status": "success", "success": True, "data": users})
    elif request.method == 'POST':
        try:
            user_mgr.create_user(request.json, created_by=1)
            return jsonify({"status": "success", "success": True, "message": "User created"})
        except Exception as e:
            return jsonify({"status": "error", "success": False, "message": str(e)}), 400

# 6. SUPPLIERS [cite: 17, 25]
@app.route('/api/suppliers', methods=['GET', 'POST'])
def api_suppliers():
    if request.method == 'GET':
        suppliers = supplier_mgr.get_suppliers()
        return jsonify({"status": "success", "success": True, "data": suppliers})
    elif request.method == 'POST':
        try:
            supplier_mgr.add_supplier(request.json)
            return jsonify({"status": "success", "success": True, "message": "Supplier created"})
        except Exception as e:
            return jsonify({"status": "error", "success": False, "message": str(e)}), 400

# 7. SALES REPORT [cite: 17, 21]
@app.route('/api/reports/sales', methods=['GET'])
def api_sales_report():
    try:
        start = request.args.get('start', datetime.now().strftime('%Y-%m-%d'))
        end = request.args.get('end', datetime.now().strftime('%Y-%m-%d'))
        report = report_mgr.generate_sales_report(datetime.strptime(start, '%Y-%m-%d'), datetime.strptime(end, '%Y-%m-%d'))
        return jsonify({"status": "success", "success": True, "data": report})
    except Exception as e:
        return jsonify({"status": "error", "success": False, "error": str(e)}), 400

# 8. TAX REPORT
@app.route('/api/reports/tax', methods=['GET'])
def api_tax_report():
    try:
        start = request.args.get('start', datetime.now().strftime('%Y-%m-%d'))
        end = request.args.get('end', datetime.now().strftime('%Y-%m-%d'))
        report = report_mgr.generate_tax_report(datetime.strptime(start, '%Y-%m-%d'), datetime.strptime(end, '%Y-%m-%d'))
        return jsonify({"status": "success", "success": True, "data": report})
    except Exception as e:
        return jsonify({"status": "error", "success": False, "error": str(e)}), 400

# 9. INVENTORY REPORT
@app.route('/api/reports/inventory', methods=['GET'])
def api_inventory_report():
    try:
        report = report_mgr.generate_inventory_report()
        return jsonify({"status": "success", "success": True, "data": report})
    except Exception as e:
        return jsonify({"status": "error", "success": False, "error": str(e)}), 400

# 10. GET ALL INVOICES
@app.route('/api/invoices', methods=['GET'])
def api_get_invoices():
    try:
        # Get recent invoices
        result = db.fetch_all(
            """
            SELECT i.*, u.full_name as cashier_name 
            FROM invoices i 
            LEFT JOIN users u ON i.user_id = u.id 
            ORDER BY i.invoice_date DESC 
            LIMIT 50
            """
        )
        
        # Convert to list of dicts
        invoices = [dict(row) for row in result] if result else []
        
        return jsonify({
            "success": True,
            "status": "success",
            "data": invoices,
            "count": len(invoices)
        })
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 400

# 11. GET SINGLE INVOICE DETAILS
@app.route('/api/invoices/<int:invoice_id>', methods=['GET'])
def api_get_invoice(invoice_id):
    try:
        # Get invoice details using the billing manager
        invoice_details = billing_mgr.get_invoice_details(invoice_id)
        
        if invoice_details:
            return jsonify({
                "success": True,
                "status": "success",
                "data": invoice_details
            })
        else:
            return jsonify({"success": False, "error": "Invoice not found"}), 404
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 400

# 12. DAILY SALES REPORT
@app.route('/api/reports/daily-sales', methods=['GET'])
def api_daily_sales():
    try:
        date_str = request.args.get('date', datetime.now().strftime('%Y-%m-%d'))
        date = datetime.strptime(date_str, '%Y-%m-%d')
        result = billing_mgr.get_daily_sales(date)
        return jsonify({"status": "success", "success": True, "data": result})
    except Exception as e:
        return jsonify({"status": "error", "success": False, "error": str(e)}), 400

# 13. TOP PRODUCTS REPORT
@app.route('/api/reports/top-products', methods=['GET'])
def api_top_products():
    try:
        start = request.args.get('start', datetime.now().strftime('%Y-%m-%d'))
        end = request.args.get('end', datetime.now().strftime('%Y-%m-%d'))
        
        # Query for top selling products
        result = db.fetch_all(
            """
            SELECT 
                p.name as product_name,
                SUM(ii.quantity) as total_quantity,
                SUM(ii.total) as total_amount
            FROM invoice_items ii
            JOIN invoices i ON ii.invoice_id = i.id
            JOIN products p ON ii.product_id = p.id
            WHERE DATE(i.invoice_date) BETWEEN ? AND ?
            GROUP BY ii.product_id
            ORDER BY total_quantity DESC
            LIMIT 10
            """,
            (start, end)
        )
        
        products = [dict(row) for row in result] if result else []
        return jsonify({"status": "success", "success": True, "data": products})
    except Exception as e:
        return jsonify({"status": "error", "success": False, "error": str(e)}), 400
@app.route('/api/invoices/<int:invoice_id>/receipt', methods=['GET'])
def api_get_receipt(invoice_id):
    try:
        # Get invoice details
        invoice_details = billing_mgr.get_invoice_details(invoice_id)
        if not invoice_details:
            return jsonify({"success": False, "error": "Invoice not found"}), 404
        
        # Get payment info
        invoice = invoice_details['invoice']
        items = invoice_details['items']
        
        # Generate receipt
        receipt_html = receipt_gen.generate_html_receipt(
            invoice_data=invoice,
            items_data=items,
            payment_data={
                'cash_received': invoice.get('cash_received', invoice['grand_total']),
                'change_amount': invoice.get('change_amount', 0)
            }
        )
        
        # Return as HTML
        from flask import make_response
        response = make_response(receipt_html)
        response.headers['Content-Type'] = 'text/html'
        return response
        
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 400

# Final Catch-all for files in web root 
@app.route('/<path:filename>')
def serve_root_files(filename):
    return send_from_directory('web', filename)

@app.route('/api/products/<int:product_id>/stock', methods=['PUT'])
def api_update_stock(product_id):
    try:
        data = request.json
        new_stock = int(data.get('new_stock', 0))
        reason = data.get('reason', 'Manual adjustment')
        user_id = data.get('user_id', 1)
        
        # Update stock in database
        db.execute_query(
            "UPDATE products SET stock_quantity = ? WHERE id = ?",
            (new_stock, product_id)
        )
        
        # Log stock transaction
        db.insert_and_get_id('stock_transactions', {
            'product_id': product_id,
            'transaction_type': 'adjustment',
            'quantity': new_stock - get_current_stock(product_id),  # Calculate difference
            'previous_stock': get_current_stock(product_id),
            'new_stock': new_stock,
            'reference_id': None,
            'notes': reason,
            'user_id': user_id
        })
        
        return jsonify({
            "status": "success",
            "success": True,
            "message": f"Stock updated to {new_stock}"
        })
    except Exception as e:
        return jsonify({"status": "error", "success": False, "error": str(e)}), 400

def get_current_stock(product_id):
    result = db.fetch_one("SELECT stock_quantity FROM products WHERE id = ?", (product_id,))
    return result['stock_quantity'] if result else 0

if __name__ == '__main__':
    print(f"\n🚀 RetailPro Server Active at http://127.0.0.1:5000")
    print(f"📊 Admin Panel: http://127.0.0.1:5000/admin/dashboard.html")
    print(f"🛒 POS Interface: http://127.0.0.1:5000/cashier/pos.html")
    print(f"📋 Invoice Viewer: http://127.0.0.1:5000/admin/invoices.html")
    print(f"📈 Reports: http://127.0.0.1:5000/admin/reports.html")
    app.run(host='0.0.0.0', port=5000, debug=True)