"""
File Manager module - handles file system operations
Enhanced with database integration
"""
import os
import shutil
import hashlib
from typing import List, Dict, Any, Optional
from config import UPLOAD_DIR, BLOCKED_EXTENSIONS, SANITIZE_FILENAMES
from utils import sanitize_filename, get_file_extension, get_mime_type, calculate_checksum
from db.database import file_db, activity_log_db


class FileManager:
    """Manages file system operations with database integration"""
    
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
                # Get file info from database if available
                db_file = file_db.get_file_by_path(item_path)
                download_count = db_file['download_count'] if db_file else 0
                
                items.append({
                    'name': name,
                    'isFolder': False,
                    'size': os.path.getsize(item_path),
                    'modified': os.path.getmtime(item_path) * 1000,
                    'download_count': download_count
                })
        
        # Sort: folders first (alphabetical), then files (by date)
        folders = [i for i in items if i['isFolder']]
        files = [i for i in items if not i['isFolder']]
        
        folders.sort(key=lambda x: x['name'].lower())
        files.sort(key=lambda x: x['modified'], reverse=True)
        
        return folders + files
    
    def create_folder(self, folder_name: str, relative_path: str = "", user_id: int = None) -> Dict[str, Any]:
        """Create a new folder"""
        current_dir = self.get_current_dir(relative_path)
        
        if SANITIZE_FILENAMES:
            folder_name = sanitize_filename(folder_name)
        
        if not folder_name:
            return {'success': False, 'error': 'Invalid folder name'}
        
        folder_path = os.path.join(current_dir, folder_name)
        
        if os.path.exists(folder_path):
            return {'success': False, 'error': 'Folder already exists'}
        
        try:
            os.makedirs(folder_path, exist_ok=True)
            
            # Log activity
            if user_id:
                activity_log_db.log_activity(
                    user_id, 
                    'create_folder', 
                    f'Created folder: {folder_name} in {relative_path or "root"}'
                )
            
            return {'success': True}
        except Exception as e:
            return {'success': False, 'error': str(e)}
    
    def delete_item(self, item_name: str, relative_path: str = "", user_id: int = None) -> Dict[str, Any]:
        """Delete a file or folder"""
        current_dir = self.get_current_dir(relative_path)
        item_path = os.path.join(current_dir, item_name)
        
        # Security check
        real_item = os.path.realpath(item_path)
        real_base = os.path.realpath(self.base_dir)
        
        if not real_item.startswith(real_base):
            return {'success': False, 'error': 'Access denied'}
        
        if not os.path.exists(item_path):
            return {'success': False, 'error': 'Item not found'}
        
        try:
            is_dir = os.path.isdir(item_path)
            
            if is_dir:
                shutil.rmtree(item_path)
            else:
                # Delete from database if exists
                db_file = file_db.get_file_by_path(item_path)
                if db_file:
                    file_db.delete_file(db_file['id'])
                os.remove(item_path)
            
            # Log activity
            if user_id:
                activity_type = 'delete_folder' if is_dir else 'delete_file'
                activity_log_db.log_activity(
                    user_id,
                    activity_type,
                    f'Deleted {"folder" if is_dir else "file"}: {item_name} from {relative_path or "root"}'
                )
            
            return {'success': True}
        except Exception as e:
            return {'success': False, 'error': str(e)}
    
    def save_file(self, filename: str, content: bytes, relative_path: str = "", user_id: int = None) -> Dict[str, Any]:
        """Save a file with database tracking"""
        current_dir = self.get_current_dir(relative_path)
        
        if SANITIZE_FILENAMES:
            filename = sanitize_filename(filename)
        
        if not filename:
            return {'success': False, 'error': 'Invalid filename'}
        
        # Check blocked extensions
        ext = get_file_extension(filename)
        if ext in BLOCKED_EXTENSIONS:
            return {'success': False, 'error': f'Extension .{ext} is not allowed'}
        
        filepath = os.path.join(current_dir, filename)
        
        # Handle duplicate filenames
        counter = 1
        name, ext = os.path.splitext(filename)
        original_filename = filename
        while os.path.exists(filepath):
            filename = f"{name}_{counter}{ext}"
            filepath = os.path.join(current_dir, filename)
            counter += 1
        
        try:
            # Write the entire content at once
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
            
            # Calculate checksum
            checksum = calculate_checksum(filepath)
            
            # Add to database
            file_id = file_db.add_file(
                user_id=user_id,
                filename=filename,
                original_filename=original_filename,
                filepath=filepath,
                file_size=saved_size,
                file_type=get_file_extension(filename),
                file_extension=ext,
                mime_type=get_mime_type(filename),
                checksum=checksum
            )
            
            # Log activity
            if user_id:
                activity_log_db.log_activity(
                    user_id,
                    'upload_file',
                    f'Uploaded file: {filename} ({saved_size} bytes)'
                )
            
            return {
                'success': True,
                'filename': filename,
                'size': saved_size,
                'file_id': file_id
            }
        except Exception as e:
            return {'success': False, 'error': str(e)}
    
    def get_file_info(self, filename: str, relative_path: str = "") -> Optional[Dict[str, Any]]:
        """Get file information"""
        current_dir = self.get_current_dir(relative_path)
        filepath = os.path.join(current_dir, filename)
        
        if not os.path.exists(filepath) or not os.path.isfile(filepath):
            return None
        
        # Get database info if available
        db_file = file_db.get_file_by_path(filepath)
        
        info = {
            'name': os.path.basename(filepath),
            'size': os.path.getsize(filepath),
            'path': filepath,
            'modified': os.path.getmtime(filepath),
            'extension': get_file_extension(filename),
            'mime_type': get_mime_type(filename)
        }
        
        if db_file:
            info['download_count'] = db_file['download_count']
            info['checksum'] = db_file['checksum']
            info['created_at'] = db_file['created_at']
        
        return info
    
    def file_exists(self, filename: str, relative_path: str = "") -> bool:
        """Check if file exists"""
        current_dir = self.get_current_dir(relative_path)
        filepath = os.path.join(current_dir, filename)
        return os.path.exists(filepath) and os.path.isfile(filepath)
    
    def rename_item(self, old_name: str, new_name: str, relative_path: str = "", user_id: int = None) -> Dict[str, Any]:
        """Rename a file or folder"""
        current_dir = self.get_current_dir(relative_path)
        old_path = os.path.join(current_dir, old_name)
        
        if SANITIZE_FILENAMES:
            new_name = sanitize_filename(new_name)
        
        if not new_name:
            return {'success': False, 'error': 'Invalid name'}
        
        new_path = os.path.join(current_dir, new_name)
        
        # Security check
        real_old = os.path.realpath(old_path)
        real_base = os.path.realpath(self.base_dir)
        
        if not real_old.startswith(real_base):
            return {'success': False, 'error': 'Access denied'}
        
        if not os.path.exists(old_path):
            return {'success': False, 'error': 'Item not found'}
        
        if os.path.exists(new_path):
            return {'success': False, 'error': 'Item with new name already exists'}
        
        try:
            os.rename(old_path, new_path)
            
            # Update database if it's a file
            if os.path.isfile(new_path):
                db_file = file_db.get_file_by_path(old_path)
                if db_file:
                    # Update filepath in database
                    from db.database import db
                    db.execute_update(
                        "UPDATE files SET filepath = ?, filename = ? WHERE id = ?",
                        (new_path, new_name, db_file['id'])
                    )
            
            # Log activity
            if user_id:
                activity_log_db.log_activity(
                    user_id,
                    'rename_item',
                    f'Renamed: {old_name} to {new_name}'
                )
            
            return {'success': True}
        except Exception as e:
            return {'success': False, 'error': str(e)}
    
    def move_item(self, item_name: str, source_path: str, dest_path: str, user_id: int = None) -> Dict[str, Any]:
        """Move a file or folder"""
        source_dir = self.get_current_dir(source_path)
        dest_dir = self.get_current_dir(dest_path)
        
        source_item = os.path.join(source_dir, item_name)
        dest_item = os.path.join(dest_dir, item_name)
        
        # Security checks
        real_source = os.path.realpath(source_item)
        real_dest = os.path.realpath(dest_item)
        real_base = os.path.realpath(self.base_dir)
        
        if not real_source.startswith(real_base) or not real_dest.startswith(real_base):
            return {'success': False, 'error': 'Access denied'}
        
        if not os.path.exists(source_item):
            return {'success': False, 'error': 'Item not found'}
        
        if os.path.exists(dest_item):
            return {'success': False, 'error': 'Item already exists in destination'}
        
        try:
            shutil.move(source_item, dest_item)
            
            # Update database if it's a file
            if os.path.isfile(dest_item):
                db_file = file_db.get_file_by_path(source_item)
                if db_file:
                    from db.database import db
                    db.execute_update(
                        "UPDATE files SET filepath = ? WHERE id = ?",
                        (dest_item, db_file['id'])
                    )
            
            # Log activity
            if user_id:
                activity_log_db.log_activity(
                    user_id,
                    'move_item',
                    f'Moved: {item_name} from {source_path or "root"} to {dest_path or "root"}'
                )
            
            return {'success': True}
        except Exception as e:
            return {'success': False, 'error': str(e)}
    
    def copy_item(self, item_name: str, source_path: str, dest_path: str, user_id: int = None) -> Dict[str, Any]:
        """Copy a file or folder"""
        source_dir = self.get_current_dir(source_path)
        dest_dir = self.get_current_dir(dest_path)
        
        source_item = os.path.join(source_dir, item_name)
        dest_item = os.path.join(dest_dir, item_name)
        
        # Security checks
        real_source = os.path.realpath(source_item)
        real_dest = os.path.realpath(dest_item)
        real_base = os.path.realpath(self.base_dir)
        
        if not real_source.startswith(real_base) or not real_dest.startswith(real_base):
            return {'success': False, 'error': 'Access denied'}
        
        if not os.path.exists(source_item):
            return {'success': False, 'error': 'Item not found'}
        
        # Handle duplicate names
        counter = 1
        name, ext = os.path.splitext(item_name)
        while os.path.exists(dest_item):
            new_name = f"{name}_{counter}{ext}"
            dest_item = os.path.join(dest_dir, new_name)
            counter += 1
        
        try:
            if os.path.isdir(source_item):
                shutil.copytree(source_item, dest_item)
            else:
                shutil.copy2(source_item, dest_item)
                
                # Add to database
                file_size = os.path.getsize(dest_item)
                checksum = calculate_checksum(dest_item)
                file_db.add_file(
                    user_id=user_id,
                    filename=os.path.basename(dest_item),
                    original_filename=item_name,
                    filepath=dest_item,
                    file_size=file_size,
                    file_type=get_file_extension(item_name),
                    file_extension=ext,
                    mime_type=get_mime_type(item_name),
                    checksum=checksum
                )
            
            # Log activity
            if user_id:
                activity_log_db.log_activity(
                    user_id,
                    'copy_item',
                    f'Copied: {item_name} from {source_path or "root"} to {dest_path or "root"}'
                )
            
            return {'success': True, 'filename': os.path.basename(dest_item)}
        except Exception as e:
            return {'success': False, 'error': str(e)}
    
    def get_folder_size(self, folder_path: str) -> int:
        """Get total size of folder"""
        total_size = 0
        for dirpath, dirnames, filenames in os.walk(folder_path):
            for f in filenames:
                fp = os.path.join(dirpath, f)
                if os.path.exists(fp):
                    total_size += os.path.getsize(fp)
        return total_size
    
    def search_files(self, query: str, relative_path: str = "") -> List[Dict[str, Any]]:
        """Search files by name"""
        current_dir = self.get_current_dir(relative_path)
        results = []
        
        query_lower = query.lower()
        
        for root, dirs, files in os.walk(current_dir):
            for name in files:
                if query_lower in name.lower():
                    filepath = os.path.join(root, name)
                    rel_path = os.path.relpath(filepath, current_dir)
                    
                    results.append({
                        'name': name,
                        'path': rel_path,
                        'size': os.path.getsize(filepath),
                        'modified': os.path.getmtime(filepath)
                    })
        
        return results


# Singleton instance
file_manager = FileManager()
