from datetime import datetime, timedelta
from decimal import Decimal
from typing import Dict, Any, List

class DashboardManager:
    def __init__(self, db_manager):
        self.db = db_manager
    
    def get_dashboard_data(self) -> Dict[str, Any]:
        today = datetime.now()
        yesterday = today - timedelta(days=1)
        week_start = today - timedelta(days=today.weekday())
        month_start = today.replace(day=1)
        
        today_sales = self._get_sales_for_date(today)
        yesterday_sales = self._get_sales_for_date(yesterday)
        week_sales = self._get_sales_for_period(week_start, today)
        month_sales = self._get_sales_for_period(month_start, today)
        
        low_stock_products = self._get_low_stock_products()
        recent_transactions = self._get_recent_transactions()
        top_products = self._get_top_products(limit=5)
        sales_trend = self._get_sales_trend(days=7)
        
        return {
            'today_sales': today_sales,
            'yesterday_sales': yesterday_sales,
            'week_sales': week_sales,
            'month_sales': month_sales,
            'growth_rate': self._calculate_growth_rate(today_sales, yesterday_sales),
            'low_stock_count': len(low_stock_products),
            'low_stock_products': low_stock_products[:5],
            'recent_transactions': recent_transactions,
            'top_products': top_products,
            'sales_trend': sales_trend,
            'inventory_summary': self._get_inventory_summary()
        }
    
    def _get_sales_for_date(self, date: datetime) -> Dict[str, Any]:
        date_str = date.strftime("%Y-%m-%d")
        
        result = self.db.fetch_one(
            """
            SELECT 
                COUNT(*) as transactions,
                SUM(grand_total) as total_sales,
                SUM(tax_amount) as total_tax,
                AVG(grand_total) as avg_transaction
            FROM invoices
            WHERE DATE(invoice_date) = ?
            """,
            (date_str,)
        )
        
        if result and result['transactions']:
            return {
                'transactions': result['transactions'],
                'total_sales': result['total_sales'] or Decimal('0'),
                'total_tax': result['total_tax'] or Decimal('0'),
                'avg_transaction': result['avg_transaction'] or Decimal('0')
            }
        
        return {'transactions': 0, 'total_sales': Decimal('0'), 'total_tax': Decimal('0'), 'avg_transaction': Decimal('0')}
    
    def _get_sales_for_period(self, start_date: datetime, end_date: datetime) -> Dict[str, Any]:
        start_str = start_date.strftime("%Y-%m-%d")
        end_str = end_date.strftime("%Y-%m-%d")
        
        result = self.db.fetch_one(
            """
            SELECT 
                COUNT(*) as transactions,
                SUM(grand_total) as total_sales,
                SUM(tax_amount) as total_tax
            FROM invoices
            WHERE invoice_date BETWEEN ? AND ?
            """,
            (start_str, end_str)
        )
        
        if result and result['transactions']:
            return {
                'transactions': result['transactions'],
                'total_sales': result['total_sales'] or Decimal('0'),
                'total_tax': result['total_tax'] or Decimal('0')
            }
        
        return {'transactions': 0, 'total_sales': Decimal('0'), 'total_tax': Decimal('0')}
    
    def _calculate_growth_rate(self, today: Dict[str, Any], yesterday: Dict[str, Any]) -> float:
        if yesterday['total_sales'] == 0:
            return 100.0 if today['total_sales'] > 0 else 0.0
        
        growth = ((today['total_sales'] - yesterday['total_sales']) / yesterday['total_sales']) * 100
        return float(growth)
    
    def _get_low_stock_products(self) -> List[Dict[str, Any]]:
        products = self.db.fetch_all(
            """
            SELECT name, stock_quantity, min_stock
            FROM products
            WHERE stock_quantity <= min_stock
            ORDER BY stock_quantity ASC
            LIMIT 10
            """
        )
        
        return [dict(product) for product in products]
    
    def _get_recent_transactions(self, limit: int = 10) -> List[Dict[str, Any]]:
        transactions = self.db.fetch_all(
            """
            SELECT 
                i.invoice_number,
                i.grand_total,
                i.payment_method,
                i.invoice_date,
                u.full_name as cashier_name
            FROM invoices i
            JOIN users u ON i.user_id = u.id
            ORDER BY i.invoice_date DESC
            LIMIT ?
            """,
            (limit,)
        )
        
        return [dict(trans) for trans in transactions]
    
    def _get_top_products(self, limit: int = 5) -> List[Dict[str, Any]]:
        products = self.db.fetch_all(
            """
            SELECT 
                p.name,
                SUM(ii.quantity) as total_sold,
                SUM(ii.total) as total_revenue
            FROM invoice_items ii
            JOIN products p ON ii.product_id = p.id
            JOIN invoices i ON ii.invoice_id = i.id
            WHERE i.invoice_date >= date('now', '-30 days')
            GROUP BY p.id
            ORDER BY total_revenue DESC
            LIMIT ?
            """,
            (limit,)
        )
        
        return [dict(product) for product in products]
    
    def _get_sales_trend(self, days: int = 7) -> List[Dict[str, Any]]:
        trend_data = []
        
        for i in range(days):
            date = datetime.now() - timedelta(days=i)
            date_str = date.strftime("%Y-%m-%d")
            
            result = self.db.fetch_one(
                """
                SELECT 
                    DATE(invoice_date) as date,
                    COUNT(*) as transactions,
                    SUM(grand_total) as total_sales
                FROM invoices
                WHERE DATE(invoice_date) = ?
                GROUP BY DATE(invoice_date)
                """,
                (date_str,)
            )
            
            if result:
                trend_data.append({
                    'date': date_str,
                    'transactions': result['transactions'],
                    'total_sales': result['total_sales'] or Decimal('0')
                })
            else:
                trend_data.append({
                    'date': date_str,
                    'transactions': 0,
                    'total_sales': Decimal('0')
                })
        
        return list(reversed(trend_data))
    
    def _get_inventory_summary(self) -> Dict[str, Any]:
        summary = self.db.fetch_one(
            """
            SELECT 
                COUNT(*) as total_products,
                SUM(stock_quantity) as total_stock,
                SUM(CASE WHEN stock_quantity <= min_stock THEN 1 ELSE 0 END) as low_stock_items,
                SUM(stock_quantity * purchase_price) as total_investment
            FROM products
            """
        )
        
        return dict(summary) if summary else {
            'total_products': 0,
            'total_stock': 0,
            'low_stock_items': 0,
            'total_investment': Decimal('0')
        }