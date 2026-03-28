/**
 * File Transfer Server - Main JavaScript
 * Enhanced with modern features
 */

// Global variables
// currentPath is initialized from template
let itemToDelete = null;

// Initialize on page load
document.addEventListener('DOMContentLoaded', () => {
    initializeApp();
});

function initializeApp() {
    // Initialize upload area
    initializeUploadArea();
    
    // Initialize file list
    refreshFileList();
    
    // Initialize breadcrumb
    updateBreadcrumb();
    
    // Auto-refresh file list every 30 seconds
    setInterval(refreshFileList, 30000);
}

// Upload Area Functions
function initializeUploadArea() {
    const uploadArea = document.getElementById('uploadArea');
    const fileInput = document.getElementById('fileInput');
    const uploadForm = document.getElementById('uploadForm');
    
    if (!uploadArea || !fileInput || !uploadForm) return;
    
    uploadArea.addEventListener('click', () => fileInput.click());
    
    uploadArea.addEventListener('dragover', (e) => {
        e.preventDefault();
        uploadArea.classList.add('dragover');
    });
    
    uploadArea.addEventListener('dragleave', () => {
        uploadArea.classList.remove('dragover');
    });
    
    uploadArea.addEventListener('drop', (e) => {
        e.preventDefault();
        uploadArea.classList.remove('dragover');
        fileInput.files = e.dataTransfer.files;
        updateFilename();
    });
    
    uploadForm.addEventListener('submit', handleUpload);
}

function updateFilename() {
    const fileInput = document.getElementById('fileInput');
    const label = document.getElementById('filename');
    
    if (!fileInput || !label) return;
    
    const files = fileInput.files;
    if (files.length > 0) {
        if (files.length === 1) {
            label.textContent = '📎 ' + files[0].name + ' (' + formatSize(files[0].size) + ')';
        } else {
            label.textContent = '📎 ' + files.length + ' files selected';
        }
    } else {
        label.textContent = '';
    }
}

async function handleUpload(e) {
    e.preventDefault();
    
    const fileInput = document.getElementById('fileInput');
    const progressContainer = document.getElementById('progressContainer');
    const progressBar = document.getElementById('progressBar');
    const progressText = document.getElementById('progressText');
    const progressPercent = document.getElementById('progressPercent');
    const fileInfo = document.getElementById('fileInfo');
    const speedInfo = document.getElementById('speedInfo');
    const uploadBtn = document.getElementById('uploadBtn');
    
    const files = fileInput.files;
    if (files.length === 0) {
        alert('Please select files first!');
        return;
    }
    
    progressContainer.classList.add('active');
    uploadBtn.disabled = true;
    uploadBtn.innerHTML = '<i class="fas fa-spinner fa-spin"></i> Uploading...';
    
    const totalSize = Array.from(files).reduce((acc, f) => acc + f.size, 0);
    const startTime = Date.now();
    let totalUploaded = 0;
    
    for (let i = 0; i < files.length; i++) {
        const file = files[i];
        await uploadFile(file, i, files.length, totalSize, (fileUploaded, fileSize) => {
            const completedSize = (i * (files[i-1] ? files[i-1].size : 0));
            totalUploaded = completedSize + fileUploaded;
            
            const elapsed = (Date.now() - startTime) / 1000;
            const speed = totalUploaded / elapsed;
            
            const percentComplete = Math.min(Math.round((totalUploaded / totalSize) * 100), 100);
            progressBar.style.width = percentComplete + '%';
            progressPercent.textContent = percentComplete + '%';
            progressText.textContent = `Uploading file ${i + 1} of ${files.length}...`;
            fileInfo.textContent = formatSize(totalUploaded) + ' / ' + formatSize(totalSize);
            speedInfo.textContent = formatSize(speed) + '/s';
        });
    }
    
    // Upload complete
    progressText.textContent = 'Upload complete!';
    uploadBtn.innerHTML = '<i class="fas fa-check"></i> Upload Complete';
    
    // Refresh file list
    setTimeout(() => {
        refreshFileList();
        progressContainer.classList.remove('active');
        uploadBtn.disabled = false;
        uploadBtn.innerHTML = '<i class="fas fa-upload"></i> Upload Files';
        fileInput.value = '';
        updateFilename();
    }, 2000);
}

async function uploadFile(file, index, totalFiles, totalSize, onProgress) {
    const formData = new FormData();
    formData.append('files', file);
    formData.append('path', currentPath);
    
    return new Promise((resolve, reject) => {
        const xhr = new XMLHttpRequest();
        
        xhr.upload.addEventListener('progress', (e) => {
            if (e.lengthComputable) {
                onProgress(e.loaded, e.total);
            }
        });
        
        xhr.addEventListener('load', () => {
            if (xhr.status === 200) {
                resolve();
            } else {
                reject(new Error('Upload failed'));
            }
        });
        
        xhr.addEventListener('error', () => {
            reject(new Error('Upload failed'));
        });
        
        xhr.open('POST', '/upload');
        xhr.send(formData);
    });
}

