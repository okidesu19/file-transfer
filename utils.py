"""
Utility functions for File Transfer Server
Enhanced with additional features
"""
import re
import json
import html
import urllib.parse
import os
import hashlib
import mimetypes
import secrets
from datetime import datetime
from typing import Optional, Dict, Any, List
from socket import error as socket_error, timeout as socket_timeout
from config import MIME_TYPES, FILE_CATEGORIES


def sanitize_filename(filename: str) -> str:
    """Remove potentially dangerous characters from filename"""
    filename = filename.strip()
    filename = filename.replace('\\', '/')
    filename = filename.split('/')[-1]
    filename = re.sub(r'[<>:"/\\|?*]', '', filename)
    
    if len(filename) > 255:
        name, ext = filename.rsplit('.', 1) if '.' in filename else (filename, '')
        max_name_len = 255 - len(ext) - 1
        filename = name[:max_name_len] + ('.' + ext if ext else '')
    
    return filename


def format_size(bytes_size: int) -> str:
    """Format bytes to human readable size"""
    if bytes_size < 1024:
        return f"{bytes_size} B"
    elif bytes_size < 1024 * 1024:
        return f"{bytes_size / 1024:.1f} KB"
    elif bytes_size < 1024 * 1024 * 1024:
        return f"{bytes_size / (1024 * 1024):.1f} MB"
    else:
        return f"{bytes_size / (1024 * 1024 * 1024):.2f} GB"


def format_date(timestamp: float) -> str:
    """Format timestamp to human readable date"""
    dt = datetime.fromtimestamp(timestamp)
    return dt.strftime("%d %b %Y, %H:%M")


def format_datetime(timestamp_ms: float) -> str:
    """Format milliseconds timestamp to human readable datetime"""
    dt = datetime.fromtimestamp(timestamp_ms / 1000)
    return dt.strftime("%d %b %Y, %H:%M")


def format_datetime_iso(timestamp: float) -> str:
    """Format timestamp to ISO format"""
    dt = datetime.fromtimestamp(timestamp)
    return dt.isoformat()


def get_file_extension(filename: str) -> str:
    """Get file extension from filename"""
    if '.' in filename:
        return filename.rsplit('.', 1)[1].lower()
    return ''


def get_file_icon_class(extension: str) -> str:
    """Get Font Awesome icon class based on file extension"""
    icons = {
        'pdf': 'fa-file-pdf', 'doc': 'fa-file-word', 'docx': 'fa-file-word',
        'xls': 'fa-file-excel', 'xlsx': 'fa-file-excel', 'ppt': 'fa-file-powerpoint',
        'pptx': 'fa-file-powerpoint', 'txt': 'fa-file-lines', 'md': 'fa-file-markdown',
        'jpg': 'fa-file-image', 'jpeg': 'fa-file-image', 'png': 'fa-file-image',
        'gif': 'fa-file-image', 'svg': 'fa-file-image', 'webp': 'fa-file-image',
        'mp4': 'fa-file-video', 'avi': 'fa-file-video', 'mkv': 'fa-file-video',
        'mov': 'fa-file-video', 'wmv': 'fa-file-video', 'flv': 'fa-file-video',
        'mp3': 'fa-file-audio', 'wav': 'fa-file-audio', 'flac': 'fa-file-audio',
        'aac': 'fa-file-audio', 'ogg': 'fa-file-audio',
        'zip': 'fa-file-zipper', 'rar': 'fa-file-zipper', '7z': 'fa-file-zipper',
        'tar': 'fa-file-zipper', 'gz': 'fa-file-zipper',
        'py': 'fa-file-code', 'js': 'fa-file-code', 'ts': 'fa-file-code',
        'html': 'fa-file-code', 'css': 'fa-file-code', 'json': 'fa-file-code',
        'xml': 'fa-file-code', 'java': 'fa-file-code', 'c': 'fa-file-code',
        'cpp': 'fa-file-code', 'h': 'fa-file-code', 'go': 'fa-file-code',
        'rs': 'fa-file-code', 'exe': 'fa-file-binary', 'apk': 'fa-mobile-screen',
        'iso': 'fa-compact-disc', 'dmg': 'fa-compact-disc',
    }
    return icons.get(extension, 'fa-file')


