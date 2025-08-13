// app.js - Main Application JavaScript

// Global variables
let optionCount = 2;

// Initialize application when page loads
document.addEventListener('DOMContentLoaded', function() {
    console.log('Polling Application Loaded');
    
    // Initialize any existing functionality
    initializeApp();
});

// Initialize application
function initializeApp() {
    // Add event listeners for dynamic elements
    setupEventListeners();
    
    // Initialize any existing polls view
    if (typeof loadPolls === 'function') {
        loadPolls();
    }
}

// Setup event listeners
function setupEventListeners() {
    // Form validation
    const forms = document.querySelectorAll('form');
    forms.forEach(form => {
        form.addEventListener('submit', function(e) {
            if (!validateForm(this)) {
                e.preventDefault();
            }
        });
    });
    
    // Button click animations
    const buttons = document.querySelectorAll('button');
    buttons.forEach(button => {
        button.addEventListener('click', function() {
            this.style.transform = 'scale(0.95)';
            setTimeout(() => {
                this.style.transform = 'scale(1)';
            }, 100);
        });
    });
}

// Form validation
function validateForm(form) {
    const inputs = form.querySelectorAll('input[required]');
    let isValid = true;
    
    inputs.forEach(input => {
        if (!input.value.trim()) {
            showError(input, 'This field is required');
            isValid = false;
        } else {
            clearError(input);
        }
    });
    
    return isValid;
}

// Show error message
function showError(input, message) {
    clearError(input);
    
    const errorDiv = document.createElement('div');
    errorDiv.className = 'error-message';
    errorDiv.textContent = message;
    errorDiv.style.fontSize = '12px';
    errorDiv.style.color = '#dc3545';
    errorDiv.style.marginTop = '5px';
    
    input.parentNode.insertBefore(errorDiv, input.nextSibling);
    input.style.borderColor = '#dc3545';
}

// Clear error message
function clearError(input) {
    const existingError = input.parentNode.querySelector('.error-message');
    if (existingError) {
        existingError.remove();
    }
    input.style.borderColor = '#ddd';
}

// Poll Creation Functions
function addOption() {
    if (optionCount >= 6) {
        showAlert('Maximum 6 options allowed', 'warning');
        return;
    }
    
    optionCount++;
    const container = document.getElementById('optionsContainer');
    const div = document.createElement('div');
    div.className = 'option-input';
    div.innerHTML = `
        <input type="text" name="options" placeholder="Option ${optionCount}" required>
        <button type="button" class="btn-danger" onclick="removeOption(this)">Remove</button>
    `;
    container.appendChild(div);
    
    // Focus on new input
    div.querySelector('input').focus();
}

function removeOption(button) {
    const optionInputs = document.querySelectorAll('input[name="options"]');
    if (optionInputs.length <= 2) {
        showAlert('Minimum 2 options required', 'warning');
        return;
    }
    
    button.parentElement.remove();
    optionCount--;
    
    // Renumber remaining options
    renumberOptions();
}

function renumberOptions() {
    const optionInputs = document.querySelectorAll('input[name="options"]');
    optionInputs.forEach((input, index) => {
        input.placeholder = `Option ${index + 1}`;
    });
    optionCount = optionInputs.length;
}

// Poll Management Functions
function closePoll(pollId) {
    if (confirm('Are you sure you want to close this poll? This cannot be undone.')) {
        showLoading('Closing poll...');
        
        fetch('/close-poll', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/x-www-form-urlencoded',
            },
            body: 'poll_id=' + encodeURIComponent(pollId)
        })
        .then(response => response.json())
        .then(data => {
            hideLoading();
            if (data.success) {
                showAlert('Poll closed successfully!', 'success');
                setTimeout(() => {
                    location.reload();
                }, 1000);
            } else {
                showAlert('Error: ' + data.message, 'error');
            }
        })
        .catch(error => {
            hideLoading();
            console.error('Error:', error);
            showAlert('Network error. Please try again.', 'error');
        });
    }
}

// Voting Functions
function submitVote(pollId, optionIndex) {
    showLoading('Submitting vote...');
    
    const formData = new FormData();
    formData.append('poll_id', pollId);
    formData.append('option_index', optionIndex);
    
    fetch('/vote', {
        method: 'POST',
        body: formData
    })
    .then(response => {
        hideLoading();
        if (response.ok) {
            showAlert('Vote submitted successfully!', 'success');
            setTimeout(() => {
                window.location.href = '/poll/' + pollId;
            }, 1000);
        } else {
            showAlert('Error submitting vote. Please try again.', 'error');
        }
    })
    .catch(error => {
        hideLoading();
        console.error('Error:', error);
        showAlert('Network error. Please try again.', 'error');
    });
}