// File List Functions
async function refreshFileList() {
    const fileList = document.getElementById('fileList');
    const loadingIcon = document.getElementById('loadingIcon');
    
    if (!fileList) return;
    
    if (loadingIcon) loadingIcon.style.display = 'inline-block';
    
    try {
        const response = await fetch(`/api/files?path=${encodeURIComponent(currentPath)}`);
        const items = await response.json();
        
        renderFileList(items);
    } catch (error) {
        console.error('Error loading files:', error);
        fileList.innerHTML = '<div class="empty-state"><div class="empty-state-icon">❌</div><p>Error loading files</p></div>';
    } finally {
        if (loadingIcon) loadingIcon.style.display = 'none';
    }
}

function renderFileList(items) {
    const fileList = document.getElementById('fileList');
    
    if (!items || items.length === 0) {
        fileList.innerHTML = `
            <div class="empty-state">
                <div class="empty-state-icon">📂</div>
                <p>No files or folders here</p>
            </div>
        `;
        return;
    }
    
    let html = '';
    
    items.forEach(item => {
        if (item.isFolder) {
            html += renderFolderCard(item);
        } else {
            html += renderFileCard(item);
        }
    });
    
    fileList.innerHTML = html;
}

function renderFolderCard(folder) {
    return `
        <div class="item-card folder">
            <div class="item-icon folder-icon">
                <i class="fas fa-folder"></i>
            </div>
            <div class="item-details">
                <div class="item-name">${escapeHtml(folder.name)}</div>
                <div class="item-meta">
                    <span><i class="fas fa-file"></i> ${folder.itemCount} items</span>
                    <span><i class="fas fa-clock"></i> ${formatDate(folder.modified)}</span>
                </div>
            </div>
            <div class="item-actions">
                <a href="?path=${encodeURIComponent(currentPath ? currentPath + '/' + folder.name : folder.name)}" class="btn-action btn-enter" title="Enter folder">
                    <i class="fas fa-folder-open"></i>
                </a>
                <a href="/download-folder/${encodeURIComponent(folder.name)}/${encodeURIComponent(currentPath)}" class="btn-action btn-download" title="Download as ZIP">
                    <i class="fas fa-download"></i>
                </a>
                <button class="btn-action btn-delete" onclick="showDeleteModal('${escapeHtml(folder.name)}', true)" title="Delete folder">
                    <i class="fas fa-trash"></i>
                </button>
            </div>
        </div>
    `;
}

function renderFileCard(file) {
    const ext = getFileExtension(file.name);
    const icon = getFileIcon(ext);
    
    return `
        <div class="item-card">
            <div class="item-icon file-icon">
                <i class="fas ${icon}"></i>
            </div>
            <div class="item-details">
                <div class="item-name">${escapeHtml(file.name)}</div>
                <div class="item-meta">
                    <span><i class="fas fa-weight"></i> ${formatSize(file.size)}</span>
                    <span><i class="fas fa-clock"></i> ${formatDate(file.modified)}</span>
                    ${file.download_count ? `<span><i class="fas fa-download"></i> ${file.download_count}</span>` : ''}
                </div>
            </div>
            <div class="item-actions">
                <button class="btn-action btn-preview" onclick="previewFile('${escapeHtml(file.name)}')" title="Preview">
                    <i class="fas fa-eye"></i>
                </button>
                <a href="/download/${encodeURIComponent(file.name)}/${encodeURIComponent(currentPath)}" class="btn-action btn-download" title="Download">
                    <i class="fas fa-download"></i>
                </a>
                <button class="btn-action btn-delete" onclick="showDeleteModal('${escapeHtml(file.name)}', false)" title="Delete">
                    <i class="fas fa-trash"></i>
                </button>
            </div>
        </div>
    `;
}

// Breadcrumb Functions
function updateBreadcrumb() {
    const breadcrumb = document.getElementById('breadcrumb');
    if (!breadcrumb) return;
    
    let html = `
        <div class="breadcrumb-item">
            <a href="?path=" class="breadcrumb-link">
                <i class="fas fa-home"></i> Home
            </a>
        </div>
    `;
    
    if (currentPath) {
        const parts = currentPath.split('/');
        let path = '';
        
        parts.forEach((part, index) => {
            path = path ? path + '/' + part : part;
            const isLast = index === parts.length - 1;
            
            html += '<span class="breadcrumb-sep"><i class="fas fa-chevron-right"></i></span>';
            
            if (isLast) {
                html += `
                    <div class="breadcrumb-item">
                        <span class="breadcrumb-current">${escapeHtml(part)}</span>
                    </div>
                `;
            } else {
                html += `
                    <div class="breadcrumb-item">
                        <a href="?path=${encodeURIComponent(path)}" class="breadcrumb-link">${escapeHtml(part)}</a>
                    </div>
                `;
            }
        });
    }
    
    breadcrumb.innerHTML = html;
}