def get_file_category(extension: str) -> str:
    """Get file category based on extension"""
    for category, extensions in FILE_CATEGORIES.items():
        if extension in extensions:
            return category
    return 'other'


def get_mime_type(filename: str) -> str:
    """Get MIME type for file"""
    ext = get_file_extension(filename)
    if ext in MIME_TYPES:
        return MIME_TYPES[ext]
    
    mime_type, _ = mimetypes.guess_type(filename)
    return mime_type or 'application/octet-stream'


def escape_html(text: str) -> str:
    """Escape HTML special characters"""
    return str(html.escape(text))


def send_json_response(handler, data: dict, status_code: int = 200) -> None:
    """Send JSON response with error handling"""
    try:
        handler.send_response(status_code)
        handler.send_header('Content-Type', 'application/json')
        # CORS headers only if enabled in config
        from config import ENABLE_CORS
        if ENABLE_CORS:
            handler.send_header('Access-Control-Allow-Origin', '*')
            handler.send_header('Access-Control-Allow-Methods', 'GET, POST, PUT, DELETE, OPTIONS')
            handler.send_header('Access-Control-Allow-Headers', 'Content-Type, Authorization')
        handler.end_headers()
        handler.wfile.write(json.dumps(data).encode())
    except (BrokenPipeError, ConnectionResetError, OSError):
        pass  # Client disconnected


def send_html_response(handler, html_content: str, status_code: int = 200) -> None:
    """Send HTML response with security headers"""
    try:
        handler.send_response(status_code)
        handler.send_header('Content-Type', 'text/html; charset=utf-8')
        # Add security headers
        handler.send_header('X-Frame-Options', 'DENY')
        handler.send_header('X-Content-Type-Options', 'nosniff')
        handler.send_header('X-XSS-Protection', '1; mode=block')
        handler.send_header('Referrer-Policy', 'strict-origin-when-cross-origin')
        handler.end_headers()
        handler.wfile.write(html_content.encode('utf-8'))
    except (BrokenPipeError, ConnectionResetError, OSError):
        pass


def send_redirect(handler, location: str) -> None:
    """Send redirect response"""
    try:
        handler.send_response(302)
        handler.send_header('Location', location)
        handler.end_headers()
    except (BrokenPipeError, ConnectionResetError, OSError):
        pass


def parse_multipart(data: bytes, boundary: bytes) -> list:
    """Parse multipart form data"""
    delimiter = b'--' + boundary
    parts = []
    chunks = data.split(delimiter)
    
    for chunk in chunks:
        chunk = chunk.strip()
        if not chunk or chunk == b'--':
            continue
        if b'\r\n\r\n' in chunk:
            header_end = chunk.find(b'\r\n\r\n')
            headers = chunk[:header_end].decode('utf-8', errors='ignore')
            content = chunk[header_end + 4:]
            if content.endswith(b'\r\n'):
                content = content[:-2]
            elif content.endswith(b'\n'):
                content = content[:-1]
            parts.append({'headers': headers, 'content': content})
    
    return parts


def get_safe_path(base_dir: str, relative_path: str) -> str:
    """Get safe path preventing directory traversal"""
    if not relative_path:
        return base_dir
    
    # Remove null bytes and other dangerous characters
    safe_path = relative_path.replace('\x00', '')
    
    # Normalize path separators
    safe_path = safe_path.replace('\\', '/')
    
    # Remove leading/trailing slashes and dots
    safe_path = safe_path.strip('/.')
    
    # Remove consecutive slashes
    while '//' in safe_path:
        safe_path = safe_path.replace('//', '/')
    
    # Remove parent directory references
    safe_path = safe_path.replace('..', '')
    
    # Build full path
    full_path = os.path.join(base_dir, safe_path)
    
    # Verify the resolved path is within base directory
    real_full = os.path.realpath(full_path)
    real_base = os.path.realpath(base_dir)
    
    # Ensure the path doesn't escape the base directory
    if not real_full.startswith(real_base + os.sep) and real_full != real_base:
        return base_dir
    
    return full_path


def calculate_checksum(filepath: str, algorithm: str = 'sha256') -> str:
    """Calculate file checksum"""
    hash_func = hashlib.new(algorithm)
    with open(filepath, 'rb') as f:
        for chunk in iter(lambda: f.read(8192), b''):
            hash_func.update(chunk)
    return hash_func.hexdigest()


