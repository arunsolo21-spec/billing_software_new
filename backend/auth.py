import hashlib
import secrets
import time
from datetime import datetime, timedelta
from typing import Optional, Dict, Any

class AuthManager:
    def __init__(self, db_manager):
        self.db = db_manager
        self.sessions = {}
    
    def hash_password(self, password: str) -> str:
        return hashlib.sha256(password.encode()).hexdigest()
    
    def verify_password(self, password: str, hashed: str) -> bool:
        return self.hash_password(password) == hashed
    
    def login(self, username: str, password: str) -> Optional[Dict[str, Any]]:
        user = self.db.fetch_one(
            "SELECT id, username, password_hash, full_name, role, is_active FROM users WHERE username = ?",
            (username,)
        )
        
        if not user:
            return None
        
        if not user['is_active']:
            return None
        
        if not self.verify_password(password, user['password_hash']):
            return None
        
        session_token = secrets.token_hex(32)
        session_expiry = datetime.now() + timedelta(hours=8)
        
        self.sessions[session_token] = {
            'user_id': user['id'],
            'username': user['username'],
            'role': user['role'],
            'full_name': user['full_name'],
            'expiry': session_expiry
        }
        
        self.db.execute_query(
            "UPDATE users SET last_login = CURRENT_TIMESTAMP WHERE id = ?",
            (user['id'],)
        )
        
        return {
            'token': session_token,
            'user_id': user['id'],
            'username': user['username'],
            'role': user['role'],
            'full_name': user['full_name']
        }
    
    def validate_session(self, token: str) -> Optional[Dict[str, Any]]:
        if token not in self.sessions:
            return None
        
        session = self.sessions[token]
        
        if datetime.now() > session['expiry']:
            del self.sessions[token]
            return None
        
        return session
    
    def logout(self, token: str):
        if token in self.sessions:
            del self.sessions[token]
    
    def change_password(self, user_id: int, old_password: str, new_password: str) -> bool:
        user = self.db.fetch_one(
            "SELECT password_hash FROM users WHERE id = ?",
            (user_id,)
        )
        
        if not user:
            return False
        
        if not self.verify_password(old_password, user['password_hash']):
            return False
        
        new_hash = self.hash_password(new_password)
        
        self.db.execute_query(
            "UPDATE users SET password_hash = ? WHERE id = ?",
            (new_hash, user_id)
        )
        
        return True
    
    def get_all_sessions(self):
        return list(self.sessions.values())