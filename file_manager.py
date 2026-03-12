"""
File Manager module - handles file system operations
Fixed version with proper streaming support
"""
import os
import shutil
from typing import List, Dict, Any, Optional
from config import UPLOAD_DIR, BLOCKED_EXTENSIONS, SANITIZE_FILENAMES
from utils import sanitize_filename, get_file_extension


class FileManager:
    """Manages file system operations"""
    
    def __init__(self, base_dir: str = None):
        self.base_dir = base_dir or UPLOAD_DIR
        os.makedirs(self.base_dir, exist_ok=True)
    
    def get_current_dir(self, relative_path: str = "") -> str:
        """Get full path for relative path"""
        if not relative_path:
            return self.base_dir
        
        safe_path = relative_path.replace('..', '').replace('//', '/').strip('/')
        full_path = os.path.join(self.base_dir, safe_path)
        
        real_full = os.path.realpath(full_path)
        real_base = os.path.realpath(self.base_dir)
        
        if not real_full.startswith(real_base):
            return self.base_dir
        
        return full_path
    
    def list_items(self, relative_path: str = "") -> List[Dict[str, Any]]:
        """List files and folders in the given path"""
        current_dir = self.get_current_dir(relative_path)
        items = []
        
        if not os.path.exists(current_dir):
            return items
        
        for name in os.listdir(current_dir):
            item_path = os.path.join(current_dir, name)
            
            if os.path.isdir(item_path):
                item_count = len(os.listdir(item_path)) if os.path.exists(item_path) else 0
                items.append({
                    'name': name,
                    'isFolder': True,
                    'itemCount': item_count,
                    'modified': os.path.getmtime(item_path) * 1000
                })
            elif os.path.isfile(item_path):
                items.append({
                    'name': name,
                    'isFolder': False,
                    'size': os.path.getsize(item_path),
                    'modified': os.path.getmtime(item_path) * 1000
                })
        
        # Sort: folders first (alphabetical), then files (by date)
        folders = [i for i in items if i['isFolder']]
        files = [i for i in items if not i['isFolder']]
        
        folders.sort(key=lambda x: x['name'].lower())
        files.sort(key=lambda x: x['modified'], reverse=True)
        
        return folders + files
    
    def create_folder(self, folder_name: str, relative_path: str = "") -> Dict[str, Any]:
        """Create a new folder"""
        current_dir = self.get_current_dir(relative_path)
        
        if SANITIZE_FILENAMES:
            folder_name = sanitize_filename(folder_name)
        
        if not folder_name:
            return {'success': False, 'error': 'Nama folder tidak valid'}
        
        folder_path = os.path.join(current_dir, folder_name)
        
        if os.path.exists(folder_path):
            return {'success': False, 'error': 'Folder sudah ada'}
        
        try:
            os.makedirs(folder_path, exist_ok=True)
            return {'success': True}
        except Exception as e:
            return {'success': False, 'error': str(e)}
    
    def delete_item(self, item_name: str, relative_path: str = "") -> Dict[str, Any]:
        """Delete a file or folder"""
        current_dir = self.get_current_dir(relative_path)
        item_path = os.path.join(current_dir, item_name)
        
        # Security check
        real_item = os.path.realpath(item_path)
        real_base = os.path.realpath(self.base_dir)
        
        if not real_item.startswith(real_base):
            return {'success': False, 'error': 'Akses ditolak'}
        
        if not os.path.exists(item_path):
            return {'success': False, 'error': 'Item tidak ditemukan'}
        
        try:
            if os.path.isdir(item_path):
                shutil.rmtree(item_path)
            else:
                os.remove(item_path)
            return {'success': True}
        except Exception as e:
            return {'success': False, 'error': str(e)}
    
    def save_file(self, filename: str, content: bytes, relative_path: str = "") -> Dict[str, Any]:
        """Save a file (legacy method)"""
        return self.save_file_streaming(filename, content, relative_path)
    
    def save_file_streaming(self, filename: str, content: bytes, relative_path: str = "") -> Dict[str, Any]:
        """Save a file with proper size validation"""
        current_dir = self.get_current_dir(relative_path)
        
        if SANITIZE_FILENAMES:
            filename = sanitize_filename(filename)
        
        if not filename:
            return {'success': False, 'error': 'Nama file tidak valid'}
        
        # Check blocked extensions
        ext = get_file_extension(filename)
        if ext in BLOCKED_EXTENSIONS:
            return {'success': False, 'error': f'Ekstensi .{ext} tidak diperbolehkan'}
        
        filepath = os.path.join(current_dir, filename)
        
        # Handle duplicate filenames
        counter = 1
        name, ext = os.path.splitext(filename)
        while os.path.exists(filepath):
            filepath = os.path.join(current_dir, f"{name}_{counter}{ext}")
            counter += 1
        
        try:
            # Write the entire content at once - ensures complete file
            with open(filepath, 'wb') as f:
                f.write(content)
            
            # Verify the file was written correctly
            saved_size = os.path.getsize(filepath)
            
            if saved_size != len(content):
                # Size mismatch - delete and report error
                os.remove(filepath)
                return {
                    'success': False, 
                    'error': f'Size mismatch: expected {len(content)}, got {saved_size}'
                }
            
            return {
                'success': True,
                'filename': os.path.basename(filepath),
                'size': saved_size
            }
        except Exception as e:
            return {'success': False, 'error': str(e)}
    
    def get_file_info(self, filename: str, relative_path: str = "") -> Optional[Dict[str, Any]]:
        """Get file information"""
        current_dir = self.get_current_dir(relative_path)
        filepath = os.path.join(current_dir, filename)
        
        if not os.path.exists(filepath) or not os.path.isfile(filepath):
            return None
        
        return {
            'name': os.path.basename(filepath),
            'size': os.path.getsize(filepath),
            'path': filepath,
            'modified': os.path.getmtime(filepath)
        }
    
    def file_exists(self, filename: str, relative_path: str = "") -> bool:
        """Check if file exists"""
        current_dir = self.get_current_dir(relative_path)
        filepath = os.path.join(current_dir, filename)
        return os.path.exists(filepath) and os.path.isfile(filepath)


# Singleton instance
file_manager = FileManager()