// Folder Functions
function showCreateFolderModal() {
    document.getElementById('folderModal').classList.add('active');
    document.getElementById('folderName').focus();
}

function hideCreateFolderModal() {
    document.getElementById('folderModal').classList.remove('active');
    document.getElementById('folderName').value = '';
}

async function createFolder() {
    const folderName = document.getElementById('folderName').value.trim();
    
    if (!folderName) {
        alert('Please enter a folder name');
        return;
    }
    
    try {
        const response = await fetch('/api/create-folder', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({
                name: folderName,
                path: currentPath
            })
        });
        
        const result = await response.json();
        
        if (result.success) {
            hideCreateFolderModal();
            refreshFileList();
        } else {
            alert(result.error || 'Failed to create folder');
        }
    } catch (error) {
        alert('Error creating folder');
    }
}

// Delete Functions
function showDeleteModal(itemName, isFolder) {
    itemToDelete = { name: itemName, isFolder };
    document.getElementById('deleteItemName').textContent = `Are you sure you want to delete "${itemName}"?`;
    document.getElementById('deleteModal').classList.add('active');
}

function hideDeleteModal() {
    document.getElementById('deleteModal').classList.remove('active');
    itemToDelete = null;
}

async function confirmDelete() {
    if (!itemToDelete) return;
    
    try {
        const response = await fetch('/api/delete', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({
                name: itemToDelete.name,
                path: currentPath
            })
        });
        
        const result = await response.json();
        
        if (result.success) {
            hideDeleteModal();
            refreshFileList();
        } else {
            alert(result.error || 'Failed to delete item');
        }
    } catch (error) {
        alert('Error deleting item');
    }
}

// Utility Functions
function formatSize(bytes) {
    if (bytes < 1024) return bytes + ' B';
    if (bytes < 1024 * 1024) return (bytes / 1024).toFixed(1) + ' KB';
    if (bytes < 1024 * 1024 * 1024) return (bytes / (1024 * 1024)).toFixed(1) + ' MB';
    return (bytes / (1024 * 1024 * 1024)).toFixed(2) + ' GB';
}

function formatDate(timestamp) {
    const date = new Date(timestamp);
    const now = new Date();
    const diff = now - date;
    
    if (diff < 60000) return 'Just now';
    if (diff < 3600000) return Math.floor(diff / 60000) + ' min ago';
    if (diff < 86400000) return Math.floor(diff / 3600000) + ' hours ago';
    if (diff < 604800000) return Math.floor(diff / 86400000) + ' days ago';
    
    return date.toLocaleDateString('en-US', {
        day: 'numeric',
        month: 'short',
        year: 'numeric'
    });
}

function getFileExtension(filename) {
    if (!filename || !filename.includes('.')) return '';
    return filename.split('.').pop().toLowerCase();
}

function getFileIcon(extension) {
    const icons = {
        'pdf': 'fa-file-pdf',
        'doc': 'fa-file-word',
        'docx': 'fa-file-word',
        'xls': 'fa-file-excel',
        'xlsx': 'fa-file-excel',
        'ppt': 'fa-file-powerpoint',
        'pptx': 'fa-file-powerpoint',
        'txt': 'fa-file-lines',
        'md': 'fa-file-markdown',
        'jpg': 'fa-file-image',
        'jpeg': 'fa-file-image',
        'png': 'fa-file-image',
        'gif': 'fa-file-image',
        'svg': 'fa-file-image',
        'webp': 'fa-file-image',
        'mp4': 'fa-file-video',
        'avi': 'fa-file-video',
        'mkv': 'fa-file-video',
        'mp3': 'fa-file-audio',
        'wav': 'fa-file-audio',
        'zip': 'fa-file-zipper',
        'rar': 'fa-file-zipper',
        '7z': 'fa-file-zipper',
        'py': 'fa-file-code',
        'js': 'fa-file-code',
        'html': 'fa-file-code',
        'css': 'fa-file-code',
        'json': 'fa-file-code',
        'exe': 'fa-file-binary'
    };
    
    return icons[extension] || 'fa-file';
}

function escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}

