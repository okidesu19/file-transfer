#!/usr/bin/env python3
"""
File Transfer Server - Main Entry Point
Modular architecture with separated concerns
"""
import http.server
import socketserver
import urllib.parse

# Import all modules
from config import PORT, UPLOAD_DIR, APP_TITLE, APP_SUBTITLE
from file_manager import file_manager
from upload_handler import upload_handler
from download_handler import download_handler, folder_download_handler
from utils import (
    send_json_response, format_size, format_datetime, 
    get_file_icon_class, escape_html, get_file_extension
)


class FileTransferHandler(http.server.SimpleHTTPRequestHandler):
    """Main HTTP request handler"""
    
    def do_GET(self):
        """Handle GET requests"""
        parsed_path = urllib.parse.urlparse(self.path)
        path = parsed_path.path
        query = urllib.parse.parse_qs(parsed_path.query)
        
        # API: Get files list
        if path == '/api/files':
            current_path = query.get('path', [''])[0]
            items = file_manager.list_items(current_path)
            send_json_response(self, items)
            return
        
        # API: Create folder
        if path == '/api/create-folder':
            folder_name = query.get('name', [''])[0]
            current_path = query.get('path', [''])[0]
            result = file_manager.create_folder(folder_name, current_path)
            send_json_response(self, result)
            return
        
        # API: Delete item
        if path == '/api/delete':
            item_name = query.get('name', [''])[0]
            current_path = query.get('path', [''])[0]
            result = file_manager.delete_item(item_name, current_path)
            send_json_response(self, result)
            return
        
        # Download file
        if path.startswith('/download/'):
            path_parts = path[10:].split('/', 1)
            filename = urllib.parse.unquote(path_parts[0])
            folder_path = urllib.parse.unquote(path_parts[1]) if len(path_parts) > 1 else ''
            download_handler.handle_download(self, filename, folder_path)
            return
        
        # Download folder as ZIP
        if path.startswith('/download-folder/'):
            path_parts = path[16:].split('/', 1)
            folder_name = urllib.parse.unquote(path_parts[0])
            folder_path = urllib.parse.unquote(path_parts[1]) if len(path_parts) > 1 else ''
            folder_download_handler.handle_folder_download(self, folder_name, folder_path)
            return
        
        # Get current path from query
        current_path = query.get('path', [''])[0]
        
        # Get messages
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
        
        breadcrumb_html = self._generate_breadcrumb(current_path)
        
        # Send HTML response
        self.send_response(200)
        self.send_header('Content-type', 'text/html; charset=utf-8')
        self.end_headers()
        
        html_content = self._generate_html(current_path, success_msg, error_msg, breadcrumb_html)
        self.wfile.write(html_content.encode('utf-8'))
    
    def do_HEAD(self):
        """Handle HEAD requests"""
        parsed_path = urllib.parse.urlparse(self.path)
        path = parsed_path.path
        
        if path.startswith('/download/'):
            path_parts = path[10:].split('/', 1)
            filename = urllib.parse.unquote(path_parts[0])
            folder_path = urllib.parse.unquote(path_parts[1]) if len(path_parts) > 1 else ''
            download_handler.handle_download_headers(self, filename, folder_path)
            return
        
        if path.startswith('/download-folder/'):
            path_parts = path[16:].split('/', 1)
            folder_name = urllib.parse.unquote(path_parts[0])
            folder_path = urllib.parse.unquote(path_parts[1]) if len(path_parts) > 1 else ''
            folder_download_handler.handle_folder_download_headers(self, folder_name, folder_path)
            return
        
        self.send_error(405, "Method not allowed")
    
    def do_POST(self):
        """Handle POST requests (file uploads)"""
        import json
        result = upload_handler.handle_upload(self)
        
        if result.get('success'):
            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.send_header('Access-Control-Allow-Origin', '*')
            self.end_headers()
            self.wfile.write(json.dumps(result).encode())
        else:
            self.send_error(400, result.get('error', 'Upload failed'))
    
    def _generate_breadcrumb(self, current_path: str) -> str:
        """Generate breadcrumb HTML"""
        if not current_path:
            return '''
                <div class="breadcrumb-item">
                    <span class="breadcrumb-current"><i class="fas fa-home"></i> Home</span>
                </div>
            '''
        
        parts = current_path.split('/')
        breadcrumb_html = '''
            <div class="breadcrumb-item">
                <a href="/?path=" class="breadcrumb-link">
                    <i class="fas fa-home"></i> Home
                </a>
            </div>
        '''
        
        path = ''
        for i, part in enumerate(parts):
            path = (path + '/' + part) if path else part
            is_last = i == len(parts) - 1
            
            breadcrumb_html += '<span class="breadcrumb-sep"><i class="fas fa-chevron-right"></i></span>'
            
            if is_last:
                breadcrumb_html += f'''
                    <div class="breadcrumb-item">
                        <span class="breadcrumb-current">{escape_html(part)}</span>
                    </div>
                '''
            else:
                breadcrumb_html += f'''
                    <div class="breadcrumb-item">
                        <a href="/?path={urllib.parse.quote(path)}" class="breadcrumb-link">{escape_html(part)}</a>
                    </div>
                '''
        
        return breadcrumb_html
    
    def _generate_html(self, current_path: str, success_msg: str, error_msg: str, breadcrumb_html: str) -> str:
        """Generate main HTML page"""
        return f"""<!DOCTYPE html>
<html>
<head>
    <title>{APP_TITLE}</title>
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.4.0/css/all.min.css">
    <style>
        :root {{
            --primary: #6366f1;
            --primary-dark: #4f46e5;
            --secondary: #ec4899;
            --success: #10b981;
            --danger: #ef4444;
            --warning: #f59e0b;
            --dark: #1e293b;
            --gray: #64748b;
            --light: #f8fafc;
            --gradient: linear-gradient(135deg, #6366f1 0%, #ec4899 100%);
        }}
        
        * {{ box-sizing: border-box; margin: 0; padding: 0; }}
        
        @keyframes slideIn {{ from {{ opacity: 0; transform: translateY(20px); }} to {{ opacity: 1; transform: translateY(0); }} }}
        @keyframes fadeOut {{ 0% {{ opacity: 1; }} 70% {{ opacity: 1; }} 100% {{ opacity: 0; }} }}
        @keyframes shimmer {{ 0% {{ transform: translateX(-100%); }} 100% {{ transform: translateX(100%); }} }}
        
        body {{
            font-family: 'Inter', 'Segoe UI', system-ui, sans-serif;
            background: #0f172a;
            min-height: 100vh;
            color: var(--dark);
        }}
        
        .app-container {{
            min-height: 100vh;
            background: radial-gradient(ellipse at 20% 20%, rgba(99, 102, 241, 0.15) 0%, transparent 50%),
                        radial-gradient(ellipse at 80% 80%, rgba(236, 72, 153, 0.1) 0%, transparent 50%), #0f172a;
            padding: 20px;
        }}
        
        .container {{ max-width: 1000px; margin: 0 auto; }}
        
        .header {{ text-align: center; margin-bottom: 30px; animation: slideIn 0.5s ease; }}
        .logo {{ display: inline-flex; align-items: center; gap: 15px; }}
        .logo-icon {{ width: 60px; height: 60px; background: var(--gradient); border-radius: 16px; display: flex; align-items: center; justify-content: center; font-size: 28px; color: white; box-shadow: 0 8px 30px rgba(99, 102, 241, 0.4); }}
        .logo h1 {{ color: white; font-size: 2.2em; font-weight: 700; }}
        .logo p {{ color: var(--gray); }}
        
        .server-info {{ background: rgba(255,255,255,0.05); backdrop-filter: blur(10px); border: 1px solid rgba(255,255,255,0.1); border-radius: 16px; padding: 20px 30px; margin-bottom: 25px; display: flex; justify-content: center; gap: 40px; flex-wrap: wrap; }}
        .server-info div {{ color: #94a3b8; font-size: 0.95em; }}
        .server-info span {{ color: #e2e8f0; font-weight: 600; font-family: monospace; }}
        
        .card {{ background: rgba(255,255,255,0.95); border-radius: 24px; padding: 30px; box-shadow: 0 10px 40px rgba(0,0,0,0.15); margin-bottom: 25px; animation: slideIn 0.5s ease; }}
        .card-title {{ font-size: 1.3em; font-weight: 700; color: var(--dark); margin-bottom: 20px; display: flex; align-items: center; gap: 10px; }}
        
        .breadcrumb {{ display: flex; align-items: center; gap: 8px; margin-bottom: 25px; flex-wrap: wrap; }}
        .breadcrumb-link {{ color: var(--primary); text-decoration: none; font-weight: 500; padding: 8px 16px; border-radius: 20px; background: rgba(99, 102, 241, 0.1); transition: all 0.3s; }}
        .breadcrumb-link:hover {{ background: rgba(99, 102, 241, 0.2); }}
        .breadcrumb-current {{ color: white; font-weight: 600; padding: 8px 16px; background: var(--gradient); border-radius: 20px; }}
        .breadcrumb-sep {{ color: var(--gray); }}
        
        .actions-bar {{ display: flex; gap: 15px; margin-bottom: 25px; flex-wrap: wrap; }}
        .btn {{ padding: 12px 24px; border: none; border-radius: 12px; cursor: pointer; font-size: 0.95em; font-weight: 600; transition: all 0.3s; display: inline-flex; align-items: center; gap: 8px; text-decoration: none; }}
        .btn-primary {{ background: var(--gradient); color: white; box-shadow: 0 4px 20px rgba(99, 102, 241, 0.4); }}
        .btn-primary:hover {{ transform: translateY(-3px); box-shadow: 0 8px 30px rgba(99, 102, 241, 0.5); }}
        .btn-secondary {{ background: var(--light); color: var(--dark); border: 2px solid #e2e8f0; }}
        
        .upload-area {{ border: 3px dashed #cbd5e1; border-radius: 20px; padding: 50px 30px; text-align: center; transition: all 0.3s; cursor: pointer; background: linear-gradient(135deg, #f8fafc 0%, #f1f5f9 100%); }}
        .upload-area:hover {{ border-color: var(--primary); background: linear-gradient(135deg, #eef2ff 0%, #e0e7ff 100%); transform: translateY(-2px); }}
        .upload-area.dragover {{ border-color: var(--primary); border-style: solid; background: linear-gradient(135deg, #e0e7ff 0%, #c7d2fe 100%); }}
        input[type="file"] {{ display: none; }}
        .upload-icon {{ font-size: 56px; margin-bottom: 15px; background: var(--gradient); -webkit-background-clip: text; -webkit-text-fill-color: transparent; }}
        .upload-area h3 {{ color: var(--dark); margin-bottom: 8px; }}
        .upload-area p {{ color: var(--gray); }}
        
        .progress-container {{ display: none; margin-top: 25px; background: #f1f5f9; border-radius: 16px; padding: 20px; }}
        .progress-container.active {{ display: block; animation: slideIn 0.3s; }}
        .progress-header {{ display: flex; justify-content: space-between; margin-bottom: 12px; font-weight: 600; }}
        .progress-bar-bg {{ background: #e2e8f0; border-radius: 10px; height: 24px; overflow: hidden; }}
        .progress-bar-fill {{ background: var(--gradient); height: 100%; width: 0%; border-radius: 10px; transition: width 0.3s; position: relative; }}
        .progress-bar-fill::after {{ content: ''; position: absolute; top: 0; left: 0; right: 0; bottom: 0; background: linear-gradient(90deg, transparent, rgba(255,255,255,0.3), transparent); animation: shimmer 1.5s infinite; }}
        .progress-detail {{ margin-top: 10px; color: var(--gray); font-size: 0.9em; display: flex; justify-content: space-between; }}
        
        .file-grid {{ display: grid; gap: 15px; }}
        .item-card {{ background: white; border-radius: 16px; padding: 20px; display: flex; align-items: center; gap: 15px; transition: all 0.3s; border: 2px solid transparent; box-shadow: 0 2px 10px rgba(0,0,0,0.05); }}
        .item-card:hover {{ transform: translateY(-3px); box-shadow: 0 10px 40px rgba(0,0,0,0.15); border-color: var(--primary); }}
        .item-card.folder {{ background: linear-gradient(135deg, #fef3c7 0%, #fde68a 100%); }}
        .item-icon {{ width: 56px; height: 56px; border-radius: 14px; display: flex; align-items: center; justify-content: center; font-size: 26px; }}
        .item-icon.folder-icon {{ background: linear-gradient(135deg, #f59e0b 0%, #d97706 100%); color: white; }}
        .item-icon.file-icon {{ background: linear-gradient(135deg, #6366f1 0%, #8b5cf6 100%); color: white; }}
        .item-details {{ flex: 1; min-width: 0; }}
        .item-name {{ font-weight: 700; color: var(--dark); margin-bottom: 4px; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }}
        .item-meta {{ font-size: 0.85em; color: var(--gray); display: flex; gap: 15px; }}
        .item-actions {{ display: flex; gap: 8px; }}
        .btn-action {{ width: 40px; height: 40px; border: none; border-radius: 10px; cursor: pointer; font-size: 1em; transition: all 0.2s; display: flex; align-items: center; justify-content: center; text-decoration: none; }}
        .btn-download {{ background: var(--primary); color: white; }}
        .btn-download:hover {{ transform: scale(1.1); }}
        .btn-delete {{ background: #fef2f2; color: var(--danger); }}
        .btn-delete:hover {{ transform: scale(1.1); }}
        .btn-enter {{ background: var(--warning); color: white; }}
        
        .empty-state {{ text-align: center; padding: 60px 20px; color: var(--gray); }}
        .empty-state-icon {{ font-size: 64px; margin-bottom: 20px; opacity: 0.5; }}
        
        .success-toast {{ background: linear-gradient(135deg, #d1fae5 0%, #a7f3d0 100%); color: #065f46; padding: 18px 24px; border-radius: 14px; margin-bottom: 25px; border-left: 4px solid var(--success); animation: fadeOut 5s forwards; font-weight: 600; }}
        .error-toast {{ background: linear-gradient(135deg, #fee2e2 0%, #fecaca 100%); color: #991b1b; padding: 18px 24px; border-radius: 14px; margin-bottom: 25px; border-left: 4px solid var(--danger); font-weight: 600; }}
        
        .modal-overlay {{ display: none; position: fixed; top: 0; left: 0; right: 0; bottom: 0; background: rgba(0,0,0,0.7); z-index: 1000; align-items: center; justify-content: center; }}
        .modal-overlay.active {{ display: flex; }}
        .modal {{ background: white; border-radius: 24px; padding: 30px; max-width: 450px; width: 90%; animation: slideIn 0.3s; }}
        .modal h3 {{ margin-bottom: 20px; }}
        .modal input {{ width: 100%; padding: 14px 18px; border: 2px solid #e2e8f0; border-radius: 12px; font-size: 1em; margin-bottom: 20px; }}
        .modal input:focus {{ outline: none; border-color: var(--primary); }}
        .modal-buttons {{ display: flex; gap: 12px; justify-content: flex-end; }}
        
        .loading {{ display: inline-block; width: 20px; height: 20px; border: 3px solid #e2e8f0; border-top: 3px solid var(--primary); border-radius: 50%; animation: spin 1s linear infinite; }}
        @keyframes spin {{ 0% {{ transform: rotate(0deg); }} 100% {{ transform: rotate(360deg); }} }}
        
        @media (max-width: 768px) {{ .container {{ padding: 0 10px; }} .card {{ padding: 20px; }} .server-info {{ flex-direction: column; gap: 10px; text-align: center; }} .item-card {{ flex-wrap: wrap; }} .item-actions {{ width: 100%; justify-content: flex-end; margin-top: 10px; }} }}
    </style>
</head>
<body>
    <div class="app-container">
        <div class="container">
            <div class="header">
                <div class="logo">
                    <div class="logo-icon">📁</div>
                    <div>
                        <h1>{APP_TITLE}</h1>
                        <p>{APP_SUBTITLE}</p>
                    </div>
                </div>
            </div>
            
            <div class="server-info">
                <div>🌐 URL: <span id="serverUrl">http://{self.server.server_address[0]}:{PORT}</span></div>
                <div>📂 Folder: <span>{UPLOAD_DIR}</span></div>
            </div>
            
            {success_msg}
            {error_msg}
            
            <div class="card">
                <div class="breadcrumb" id="breadcrumb">
                    {breadcrumb_html}
                </div>
                
                <div class="actions-bar">
                    <button class="btn btn-primary" onclick="showCreateFolderModal()">
                        <i class="fas fa-folder-plus"></i> Buat Folder
                    </button>
                    <a href="?path=" class="btn btn-secondary">
                        <i class="fas fa-home"></i> Home
                    </a>
                </div>
                
                <form id="uploadForm" enctype="multipart/form-data">
                    <input type="hidden" id="currentPath" value="{current_path}">
                    
                    <div class="upload-area" id="uploadArea">
                        <i class="fas fa-cloud-upload-alt upload-icon"></i>
                        <h3>Klik atau drop file di sini</h3>
                        <p>Mendukung multiple file • Upload file besar (bisa >1GB)</p>
                        <p style="font-size: 12px; color: #94a3b8;" id="filename"></p>
                        <input type="file" name="files" id="fileInput" multiple onchange="updateFilename()">
                    </div>
                    
                    <div class="progress-container" id="progressContainer">
                        <div class="progress-header">
                            <span id="progressText">Mengupload...</span>
                            <span id="progressPercent">0%</span>
                        </div>
                        <div class="progress-bar-bg">
                            <div class="progress-bar-fill" id="progressBar"></div>
                        </div>
                        <div class="progress-detail">
                            <span id="fileInfo"></span>
                            <span id="speedInfo"></span>
                        </div>
                    </div>
                    
                    <button type="submit" class="btn btn-primary" id="uploadBtn" style="width: 100%; justify-content: center; margin-top: 20px;">
                        <i class="fas fa-upload"></i> Upload File
                    </button>
                </form>
            </div>
            
            <div class="card">
                <div class="card-title">
                    <i class="fas fa-folder-open"></i> 
                    File & Folder 
                    <span class="loading" id="loadingIcon" style="display:none;"></span>
                </div>
                <div class="file-grid" id="fileList">
                    {self._get_file_list_html()}
                </div>
            </div>
        </div>
    </div>
    
    <!-- Create Folder Modal -->
    <div class="modal-overlay" id="folderModal">
        <div class="modal">
            <h3><i class="fas fa-folder-plus"></i> Buat Folder Baru</h3>
            <input type="text" id="folderName" placeholder="Nama folder..." autofocus>
            <div class="modal-buttons">
                <button class="btn btn-secondary" onclick="hideCreateFolderModal()">Batal</button>
                <button class="btn btn-primary" onclick="createFolder()">Buat</button>
            </div>
        </div>
    </div>
    
    <!-- Delete Confirmation Modal -->
    <div class="modal-overlay" id="deleteModal">
        <div class="modal">
            <h3><i class="fas fa-exclamation-triangle" style="color: var(--danger);"></i> Hapus Item?</h3>
            <p id="deleteItemName" style="margin-bottom: 20px; color: var(--gray);"></p>
            <div class="modal-buttons">
                <button class="btn btn-secondary" onclick="hideDeleteModal()">Batal</button>
                <button class="btn btn-danger" onclick="confirmDelete()" style="background: var(--danger); color: white;">Hapus</button>
            </div>
        </div>
    </div>
    
    <script>
        let currentPath = '{current_path}';
        let itemToDelete = null;
        
        document.addEventListener('DOMContentLoaded', () => {{
            refreshFileList();
            document.getElementById('serverUrl').textContent = window.location.origin;
        }});
        
        const uploadArea = document.getElementById('uploadArea');
        const fileInput = document.getElementById('fileInput');
        const uploadForm = document.getElementById('uploadForm');
        const progressContainer = document.getElementById('progressContainer');
        const progressBar = document.getElementById('progressBar');
        const progressText = document.getElementById('progressText');
        const progressPercent = document.getElementById('progressPercent');
        const fileInfo = document.getElementById('fileInfo');
        const speedInfo = document.getElementById('speedInfo');
        const uploadBtn = document.getElementById('uploadBtn');
        const fileList = document.getElementById('fileList');
        
        uploadArea.addEventListener('click', () => fileInput.click());
        
        uploadArea.addEventListener('dragover', (e) => {{
            e.preventDefault();
            uploadArea.classList.add('dragover');
        }});
        
        uploadArea.addEventListener('dragleave', () => {{
            uploadArea.classList.remove('dragover');
        }});
        
        uploadArea.addEventListener('drop', (e) => {{
            e.preventDefault();
            uploadArea.classList.remove('dragover');
            fileInput.files = e.dataTransfer.files;
            updateFilename();
        }});
        
        function updateFilename() {{
            const files = fileInput.files;
            const label = document.getElementById('filename');
            if (files.length > 0) {{
                if (files.length === 1) {{
                    label.textContent = '📎 ' + files[0].name + ' (' + formatSize(files[0].size) + ')';
                }} else {{
                    label.textContent = '📎 ' + files.length + ' files selected';
                }}
            }} else {{
                label.textContent = '';
            }}
        }}
        
        function formatSize(bytes) {{
            if (bytes < 1024) return bytes + ' B';
            if (bytes < 1024*1024) return (bytes/1024).toFixed(1) + ' KB';
            if (bytes < 1024*1024*1024) return (bytes/(1024*1024)).toFixed(1) + ' MB';
            return (bytes/(1024*1024*1024)).toFixed(2) + ' GB';
        }}
        
        function getFileIcon(extension) {{
            const icons = {{
                'pdf': 'fa-file-pdf', 'doc': 'fa-file-word', 'docx': 'fa-file-word',
                'jpg': 'fa-file-image', 'jpeg': 'fa-file-image', 'png': 'fa-file-image',
                'mp4': 'fa-file-video', 'mp3': 'fa-file-audio', 'zip': 'fa-file-zipper',
                'py': 'fa-file-code', 'js': 'fa-file-code', 'txt': 'fa-file-lines'
            }};
            return icons[extension] || 'fa-file';
        }}
        
        uploadForm.addEventListener('submit', async (e) => {{
            e.preventDefault();
            
            const files = fileInput.files;
            if (files.length === 0) {{
                alert('Pilih file terlebih dahulu!');
                return;
            }}
            
            progressContainer.classList.add('active');
            uploadBtn.disabled = true;
            uploadBtn.innerHTML = '<i class="fas fa-spinner fa-spin"></i> Mengupload...';
            
            const totalSize = Array.from(files).reduce((acc, f) => acc + f.size, 0);
            const startTime = Date.now();
            let totalUploaded = 0;
            
            for (let i = 0; i < files.length; i++) {{
                const file = files[i];
                await uploadFile(file, i, files.length, totalSize, (fileUploaded, fileSize) => {{
                    // Calculate total: completed files + current file progress
                    const completedSize = (i * (files[i-1] ? files[i-1].size : 0));
                    totalUploaded = completedSize + fileUploaded;
                    
                    const elapsed = (Date.now() - startTime) / 1000;
                    const speed = totalUploaded / elapsed;
                    
                    const percentComplete = Math.min(Math.round((totalUploaded / totalSize) * 100), 100);
                    progressBar.style.width = percentComplete + '%';
                    progressPercent.textContent = percentComplete + '%';
                    progressText.textContent = `Mengupload file ${{i + 1}} dari ${{files.length}}...`;
                    fileInfo.textContent = formatSize(totalUploaded) + ' / ' + formatSize(totalSize);
                    speedInfo.textContent = formatSize(speed) + '/s';
                }});
            }}
            
            progressText.textContent = 'Selesai!';
            progressBar.style.width = '100%';
            progressPercent.textContent = '100%';
            setTimeout(() => {{
                window.location.href = '/?success=1&count=' + files.length + '&path=' + encodeURIComponent(currentPath);
            }}, 500);
        }});
        
        async function uploadFile(file, index, total, totalSize, onProgress) {{
            return new Promise((resolve, reject) => {{
                const formData = new FormData();
                formData.append('files', file);
                formData.append('path', currentPath);
                
                const xhr = new XMLHttpRequest();
                let lastLoaded = 0;
                
                xhr.upload.addEventListener('progress', (e) => {{
                    if (e.lengthComputable) {{
                        // Only use the delta to avoid double counting
                        const delta = e.loaded - lastLoaded;
                        if (delta > 0) {{
                            lastLoaded = e.loaded;
                            onProgress(e.loaded, file.size);
                        }}
                    }}
                }});
                
                xhr.addEventListener('load', () => {{
                    // Ensure we report 100% for this file
                    onProgress(file.size, file.size);
                    if (xhr.status === 200) resolve();
                    else reject(new Error('Upload failed'));
                }});
                
                xhr.addEventListener('error', () => reject(new Error('Connection error')));
                xhr.addEventListener('abort', () => reject(new Error('Upload aborted')));
                
                xhr.open('POST', '/');
                xhr.send(formData);
            }});
        }}
        
        async function refreshFileList() {{
            document.getElementById('loadingIcon').style.display = 'inline-block';
            try {{
                const response = await fetch('/api/files?path=' + encodeURIComponent(currentPath));
                const data = await response.json();
                renderFileList(data);
                updateBreadcrumb();
            }} catch (e) {{
                console.error('Error loading files:', e);
            }}
            document.getElementById('loadingIcon').style.display = 'none';
        }}
        
        function renderFileList(items) {{
            if (items.length === 0) {{
                fileList.innerHTML = `
                    <div class="empty-state">
                        <div class="empty-state-icon">📂</div>
                        <h3>Folder kosong</h3>
                        <p>Upload file atau buat folder baru</p>
                    </div>
                `;
                return;
            }}
            
            fileList.innerHTML = items.map((item, index) => {{
                if (item.isFolder) {{
                    return `
                        <div class="item-card folder">
                            <div class="item-icon folder-icon">
                                <i class="fas fa-folder"></i>
                            </div>
                            <div class="item-details">
                                <div class="item-name">${{item.name}}</div>
                                <div class="item-meta">
                                    <span><i class="fas fa-folder"></i> Folder</span>
                                    <span>${{item.itemCount || 0}} item</span>
                                </div>
                            </div>
                            <div class="item-actions">
                                <a href="/download-folder/${{encodeURIComponent(item.name)}}/${{encodeURIComponent(currentPath)}}" class="btn-action btn-download" download title="Download folder sebagai ZIP">
                                    <i class="fas fa-file-zip"></i>
                                </a>
                                <button class="btn-action btn-enter" onclick="navigateToFolder('${{encodeURIComponent(item.name)}}')" title="Masuk folder">
                                    <i class="fas fa-arrow-right"></i>
                                </button>
                                <button class="btn-action btn-delete" onclick="showDeleteModal('${{encodeURIComponent(item.name)}}', true)" title="Hapus folder">
                                    <i class="fas fa-trash"></i>
                                </button>
                            </div>
                        </div>
                    `;
                }} else {{
                    const ext = item.name.split('.').pop().toLowerCase();
                    const iconClass = getFileIcon(ext);
                    return `
                        <div class="item-card">
                            <div class="item-icon file-icon">
                                <i class="fas ${{iconClass}}"></i>
                            </div>
                            <div class="item-details">
                                <div class="item-name">${{item.name}}</div>
                                <div class="item-meta">
                                    <span>${{formatSize(item.size)}}</span>
                                    <span>${{new Date(item.modified).toLocaleDateString('id-ID')}}</span>
                                </div>
                            </div>
                            <div class="item-actions">
                                <a href="/download/${{encodeURIComponent(item.name)}}/${{encodeURIComponent(currentPath)}}" class="btn-action btn-download" download title="Download">
                                    <i class="fas fa-download"></i>
                                </a>
                                <button class="btn-action btn-delete" onclick="showDeleteModal('${{encodeURIComponent(item.name)}}', false)" title="Hapus file">
                                    <i class="fas fa-trash"></i>
                                </button>
                            </div>
                        </div>
                    `;
                }}
            }}).join('');
        }}
        
        function navigateToFolder(folderName) {{
            const newPath = currentPath ? currentPath + '/' + folderName : folderName;
            window.location.href = '/?path=' + encodeURIComponent(newPath);
        }}
        
        function updateBreadcrumb() {{
            const breadcrumb = document.getElementById('breadcrumb');
            let html = '';
            
            html += `
                <div class="breadcrumb-item">
                    <a href="/?path=" class="breadcrumb-link">
                        <i class="fas fa-home"></i> Home
                    </a>
                </div>
            `;
            
            if (currentPath) {{
                const parts = currentPath.split('/');
                let path = '';
                
                for (let i = 0; i < parts.length; i++) {{
                    path = path ? path + '/' + parts[i] : parts[i];
                    const isLast = i === parts.length - 1;
                    
                    html += '<span class="breadcrumb-sep"><i class="fas fa-chevron-right"></i></span>';
                    
                    if (isLast) {{
                        html += `<div class="breadcrumb-item"><span class="breadcrumb-current">${{parts[i]}}</span></div>`;
                    }} else {{
                        html += `<div class="breadcrumb-item"><a href="/?path=${{encodeURIComponent(path)}}" class="breadcrumb-link">${{parts[i]}}</a></div>`;
                    }}
                }}
            }}
            
            breadcrumb.innerHTML = html;
        }}
        
        function showCreateFolderModal() {{
            document.getElementById('folderModal').classList.add('active');
            document.getElementById('folderName').focus();
        }}
        
        function hideCreateFolderModal() {{
            document.getElementById('folderModal').classList.remove('active');
            document.getElementById('folderName').value = '';
        }}
        
        async function createFolder() {{
            const folderName = document.getElementById('folderName').value.trim();
            if (!folderName) {{
                alert('Masukkan nama folder!');
                return;
            }}
            
            try {{
                const response = await fetch('/api/create-folder?name=' + encodeURIComponent(folderName) + '&path=' + encodeURIComponent(currentPath));
                const data = await response.json();
                
                if (data.success) {{
                    hideCreateFolderModal();
                    window.location.href = '/?folder-created=1&path=' + encodeURIComponent(currentPath);
                }} else {{
                    alert(data.error || 'Gagal membuat folder');
                }}
            }} catch (e) {{
                alert('Terjadi kesalahan');
            }}
        }}
        
        function showDeleteModal(itemName, isFolder) {{
            itemToDelete = itemName;
            document.getElementById('deleteItemName').textContent = isFolder 
                ? 'Folder "' + decodeURIComponent(itemName) + '" akan dihapus permanen!'
                : 'File "' + decodeURIComponent(itemName) + '" akan dihapus permanen!';
            document.getElementById('deleteModal').classList.add('active');
        }}
        
        function hideDeleteModal() {{
            document.getElementById('deleteModal').classList.remove('active');
            itemToDelete = null;
        }}
        
        async function confirmDelete() {{
            if (!itemToDelete) return;
            
            try {{
                const response = await fetch('/api/delete?name=' + itemToDelete + '&path=' + encodeURIComponent(currentPath));
                const data = await response.json();
                
                if (data.success) {{
                    hideDeleteModal();
                    window.location.href = '/?deleted=1&path=' + encodeURIComponent(currentPath);
                }} else {{
                    alert(data.error || 'Gagal menghapus');
                }}
            }} catch (e) {{
                alert('Terjadi kesalahan');
            }}
        }}
        
        document.addEventListener('keydown', (e) => {{
            if (e.key === 'Escape') {{
                hideCreateFolderModal();
                hideDeleteModal();
            }}
            if (e.key === 'Enter' && document.getElementById('folderModal').classList.contains('active')) {{
                createFolder();
            }}
        }});
        
        setInterval(refreshFileList, 30000);
    </script>
</body>
</html>
"""
    
    def _get_file_list_html(self) -> str:
        """Get initial file list HTML (will be populated by JS)"""
        return ''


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