def validate_email(email: str) -> bool:
    """Validate email format"""
    pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    return bool(re.match(pattern, email))


def validate_username(username: str) -> bool:
    """Validate username format"""
    pattern = r'^[a-zA-Z0-9_]{3,30}$'
    return bool(re.match(pattern, username))


def validate_password(password: str) -> Dict[str, Any]:
    """Validate password strength"""
    errors = []
    
    if len(password) < 8:
        errors.append('Password must be at least 8 characters')
    if not re.search(r'[A-Z]', password):
        errors.append('Password must contain uppercase letter')
    if not re.search(r'[a-z]', password):
        errors.append('Password must contain lowercase letter')
    if not re.search(r'[0-9]', password):
        errors.append('Password must contain number')
    
    if errors:
        return {'valid': False, 'errors': errors}
    return {'valid': True}


def generate_pagination(total_items: int, page: int = 1, per_page: int = 20) -> Dict[str, Any]:
    """Generate pagination data"""
    total_pages = (total_items + per_page - 1) // per_page
    page = max(1, min(page, total_pages)) if total_pages > 0 else 1
    
    start = (page - 1) * per_page
    end = min(start + per_page, total_items)
    
    return {
        'page': page,
        'per_page': per_page,
        'total_items': total_items,
        'total_pages': total_pages,
        'has_prev': page > 1,
        'has_next': page < total_pages,
        'start': start,
        'end': end
    }


def truncate_text(text: str, max_length: int = 100) -> str:
    """Truncate text with ellipsis"""
    if len(text) <= max_length:
        return text
    return text[:max_length - 3] + '...'


def parse_query_string(query_string: str) -> Dict[str, str]:
    """Parse query string to dictionary"""
    params = {}
    if query_string:
        for param in query_string.split('&'):
            if '=' in param:
                key, value = param.split('=', 1)
                params[urllib.parse.unquote(key)] = urllib.parse.unquote(value)
    return params


def build_query_string(params: Dict[str, str]) -> str:
    """Build query string from dictionary"""
    return '&'.join(f"{k}={urllib.parse.quote(str(v))}" for k, v in params.items() if v)


def get_client_ip(handler) -> str:
    """Get client IP address from handler"""
    if hasattr(handler, 'headers'):
        forwarded = handler.headers.get('X-Forwarded-For')
        if forwarded:
            return forwarded.split(',')[0].strip()
    return handler.client_address[0] if hasattr(handler, 'client_address') else 'unknown'


def get_user_agent(handler) -> str:
    """Get user agent from handler"""
    if hasattr(handler, 'headers'):
        return handler.headers.get('User-Agent', 'unknown')
    return 'unknown'


def time_ago(timestamp: float) -> str:
    """Get human readable time ago string"""
    now = datetime.now()
    dt = datetime.fromtimestamp(timestamp)
    diff = now - dt
    
    seconds = diff.total_seconds()
    
    if seconds < 60:
        return 'just now'
    elif seconds < 3600:
        minutes = int(seconds / 60)
        return f'{minutes} minute{"s" if minutes != 1 else ""} ago'
    elif seconds < 86400:
        hours = int(seconds / 3600)
        return f'{hours} hour{"s" if hours != 1 else ""} ago'
    elif seconds < 604800:
        days = int(seconds / 86400)
        return f'{days} day{"s" if days != 1 else ""} ago'
    else:
        return dt.strftime('%d %b %Y')


def format_duration(seconds: float) -> str:
    """Format duration in seconds to human readable string"""
    if seconds < 60:
        return f'{seconds:.1f}s'
    elif seconds < 3600:
        minutes = int(seconds / 60)
        secs = int(seconds % 60)
        return f'{minutes}m {secs}s'
    else:
        hours = int(seconds / 3600)
        minutes = int((seconds % 3600) / 60)
        return f'{hours}h {minutes}m'


def generate_csrf_token() -> str:
    """Generate a CSRF token"""
    return secrets.token_urlsafe(32)


def validate_csrf_token(token: str, session_token: str) -> bool:
    """Validate CSRF token (simplified - in production, store in session)"""
    # In a real implementation, you would store the CSRF token in the session
    # and validate it here. This is a simplified version.
    return token is not None and len(token) > 0
