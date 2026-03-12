"""
Configuration module for File Transfer Server
"""
import os

# Server Configuration
PORT = 8012
SERVER_HOST = ""  # Empty means all interfaces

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
ENABLE_CORS = True
AUTO_REFRESH_INTERVAL = 30000  # milliseconds

# UI Settings
APP_TITLE = "File Transfer - Garuda Linux"
APP_SUBTITLE = "Upload, organize & share your files"

# Logging
LOG_FILE = None  # None means no file logging
LOG_LEVEL = "INFO"

# Security
PREVENT_DIRECTORY_TRAVERSAL = True
SANITIZE_FILENAMES = True