class ThreadedTCPServer(socketserver.ThreadingMixIn, socketserver.TCPServer):
    """Multi-threaded TCP Server for handling large file uploads"""
    allow_reuse_address = True
    daemon_threads = True
    
    def handle_error(self, request, client_address):
        """Handle errors without crashing"""
        pass  # Silently ignore errors


class FileTransferHandlerWithTimeout(FileTransferHandler):
    """HTTP Handler with timeout handling for large uploads"""
    
    # Increase timeout for large file uploads (10 minutes)
    timeout = 600
    
    def handle(self):
        """Handle one request with error handling"""
        try:
            super().handle()
        except (BrokenPipeError, ConnectionResetError, OSError):
            pass  # Client disconnected
    
    def do_POST(self):
        """Handle POST with extended timeout"""
        # Set longer timeout for uploads
        self.connection.settimeout(600)  # 10 minutes
        super().do_POST()


if __name__ == "__main__":
    IP = get_local_ip()
    
    print(f"🚀 File Transfer Server Starting...")
    print(f"   📍 http://{IP}:{PORT}")
    print(f"   📍 http://localhost:{PORT}")
    print(f"\n📂 Upload folder: {UPLOAD_DIR}")
    print(f"\n✨ Fitur:")
    print(f"   • Upload file besar (>1GB)")
    print(f"   • Buat & hapus folder")
    print(f"   • Navigasi folder")
    print(f"   • Download file")
    print(f"   • UI modern")
    print(f"\nPress Ctrl+C to stop\n")
    
    with ThreadedTCPServer(("", PORT), FileTransferHandlerWithTimeout) as httpd:
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            print("\n\n⛔ Server stopped")
