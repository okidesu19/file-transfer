/**
 * File Transfer Server - Analytics JavaScript
 * Handles charts and data visualization
 */

// Initialize analytics on page load
document.addEventListener('DOMContentLoaded', () => {
    loadAnalytics();
});

async function loadAnalytics() {
    try {
        // Load upload trends
        const uploadTrends = await fetch('/api/analytics/trends?days=30').then(r => r.json());
        renderUploadTrendsChart(uploadTrends);
        
        // Load download trends
        const downloadTrends = await fetch('/api/analytics/downloads?days=30').then(r => r.json());
        renderDownloadTrendsChart(downloadTrends);
        
        // Load file type distribution
        const fileTypes = await fetch('/api/analytics/file-types').then(r => r.json());
        renderFileTypeChart(fileTypes);
        
        // Load hourly activity
        const hourlyActivity = await fetch('/api/analytics/hourly').then(r => r.json());
        renderHourlyActivityChart(hourlyActivity);
        
        // Load top uploaders
        const topUploaders = await fetch('/api/analytics/top-uploaders').then(r => r.json());
        renderTopUploadersTable(topUploaders);
        
        // Load top downloaded files
        const topDownloaded = await fetch('/api/analytics/top-downloaded').then(r => r.json());
        renderTopDownloadedTable(topDownloaded);
    } catch (error) {
        console.error('Error loading analytics:', error);
    }
}

function renderUploadTrendsChart(data) {
    const ctx = document.getElementById('uploadTrendsChart');
    if (!ctx) return;
    
    const labels = data.trends.map(t => t.date);
    const values = data.trends.map(t => t.count);
    
    new Chart(ctx, {
        type: 'line',
        data: {
            labels: labels,
            datasets: [{
                label: 'Uploads',
                data: values,
                borderColor: '#6366f1',
                backgroundColor: 'rgba(99, 102, 241, 0.1)',
                tension: 0.4,
                fill: true
            }]
        },
        options: {
            responsive: true,
            plugins: {
                legend: {
                    display: false
                }
            },
            scales: {
                y: {
                    beginAtZero: true,
                    ticks: {
                        stepSize: 1
                    }
                }
            }
        }
    });
}

function renderDownloadTrendsChart(data) {
    const ctx = document.getElementById('downloadTrendsChart');
    if (!ctx) return;
    
    const labels = data.trends.map(t => t.date);
    const values = data.trends.map(t => t.count);
    
    new Chart(ctx, {
        type: 'line',
        data: {
            labels: labels,
            datasets: [{
                label: 'Downloads',
                data: values,
                borderColor: '#ec4899',
                backgroundColor: 'rgba(236, 72, 153, 0.1)',
                tension: 0.4,
                fill: true
            }]
        },
        options: {
            responsive: true,
            plugins: {
                legend: {
                    display: false
                }
            },
            scales: {
                y: {
                    beginAtZero: true,
                    ticks: {
                        stepSize: 1
                    }
                }
            }
        }
    });
}

function renderFileTypeChart(data) {
    const ctx = document.getElementById('fileTypeChart');
    if (!ctx) return;
    
    const labels = data.distribution.map(d => d.extension || 'unknown');
    const values = data.distribution.map(d => d.count);
    const colors = [
        '#6366f1', '#ec4899', '#10b981', '#f59e0b', '#3b82f6',
        '#8b5cf6', '#ef4444', '#14b8a6', '#f97316', '#06b6d4'
    ];
    
    new Chart(ctx, {
        type: 'doughnut',
        data: {
            labels: labels,
            datasets: [{
                data: values,
                backgroundColor: colors.slice(0, labels.length),
                borderWidth: 0
            }]
        },
        options: {
            responsive: true,
            plugins: {
                legend: {
                    position: 'right'
                }
            }
        }
    });
}

function renderHourlyActivityChart(data) {
    const ctx = document.getElementById('hourlyActivityChart');
    if (!ctx) return;
    
    const labels = data.hourly.map(h => `${h.hour}:00`);
    const values = data.hourly.map(h => h.count);
    
    new Chart(ctx, {
        type: 'bar',
        data: {
            labels: labels,
            datasets: [{
                label: 'Activities',
                data: values,
                backgroundColor: '#6366f1',
                borderRadius: 4
            }]
        },
        options: {
            responsive: true,
            plugins: {
                legend: {
                    display: false
                }
            },
            scales: {
                y: {
                    beginAtZero: true,
                    ticks: {
                        stepSize: 1
                    }
                }
            }
        }
    });
}

function renderTopUploadersTable(uploaders) {
    const tbody = document.getElementById('topUploadersTable');
    if (!tbody) return;
    
    if (!uploaders || uploaders.length === 0) {
        tbody.innerHTML = '<tr><td colspan="4" style="text-align: center;">No data available</td></tr>';
        return;
    }
    
    let html = '';
    uploaders.forEach((uploader, index) => {
        html += `
            <tr>
                <td>${index + 1}</td>
                <td>${escapeHtml(uploader.username)}</td>
                <td>${uploader.file_count}</td>
                <td>${formatSize(uploader.total_size)}</td>
            </tr>
        `;
    });
    
    tbody.innerHTML = html;
}

function renderTopDownloadedTable(files) {
    const tbody = document.getElementById('topDownloadedTable');
    if (!tbody) return;
    
    if (!files || files.length === 0) {
        tbody.innerHTML = '<tr><td colspan="4" style="text-align: center;">No data available</td></tr>';
        return;
    }
    
    let html = '';
    files.forEach((file, index) => {
        html += `
            <tr>
                <td>${index + 1}</td>
                <td>${escapeHtml(file.original_filename || file.filename)}</td>
                <td>${file.download_count}</td>
                <td>${formatSize(file.file_size)}</td>
            </tr>
        `;
    });
    
    tbody.innerHTML = html;
}

function formatSize(bytes) {
    if (bytes < 1024) return bytes + ' B';
    if (bytes < 1024 * 1024) return (bytes / 1024).toFixed(1) + ' KB';
    if (bytes < 1024 * 1024 * 1024) return (bytes / (1024 * 1024)).toFixed(1) + ' MB';
    return (bytes / (1024 * 1024 * 1024)).toFixed(2) + ' GB';
}

function escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}
