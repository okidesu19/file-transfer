"""
Download Handler module - handles file downloads
Enhanced with database tracking and shared links
"""
import os
import zipfile
import io
import time
from typing import Optional, Dict, Any
from config import UPLOAD_DIR, CHUNK_SIZE
from file_manager import file_manager
from utils import get_client_ip, get_user_agent
from db.database import file_db, activity_log_db


class DownloadHandler:
    """Handles file downloads with database tracking"""
    
    def __init__(self):
        self.chunk_size = CHUNK_SIZE
    
    def handle_download(self, handler, filename: str, folder_path: str = "", user_id: int = None) -> None:
        """Handle file download request"""
        start_time = time.time()
        ip_address = get_client_ip(handler)
        user_agent = get_user_agent(handler)
        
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
            
            # Get file from database
            db_file = file_db.get_file_by_path(filepath)
            file_id = db_file['id'] if db_file else None
            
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
            
            # Track download
            if file_id:
                file_db.increment_download_count(file_id)
                
                # Log download
                from db.database import db
                db.execute_insert(
                    "INSERT INTO download_logs (file_id, user_id, ip_address, user_agent) VALUES (?, ?, ?, ?)",
                    (file_id, user_id, ip_address, user_agent)
                )
            
            # Log activity
            if user_id:
                download_duration = time.time() - start_time
                activity_log_db.log_activity(
                    user_id,
                    'download_file',
                    f'Downloaded: {filename} ({file_size} bytes) in {download_duration:.2f}s',
                    ip_address
                )
                    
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
    
    def get_download_stats(self, file_id: int) -> Dict[str, Any]:
        """Get download statistics for a file"""
        from db.database import db
        
        total_downloads = db.execute_one(
            "SELECT COUNT(*) as count FROM download_logs WHERE file_id = ?",
            (file_id,)
        )['count']
        
        recent_downloads = db.execute(
            "SELECT * FROM download_logs WHERE file_id = ? ORDER BY downloaded_at DESC LIMIT 10",
            (file_id,)
        )
        
        return {
            'total_downloads': total_downloads,
            'recent_downloads': [dict(d) for d in recent_downloads]
        }


class FolderDownloadHandler:
    """Handles folder downloads as ZIP files"""
    
    def __init__(self):
        self.chunk_size = CHUNK_SIZE
    
    def handle_folder_download(self, handler, folder_name: str, folder_path: str = "", user_id: int = None) -> None:
        """Handle folder download request as ZIP file"""
        start_time = time.time()
        ip_address = get_client_ip(handler)
        
        try:
            # Security: prevent directory traversal
            folder_name = os.path.basename(folder_name)
            if not folder_name:
                handler.send_error(400, "Invalid folder name")
                return
            
            # Determine the full path
            if folder_path:
                folder_path = folder_path.strip('/')
                folder_full_path = os.path.join(UPLOAD_DIR, folder_path, folder_name)
            else:
                folder_full_path = os.path.join(UPLOAD_DIR, folder_name)
            
            # Verify folder is within UPLOAD_DIR
            real_folder_path = os.path.realpath(folder_full_path)
            real_upload_dir = os.path.realpath(UPLOAD_DIR)
            
            if not real_folder_path.startswith(real_upload_dir):
                handler.send_error(403, "Access denied")
                return
            
            if not os.path.exists(folder_full_path) or not os.path.isdir(folder_full_path):
                handler.send_error(404, "Folder not found")
                return
            
            # Create ZIP file in memory
            zip_buffer = io.BytesIO()
            
            with zipfile.ZipFile(zip_buffer, 'w', zipfile.ZIP_DEFLATED) as zipf:
                # Walk through folder and add files to ZIP
                for root, dirs, files in os.walk(folder_full_path):
                    for file in files:
                        file_path = os.path.join(root, file)
                        # Create relative path for ZIP entry
                        arcname = os.path.relpath(file_path, folder_full_path)
                        zipf.write(file_path, arcname)
            
            zip_buffer.seek(0)
            zip_data = zip_buffer.getvalue()
            zip_filename = f"{folder_name}.zip"
            
            # Send response headers
            handler.send_response(200)
            handler.send_header('Content-Type', 'application/zip')
            handler.send_header('Content-Disposition', f'attachment; filename="{zip_filename}"')
            handler.send_header('Content-Length', str(len(zip_data)))
            handler.send_header('Cache-Control', 'no-cache')
            handler.end_headers()
            
            # Send ZIP data
            handler.wfile.write(zip_buffer.getvalue())
            
            # Log activity
            if user_id:
                download_duration = time.time() - start_time
                activity_log_db.log_activity(
                    user_id,
                    'download_folder',
                    f'Downloaded folder: {folder_name} as ZIP ({len(zip_data)} bytes) in {download_duration:.2f}s',
                    ip_address
                )
            
        except Exception as e:
            handler.send_error(500, f"Folder download error: {str(e)}")
    
    def handle_folder_download_headers(self, handler, folder_name: str, folder_path: str = "") -> None:
        """Send headers for folder download (HEAD request)"""
        try:
            folder_name = os.path.basename(folder_name)
            if not folder_name:
                handler.send_error(400, "Invalid folder name")
                return
            
            if folder_path:
                folder_path = folder_path.strip('/')
                folder_full_path = os.path.join(UPLOAD_DIR, folder_path, folder_name)
            else:
                folder_full_path = os.path.join(UPLOAD_DIR, folder_name)
            
            real_folder_path = os.path.realpath(folder_full_path)
            real_upload_dir = os.path.realpath(UPLOAD_DIR)
            
            if not real_folder_path.startswith(real_upload_dir):
                handler.send_error(403, "Access denied")
                return
            
            if not os.path.exists(folder_full_path) or not os.path.isdir(folder_full_path):
                handler.send_error(404, "Folder not found")
                return
            
            # Calculate ZIP size (same as actual download)
            zip_buffer = io.BytesIO()
            with zipfile.ZipFile(zip_buffer, 'w', zipfile.ZIP_DEFLATED) as zipf:
                for root, dirs, files in os.walk(folder_full_path):
                    for file in files:
                        file_path = os.path.join(root, file)
                        arcname = os.path.relpath(file_path, folder_full_path)
                        zipf.write(file_path, arcname)
            
            zip_buffer.seek(0)
            zip_data = zip_buffer.getvalue()
            zip_filename = f"{folder_name}.zip"
            
            handler.send_response(200)
            handler.send_header('Content-Type', 'application/zip')
            handler.send_header('Content-Disposition', f'attachment; filename="{zip_filename}"')
            handler.send_header('Content-Length', str(len(zip_data)))
            handler.send_header('Cache-Control', 'no-cache')
            handler.end_headers()
            
        except Exception as e:
            handler.send_error(500, f"Error: {str(e)}")


# Singleton instances
download_handler = DownloadHandler()
folder_download_handler = FolderDownloadHandler()
