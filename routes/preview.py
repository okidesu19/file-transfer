"""
Preview and Interaction module - handles file preview and interactions
"""
import os
import mimetypes
from typing import Optional, Dict, Any
from config import UPLOAD_DIR, PREVIEW_ENABLED, PREVIEW_MAX_SIZE, PREVIEW_IMAGE_MAX_SIZE
from utils import get_file_extension, get_file_category, get_mime_type


class PreviewHandler:
    """Handles file preview and interactions"""
    
    def __init__(self):
        self.previewable_extensions = {
            'image': ['jpg', 'jpeg', 'png', 'gif', 'svg', 'webp', 'bmp', 'ico'],
            'video': ['mp4', 'webm', 'ogg'],
            'audio': ['mp3', 'wav', 'ogg', 'aac'],
            'text': ['txt', 'md', 'json', 'xml', 'html', 'css', 'js', 'py', 'java', 'c', 'cpp', 'go', 'rs'],
            'pdf': ['pdf']
        }
    
    def can_preview(self, filename: str, file_size: int = 0) -> bool:
        """Check if file can be previewed"""
        if not PREVIEW_ENABLED:
            return False
        
        ext = get_file_extension(filename)
        category = get_file_category(ext)
        
        # Check if extension is previewable
        for preview_type, extensions in self.previewable_extensions.items():
            if ext in extensions:
                # Check size limits
                if preview_type == 'image' and file_size > PREVIEW_IMAGE_MAX_SIZE:
                    return False
                if file_size > PREVIEW_MAX_SIZE:
                    return False
                return True
        
        return False
    
    def get_preview_type(self, filename: str) -> Optional[str]:
        """Get preview type for file"""
        ext = get_file_extension(filename)
        
        for preview_type, extensions in self.previewable_extensions.items():
            if ext in extensions:
                return preview_type
        
        return None
    
    def handle_preview(self, handler, filename: str, folder_path: str = "") -> None:
        """Handle file preview request"""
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
            
            # Check if file can be previewed
            if not self.can_preview(filename, file_size):
                handler.send_error(400, "File cannot be previewed")
                return
            
            # Get preview type
            preview_type = self.get_preview_type(filename)
            
            # Send file with appropriate headers
            mime_type = get_mime_type(filename)
            
            handler.send_response(200)
            handler.send_header('Content-Type', mime_type)
            handler.send_header('Content-Length', str(file_size))
            handler.send_header('Content-Disposition', f'inline; filename="{filename}"')
            handler.send_header('Cache-Control', 'public, max-age=3600')
            handler.end_headers()
            
            # Stream file
            with open(filepath, 'rb') as f:
                while True:
                    chunk = f.read(64 * 1024)  # 64KB chunks
                    if not chunk:
                        break
                    handler.wfile.write(chunk)
                    
        except Exception as e:
            handler.send_error(500, f"Preview error: {str(e)}")
    
    def get_file_info(self, filename: str, folder_path: str = "") -> Optional[Dict[str, Any]]:
        """Get detailed file information for preview"""
        try:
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
                return None
            
            if not os.path.exists(filepath) or not os.path.isfile(filepath):
                return None
            
            file_size = os.path.getsize(filepath)
            ext = get_file_extension(filename)
            category = get_file_category(ext)
            mime_type = get_mime_type(filename)
            preview_type = self.get_preview_type(filename)
            
            return {
                'name': filename,
                'size': file_size,
                'extension': ext,
                'category': category,
                'mime_type': mime_type,
                'preview_type': preview_type,
                'can_preview': self.can_preview(filename, file_size),
                'modified': os.path.getmtime(filepath)
            }
        except Exception:
            return None
    
    def get_text_preview(self, filename: str, folder_path: str = "", max_lines: int = 100) -> Optional[str]:
        """Get text file preview"""
        try:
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
                return None
            
            if not os.path.exists(filepath) or not os.path.isfile(filepath):
                return None
            
            # Check if it's a text file
            ext = get_file_extension(filename)
            text_extensions = ['txt', 'md', 'json', 'xml', 'html', 'css', 'js', 'py', 'java', 'c', 'cpp', 'go', 'rs']
            
            if ext not in text_extensions:
                return None
            
            # Read file content
            with open(filepath, 'r', encoding='utf-8', errors='ignore') as f:
                lines = []
                for i, line in enumerate(f):
                    if i >= max_lines:
                        lines.append(f'\n... (truncated at {max_lines} lines)')
                        break
                    lines.append(line)
                
                return ''.join(lines)
        except Exception:
            return None


class InteractionHandler:
    """Handles file interactions like likes, comments, etc."""
    
    def __init__(self):
        pass
    
    def like_file(self, file_id: int, user_id: int) -> Dict[str, Any]:
        """Like a file"""
        from db.database import db
        
        try:
            # Check if already liked
            existing = db.execute_one(
                "SELECT id FROM file_likes WHERE file_id = ? AND user_id = ?",
                (file_id, user_id)
            )
            
            if existing:
                # Unlike
                db.execute_update("DELETE FROM file_likes WHERE file_id = ? AND user_id = ?", (file_id, user_id))
                return {'success': True, 'action': 'unliked'}
            else:
                # Like
                db.execute_insert("INSERT INTO file_likes (file_id, user_id) VALUES (?, ?)", (file_id, user_id))
                return {'success': True, 'action': 'liked'}
        except Exception as e:
            return {'success': False, 'error': str(e)}
    
    def get_like_count(self, file_id: int) -> int:
        """Get like count for file"""
        from db.database import db
        
        result = db.execute_one("SELECT COUNT(*) as count FROM file_likes WHERE file_id = ?", (file_id,))
        return result['count'] if result else 0
    
    def has_liked(self, file_id: int, user_id: int) -> bool:
        """Check if user has liked file"""
        from db.database import db
        
        result = db.execute_one(
            "SELECT id FROM file_likes WHERE file_id = ? AND user_id = ?",
            (file_id, user_id)
        )
        return result is not None


# Singleton instances
preview_handler = PreviewHandler()
interaction_handler = InteractionHandler()
