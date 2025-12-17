from typing import List, Dict, Any, Optional
from ..auth import AuthManager

class UserManager:
    def __init__(self, db_manager, auth_manager: AuthManager):
        self.db = db_manager
        self.auth = auth_manager
    
    def create_user(self, user_data: Dict[str, Any], created_by: int) -> int:
        required_fields = ['username', 'full_name', 'role']
        
        for field in required_fields:
            if field not in user_data:
                raise ValueError(f"Missing required field: {field}")
        
        if user_data['role'] not in ['admin', 'cashier']:
            raise ValueError("Role must be either 'admin' or 'cashier'")
        
        existing = self.db.fetch_one(
            "SELECT id FROM users WHERE username = ?",
            (user_data['username'],)
        )
        
        if existing:
            raise ValueError("Username already exists")
        
        password = user_data.get('password', '123456')
        hashed_password = self.auth.hash_password(password)
        
        user_data['password_hash'] = hashed_password
        del user_data['password']
        
        return self.db.insert_and_get_id('users', user_data)
    
    def update_user(self, user_id: int, user_data: Dict[str, Any]) -> bool:
        if 'password' in user_data:
            hashed_password = self.auth.hash_password(user_data['password'])
            user_data['password_hash'] = hashed_password
            del user_data['password']
        
        if not user_data:
            return False
        
        set_clause = ', '.join([f"{key} = ?" for key in user_data.keys()])
        values = list(user_data.values())
        values.append(user_id)
        
        query = f"UPDATE users SET {set_clause} WHERE id = ?"
        
        self.db.execute_query(query, tuple(values))
        return True
    
    def get_all_users(self) -> List[Dict[str, Any]]:
        users = self.db.fetch_all(
            "SELECT id, username, full_name, role, is_active, created_at, last_login FROM users ORDER BY created_at DESC"
        )
        
        return [dict(user) for user in users]
    
    def toggle_user_status(self, user_id: int) -> bool:
        current = self.db.fetch_one(
            "SELECT is_active FROM users WHERE id = ?",
            (user_id,)
        )
        
        if not current:
            return False
        
        new_status = 0 if current['is_active'] else 1
        
        self.db.execute_query(
            "UPDATE users SET is_active = ? WHERE id = ?",
            (new_status, user_id)
        )
        
        return True
    
    def get_user_activity(self, user_id: int, days: int = 7) -> List[Dict[str, Any]]:
        from datetime import datetime, timedelta
        
        start_date = datetime.now() - timedelta(days=days)
        
        invoices = self.db.fetch_all(
            """
            SELECT invoice_number, grand_total, invoice_date
            FROM invoices
            WHERE user_id = ? AND invoice_date >= ?
            ORDER BY invoice_date DESC
            """,
            (user_id, start_date.strftime("%Y-%m-%d"))
        )
        
        return [dict(invoice) for invoice in invoices]
    
    def get_user_statistics(self, user_id: int) -> Dict[str, Any]:
        today = datetime.now().strftime("%Y-%m-%d")
        
        daily_stats = self.db.fetch_one(
            """
            SELECT 
                COUNT(*) as today_transactions,
                SUM(grand_total) as today_sales
            FROM invoices
            WHERE user_id = ? AND DATE(invoice_date) = ?
            """,
            (user_id, today)
        )
        
        total_stats = self.db.fetch_one(
            """
            SELECT 
                COUNT(*) as total_transactions,
                SUM(grand_total) as total_sales
            FROM invoices
            WHERE user_id = ?
            """,
            (user_id,)
        )
        
        return {
            'today': dict(daily_stats) if daily_stats else {'today_transactions': 0, 'today_sales': Decimal('0')},
            'total': dict(total_stats) if total_stats else {'total_transactions': 0, 'total_sales': Decimal('0')}
        }