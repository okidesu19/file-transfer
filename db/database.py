"""
Database module for File Transfer Server
Handles SQLite database operations
"""
import sqlite3
import os
import hashlib
import secrets
import time
from datetime import datetime, timedelta
from typing import Optional, Dict, Any, List, Tuple
from contextlib import contextmanager

# Database path
DB_PATH = os.path.join(os.path.dirname(__file__), 'filetransfer.db')
SCHEMA_PATH = os.path.join(os.path.dirname(__file__), 'schema.sql')


class Database:
    """Database manager for SQLite operations"""
    
    def __init__(self, db_path: str = None):
        self.db_path = db_path or DB_PATH
        self._init_database()
    
    def _init_database(self):
        """Initialize database with schema"""
        # Create database directory if not exists
        os.makedirs(os.path.dirname(self.db_path), exist_ok=True)
        
        # Check if database exists
        db_exists = os.path.exists(self.db_path)
        
        if not db_exists:
            # Create new database and apply schema
            conn = sqlite3.connect(self.db_path)
            with open(SCHEMA_PATH, 'r') as f:
                schema = f.read()
            conn.executescript(schema)
            conn.commit()
            conn.close()
            print(f"✅ Database created at {self.db_path}")
        else:
            print(f"✅ Database connected at {self.db_path}")
    
    @contextmanager
    def get_connection(self):
        """Get database connection with context manager"""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA journal_mode=WAL")
        conn.execute("PRAGMA foreign_keys=ON")
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()
    
    def execute(self, query: str, params: tuple = None) -> List[sqlite3.Row]:
        """Execute a query and return results"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            if params:
                cursor.execute(query, params)
            else:
                cursor.execute(query)
            return cursor.fetchall()
    
    def execute_one(self, query: str, params: tuple = None) -> Optional[sqlite3.Row]:
        """Execute a query and return single result"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            if params:
                cursor.execute(query, params)
            else:
                cursor.execute(query)
            return cursor.fetchone()
    
    def execute_insert(self, query: str, params: tuple = None) -> int:
        """Execute insert and return last row id"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            if params:
                cursor.execute(query, params)
            else:
                cursor.execute(query)
            return cursor.lastrowid
    
    def execute_update(self, query: str, params: tuple = None) -> int:
        """Execute update and return affected rows"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            if params:
                cursor.execute(query, params)
            else:
                cursor.execute(query)
            return cursor.rowcount


