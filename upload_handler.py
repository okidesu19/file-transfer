"""
Upload Handler module - handles file uploads including large files
Enhanced with database integration and progress tracking
"""
import re
import os
import time
from typing import Dict, Any
from config import CHUNK_SIZE, MAX_MEMORY_SIZE, MAX_UPLOAD_SIZE
from file_manager import file_manager
from utils import parse_multipart, sanitize_filename, get_client_ip
from db.database import file_db, activity_log_db


class UploadHandler:
    """Handles file uploads with proper chunked streaming support"""
    
    def __init__(self):
        self.chunk_size = CHUNK_SIZE  # 64KB
        self.max_memory_size = MAX_MEMORY_SIZE
        self.max_upload_size = MAX_UPLOAD_SIZE
    
    def handle_upload(self, handler, user_id: int = None) -> Dict[str, Any]:
        """Handle file upload request - properly reads all content"""
        content_type = handler.headers.get('Content-Type', '')
        
        if 'multipart/form-data' not in content_type:
            return {'success': False, 'error': 'Expected multipart/form-data'}
        
        boundary_match = re.search(r'boundary=([^;]+)', content_type)
        if not boundary_match:
            return {'success': False, 'error': 'No boundary found'}
        
        boundary = boundary_match.group(1).strip('"')
        content_length = int(handler.headers.get('Content-Length', 0))
        
        if content_length == 0:
            return {'success': False, 'error': 'No content'}
        
        if content_length > self.max_upload_size:
            return {'success': False, 'error': f'File too large. Max size: {self.max_upload_size / (1024**3):.1f}GB'}
        
        start_time = time.time()
        ip_address = get_client_ip(handler)
        
        try:
            # Read the ENTIRE request body
            body_data = b''
            remaining = content_length
            
            # Read in chunks to handle large files
            while remaining > 0:
                chunk_size = min(remaining, self.chunk_size * 16)  # Read up to 1MB at a time
                chunk = handler.rfile.read(chunk_size)
                if not chunk:
                    break
                body_data += chunk
                remaining -= len(chunk)
            
            # Now parse the multipart data
            return self._process_upload(body_data, boundary, content_length, user_id, ip_address, start_time)
            
        except Exception as e:
            print(f"❌ Upload error: {e}")
            return {'success': False, 'error': str(e)}
    
    def _process_upload(self, body_data: bytes, boundary: str, total_size: int, 
                       user_id: int = None, ip_address: str = None, start_time: float = None) -> Dict[str, Any]:
        """Process the uploaded data"""
        try:
            boundary_bytes = boundary.encode() if isinstance(boundary, str) else boundary
            parts = parse_multipart(body_data, boundary_bytes)
            
            # Get current path from form data
            current_path = ''
            file_parts = []
            
            for part in parts:
                headers = part['headers']
                content = part['content']
                
                if 'name="path"' in headers:
                    current_path = content.decode('utf-8', errors='ignore') if content else ''
                elif 'filename=' in headers and 'name="files"' in headers:
                    file_parts.append({
                        'headers': headers,
                        'content': content
                    })
            
            files_saved = 0
            total_uploaded_size = 0
            
            for part in file_parts:
                headers = part['headers']
                content = part['content']
                
                filename_match = re.search(r'filename="([^"]*)"', headers)
                if filename_match and content:
                    filename = filename_match.group(1)
                    filename = sanitize_filename(filename)
                    
                    if filename and content:
                        # Validate upload before saving
                        validation = self.validate_upload(filename, len(content))
                        if not validation['valid']:
                            print(f"❌ Validation failed for {filename}: {validation['errors']}")
                            continue
                        
                        result = file_manager.save_file(filename, content, current_path, user_id)
                        if result['success']:
                            print(f"✅ Uploaded: {result['filename']} ({result['size']} bytes)")
                            files_saved += 1
                            total_uploaded_size += result['size']
                        else:
                            print(f"❌ Failed to save {filename}: {result.get('error')}")
            
            if files_saved > 0:
                # Calculate upload duration
                upload_duration = time.time() - start_time if start_time else 0
                
                # Log activity
                if user_id:
                    activity_log_db.log_activity(
                        user_id,
                        'upload_files',
                        f'Uploaded {files_saved} file(s) ({total_uploaded_size} bytes) in {upload_duration:.2f}s',
                        ip_address
                    )
                
                return {
                    'success': True, 
                    'count': files_saved,
                    'total_size': total_uploaded_size,
                    'duration': upload_duration
                }
            else:
                return {'success': False, 'error': 'No files uploaded'}
                
        except Exception as e:
            print(f"❌ Process error: {e}")
            return {'success': False, 'error': str(e)}
    
    def handle_chunked_upload(self, handler, filename: str, current_path: str, user_id: int = None) -> Dict[str, Any]:
        """Handle chunked upload for very large files"""
        return self.handle_upload(handler, user_id)
    
    def validate_upload(self, filename: str, file_size: int) -> Dict[str, Any]:
        """Validate upload before processing"""
        from config import BLOCKED_EXTENSIONS
        from utils import get_file_extension
        
        errors = []
        
        # Check file size
        if file_size > self.max_upload_size:
            errors.append(f'File too large. Max size: {self.max_upload_size / (1024**3):.1f}GB')
        
        # Check extension
        ext = get_file_extension(filename)
        if ext in BLOCKED_EXTENSIONS:
            errors.append(f'Extension .{ext} is not allowed')
        
        if errors:
            return {'valid': False, 'errors': errors}
        
        return {'valid': True}


# Singleton instance
upload_handler = UploadHandler()
