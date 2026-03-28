"""
Admin and Management module - handles administrative functions
"""
import os
import shutil
from typing import List, Dict, Any, Optional
from config import UPLOAD_DIR
from db.database import db, user_db, file_db, activity_log_db
from utils import format_size, time_ago


class AdminHandler:
    """Handles administrative functions"""
    
    def __init__(self):
        pass
    
    def get_dashboard_stats(self) -> Dict[str, Any]:
        """Get dashboard statistics"""
        # User stats
        total_users = db.execute_one("SELECT COUNT(*) as count FROM users")['count']
        active_users = db.execute_one("SELECT COUNT(*) as count FROM users WHERE is_active = 1")['count']
        admin_users = db.execute_one("SELECT COUNT(*) as count FROM users WHERE role = 'admin'")['count']
        
        # File stats
        file_stats = file_db.get_file_stats()
        
        # Activity stats
        today_activities = db.execute_one(
            "SELECT COUNT(*) as count FROM activity_logs WHERE DATE(created_at) = DATE('now')"
        )['count']
        
        week_activities = db.execute_one(
            "SELECT COUNT(*) as count FROM activity_logs WHERE created_at >= DATE('now', '-7 days')"
        )['count']
        
        # Session stats
        active_sessions = db.execute_one(
            "SELECT COUNT(*) as count FROM sessions WHERE expires_at > CURRENT_TIMESTAMP"
        )['count']
        
        # Storage stats
        total_storage = self._get_total_storage()
        
        return {
            'users': {
                'total': total_users,
                'active': active_users,
                'admins': admin_users
            },
            'files': file_stats,
            'activities': {
                'today': today_activities,
                'week': week_activities
            },
            'sessions': {
                'active': active_sessions
            },
            'storage': {
                'total': total_storage,
                'formatted': format_size(total_storage)
            }
        }
    
    def get_all_users(self, page: int = 1, per_page: int = 20) -> Dict[str, Any]:
        """Get all users with pagination"""
        total = db.execute_one("SELECT COUNT(*) as count FROM users")['count']
        offset = (page - 1) * per_page
        
        users = db.execute(
            "SELECT id, username, email, role, is_active, created_at, last_login FROM users ORDER BY created_at DESC LIMIT ? OFFSET ?",
            (per_page, offset)
        )
        
        return {
            'users': [dict(u) for u in users],
            'total': total,
            'page': page,
            'per_page': per_page,
            'total_pages': (total + per_page - 1) // per_page
        }
    
    def get_user_details(self, user_id: int) -> Optional[Dict[str, Any]]:
        """Get detailed user information"""
        user = user_db.get_user(user_id)
        if not user:
            return None
        
        # Get user's files
        files = file_db.get_user_files(user_id, limit=100)
        
        # Get user's activities
        activities = activity_log_db.get_user_activities(user_id, limit=50)
        
        # Get user's sessions
        sessions = db.execute(
            "SELECT * FROM sessions WHERE user_id = ? ORDER BY created_at DESC LIMIT 10",
            (user_id,)
        )
        
        return {
            'user': user,
            'files': files,
            'activities': activities,
            'sessions': [dict(s) for s in sessions],
            'stats': {
                'total_files': len(files),
                'total_size': sum(f['file_size'] for f in files)
            }
        }
    
    def update_user(self, user_id: int, **kwargs) -> Dict[str, Any]:
        """Update user information"""
        return user_db.update_user(user_id, **kwargs)
    
    def delete_user(self, user_id: int) -> Dict[str, Any]:
        """Delete user and associated data"""
        try:
            # Delete user's files from database
            db.execute_update("DELETE FROM files WHERE user_id = ?", (user_id,))
            
            # Delete user's sessions
            db.execute_update("DELETE FROM sessions WHERE user_id = ?", (user_id,))
            
            # Delete user's activity logs
            db.execute_update("DELETE FROM activity_logs WHERE user_id = ?", (user_id,))
            
            # Delete user
            user_db.delete_user(user_id)
            
            return {'success': True}
        except Exception as e:
            return {'success': False, 'error': str(e)}
    
    def get_all_files(self, page: int = 1, per_page: int = 50) -> Dict[str, Any]:
        """Get all files with pagination"""
        total = db.execute_one("SELECT COUNT(*) as count FROM files")['count']
        offset = (page - 1) * per_page
        
        files = db.execute(
            """SELECT f.*, u.username 
               FROM files f 
               LEFT JOIN users u ON f.user_id = u.id 
               ORDER BY f.created_at DESC 
               LIMIT ? OFFSET ?""",
            (per_page, offset)
        )
        
        return {
            'files': [dict(f) for f in files],
            'total': total,
            'page': page,
            'per_page': per_page,
            'total_pages': (total + per_page - 1) // per_page
        }
    
    def delete_file(self, file_id: int) -> Dict[str, Any]:
        """Delete file from database and filesystem"""
        try:
            file = file_db.get_file(file_id)
            if not file:
                return {'success': False, 'error': 'File not found'}
            
            # Delete from filesystem
            if os.path.exists(file['filepath']):
                os.remove(file['filepath'])
            
            # Delete from database
            file_db.delete_file(file_id)
            
            return {'success': True}
        except Exception as e:
            return {'success': False, 'error': str(e)}
    
    def get_activity_logs(self, page: int = 1, per_page: int = 50, 
                         user_id: int = None, action: str = None) -> Dict[str, Any]:
        """Get activity logs with filters"""
        query = "SELECT al.*, u.username FROM activity_logs al LEFT JOIN users u ON al.user_id = u.id"
        params = []
        conditions = []
        
        if user_id:
            conditions.append("al.user_id = ?")
            params.append(user_id)
        
        if action:
            conditions.append("al.action = ?")
            params.append(action)
        
        if conditions:
            query += " WHERE " + " AND ".join(conditions)
        
        # Get total count
        count_query = query.replace("SELECT al.*, u.username", "SELECT COUNT(*) as count")
        total = db.execute_one(count_query, tuple(params))['count']
        
        # Get paginated results
        query += " ORDER BY al.created_at DESC LIMIT ? OFFSET ?"
        offset = (page - 1) * per_page
        params.extend([per_page, offset])
        
        activities = db.execute(query, tuple(params))
        
        return {
            'activities': [dict(a) for a in activities],
            'total': total,
            'page': page,
            'per_page': per_page,
            'total_pages': (total + per_page - 1) // per_page
        }
    
    def get_system_settings(self) -> Dict[str, Any]:
        """Get system settings"""
        settings = db.execute("SELECT * FROM settings")
        return {s['key']: s['value'] for s in settings}
    
    def update_system_settings(self, settings: Dict[str, str]) -> Dict[str, Any]:
        """Update system settings"""
        try:
            for key, value in settings.items():
                db.execute_update(
                    "INSERT OR REPLACE INTO settings (key, value, updated_at) VALUES (?, ?, CURRENT_TIMESTAMP)",
                    (key, value)
                )
            return {'success': True}
        except Exception as e:
            return {'success': False, 'error': str(e)}
    
    def clean_expired_sessions(self) -> int:
        """Clean expired sessions"""
        return db.execute_update("DELETE FROM sessions WHERE expires_at <= CURRENT_TIMESTAMP")
    
    def clean_old_logs(self, days: int = 30) -> int:
        """Clean old activity logs"""
        return db.execute_update(
            "DELETE FROM activity_logs WHERE created_at < DATE('now', ?)",
            (f'-{days} days',)
        )
    
    def _get_total_storage(self) -> int:
        """Get total storage used"""
        total = 0
        for dirpath, dirnames, filenames in os.walk(UPLOAD_DIR):
            for f in filenames:
                fp = os.path.join(dirpath, f)
                if os.path.exists(fp):
                    total += os.path.getsize(fp)
        return total
    
    def get_storage_breakdown(self) -> Dict[str, Any]:
        """Get storage breakdown by file type"""
        breakdown = db.execute(
            "SELECT file_extension, COUNT(*) as count, SUM(file_size) as total_size FROM files GROUP BY file_extension ORDER BY total_size DESC"
        )
        
        return {
            'breakdown': [dict(b) for b in breakdown],
            'total': self._get_total_storage()
        }
    
    def export_data(self, export_type: str = 'json') -> Dict[str, Any]:
        """Export system data"""
        try:
            data = {
                'users': [dict(u) for u in db.execute("SELECT * FROM users")],
                'files': [dict(f) for f in db.execute("SELECT * FROM files")],
                'settings': [dict(s) for s in db.execute("SELECT * FROM settings")],
                'exported_at': str(db.execute_one("SELECT CURRENT_TIMESTAMP as time")['time'])
            }
            
            return {'success': True, 'data': data}
        except Exception as e:
            return {'success': False, 'error': str(e)}


# Singleton instance
admin_handler = AdminHandler()
