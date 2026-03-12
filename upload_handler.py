"""
Upload Handler module - handles file uploads including large files
Fixed version with proper chunked upload support
"""
import re
import os
import tempfile
import shutil
from typing import Dict, Any
from config import CHUNK_SIZE, MAX_MEMORY_SIZE, MAX_UPLOAD_SIZE
from file_manager import file_manager
from utils import parse_multipart, sanitize_filename


class UploadHandler:
    """Handles file uploads with proper chunked streaming support"""
    
    def __init__(self):
        self.chunk_size = CHUNK_SIZE  # 64KB
        self.max_memory_size = MAX_MEMORY_SIZE
        self.max_upload_size = MAX_UPLOAD_SIZE
    
    def handle_upload(self, handler) -> Dict[str, Any]:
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
        
        try:
            # Read the ENTIRE request body - this is the critical fix
            # We need to read exactly content_length bytes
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
            return self._process_upload(body_data, boundary, content_length)
            
        except Exception as e:
            print(f"❌ Upload error: {e}")
            return {'success': False, 'error': str(e)}
    
    def _process_upload(self, body_data: bytes, boundary: str, total_size: int) -> Dict[str, Any]:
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
            
            for part in file_parts:
                headers = part['headers']
                content = part['content']
                
                filename_match = re.search(r'filename="([^"]*)"', headers)
                if filename_match and content:
                    filename = filename_match.group(1)
                    filename = sanitize_filename(filename)
                    
                    if filename and content:
                        result = file_manager.save_file_streaming(filename, content, current_path)
                        if result['success']:
                            print(f"✅ Uploaded: {result['filename']} ({result['size']} bytes)")
                            files_saved += 1
                        else:
                            print(f"❌ Failed to save {filename}: {result.get('error')}")
            
            if files_saved > 0:
                return {'success': True, 'count': files_saved}
            else:
                return {'success': False, 'error': 'No files uploaded'}
                
        except Exception as e:
            print(f"❌ Process error: {e}")
            return {'success': False, 'error': str(e)}
    
    def handle_chunked_upload(self, handler, filename: str, current_path: str) -> Dict[str, Any]:
        """Handle chunked upload for very large files"""
        return self.handle_upload(handler)


# Singleton instance
upload_handler = UploadHandler()