// UI Helper Functions
function showAlert(message, type = 'info') {
    // Remove existing alerts
    const existingAlerts = document.querySelectorAll('.alert-message');
    existingAlerts.forEach(alert => alert.remove());
    
    const alertDiv = document.createElement('div');
    alertDiv.className = `alert-message ${type}`;
    alertDiv.style.cssText = `
        position: fixed;
        top: 20px;
        right: 20px;
        padding: 15px 20px;
        border-radius: 5px;
        color: white;
        font-weight: bold;
        z-index: 1000;
        animation: slideIn 0.3s ease;
        max-width: 300px;
        word-wrap: break-word;
    `;
    
    // Set background color based on type
    switch(type) {
        case 'success':
            alertDiv.style.background = '#28a745';
            break;
        case 'error':
            alertDiv.style.background = '#dc3545';
            break;
        case 'warning':
            alertDiv.style.background = '#ffc107';
            alertDiv.style.color = '#000';
            break;
        default:
            alertDiv.style.background = '#17a2b8';
    }
    
    alertDiv.textContent = message;
    document.body.appendChild(alertDiv);
    
    // Auto remove after 3 seconds
    setTimeout(() => {
        if (alertDiv.parentNode) {
            alertDiv.remove();
        }
    }, 3000);
}

function showLoading(message = 'Loading...') {
    // Remove existing loading
    hideLoading();
    
    const loadingDiv = document.createElement('div');
    loadingDiv.id = 'loading-overlay';
    loadingDiv.style.cssText = `
        position: fixed;
        top: 0;
        left: 0;
        width: 100%;
        height: 100%;
        background: rgba(0, 0, 0, 0.5);
        display: flex;
        justify-content: center;
        align-items: center;
        z-index: 2000;
    `;
    
    const loadingContent = document.createElement('div');
    loadingContent.style.cssText = `
        background: white;
        padding: 20px 30px;
        border-radius: 10px;
        text-align: center;
        box-shadow: 0 4px 20px rgba(0, 0, 0, 0.2);
    `;
    
    loadingContent.innerHTML = `
        <div style="margin-bottom: 15px;">
            <div style="border: 3px solid #f3f3f3; border-top: 3px solid #007bff; border-radius: 50%; width: 30px; height: 30px; animation: spin 1s linear infinite; margin: 0 auto;"></div>
        </div>
        <div style="color: #333; font-weight: bold;">${message}</div>
    `;
    
    loadingDiv.appendChild(loadingContent);
    document.body.appendChild(loadingDiv);
    
    // Add CSS animation for spinner
    if (!document.getElementById('spinner-style')) {
        const style = document.createElement('style');
        style.id = 'spinner-style';
        style.textContent = `
            @keyframes spin {
                0% { transform: rotate(0deg); }
                100% { transform: rotate(360deg); }
            }
            @keyframes slideIn {
                from { transform: translateX(100%); opacity: 0; }
                to { transform: translateX(0); opacity: 1; }
            }
        `;
        document.head.appendChild(style);
    }
}

function hideLoading() {
    const loadingOverlay = document.getElementById('loading-overlay');
    if (loadingOverlay) {
        loadingOverlay.remove();
    }
}

// Utility Functions
function formatDate(dateString) {
    const date = new Date(dateString);
    return date.toLocaleDateString() + ' ' + date.toLocaleTimeString();
}

function calculatePercentage(votes, total) {
    if (total === 0) return 0;
    return Math.round((votes / total) * 100);
}

// Enhanced Poll Display Functions
function displayPollResults(poll) {
    const totalVotes = poll.options.reduce((sum, option) => sum + (option.votes || 0), 0);
    
    let resultsHTML = '<div class="results-container">';
    
    poll.options.forEach((option, index) => {
        const percentage = calculatePercentage(option.votes || 0, totalVotes);
        const isUserVote = poll.userVote === index;
        
        resultsHTML += `
            <div class="option-results ${isUserVote ? 'user-voted' : ''}">
                <div class="option-text" style="min-width: 200px; font-weight: ${isUserVote ? 'bold' : 'normal'};">
                    ${option.text}${isUserVote ? ' ← Your Vote' : ''}
                </div>
                <div class="progress-bar">
                    <div class="progress-fill" style="width: ${percentage}%;">
                        ${percentage}%
                    </div>
                </div>
                <div class="vote-count">${option.votes || 0}</div>
            </div>
        `;
    });
    
    resultsHTML += '</div>';
    return resultsHTML;
}

// Mobile-specific enhancements
function isMobile() {
    return window.innerWidth <= 768;
}

function handleMobileMenu() {
    if (isMobile()) {
        // Add mobile-specific functionality
        const nav = document.querySelector('.nav');
        if (nav) {
            nav.style.flexDirection = 'column';
        }
    }
}

// Initialize mobile handling
window.addEventListener('resize', handleMobileMenu);
window.addEventListener('load', handleMobileMenu);

// Form enhancement for better UX
function enhanceForms() {
    const inputs = document.querySelectorAll('input, textarea');
    
    inputs.forEach(input => {
        // Add floating label effect
        input.addEventListener('focus', function() {
            this.parentNode.classList.add('focused');
        });
        
        input.addEventListener('blur', function() {
            if (!this.value) {
                this.parentNode.classList.remove('focused');
            }
        });
        
        // Real-time validation
        input.addEventListener('input', function() {
            if (this.hasAttribute('required') && this.value.trim()) {
                clearError(this);
            }
        });
    });
}

// Call form enhancement on load
document.addEventListener('DOMContentLoaded', enhanceForms);

// Export functions for global access
window.addOption = addOption;
window.removeOption = removeOption;
window.closePoll = closePoll;
window.submitVote = submitVote;
window.showAlert = showAlert;
window.showLoading = showLoading;
window.hideLoading = hideLoading;