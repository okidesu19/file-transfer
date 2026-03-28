"""
Configuration module for File Transfer Server
Enhanced with database support
"""
import os
import secrets

# Server Configuration
PORT = 8012
SERVER_HOST = ""  # Empty means all interfaces
SECRET_KEY = secrets.token_hex(32)

# Upload Directory
UPLOAD_DIR = "/home/tan/Unduhan/Uploads"
os.makedirs(UPLOAD_DIR, exist_ok=True)

# Upload Settings
MAX_MEMORY_SIZE = 10 * 1024 * 1024  # 10MB - files larger than this will be streamed to disk
CHUNK_SIZE = 64 * 1024  # 64KB chunks for streaming
MAX_UPLOAD_SIZE = 10 * 1024 * 1024 * 1024  # 10GB max upload size

# File Settings
ALLOWED_EXTENSIONS = None  # None means all extensions allowed
BLOCKED_EXTENSIONS = ['exe', 'bat', 'sh', 'cmd', 'ps1', 'scr']  # Blocked extensions

# Server Settings
ENABLE_CORS = False  # Disable CORS by default for security
AUTO_REFRESH_INTERVAL = 30000  # milliseconds

# UI Settings
APP_TITLE = "File Transfer Server"
APP_SUBTITLE = "Upload, organize & share your files"

# Logging
LOG_FILE = None  # None means no file logging
LOG_LEVEL = "INFO"

# Security
PREVENT_DIRECTORY_TRAVERSAL = True
SANITIZE_FILENAMES = True

# Session Settings
SESSION_TIMEOUT = 86400  # 24 hours in seconds
MAX_LOGIN_ATTEMPTS = 5
LOCKOUT_DURATION = 900  # 15 minutes in seconds

# Database Settings
DB_PATH = os.path.join(os.path.dirname(__file__), 'db', 'filetransfer.db')

# Preview Settings
PREVIEW_ENABLED = True
PREVIEW_MAX_SIZE = 10 * 1024 * 1024  # 10MB max size for preview
PREVIEW_IMAGE_MAX_SIZE = 5 * 1024 * 1024  # 5MB for image preview

# Search Settings
SEARCH_RESULTS_PER_PAGE = 20
SEARCH_MAX_QUERY_LENGTH = 100

# Admin Settings
ADMIN_EMAIL = "admin@filetransfer.local"

# Feature Flags
ENABLE_REGISTRATION = True
ENABLE_PUBLIC_SHARING = True
ENABLE_FILE_TAGS = True
ENABLE_ACTIVITY_LOGGING = True
ENABLE_DOWNLOAD_LIMITS = True

# File Type Categories
FILE_CATEGORIES = {
    'image': ['jpg', 'jpeg', 'png', 'gif', 'svg', 'webp', 'bmp', 'ico'],
    'video': ['mp4', 'avi', 'mkv', 'mov', 'wmv', 'flv', 'webm'],
    'audio': ['mp3', 'wav', 'flac', 'aac', 'ogg', 'wma'],
    'document': ['pdf', 'doc', 'docx', 'xls', 'xlsx', 'ppt', 'pptx', 'txt', 'md'],
    'archive': ['zip', 'rar', '7z', 'tar', 'gz', 'bz2'],
    'code': ['py', 'js', 'ts', 'html', 'css', 'json', 'xml', 'java', 'c', 'cpp', 'go', 'rs'],
    'executable': ['exe', 'bat', 'sh', 'cmd', 'ps1', 'scr', 'apk', 'dmg', 'iso']
}

# MIME Types
MIME_TYPES = {
    'pdf': 'application/pdf',
    'doc': 'application/msword',
    'docx': 'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
    'xls': 'application/vnd.ms-excel',
    'xlsx': 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
    'ppt': 'application/vnd.ms-powerpoint',
    'pptx': 'application/vnd.openxmlformats-officedocument.presentationml.presentation',
    'txt': 'text/plain',
    'md': 'text/markdown',
    'html': 'text/html',
    'css': 'text/css',
    'js': 'application/javascript',
    'json': 'application/json',
    'xml': 'application/xml',
    'jpg': 'image/jpeg',
    'jpeg': 'image/jpeg',
    'png': 'image/png',
    'gif': 'image/gif',
    'svg': 'image/svg+xml',
    'webp': 'image/webp',
    'mp4': 'video/mp4',
    'avi': 'video/x-msvideo',
    'mkv': 'video/x-matroska',
    'mp3': 'audio/mpeg',
    'wav': 'audio/wav',
    'zip': 'application/zip',
    'rar': 'application/x-rar-compressed',
    '7z': 'application/x-7z-compressed',
    'tar': 'application/x-tar',
    'gz': 'application/gzip'
}
