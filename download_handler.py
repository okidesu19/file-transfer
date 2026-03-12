"""
Download Handler module - handles file downloads
"""
import os
from typing import Optional
from config import UPLOAD_DIR, CHUNK_SIZE
from file_manager import file_manager


class DownloadHandler:
    """Handles file downloads"""
    
    def __init__(self):
        self.chunk_size = CHUNK_SIZE
    
    def handle_download(self, handler, filename: str, folder_path: str = "") -> None:
        """Handle file download request"""
        try:
            # Security: prevent directory traversal
            filename = os.path.basename(filename)
            if not filename:
                handler.send_error(400, "Invalid filename")
                return
            
            # Determine the full path
            if folder_path:
                folder_path = folder_path.strip('/')
                filepath = os.path.join(UPLOAD_DIR, folder_path, filename)
            else:
                filepath = os.path.join(UPLOAD_DIR, filename)
            
            # Verify file is within UPLOAD_DIR
            real_filepath = os.path.realpath(filepath)
            real_upload_dir = os.path.realpath(UPLOAD_DIR)
            
            if not real_filepath.startswith(real_upload_dir):
                handler.send_error(403, "Access denied")
                return
            
            if not os.path.exists(filepath) or not os.path.isfile(filepath):
                handler.send_error(404, "File not found")
                return
            
            file_size = os.path.getsize(filepath)
            
            # Send response headers
            handler.send_response(200)
            handler.send_header('Content-Type', 'application/octet-stream')
            handler.send_header('Content-Disposition', f'attachment; filename="{filename}"')
            handler.send_header('Content-Length', str(file_size))
            handler.send_header('Cache-Control', 'no-cache')
            handler.send_header('Accept-Ranges', 'bytes')
            handler.end_headers()
            
            # Stream file in chunks
            with open(filepath, 'rb') as f:
                while True:
                    chunk = f.read(self.chunk_size)
                    if not chunk:
                        break
                    handler.wfile.write(chunk)
                    
        except Exception as e:
            handler.send_error(500, f"Download error: {str(e)}")
    
    def handle_download_headers(self, handler, filename: str, folder_path: str = "") -> None:
        """Send headers for download (HEAD request)"""
        try:
            filename = os.path.basename(filename)
            if not filename:
                handler.send_error(400, "Invalid filename")
                return
            
            if folder_path:
                folder_path = folder_path.strip('/')
                filepath = os.path.join(UPLOAD_DIR, folder_path, filename)
            else:
                filepath = os.path.join(UPLOAD_DIR, filename)
            
            real_filepath = os.path.realpath(filepath)
            real_upload_dir = os.path.realpath(UPLOAD_DIR)
            
            if not real_filepath.startswith(real_upload_dir):
                handler.send_error(403, "Access denied")
                return
            
            if not os.path.exists(filepath) or not os.path.isfile(filepath):
                handler.send_error(404, "File not found")
                return
            
            file_size = os.path.getsize(filepath)
            
            handler.send_response(200)
            handler.send_header('Content-Type', 'application/octet-stream')
            handler.send_header('Content-Disposition', f'attachment; filename="{filename}"')
            handler.send_header('Content-Length', str(file_size))
            handler.send_header('Cache-Control', 'no-cache')
            handler.send_header('Accept-Ranges', 'bytes')
            handler.end_headers()
            
        except Exception as e:
            handler.send_error(500, f"Error: {str(e)}")


# Singleton instance
download_handler = DownloadHandler()
