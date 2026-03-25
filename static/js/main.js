// Arista Switch Manager - Main JavaScript File

document.addEventListener('DOMContentLoaded', function() {
    // Initialize tooltips if Bootstrap is available
    if (typeof bootstrap !== 'undefined') {
        const tooltipTriggerList = [].slice.call(document.querySelectorAll('[data-bs-toggle="tooltip"]'));
        tooltipTriggerList.map(function (tooltipTriggerEl) {
            return new bootstrap.Tooltip(tooltipTriggerEl);
        });
    }

    // Add keyboard shortcuts
    document.addEventListener('keydown', function(e) {
        // Ctrl/Cmd + R to refresh switch list
        if ((e.ctrlKey || e.metaKey) && e.key === 'r') {
            e.preventDefault();
            refreshSwitchList();
        }
        
        // Escape key to close data section
        if (e.key === 'Escape' && document.getElementById('dataSection').style.display !== 'none') {
            hideDataSection();
        }
    });

    console.log('Arista Switch Manager loaded successfully!');
});

// Utility function to format timestamps
function formatDate(timestamp) {
    const date = new Date(timestamp);
    return date.toLocaleString();
}

// Debounce function for search inputs
function debounce(func, wait) {
    let timeout;
    return function executedFunction(...args) {
        const later = () => {
            clearTimeout(timeout);
            func(...args);
        };
        clearTimeout(timeout);
        timeout = setTimeout(later, wait);
    };
}

// Add notification system
function showNotification(message, type = 'info') {
    const notification = document.createElement('div');
    notification.className = `alert alert-${type} alert-dismissible fade show`;
    notification.innerHTML = `
        ${message}
        <button type="button" class="btn-close" data-bs-dismiss="alert"></button>
    `;
    
    // Add to top of page
    const container = document.querySelector('.container-fluid');
    if (container) {
        container.insertBefore(notification, container.firstChild);
        
        // Auto-remove after 5 seconds
        setTimeout(() => {
            notification.remove();
        }, 5000);
    }
}

// Export data to different formats
function exportData(data, format = 'csv', filename) {
    if (!data || !Array.isArray(data)) {
        console.error('Invalid data for export');
        return;
    }

    let content;
    
    if (format === 'csv') {
        const headers = Object.keys(data[0]);
        content = [headers.join(','), ...data.map(row => headers.map(h => row[h]).join(','))].join('\n');
    } else if (format === 'json') {
        content = JSON.stringify(data, null, 2);
    }

    const blob = new Blob([content], { type: `text/${format}` });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = filename || `export.${format}`;
    a.click();
    URL.revokeObjectURL(url);
}

// Search functionality for tables
function searchTable(tableId, query) {
    const rows = document.querySelectorAll(`#${tableId} tr`);
    query = query.toLowerCase().trim();
    
    rows.forEach(row => {
        if (query === '') {
            row.style.display = '';
        } else {
            const text = row.textContent.toLowerCase();
            row.style.display = text.includes(query) ? '' : 'none';
        }
    });
}

// Filter by status
function filterByStatus(status, tableId) {
    const rows = document.querySelectorAll(`#${tableId} tr`);
    
    rows.forEach(row => {
        if (status === 'all') {
            row.style.display = '';
        } else {
            const badge = row.querySelector('.badge');
            if (badge && badge.classList.contains(`bg-${status.toLowerCase()}`)) {
                row.style.display = '';
            } else {
                row.style.display = 'none';
            }
        }
    });
}

// Add bulk operations support
async function bulkOperation(operations) {
    showLoading();
    
    const results = [];
    for (const op of operations) {
        try {
            const response = await fetch(op.endpoint, { method: op.method || 'GET' });
            if (response.ok) {
                results.push({ success: true, ip: op.ip });
            } else {
                results.push({ success: false, ip: op.ip, error: 'Failed to execute operation' });
            }
        } catch (error) {
            results.push({ success: false, ip: op.ip, error: error.message });
        }
    }
    
    hideLoading();
    return results;
}

// Real-time monitoring with polling
let monitorInterval = null;

function startMonitoring(ip, intervalMs = 30000) {
    if (monitorInterval) {
        stopMonitoring();
    }
    
    console.log(`Starting real-time monitoring for ${ip}`);
    
    monitorInterval = setInterval(async () => {
        try {
            const response = await fetch(`/api/${ip}/refresh`);
            if (response.ok) {
                // Update UI with new data
                refreshSwitchList();
            }
        } catch (error) {
            console.error('Monitoring error:', error);
        }
    }, intervalMs);
}

function stopMonitoring() {
    if (monitorInterval) {
        clearInterval(monitorInterval);
        monitorInterval = null;
        console.log('Stopped real-time monitoring');
    }
}

// Error handling wrapper for API calls
async function safeFetch(url, options = {}) {
    try {
        const response = await fetch(url, options);
        
        if (!response.ok) {
            const errorData = await response.json().catch(() => ({ error: 'Unknown error' }));
            throw new Error(errorData.error || `HTTP ${response.status}`);
        }
        
        return await response;
    } catch (error) {
        console.error('API call failed:', error.message);
        showNotification(`Error: ${error.message}`, 'danger');
        throw error;
    }
}

// Make functions globally available
window.showNotification = showNotification;
window.exportData = exportData;
window.searchTable = searchTable;
window.filterByStatus = filterByStatus;
window.startMonitoring = startMonitoring;
window.stopMonitoring = stopMonitoring;
window.safeFetch = safeFetch;
