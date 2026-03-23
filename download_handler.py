"""
Download Handler module - handles file downloads
"""
import os
import zipfile
import io
import tempfile
import shutil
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


class FolderDownloadHandler:
    """Handles folder downloads as ZIP files"""
    
    def __init__(self):
        self.chunk_size = CHUNK_SIZE
    
    def handle_folder_download(self, handler, folder_name: str, folder_path: str = "") -> None:
        """Handle folder download request as ZIP file"""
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


# Singleton instance
folder_download_handler = FolderDownloadHandler()
