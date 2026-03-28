"""
Search and Organization module - handles file search and organization
"""
import os
from typing import List, Dict, Any, Optional
from config import UPLOAD_DIR, SEARCH_RESULTS_PER_PAGE
from file_manager import file_manager
from db.database import file_db, db
from utils import get_file_extension, get_file_category, generate_pagination


class SearchHandler:
    """Handles file search and organization"""
    
    def __init__(self):
        pass
    
    def search_files(self, query: str, user_id: int = None, page: int = 1, 
                    category: str = None, file_type: str = None) -> Dict[str, Any]:
        """Search files with filters"""
        if not query or not isinstance(query, str) or len(query) > 100:
            return {'success': False, 'error': 'Invalid search query'}
        
        # Search in database
        if user_id:
            files = file_db.search_files(query, user_id)
        else:
            files = file_db.search_files(query)
        
        # Apply filters
        if category:
            files = [f for f in files if get_file_category(f.get('file_extension', '')) == category]
        
        if file_type:
            files = [f for f in files if f.get('file_extension') == file_type]
        
        # Apply pagination
        pagination = generate_pagination(len(files), page, SEARCH_RESULTS_PER_PAGE)
        paginated_files = files[pagination['start']:pagination['end']]
        
        return {
            'success': True,
            'files': paginated_files,
            'pagination': pagination,
            'query': query
        }
    
    def search_filesystem(self, query: str, relative_path: str = "") -> List[Dict[str, Any]]:
        """Search files in filesystem"""
        return file_manager.search_files(query, relative_path)
    
    def get_files_by_category(self, user_id: int = None) -> Dict[str, List[Dict[str, Any]]]:
        """Get files organized by category"""
        if user_id:
            files = file_db.get_user_files(user_id, limit=1000)
        else:
            files = file_db.get_all_files(limit=1000)
        
        categorized = {
            'image': [],
            'video': [],
            'audio': [],
            'document': [],
            'archive': [],
            'code': [],
            'other': []
        }
        
        for file in files:
            category = get_file_category(file.get('file_extension', ''))
            if category in categorized:
                categorized[category].append(file)
            else:
                categorized['other'].append(file)
        
        return categorized
    
    def get_recent_files(self, user_id: int = None, limit: int = 20) -> List[Dict[str, Any]]:
        """Get recently uploaded files"""
        if user_id:
            return file_db.get_user_files(user_id, limit=limit)
        return file_db.get_all_files(limit=limit)
    
    def get_popular_files(self, limit: int = 20) -> List[Dict[str, Any]]:
        """Get most downloaded files"""
        files = db.execute(
            "SELECT * FROM files ORDER BY download_count DESC LIMIT ?",
            (limit,)
        )
        return [dict(f) for f in files]
    
    def get_files_by_extension(self, extension: str, user_id: int = None) -> List[Dict[str, Any]]:
        """Get files by extension"""
        if user_id:
            files = db.execute(
                "SELECT * FROM files WHERE user_id = ? AND file_extension = ? ORDER BY created_at DESC",
                (user_id, extension)
            )
        else:
            files = db.execute(
                "SELECT * FROM files WHERE file_extension = ? ORDER BY created_at DESC",
                (extension,)
            )
        return [dict(f) for f in files]
    
    def get_files_by_date_range(self, start_date: str, end_date: str, user_id: int = None) -> List[Dict[str, Any]]:
        """Get files by date range"""
        if user_id:
            files = db.execute(
                "SELECT * FROM files WHERE user_id = ? AND created_at BETWEEN ? AND ? ORDER BY created_at DESC",
                (user_id, start_date, end_date)
            )
        else:
            files = db.execute(
                "SELECT * FROM files WHERE created_at BETWEEN ? AND ? ORDER BY created_at DESC",
                (start_date, end_date)
            )
        return [dict(f) for f in files]
    
    def get_file_types(self) -> List[Dict[str, Any]]:
        """Get all file types with counts"""
        types = db.execute(
            "SELECT file_extension, COUNT(*) as count, SUM(file_size) as total_size FROM files GROUP BY file_extension ORDER BY count DESC"
        )
        return [dict(t) for t in types]
    
    def add_tag(self, file_id: int, tag_name: str, color: str = '#6366f1') -> Dict[str, Any]:
        """Add tag to file"""
        try:
            # Get or create tag
            tag = db.execute_one("SELECT id FROM tags WHERE name = ?", (tag_name,))
            if not tag:
                tag_id = db.execute_insert("INSERT INTO tags (name, color) VALUES (?, ?)", (tag_name, color))
            else:
                tag_id = tag['id']
            
            # Add file-tag relationship
            db.execute_insert("INSERT OR IGNORE INTO file_tags (file_id, tag_id) VALUES (?, ?)", (file_id, tag_id))
            
            return {'success': True, 'tag_id': tag_id}
        except Exception as e:
            return {'success': False, 'error': str(e)}
    
    def remove_tag(self, file_id: int, tag_name: str) -> Dict[str, Any]:
        """Remove tag from file"""
        try:
            tag = db.execute_one("SELECT id FROM tags WHERE name = ?", (tag_name,))
            if tag:
                db.execute_update("DELETE FROM file_tags WHERE file_id = ? AND tag_id = ?", (file_id, tag['id']))
            return {'success': True}
        except Exception as e:
            return {'success': False, 'error': str(e)}
    
    def get_file_tags(self, file_id: int) -> List[Dict[str, Any]]:
        """Get tags for a file"""
        tags = db.execute(
            "SELECT t.* FROM tags t JOIN file_tags ft ON t.id = ft.tag_id WHERE ft.file_id = ?",
            (file_id,)
        )
        return [dict(t) for t in tags]
    
    def get_all_tags(self) -> List[Dict[str, Any]]:
        """Get all tags with file counts"""
        tags = db.execute(
            "SELECT t.*, COUNT(ft.file_id) as file_count FROM tags t LEFT JOIN file_tags ft ON t.id = ft.tag_id GROUP BY t.id ORDER BY t.name"
        )
        return [dict(t) for t in tags]
    
    def get_files_by_tag(self, tag_name: str, user_id: int = None) -> List[Dict[str, Any]]:
        """Get files by tag"""
        if user_id:
            files = db.execute(
                """SELECT f.* FROM files f 
                   JOIN file_tags ft ON f.id = ft.file_id 
                   JOIN tags t ON ft.tag_id = t.id 
                   WHERE t.name = ? AND f.user_id = ? 
                   ORDER BY f.created_at DESC""",
                (tag_name, user_id)
            )
        else:
            files = db.execute(
                """SELECT f.* FROM files f 
                   JOIN file_tags ft ON f.id = ft.file_id 
                   JOIN tags t ON ft.tag_id = t.id 
                   WHERE t.name = ? 
                   ORDER BY f.created_at DESC""",
                (tag_name,)
            )
        return [dict(f) for f in files]


# Singleton instance
search_handler = SearchHandler()
