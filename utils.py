"""
Utility functions for File Transfer Server
"""
import re
import json
import html
import urllib.parse
import os
from datetime import datetime
from socket import error as socket_error, timeout as socket_timeout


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


def escape_html(text: str) -> str:
    """Escape HTML special characters"""
    return str(html.escape(text))


def send_json_response(handler, data: dict) -> None:
    """Send JSON response with error handling"""
    try:
        handler.send_response(200)
        handler.send_header('Content-Type', 'application/json')
        handler.send_header('Access-Control-Allow-Origin', '*')
        handler.end_headers()
        handler.wfile.write(json.dumps(data).encode())
    except (BrokenPipeError, ConnectionResetError, OSError):
        pass  # Client disconnected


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
    
    safe_path = relative_path.replace('..', '').replace('//', '/').strip('/')
    full_path = os.path.join(base_dir, safe_path)
    
    real_full = os.path.realpath(full_path)
    real_base = os.path.realpath(base_dir)
    
    if not real_full.startswith(real_base):
        return base_dir
    
    return full_path
