#!/usr/bin/env python3
"""
File Transfer Server - Main Entry Point
Enhanced with authentication, database, and advanced features
"""
import http.server
import socketserver
import urllib.parse
import json
import os
import sys

# Import configuration
from config import PORT, SERVER_HOST, UPLOAD_DIR, APP_TITLE, APP_SUBTITLE

# Import handlers
from file_manager import file_manager
from upload_handler import upload_handler
from download_handler import download_handler, folder_download_handler

# Import routes
from routes import auth_handler, search_handler, preview_handler, admin_handler, analytics_handler

# Import utilities
from utils import (
    send_json_response, send_html_response, send_redirect,
    format_size, format_datetime, escape_html, get_file_extension,
    get_client_ip, get_user_agent
)


def get_local_ip():
    """Get local IP address"""
    try:
        import socket
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.settimeout(2)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except:
        try:
            hostname = socket.gethostname()
            return socket.getaddrinfo(hostname, None, socket.AF_INET)[0][4][0]
        except:
            return "localhost"


IP = get_local_ip()


def _generate_users_table_rows(users: list) -> str:
    """Generate HTML table rows for users list"""
    if not users:
        return '<tr><td colspan="8" style="text-align: center;">No users found</td></tr>'
    
    rows = []
    for user in users:
        status_class = 'status-active' if user.get('is_active') else 'status-inactive'
        status_text = 'Active' if user.get('is_active') else 'Inactive'
        role_class = 'role-admin' if user.get('role') == 'admin' else 'role-user'
        
        created_at = user.get('created_at', '')
        if created_at:
            try:
                created_at = format_datetime(created_at)
            except:
                pass
        
        last_login = user.get('last_login', '')
        if last_login:
            try:
                last_login = format_datetime(last_login)
            except:
                pass
        
        rows.append(f'''
            <tr>
                <td>{user.get('id', '')}</td>
                <td>{escape_html(str(user.get('username', '')))}</td>
                <td>{escape_html(str(user.get('email', '')))}</td>
                <td><span class="badge {role_class}">{user.get('role', 'user')}</span></td>
                <td><span class="badge {status_class}">{status_text}</span></td>
                <td>{created_at}</td>
                <td>{last_login}</td>
                <td>
                    <button class="btn btn-sm btn-danger" onclick="deleteUser({user.get('id', '')})">
                        <i class="fas fa-trash"></i>
                    </button>
                </td>
            </tr>
        ''')
    
    return '\n'.join(rows)


def _generate_files_table_rows(files: list) -> str:
    """Generate HTML table rows for files list"""
    if not files:
        return '<tr><td colspan="8" style="text-align: center;">No files found</td></tr>'
    
    rows = []
    for file in files:
        file_size = format_size(file.get('file_size', 0))
        file_extension = file.get('file_extension', '')
        file_icon = get_file_extension(file.get('filename', ''))
        
        created_at = file.get('created_at', '')
        if created_at:
            try:
                created_at = format_datetime(created_at)
            except:
                pass
        
        rows.append(f'''
            <tr>
                <td>{file.get('id', '')}</td>
                <td><i class="fas {file_icon}"></i> {escape_html(str(file.get('filename', '')))}</td>
                <td>{file_size}</td>
                <td>{file_extension.upper() if file_extension else 'Unknown'}</td>
                <td>{file.get('download_count', 0)}</td>
                <td>{escape_html(str(file.get('username', 'Unknown')))}</td>
                <td>{created_at}</td>
                <td>
                    <button class="btn btn-sm btn-danger" onclick="deleteFile({file.get('id', '')})">
                        <i class="fas fa-trash"></i>
                    </button>
                </td>
            </tr>
        ''')
    
    return '\n'.join(rows)