class UserDB:
    """User database operations"""
    
    def __init__(self, db: Database):
        self.db = db
    
    def create_user(self, username: str, email: str, password: str, role: str = 'user') -> Dict[str, Any]:
        """Create a new user"""
        # Check if username exists
        existing = self.db.execute_one("SELECT id FROM users WHERE username = ?", (username,))
        if existing:
            return {'success': False, 'error': 'Username already exists'}
        
        # Check if email exists
        existing = self.db.execute_one("SELECT id FROM users WHERE email = ?", (email,))
        if existing:
            return {'success': False, 'error': 'Email already exists'}
        
        # Hash password
        salt = secrets.token_hex(32)
        password_hash = self._hash_password(password, salt)
        
        try:
            user_id = self.db.execute_insert(
                "INSERT INTO users (username, email, password_hash, salt, role) VALUES (?, ?, ?, ?, ?)",
                (username, email, password_hash, salt, role)
            )
            return {'success': True, 'user_id': user_id}
        except Exception as e:
            return {'success': False, 'error': str(e)}
    
    def authenticate(self, username: str, password: str, ip_address: str = None) -> Dict[str, Any]:
        """Authenticate user"""
        user = self.db.execute_one(
            "SELECT id, username, password_hash, salt, role, is_active, login_attempts, locked_until FROM users WHERE username = ?",
            (username,)
        )
        
        if not user:
            return {'success': False, 'error': 'Invalid username or password'}
        
        # Check if account is locked
        if user['locked_until']:
            try:
                locked_until = datetime.fromisoformat(user['locked_until'])
                if datetime.now() < locked_until:
                    return {'success': False, 'error': 'Account is locked. Try again later.'}
                else:
                    # Unlock account
                    self.db.execute_update(
                        "UPDATE users SET login_attempts = 0, locked_until = NULL WHERE id = ?",
                        (user['id'],)
                    )
            except (ValueError, TypeError):
                # Invalid locked_until format, unlock account
                self.db.execute_update(
                    "UPDATE users SET login_attempts = 0, locked_until = NULL WHERE id = ?",
                    (user['id'],)
                )
        
        # Check if account is active
        if not user['is_active']:
            return {'success': False, 'error': 'Account is disabled'}
        
        # Verify password
        password_hash = self._hash_password(password, user['salt'])
        if password_hash != user['password_hash']:
            # Increment login attempts
            attempts = user['login_attempts'] + 1
            self.db.execute_update(
                "UPDATE users SET login_attempts = ? WHERE id = ?",
                (attempts, user['id'])
            )
            
            # Lock account if too many attempts
            if attempts >= 5:
                lockout_duration = self.get_setting('lockout_duration', '900')
                try:
                    lockout_seconds = int(lockout_duration)
                except (ValueError, TypeError):
                    lockout_seconds = 900
                locked_until = datetime.now() + timedelta(seconds=lockout_seconds)
                self.db.execute_update(
                    "UPDATE users SET locked_until = ? WHERE id = ?",
                    (locked_until.isoformat(), user['id'])
                )
                return {'success': False, 'error': 'Account locked due to too many failed attempts'}
            
            return {'success': False, 'error': 'Invalid username or password'}
        
        # Reset login attempts on successful login
        self.db.execute_update(
            "UPDATE users SET login_attempts = 0, last_login = CURRENT_TIMESTAMP WHERE id = ?",
            (user['id'],)
        )
        
        return {
            'success': True,
            'user_id': user['id'],
            'username': user['username'],
            'role': user['role']
        }
    
    def get_user(self, user_id: int) -> Optional[Dict[str, Any]]:
        """Get user by ID"""
        user = self.db.execute_one(
            "SELECT id, username, email, role, is_active, created_at, last_login FROM users WHERE id = ?",
            (user_id,)
        )
        if user:
            return dict(user)
        return None
    
    def get_all_users(self) -> List[Dict[str, Any]]:
        """Get all users"""
        users = self.db.execute(
            "SELECT id, username, email, role, is_active, created_at, last_login FROM users ORDER BY created_at DESC"
        )
        return [dict(u) for u in users]
    
    def update_user(self, user_id: int, **kwargs) -> Dict[str, Any]:
        """Update user information"""
        allowed_fields = ['email', 'role', 'is_active']
        updates = []
        params = []
        
        for key, value in kwargs.items():
            if key in allowed_fields:
                updates.append(f"{key} = ?")
                params.append(value)
        
        if not updates:
            return {'success': False, 'error': 'No valid fields to update'}
        
        params.append(user_id)
        query = f"UPDATE users SET {', '.join(updates)} WHERE id = ?"
        
        try:
            self.db.execute_update(query, tuple(params))
            return {'success': True}
        except Exception as e:
            return {'success': False, 'error': str(e)}
    
    def delete_user(self, user_id: int) -> Dict[str, Any]:
        """Delete user"""
        try:
            self.db.execute_update("DELETE FROM users WHERE id = ?", (user_id,))
            return {'success': True}
        except Exception as e:
            return {'success': False, 'error': str(e)}
    
    def change_password(self, user_id: int, old_password: str, new_password: str) -> Dict[str, Any]:
        """Change user password"""
        user = self.db.execute_one(
            "SELECT password_hash, salt FROM users WHERE id = ?",
            (user_id,)
        )
        
        if not user:
            return {'success': False, 'error': 'User not found'}
        
        # Verify old password
        old_hash = self._hash_password(old_password, user['salt'])
        if old_hash != user['password_hash']:
            return {'success': False, 'error': 'Current password is incorrect'}
        
        # Hash new password
        new_salt = secrets.token_hex(32)
        new_hash = self._hash_password(new_password, new_salt)
        
        try:
            self.db.execute_update(
                "UPDATE users SET password_hash = ?, salt = ? WHERE id = ?",
                (new_hash, new_salt, user_id)
            )
            return {'success': True}
        except Exception as e:
            return {'success': False, 'error': str(e)}
    
    def _hash_password(self, password: str, salt: str) -> str:
        """Hash password with salt"""
        return hashlib.sha256((password + salt).encode()).hexdigest()
    
    def get_setting(self, key: str, default: str = None) -> Optional[str]:
        """Get setting value"""
        result = self.db.execute_one("SELECT value FROM settings WHERE key = ?", (key,))
        if result:
            return result['value']
        return default


class SessionDB:
    """Session database operations"""
    
    def __init__(self, db: Database):
        self.db = db
    
    def create_session(self, user_id: int, ip_address: str = None, user_agent: str = None) -> str:
        """Create a new session"""
        session_token = secrets.token_urlsafe(64)
        timeout = self.db.execute_one("SELECT value FROM settings WHERE key = 'session_timeout'")
        timeout_seconds = 86400  # Default 24 hours
        if timeout and timeout['value']:
            try:
                timeout_seconds = int(timeout['value'])
            except (ValueError, TypeError):
                timeout_seconds = 86400
        expires_at = datetime.now() + timedelta(seconds=timeout_seconds)
        
        self.db.execute_insert(
            "INSERT INTO sessions (user_id, session_token, ip_address, user_agent, expires_at) VALUES (?, ?, ?, ?, ?)",
            (user_id, session_token, ip_address, user_agent, expires_at.isoformat())
        )
        
        return session_token
    
    def get_session(self, session_token: str) -> Optional[Dict[str, Any]]:
        """Get session by token"""
        session = self.db.execute_one(
            """SELECT s.*, u.username, u.role, u.is_active 
               FROM sessions s 
               JOIN users u ON s.user_id = u.id 
               WHERE s.session_token = ? AND s.expires_at > CURRENT_TIMESTAMP""",
            (session_token,)
        )
        
        if session:
            return dict(session)
        return None
    
    def delete_session(self, session_token: str) -> bool:
        """Delete session"""
        try:
            self.db.execute_update("DELETE FROM sessions WHERE session_token = ?", (session_token,))
            return True
        except Exception:
            return False
    
    def clean_expired_sessions(self) -> int:
        """Clean expired sessions"""
        return self.db.execute_update("DELETE FROM sessions WHERE expires_at <= CURRENT_TIMESTAMP")


