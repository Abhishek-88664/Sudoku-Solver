// Sudoku Image Solver - JavaScript Functions

// Global variables
let currentTaskId = null;
let statusCheckInterval = null;
let selectedFile = null;

// DOM elements
const uploadArea = document.getElementById('uploadArea');
const fileInput = document.getElementById('fileInput');
const previewArea = document.getElementById('previewArea');
const progressArea = document.getElementById('progressArea');
const successArea = document.getElementById('successArea');
const errorArea = document.getElementById('errorArea');
const imagePreview = document.getElementById('imagePreview');
const fileName = document.getElementById('fileName');
const fileSize = document.getElementById('fileSize');
const uploadBtn = document.getElementById('uploadBtn');
const progressBar = document.getElementById('progressBar');
const statusMessage = document.getElementById('statusMessage');
const viewResultBtn = document.getElementById('viewResultBtn');
const startOverBtn = document.getElementById('startOverBtn');
const retryBtn = document.getElementById('retryBtn');
const errorMessage = document.getElementById('errorMessage');

// Initialize when DOM is loaded
document.addEventListener('DOMContentLoaded', function() {
    initializeUploadArea();
    initializeButtons();
});

// Initialize upload area with drag and drop
function initializeUploadArea() {
    if (!uploadArea || !fileInput) return;
    
    // File input change event
    fileInput.addEventListener('change', handleFileSelect);
    
    // Drag and drop events
    uploadArea.addEventListener('dragover', handleDragOver);
    uploadArea.addEventListener('dragleave', handleDragLeave);
    uploadArea.addEventListener('drop', handleDrop);
    uploadArea.addEventListener('click', () => fileInput.click());
    
    // Prevent default drag behaviors on document
    document.addEventListener('dragover', e => e.preventDefault());
    document.addEventListener('drop', e => e.preventDefault());
}

// Initialize button event listeners
function initializeButtons() {
    if (uploadBtn) uploadBtn.addEventListener('click', uploadFile);
    if (startOverBtn) startOverBtn.addEventListener('click', resetUpload);
    if (retryBtn) retryBtn.addEventListener('click', resetUpload);
    if (viewResultBtn) viewResultBtn.addEventListener('click', viewResult);
}

// Handle drag over event
function handleDragOver(e) {
    e.preventDefault();
    uploadArea.classList.add('dragover');
}

// Handle drag leave event
function handleDragLeave(e) {
    e.preventDefault();
    uploadArea.classList.remove('dragover');
}

// Handle drop event
function handleDrop(e) {
    e.preventDefault();
    uploadArea.classList.remove('dragover');
    
    const files = e.dataTransfer.files;
    if (files.length > 0) {
        handleFileSelection(files[0]);
    }
}

// Handle file selection from input
function handleFileSelect(e) {
    const files = e.target.files;
    if (files.length > 0) {
        handleFileSelection(files[0]);
    }
}

// Process selected file
function handleFileSelection(file) {
    // Validate file type
    const allowedTypes = ['image/jpeg', 'image/jpg', 'image/png', 'image/gif', 'image/bmp', 'image/tiff'];
    if (!allowedTypes.includes(file.type)) {
        showError('Please select a valid image file (JPG, PNG, GIF, BMP, TIFF).');
        return;
    }
    
    // Validate file size (16MB = 16 * 1024 * 1024 bytes)
    const maxSize = 16 * 1024 * 1024;
    if (file.size > maxSize) {
        showError('File size too large. Maximum size is 16MB.');
        return;
    }
    
    selectedFile = file;
    showPreview(file);
}

// Show file preview
function showPreview(file) {
    // Hide other areas
    hideAllAreas();
    
    // Update file info
    fileName.textContent = file.name;
    fileSize.textContent = formatFileSize(file.size);
    
    // Create image preview
    const reader = new FileReader();
    reader.onload = function(e) {
        imagePreview.src = e.target.result;
        imagePreview.style.maxHeight = '300px';
        previewArea.classList.remove('d-none');
    };
    reader.readAsDataURL(file);
}

// Upload file to server
async function uploadFile() {
    if (!selectedFile) {
        showError('Please select a file first.');
        return;
    }
    
    // Show progress area
    hideAllAreas();
    progressArea.classList.remove('d-none');
    
    // Create form data
    const formData = new FormData();
    formData.append('file', selectedFile);
    
    try {
        // Upload file
        const response = await fetch('/upload', {
            method: 'POST',
            body: formData
        });
        
        const data = await response.json();
        
        if (response.ok) {
            currentTaskId = data.task_id;
            startStatusChecking();
        } else {
            showError(data.error || 'Upload failed. Please try again.');
        }
    } catch (error) {
        console.error('Upload error:', error);
        showError('Network error. Please check your connection and try again.');
    }
}

// Start checking processing status
function startStatusChecking() {
    if (statusCheckInterval) {
        clearInterval(statusCheckInterval);
    }
    
    statusCheckInterval = setInterval(checkStatus, 1000);
    checkStatus(); // Check immediately
}

// Check processing status
async function checkStatus() {
    if (!currentTaskId) return;
    
    try {
        const response = await fetch(`/status/${currentTaskId}`);
        const data = await response.json();
        
        if (response.ok) {
            updateProgress(data);
            
            if (data.status === 'completed') {
                clearInterval(statusCheckInterval);
                showSuccess(data);
            } else if (data.status === 'error') {
                clearInterval(statusCheckInterval);
                showError(data.message || 'Processing failed.');
            }
        } else {
            clearInterval(statusCheckInterval);
            showError('Failed to check status. Please try again.');
        }
    } catch (error) {
        console.error('Status check error:', error);
        clearInterval(statusCheckInterval);
        showError('Network error. Please check your connection.');
    }
}