def _generate_pagination(current_page: int, total_pages: int, base_url: str) -> str:
    """Generate pagination HTML"""
    if total_pages <= 1:
        return ''
    
    html_parts = []
    
    # Previous button
    if current_page > 1:
        html_parts.append(f'<a href="{base_url}?page={current_page - 1}" class="pagination-btn">&laquo; Previous</a>')
    else:
        html_parts.append('<span class="pagination-btn disabled">&laquo; Previous</span>')
    
    # Page numbers
    start_page = max(1, current_page - 2)
    end_page = min(total_pages, current_page + 2)
    
    if start_page > 1:
        html_parts.append(f'<a href="{base_url}?page=1" class="pagination-btn">1</a>')
        if start_page > 2:
            html_parts.append('<span class="pagination-btn disabled">...</span>')
    
    for page in range(start_page, end_page + 1):
        if page == current_page:
            html_parts.append(f'<span class="pagination-btn active">{page}</span>')
        else:
            html_parts.append(f'<a href="{base_url}?page={page}" class="pagination-btn">{page}</a>')
    
    if end_page < total_pages:
        if end_page < total_pages - 1:
            html_parts.append('<span class="pagination-btn disabled">...</span>')
        html_parts.append(f'<a href="{base_url}?page={total_pages}" class="pagination-btn">{total_pages}</a>')
    
    # Next button
    if current_page < total_pages:
        html_parts.append(f'<a href="{base_url}?page={current_page + 1}" class="pagination-btn">Next &raquo;</a>')
    else:
        html_parts.append('<span class="pagination-btn disabled">Next &raquo;</span>')
    
    return '\n'.join(html_parts)

# Import templates
from templates import render_template


