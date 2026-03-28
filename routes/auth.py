"""
Authentication module - handles user authentication and sessions
"""
import secrets
import time
from typing import Optional, Dict, Any
from db.database import user_db, session_db, activity_log_db
from utils import get_client_ip, get_user_agent, validate_email, validate_username, validate_password

# Rate limiting storage (in production, use Redis or similar)
login_attempts = {}  # {ip_address: [timestamp1, timestamp2, ...]}
RATE_LIMIT_WINDOW = 300  # 5 minutes
RATE_LIMIT_MAX_ATTEMPTS = 10  # Max 10 attempts per window


class AuthHandler:
    """Handles authentication operations"""
    
    def __init__(self):
        pass
    
    def login(self, username: str, password: str, ip_address: str = None, user_agent: str = None) -> Dict[str, Any]:
        """Authenticate user and create session"""
        # Check rate limiting
        if ip_address:
            current_time = time.time()
            if ip_address in login_attempts:
                # Clean old attempts
                login_attempts[ip_address] = [
                    t for t in login_attempts[ip_address] 
                    if current_time - t < RATE_LIMIT_WINDOW
                ]
                # Check if too many attempts
                if len(login_attempts[ip_address]) >= RATE_LIMIT_MAX_ATTEMPTS:
                    return {'success': False, 'error': 'Too many login attempts. Please try again later.'}
            else:
                login_attempts[ip_address] = []
        
        result = user_db.authenticate(username, password, ip_address)
        
        if result['success']:
            # Clear rate limiting on successful login
            if ip_address and ip_address in login_attempts:
                del login_attempts[ip_address]
            
            # Create session
            session_token = session_db.create_session(
                result['user_id'],
                ip_address,
                user_agent
            )
            
            # Log activity
            activity_log_db.log_activity(
                result['user_id'],
                'login',
                f'User logged in from {ip_address}',
                ip_address
            )
            
            return {
                'success': True,
                'session_token': session_token,
                'user_id': result['user_id'],
                'username': result['username'],
                'role': result['role']
            }
        else:
            # Track failed attempt
            if ip_address:
                if ip_address not in login_attempts:
                    login_attempts[ip_address] = []
                login_attempts[ip_address].append(time.time())
        
        return result
    
    def register(self, username: str, email: str, password: str, ip_address: str = None) -> Dict[str, Any]:
        """Register new user"""
        # Validate username
        if not validate_username(username):
            return {'success': False, 'error': 'Invalid username format (3-30 chars, alphanumeric and underscore only)'}
        
        # Validate email
        if not validate_email(email):
            return {'success': False, 'error': 'Invalid email format'}
        
        # Validate password
        password_validation = validate_password(password)
        if not password_validation['valid']:
            return {'success': False, 'error': '; '.join(password_validation['errors'])}
        
        # Create user
        result = user_db.create_user(username, email, password)
        
        if result['success']:
            # Log activity
            activity_log_db.log_activity(
                result['user_id'],
                'register',
                f'New user registered: {username}',
                ip_address
            )
        
        return result
    
    def logout(self, session_token: str, user_id: int = None, ip_address: str = None) -> bool:
        """Logout user and delete session"""
        if user_id:
            activity_log_db.log_activity(
                user_id,
                'logout',
                'User logged out',
                ip_address
            )
        
        return session_db.delete_session(session_token)
    
    def get_current_user(self, session_token: str) -> Optional[Dict[str, Any]]:
        """Get current user from session token"""
        session = session_db.get_session(session_token)
        
        if session:
            return {
                'user_id': session['user_id'],
                'username': session['username'],
                'role': session['role'],
                'is_active': session['is_active']
            }
        
        return None
    
    def change_password(self, user_id: int, old_password: str, new_password: str, ip_address: str = None) -> Dict[str, Any]:
        """Change user password"""
        # Validate new password
        password_validation = validate_password(new_password)
        if not password_validation['valid']:
            return {'success': False, 'error': '; '.join(password_validation['errors'])}
        
        result = user_db.change_password(user_id, old_password, new_password)
        
        if result['success']:
            activity_log_db.log_activity(
                user_id,
                'change_password',
                'Password changed successfully',
                ip_address
            )
        
        return result
    
    def require_auth(self, handler) -> Optional[Dict[str, Any]]:
        """Check if request is authenticated"""
        # Check for session cookie
        cookies = handler.headers.get('Cookie', '')
        session_token = None
        
        for cookie in cookies.split(';'):
            cookie = cookie.strip()
            if cookie.startswith('session='):
                session_token = cookie.split('=', 1)[1]
                break
        
        # Check for Authorization header
        if not session_token:
            auth_header = handler.headers.get('Authorization', '')
            if auth_header.startswith('Bearer '):
                session_token = auth_header[7:]
        
        if not session_token:
            return None
        
        return self.get_current_user(session_token)
    
    def require_admin(self, handler) -> Optional[Dict[str, Any]]:
        """Check if request is authenticated and user is admin"""
        user = self.require_auth(handler)
        
        if user and user['role'] == 'admin':
            return user
        
        return None


# Singleton instance
auth_handler = AuthHandler()