// Update progress display
function updateProgress(data) {
    const progress = data.progress || 0;
    const message = data.message || 'Processing...';
    
    progressBar.style.width = `${progress}%`;
    progressBar.setAttribute('aria-valuenow', progress);
    statusMessage.textContent = message;
    
    // Add some visual feedback
    if (progress > 0) {
        progressBar.classList.add('progress-bar-animated');
    }
}

// Show success state
function showSuccess(data) {
    hideAllAreas();
    successArea.classList.remove('d-none');
    
    // Store result info for navigation
    if (viewResultBtn) {
        viewResultBtn.onclick = () => {
            window.location.href = `/result/${currentTaskId}`;
        };
    }
}

// Show error state
function showError(message) {
    hideAllAreas();
    errorArea.classList.remove('d-none');
    errorMessage.textContent = message;
    
    // Clear any running intervals
    if (statusCheckInterval) {
        clearInterval(statusCheckInterval);
    }
}

// Hide all status areas
function hideAllAreas() {
    const areas = [previewArea, progressArea, successArea, errorArea];
    areas.forEach(area => {
        if (area) area.classList.add('d-none');
    });
}

// Reset upload state
function resetUpload() {
    // Clear state
    selectedFile = null;
    currentTaskId = null;
    
    // Clear intervals
    if (statusCheckInterval) {
        clearInterval(statusCheckInterval);
    }
    
    // Reset file input
    if (fileInput) {
        fileInput.value = '';
    }
    
    // Hide all areas and show upload area
    hideAllAreas();
    if (uploadArea) {
        uploadArea.style.display = 'block';
    }
    
    // Reset progress bar
    if (progressBar) {
        progressBar.style.width = '0%';
        progressBar.classList.remove('progress-bar-animated');
    }
}

// Navigate to result page
function viewResult() {
    if (currentTaskId) {
        window.location.href = `/result/${currentTaskId}`;
    }
}

// Format file size for display
function formatFileSize(bytes) {
    if (bytes === 0) return '0 Bytes';
    
    const k = 1024;
    const sizes = ['Bytes', 'KB', 'MB', 'GB'];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    
    return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i];
}

// Add smooth scrolling for anchor links
document.querySelectorAll('a[href^="#"]').forEach(anchor => {
    anchor.addEventListener('click', function (e) {
        e.preventDefault();
        const target = document.querySelector(this.getAttribute('href'));
        if (target) {
            target.scrollIntoView({
                behavior: 'smooth',
                block: 'start'
            });
        }
    });
});

// Add loading animation to buttons on click
document.querySelectorAll('.btn').forEach(button => {
    button.addEventListener('click', function() {
        if (!this.disabled && !this.classList.contains('btn-outline-secondary')) {
            const originalText = this.innerHTML;
            this.innerHTML = '<i class="fas fa-spinner fa-spin me-2"></i>Loading...';
            this.disabled = true;
            
            // Reset after 3 seconds if not manually reset
            setTimeout(() => {
                if (this.disabled) {
                    this.innerHTML = originalText;
                    this.disabled = false;
                }
            }, 3000);
        }
    });
});

// Add intersection observer for animations
const observerOptions = {
    threshold: 0.1,
    rootMargin: '0px 0px -50px 0px'
};

const observer = new IntersectionObserver((entries) => {
    entries.forEach(entry => {
        if (entry.isIntersecting) {
            entry.target.style.animation = 'fadeInUp 0.6s ease forwards';
        }
    });
}, observerOptions);

// Observe elements for animation
document.querySelectorAll('.card, .step-card, .feature-item').forEach(el => {
    observer.observe(el);
});

// Add CSS animation keyframes if not already defined
if (!document.querySelector('#custom-animations')) {
    const style = document.createElement('style');
    style.id = 'custom-animations';
    style.textContent = `
        @keyframes fadeInUp {
            from {
                opacity: 0;
                transform: translateY(30px);
            }
            to {
                opacity: 1;
                transform: translateY(0);
            }
        }
        
        .card, .step-card, .feature-item {
            opacity: 0;
        }
    `;
    document.head.appendChild(style);
}

// Performance monitoring
window.addEventListener('load', function() {
    // Log performance metrics
    if (window.performance && window.performance.timing) {
        const loadTime = window.performance.timing.loadEventEnd - window.performance.timing.navigationStart;
        console.log(`Page load time: ${loadTime}ms`);
    }
});

// Error handling for uncaught errors
window.addEventListener('error', function(e) {
    console.error('JavaScript error:', e.error);
    // Could send error reports to server here
});

// Handle network status changes
window.addEventListener('online', function() {
    console.log('Network connection restored');
    // Could retry failed requests here
});

window.addEventListener('offline', function() {
    console.log('Network connection lost');
    showError('Network connection lost. Please check your internet connection.');
});

// Keyboard shortcuts
document.addEventListener('keydown', function(e) {
    // Ctrl/Cmd + U to trigger file upload
    if ((e.ctrlKey || e.metaKey) && e.key === 'u') {
        e.preventDefault();
        if (fileInput) fileInput.click();
    }
    
    // Escape key to reset upload
    if (e.key === 'Escape') {
        resetUpload();
    }
});

// Touch device optimizations
if ('ontouchstart' in window) {
    // Add touch-friendly classes
    document.body.classList.add('touch-device');
    
    // Prevent zoom on double tap
    let lastTouchEnd = 0;
    document.addEventListener('touchend', function(e) {
        const now = (new Date()).getTime();
        if (now - lastTouchEnd <= 300) {
            e.preventDefault();
        }
        lastTouchEnd = now;
    }, false);
}

// Export functions for testing
window.SudokuSolver = {
    handleFileSelection,
    uploadFile,
    resetUpload,
    formatFileSize,
    checkStatus
}; 