class FileTransferHandler(http.server.SimpleHTTPRequestHandler):
    """Main HTTP request handler with enhanced features"""
    
    def do_GET(self):
        """Handle GET requests"""
        parsed_path = urllib.parse.urlparse(self.path)
        path = parsed_path.path
        query = urllib.parse.parse_qs(parsed_path.query)
        
        # Get current user
        current_user = auth_handler.require_auth(self)
        
        # API routes
        if path.startswith('/api/'):
            self._handle_api_get(path, query, current_user)
            return
        
        # Static files
        if path.startswith('/static/'):
            self._serve_static_file(path)
            return
        
        # Preview routes
        if path.startswith('/preview/'):
            self._handle_preview(path, current_user)
            return
        
        # Download routes
        if path.startswith('/download/'):
            self._handle_download(path, current_user)
            return
        
        if path.startswith('/download-folder/'):
            self._handle_folder_download(path, current_user)
            return
        
        # Page routes
        if path == '/login':
            self._render_login_page()
            return
        
        if path == '/register':
            self._render_register_page()
            return
        
        if path == '/logout':
            self._handle_logout()
            return
        
        if path == '/admin' or path.startswith('/admin/'):
            if not current_user or current_user['role'] != 'admin':
                send_redirect(self, '/login')
                return
            self._handle_admin_routes(path, query, current_user)
            return
        
        # Main dashboard
        if path == '/' or path == '/index.html':
            if not current_user:
                send_redirect(self, '/login')
                return
            self._render_dashboard(current_user, query)
            return
        
        # 404
        self.send_error(404, "Page not found")
    
    def do_POST(self):
        """Handle POST requests"""
        parsed_path = urllib.parse.urlparse(self.path)
        path = parsed_path.path
        
        # Get current user
        current_user = auth_handler.require_auth(self)
        
        # API routes
        if path.startswith('/api/'):
            self._handle_api_post(path, current_user)
            return
        
        # Auth routes
        if path == '/login':
            self._handle_login()
            return
        
        if path == '/register':
            self._handle_register()
            return
        
        # Upload route
        if path == '/upload':
            if not current_user:
                send_json_response(self, {'success': False, 'error': 'Unauthorized'}, 401)
                return
            self._handle_upload(current_user)
            return
        
        # Admin routes
        if path.startswith('/admin/'):
            if not current_user or current_user['role'] != 'admin':
                send_json_response(self, {'success': False, 'error': 'Unauthorized'}, 401)
                return
            self._handle_admin_post(path, current_user)
            return
        
        self.send_error(404, "Page not found")
    
    def do_OPTIONS(self):
        """Handle OPTIONS requests for CORS"""
        self.send_response(200)
        # Only send CORS headers if enabled
        from config import ENABLE_CORS
        if ENABLE_CORS:
            self.send_header('Access-Control-Allow-Origin', '*')
            self.send_header('Access-Control-Allow-Methods', 'GET, POST, PUT, DELETE, OPTIONS')
            self.send_header('Access-Control-Allow-Headers', 'Content-Type, Authorization')
        self.end_headers()
    
    def _add_security_headers(self):
        """Add security headers to response"""
        # Prevent clickjacking
        self.send_header('X-Frame-Options', 'DENY')
        # Prevent MIME type sniffing
        self.send_header('X-Content-Type-Options', 'nosniff')
        # Enable XSS protection
        self.send_header('X-XSS-Protection', '1; mode=block')
        # Strict Transport Security (for HTTPS)
        self.send_header('Strict-Transport-Security', 'max-age=31536000; includeSubDomains')
        # Content Security Policy
        self.send_header('Content-Security-Policy', "default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'")
        # Referrer Policy
        self.send_header('Referrer-Policy', 'strict-origin-when-cross-origin')
    
    def _handle_api_get(self, path: str, query: dict, current_user: dict):
        """Handle API GET requests"""
        # Files list
        if path == '/api/files':
            current_path = query.get('path', [''])[0]
            items = file_manager.list_items(current_path)
            send_json_response(self, items)
            return
        
        # Search files
        if path == '/api/search':
            search_query = query.get('q', [''])[0]
            page = int(query.get('page', ['1'])[0])
            category = query.get('category', [None])[0]
            file_type = query.get('type', [None])[0]
            
            user_id = current_user['user_id'] if current_user else None
            result = search_handler.search_files(search_query, user_id, page, category, file_type)
            send_json_response(self, result)
            return
        
        # File info
        if path == '/api/file-info':
            filename = query.get('filename', [''])[0]
            folder_path = query.get('path', [''])[0]
            info = preview_handler.get_file_info(filename, folder_path)
            if info:
                send_json_response(self, info)
            else:
                send_json_response(self, {'error': 'File not found'}, 404)
            return
        
        # User stats
        if path == '/api/user/stats' and current_user:
            from db.database import file_db
            stats = file_db.get_file_stats()
            send_json_response(self, stats)
            return
        
        # Admin stats
        if path == '/api/admin/stats' and current_user and current_user['role'] == 'admin':
            stats = admin_handler.get_dashboard_stats()
            send_json_response(self, stats)
            return
        
        # Analytics - Upload trends
        if path == '/api/analytics/trends' and current_user and current_user['role'] == 'admin':
            days = int(query.get('days', ['30'])[0])
            trends = analytics_handler.get_upload_trends(days)
            send_json_response(self, trends)
            return
        
        # Analytics - Download trends
        if path == '/api/analytics/downloads' and current_user and current_user['role'] == 'admin':
            days = int(query.get('days', ['30'])[0])
            trends = analytics_handler.get_download_trends(days)
            send_json_response(self, trends)
            return
        
        # Analytics - File type distribution
        if path == '/api/analytics/file-types' and current_user and current_user['role'] == 'admin':
            distribution = analytics_handler.get_file_type_distribution()
            send_json_response(self, distribution)
            return
        
        # Analytics - Hourly activity
        if path == '/api/analytics/hourly' and current_user and current_user['role'] == 'admin':
            hourly = analytics_handler.get_hourly_activity()
            send_json_response(self, hourly)
            return
        
        # Analytics - Top uploaders
        if path == '/api/analytics/top-uploaders' and current_user and current_user['role'] == 'admin':
            limit = int(query.get('limit', ['10'])[0])
            uploaders = analytics_handler.get_top_uploaders(limit)
            send_json_response(self, uploaders)
            return
        
        # Analytics - Top downloaded files
        if path == '/api/analytics/top-downloaded' and current_user and current_user['role'] == 'admin':
            limit = int(query.get('limit', ['10'])[0])
            files = analytics_handler.get_top_downloaded_files(limit)
            send_json_response(self, files)
            return
        
        send_json_response(self, {'error': 'Not found'}, 404)
    
    def _handle_api_post(self, path: str, current_user: dict):
        """Handle API POST requests"""
        content_length = int(self.headers.get('Content-Length', 0))
        body = self.rfile.read(content_length).decode('utf-8') if content_length > 0 else '{}'
        
        try:
            data = json.loads(body) if body else {}
        except json.JSONDecodeError:
            data = {}
        
        # Create folder
        if path == '/api/create-folder':
            folder_name = data.get('name', '')
            current_path = data.get('path', '')
            user_id = current_user['user_id'] if current_user else None
            result = file_manager.create_folder(folder_name, current_path, user_id)
            send_json_response(self, result)
            return
        
        # Delete item
        if path == '/api/delete':
            item_name = data.get('name', '')
            current_path = data.get('path', '')
            user_id = current_user['user_id'] if current_user else None
            result = file_manager.delete_item(item_name, current_path, user_id)
            send_json_response(self, result)
            return
        
        # Rename item
        if path == '/api/rename':
            old_name = data.get('old_name', '')
            new_name = data.get('new_name', '')
            current_path = data.get('path', '')
            user_id = current_user['user_id'] if current_user else None
            result = file_manager.rename_item(old_name, new_name, current_path, user_id)
            send_json_response(self, result)
            return
        
        # Admin: Update user
        if path == '/api/admin/user/update' and current_user and current_user['role'] == 'admin':
            user_id = data.get('user_id')
            result = admin_handler.update_user(user_id, **data)
            send_json_response(self, result)
            return
        
        # Admin: Delete user
        if path == '/api/admin/user/delete' and current_user and current_user['role'] == 'admin':
            user_id = data.get('user_id')
            result = admin_handler.delete_user(user_id)
            send_json_response(self, result)
            return
        
        # Admin: Delete file
        if path == '/api/admin/file/delete' and current_user and current_user['role'] == 'admin':
            file_id = data.get('file_id')
            result = admin_handler.delete_file(file_id)
            send_json_response(self, result)
            return
        
        send_json_response(self, {'error': 'Not found'}, 404)
    
    def _handle_login(self):
        """Handle login request"""
        content_length = int(self.headers.get('Content-Length', 0))
        body = self.rfile.read(content_length).decode('utf-8') if content_length > 0 else '{}'
        
        try:
            data = json.loads(body)
        except json.JSONDecodeError:
            data = {}
        
        username = data.get('username', '')
        password = data.get('password', '')
        ip_address = get_client_ip(self)
        user_agent = get_user_agent(self)
        
        result = auth_handler.login(username, password, ip_address, user_agent)
        
        if result['success']:
            # Set session cookie with security flags
            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            # Add Secure flag for HTTPS (comment out for HTTP development)
            self.send_header('Set-Cookie', f"session={result['session_token']}; Path=/; HttpOnly; SameSite=Strict; Secure")
            self.end_headers()
            self.wfile.write(json.dumps(result).encode())
        else:
            send_json_response(self, result, 401)
    
    def _handle_register(self):
        """Handle registration request"""
        content_length = int(self.headers.get('Content-Length', 0))
        body = self.rfile.read(content_length).decode('utf-8') if content_length > 0 else '{}'
        
        try:
            data = json.loads(body)
        except json.JSONDecodeError:
            data = {}
        
        username = data.get('username', '')
        email = data.get('email', '')
        password = data.get('password', '')
        ip_address = get_client_ip(self)
        
        result = auth_handler.register(username, email, password, ip_address)
        
        if result['success']:
            send_json_response(self, result, 201)
        else:
            send_json_response(self, result, 400)
    
    def _handle_logout(self):
        """Handle logout request"""
        cookies = self.headers.get('Cookie', '')
        session_token = None
        
        for cookie in cookies.split(';'):
            cookie = cookie.strip()
            if cookie.startswith('session='):
                session_token = cookie.split('=', 1)[1]
                break
        
        if session_token:
            current_user = auth_handler.get_current_user(session_token)
            user_id = current_user['user_id'] if current_user else None
            ip_address = get_client_ip(self)
            auth_handler.logout(session_token, user_id, ip_address)
        
        self.send_response(302)
        self.send_header('Set-Cookie', 'session=; Path=/; HttpOnly; Max-Age=0')
        self.send_header('Location', '/login')
        self.end_headers()
    
    def _handle_upload(self, current_user: dict):
        """Handle file upload"""
        result = upload_handler.handle_upload(self, current_user['user_id'])
        
        if result.get('success'):
            send_json_response(self, result)
        else:
            send_json_response(self, result, 400)
    
    def _handle_download(self, path: str, current_user: dict):
        """Handle file download"""
        path_parts = path[10:].split('/', 1)
        filename = urllib.parse.unquote(path_parts[0])
        folder_path = urllib.parse.unquote(path_parts[1]) if len(path_parts) > 1 else ''
        
        user_id = current_user['user_id'] if current_user else None
        download_handler.handle_download(self, filename, folder_path, user_id)
    
    def _handle_folder_download(self, path: str, current_user: dict):
        """Handle folder download"""
        path_parts = path[16:].split('/', 1)
        folder_name = urllib.parse.unquote(path_parts[0])
        folder_path = urllib.parse.unquote(path_parts[1]) if len(path_parts) > 1 else ''
        
        user_id = current_user['user_id'] if current_user else None
        folder_download_handler.handle_folder_download(self, folder_name, folder_path, user_id)
    
    def _handle_preview(self, path: str, current_user: dict):
        """Handle file preview"""
        path_parts = path[9:].split('/', 1)
        filename = urllib.parse.unquote(path_parts[0])
        folder_path = urllib.parse.unquote(path_parts[1]) if len(path_parts) > 1 else ''
        
        preview_handler.handle_preview(self, filename, folder_path)
    
    def _handle_admin_routes(self, path: str, query: dict, current_user: dict):
        """Handle admin page routes"""
        if path == '/admin' or path == '/admin/':
            self._render_admin_dashboard(current_user)
            return
        
        if path == '/admin/users':
            self._render_admin_users(current_user, query)
            return
        
        if path == '/admin/files':
            self._render_admin_files(current_user, query)
            return
        
        if path == '/admin/analytics':
            self._render_admin_analytics(current_user)
            return
        
        if path == '/admin/settings':
            self._render_admin_settings(current_user)
            return
        
        self.send_error(404, "Page not found")
    
    def _handle_admin_post(self, path: str, current_user: dict):
        """Handle admin POST requests"""
        content_length = int(self.headers.get('Content-Length', 0))
        body = self.rfile.read(content_length).decode('utf-8') if content_length > 0 else '{}'
        
        try:
            data = json.loads(body)
        except json.JSONDecodeError:
            data = {}
        
        if path == '/admin/settings/save':
            result = admin_handler.update_system_settings(data)
            send_json_response(self, result)
            return
        
        send_json_response(self, {'error': 'Not found'}, 404)
    
    def _serve_static_file(self, path: str):
        """Serve static files"""
        # Remove /static/ prefix
        file_path = path[8:]
        static_dir = os.path.join(os.path.dirname(__file__), 'static')
        full_path = os.path.join(static_dir, file_path)
        
        # Security check
        real_path = os.path.realpath(full_path)
        real_static = os.path.realpath(static_dir)
        
        if not real_path.startswith(real_static):
            self.send_error(403, "Access denied")
            return
        
        if not os.path.exists(real_path) or not os.path.isfile(real_path):
            self.send_error(404, "File not found")
            return
        
        # Determine content type
        ext = get_file_extension(file_path)
        content_types = {
            'css': 'text/css',
            'js': 'application/javascript',
            'png': 'image/png',
            'jpg': 'image/jpeg',
            'jpeg': 'image/jpeg',
            'gif': 'image/gif',
            'svg': 'image/svg+xml',
            'ico': 'image/x-icon',
            'woff': 'font/woff',
            'woff2': 'font/woff2',
            'ttf': 'font/ttf',
            'eot': 'application/vnd.ms-fontobject'
        }
        
        content_type = content_types.get(ext, 'application/octet-stream')
        
        self.send_response(200)
        self.send_header('Content-Type', content_type)
        self.send_header('Cache-Control', 'no-cache, no-store, must-revalidate')
        self.end_headers()
        
        with open(real_path, 'rb') as f:
            self.wfile.write(f.read())
    
    def _render_login_page(self):
        """Render login page"""
        html = render_template('login.html', {
            'title': APP_TITLE,
            'subtitle': APP_SUBTITLE
        })
        send_html_response(self, html)
    
    def _render_register_page(self):
        """Render registration page"""
        html = render_template('register.html', {
            'title': APP_TITLE,
            'subtitle': APP_SUBTITLE
        })
        send_html_response(self, html)
    
    def _render_dashboard(self, current_user: dict, query: dict):
        """Render main dashboard"""
        current_path = query.get('path', [''])[0]
        success_msg = ""
        error_msg = ""
        
        if 'success' in query:
            count = query.get('count', ['1'])[0]
            success_msg = f'<div class="success-toast">✅ {count} file berhasil diupload!</div>'
        if 'folder-created' in query:
            success_msg = f'<div class="success-toast">✅ Folder berhasil dibuat!</div>'
        if 'deleted' in query:
            success_msg = f'<div class="success-toast">✅ Item berhasil dihapus!</div>'
        if 'error' in query:
            error_msg = query.get('error', ['Terjadi kesalahan'])[0]
            error_msg = f'<div class="error-toast">❌ {urllib.parse.unquote(error_msg)}</div>'
        
        html = render_template('dashboard.html', {
            'title': APP_TITLE,
            'subtitle': APP_SUBTITLE,
            'current_user': current_user,
            'current_path': current_path,
            'success_msg': success_msg,
            'error_msg': error_msg,
            'file_list': file_manager.list_items(current_path)
        })
        send_html_response(self, html)
    
    def _render_admin_dashboard(self, current_user: dict):
        """Render admin dashboard"""
        stats = admin_handler.get_dashboard_stats()
        html = render_template('admin/dashboard.html', {
            'title': f'{APP_TITLE} - Admin',
            'current_user': current_user,
            'stats': stats
        })
        send_html_response(self, html)
    
    def _render_admin_users(self, current_user: dict, query: dict):
        """Render admin users page"""
        page = int(query.get('page', ['1'])[0])
        users_data = admin_handler.get_all_users(page)
        
        # Generate HTML table rows and pagination
        users_table_rows = _generate_users_table_rows(users_data.get('users', []))
        pagination = _generate_pagination(
            users_data.get('page', 1),
            users_data.get('total_pages', 1),
            '/admin/users'
        )
        
        html = render_template('admin/users.html', {
            'title': f'{APP_TITLE} - Users',
            'current_user': current_user,
            'users_data': users_data,
            'users_table_rows': users_table_rows,
            'pagination': pagination
        })
        send_html_response(self, html)
    
    def _render_admin_files(self, current_user: dict, query: dict):
        """Render admin files page"""
        page = int(query.get('page', ['1'])[0])
        files_data = admin_handler.get_all_files(page)
        
        # Generate HTML table rows and pagination
        files_table_rows = _generate_files_table_rows(files_data.get('files', []))
        pagination = _generate_pagination(
            files_data.get('page', 1),
            files_data.get('total_pages', 1),
            '/admin/files'
        )
        
        html = render_template('admin/files.html', {
            'title': f'{APP_TITLE} - Files',
            'current_user': current_user,
            'files_data': files_data,
            'files_table_rows': files_table_rows,
            'pagination': pagination
        })
        send_html_response(self, html)
    
    def _render_admin_analytics(self, current_user: dict):
        """Render admin analytics page"""
        html = render_template('admin/analytics.html', {
            'title': f'{APP_TITLE} - Analytics',
            'current_user': current_user
        })
        send_html_response(self, html)
    
    def _render_admin_settings(self, current_user: dict):
        """Render admin settings page"""
        settings = admin_handler.get_system_settings()
        html = render_template('admin/settings.html', {
            'title': f'{APP_TITLE} - Settings',
            'current_user': current_user,
            'settings': settings
        })
        send_html_response(self, html)


def run_server():
    """Run the server"""
    with socketserver.TCPServer((SERVER_HOST, PORT), FileTransferHandler) as httpd:
        print(f"🚀 {APP_TITLE}")
        print(f"📂 Upload directory: {UPLOAD_DIR}")
        print(f"🌐 Server running at http://localhost:{PORT}")
        print(f"🌐 Local IP: http://{IP}:{PORT}")
        print(f"Press Ctrl+C to stop the server")
        
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            print("\n👋 Server stopped")


if __name__ == '__main__':
    run_server()