class FileDB:
    """File database operations"""
    
    def __init__(self, db: Database):
        self.db = db
    
    def add_file(self, user_id: int, filename: str, original_filename: str, filepath: str,
                 file_size: int, file_type: str = None, file_extension: str = None,
                 mime_type: str = None, checksum: str = None) -> int:
        """Add file record"""
        return self.db.execute_insert(
            """INSERT INTO files (user_id, filename, original_filename, filepath, file_size, 
               file_type, file_extension, mime_type, checksum) 
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (user_id, filename, original_filename, filepath, file_size, file_type, file_extension, mime_type, checksum)
        )
    
    def get_file(self, file_id: int) -> Optional[Dict[str, Any]]:
        """Get file by ID"""
        file = self.db.execute_one("SELECT * FROM files WHERE id = ?", (file_id,))
        if file:
            return dict(file)
        return None
    
    def get_file_by_path(self, filepath: str) -> Optional[Dict[str, Any]]:
        """Get file by path"""
        file = self.db.execute_one("SELECT * FROM files WHERE filepath = ?", (filepath,))
        if file:
            return dict(file)
        return None
    
    def get_user_files(self, user_id: int, limit: int = 100, offset: int = 0) -> List[Dict[str, Any]]:
        """Get files uploaded by user"""
        files = self.db.execute(
            "SELECT * FROM files WHERE user_id = ? ORDER BY created_at DESC LIMIT ? OFFSET ?",
            (user_id, limit, offset)
        )
        return [dict(f) for f in files]
    
    def get_all_files(self, limit: int = 100, offset: int = 0) -> List[Dict[str, Any]]:
        """Get all files"""
        files = self.db.execute(
            "SELECT * FROM files ORDER BY created_at DESC LIMIT ? OFFSET ?",
            (limit, offset)
        )
        return [dict(f) for f in files]
    
    def search_files(self, query: str, user_id: int = None) -> List[Dict[str, Any]]:
        """Search files by name"""
        if user_id:
            files = self.db.execute(
                "SELECT * FROM files WHERE user_id = ? AND (filename LIKE ? OR original_filename LIKE ?) ORDER BY created_at DESC",
                (user_id, f'%{query}%', f'%{query}%')
            )
        else:
            files = self.db.execute(
                "SELECT * FROM files WHERE filename LIKE ? OR original_filename LIKE ? ORDER BY created_at DESC",
                (f'%{query}%', f'%{query}%')
            )
        return [dict(f) for f in files]
    
    def increment_download_count(self, file_id: int):
        """Increment download count"""
        self.db.execute_update(
            "UPDATE files SET download_count = download_count + 1 WHERE id = ?",
            (file_id,)
        )
    
    def delete_file(self, file_id: int) -> bool:
        """Delete file record"""
        try:
            self.db.execute_update("DELETE FROM files WHERE id = ?", (file_id,))
            return True
        except Exception:
            return False
    
    def get_file_stats(self) -> Dict[str, Any]:
        """Get file statistics"""
        total_files = self.db.execute_one("SELECT COUNT(*) as count FROM files")['count']
        total_size = self.db.execute_one("SELECT COALESCE(SUM(file_size), 0) as total FROM files")['total']
        total_downloads = self.db.execute_one("SELECT COALESCE(SUM(download_count), 0) as total FROM files")['total']
        
        return {
            'total_files': total_files,
            'total_size': total_size,
            'total_downloads': total_downloads
        }


class ActivityLogDB:
    """Activity log database operations"""
    
    def __init__(self, db: Database):
        self.db = db
    
    def log_activity(self, user_id: int, action: str, details: str = None, ip_address: str = None):
        """Log user activity"""
        self.db.execute_insert(
            "INSERT INTO activity_logs (user_id, action, details, ip_address) VALUES (?, ?, ?, ?)",
            (user_id, action, details, ip_address)
        )
    
    def get_user_activities(self, user_id: int, limit: int = 50) -> List[Dict[str, Any]]:
        """Get user activities"""
        activities = self.db.execute(
            "SELECT * FROM activity_logs WHERE user_id = ? ORDER BY created_at DESC LIMIT ?",
            (user_id, limit)
        )
        return [dict(a) for a in activities]
    
    def get_all_activities(self, limit: int = 100) -> List[Dict[str, Any]]:
        """Get all activities"""
        activities = self.db.execute(
            "SELECT al.*, u.username FROM activity_logs al LEFT JOIN users u ON al.user_id = u.id ORDER BY al.created_at DESC LIMIT ?",
            (limit,)
        )
        return [dict(a) for a in activities]


# Singleton instances
db = Database()
user_db = UserDB(db)
session_db = SessionDB(db)
file_db = FileDB(db)
activity_log_db = ActivityLogDB(db)