// Preview Functions
async function previewFile(filename) {
    const previewModal = document.getElementById('previewModal');
    const previewTitle = document.getElementById('previewTitle');
    const previewBody = document.getElementById('previewBody');
    
    previewTitle.innerHTML = `<i class="fas fa-eye"></i> ${escapeHtml(filename)}`;
    previewBody.innerHTML = '<div class="loading"><i class="fas fa-spinner fa-spin"></i> Loading preview...</div>';
    previewModal.classList.add('active');
    
    try {
        // Get file info first
        const infoResponse = await fetch(`/api/file-info?filename=${encodeURIComponent(filename)}&path=${encodeURIComponent(currentPath)}`);
        const fileInfo = await infoResponse.json();
        
        if (!fileInfo || fileInfo.error) {
            previewBody.innerHTML = '<div class="error">File not found or cannot be previewed</div>';
            return;
        }
        
        if (!fileInfo.can_preview) {
            previewBody.innerHTML = '<div class="error">This file type cannot be previewed</div>';
            return;
        }
        
        // Load preview based on type
        const previewType = fileInfo.preview_type;
        const previewUrl = `/preview/${encodeURIComponent(filename)}/${encodeURIComponent(currentPath)}`;
        
        if (previewType === 'image') {
            previewBody.innerHTML = `<img src="${previewUrl}" alt="${escapeHtml(filename)}" style="max-width: 100%; max-height: 70vh; object-fit: contain;">`;
        } else if (previewType === 'video') {
            previewBody.innerHTML = `<video controls style="max-width: 100%; max-height: 70vh;"><source src="${previewUrl}" type="${fileInfo.mime_type}">Your browser does not support the video tag.</video>`;
        } else if (previewType === 'audio') {
            previewBody.innerHTML = `<audio controls style="width: 100%;"><source src="${previewUrl}" type="${fileInfo.mime_type}">Your browser does not support the audio tag.</audio>`;
        } else if (previewType === 'pdf') {
            previewBody.innerHTML = `<iframe src="${previewUrl}" style="width: 100%; height: 70vh; border: none;"></iframe>`;
        } else if (previewType === 'text') {
            // Load text content
            const textResponse = await fetch(previewUrl);
            const textContent = await textResponse.text();
            previewBody.innerHTML = `<pre style="max-height: 70vh; overflow: auto; white-space: pre-wrap; word-wrap: break-word;">${escapeHtml(textContent)}</pre>`;
        } else {
            previewBody.innerHTML = '<div class="error">Preview not available for this file type</div>';
        }
    } catch (error) {
        console.error('Preview error:', error);
        previewBody.innerHTML = '<div class="error">Error loading preview</div>';
    }
}

function hidePreviewModal() {
    document.getElementById('previewModal').classList.remove('active');
}

// Search Functions
async function searchFiles(query) {
    if (!query || query.length < 2) return;
    
    try {
        const response = await fetch(`/api/search?q=${encodeURIComponent(query)}`);
        const result = await response.json();
        
        if (result.success) {
            renderSearchResults(result.files);
        }
    } catch (error) {
        console.error('Search error:', error);
    }
}

function renderSearchResults(files) {
    const fileList = document.getElementById('fileList');
    
    if (!files || files.length === 0) {
        fileList.innerHTML = `
            <div class="empty-state">
                <div class="empty-state-icon">🔍</div>
                <p>No files found</p>
            </div>
        `;
        return;
    }
    
    let html = '';
    files.forEach(file => {
        html += renderFileCard(file);
    });
    
    fileList.innerHTML = html;
}

// Admin Functions
async function deleteUser(userId) {
    if (!confirm('Are you sure you want to delete this user? This action cannot be undone.')) {
        return;
    }
    
    try {
        const response = await fetch('/api/admin/user/delete', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({ user_id: userId })
        });
        
        const result = await response.json();
        
        if (result.success) {
            alert('User deleted successfully!');
            location.reload();
        } else {
            alert('Failed to delete user: ' + (result.error || 'Unknown error'));
        }
    } catch (error) {
        console.error('Delete user error:', error);
        alert('Error deleting user');
    }
}

async function deleteFile(fileId) {
    if (!confirm('Are you sure you want to delete this file? This action cannot be undone.')) {
        return;
    }
    
    try {
        const response = await fetch('/api/admin/file/delete', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({ file_id: fileId })
        });
        
        const result = await response.json();
        
        if (result.success) {
            alert('File deleted successfully!');
            location.reload();
        } else {
            alert('Failed to delete file: ' + (result.error || 'Unknown error'));
        }
    } catch (error) {
        console.error('Delete file error:', error);
        alert('Error deleting file');
    }
}

// Export functions for global access
window.showCreateFolderModal = showCreateFolderModal;
window.hideCreateFolderModal = hideCreateFolderModal;
window.createFolder = createFolder;
window.showDeleteModal = showDeleteModal;
window.hideDeleteModal = hideDeleteModal;
window.confirmDelete = confirmDelete;
window.searchFiles = searchFiles;
window.refreshFileList = refreshFileList;
window.deleteUser = deleteUser;
window.deleteFile = deleteFile;
