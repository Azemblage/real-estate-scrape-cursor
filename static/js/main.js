// Main JavaScript for Real Estate Deal Finder

// Utility functions
const Utils = {
    // Format currency
    formatCurrency: (amount) => {
        return new Intl.NumberFormat('en-GB', {
            style: 'currency',
            currency: 'GBP'
        }).format(amount);
    },
    
    // Format number with commas
    formatNumber: (number) => {
        return new Intl.NumberFormat('en-GB').format(number);
    },
    
    // Show notification
    showNotification: (message, type = 'info') => {
        const alertDiv = document.createElement('div');
        alertDiv.className = `alert alert-${type} alert-dismissible fade show`;
        alertDiv.innerHTML = `
            ${message}
            <button type="button" class="btn-close" data-bs-dismiss="alert"></button>
        `;
        
        // Insert at top of main container
        const mainContainer = document.querySelector('main .container');
        mainContainer.insertBefore(alertDiv, mainContainer.firstChild);
        
        // Auto remove after 5 seconds
        setTimeout(() => {
            if (alertDiv.parentNode) {
                alertDiv.remove();
            }
        }, 5000);
    },
    
    // Debounce function
    debounce: (func, wait) => {
        let timeout;
        return function executedFunction(...args) {
            const later = () => {
                clearTimeout(timeout);
                func(...args);
            };
            clearTimeout(timeout);
            timeout = setTimeout(later, wait);
        };
    },
    
    // Validate form
    validateForm: (formElement) => {
        const inputs = formElement.querySelectorAll('input[required], select[required]');
        let isValid = true;
        
        inputs.forEach(input => {
            if (!input.value.trim()) {
                input.classList.add('is-invalid');
                isValid = false;
            } else {
                input.classList.remove('is-invalid');
            }
        });
        
        return isValid;
    }
};

// API functions
const API = {
    // Make API request
    request: async (url, options = {}) => {
        try {
            const response = await fetch(url, {
                headers: {
                    'Content-Type': 'application/json',
                    ...options.headers
                },
                ...options
            });
            
            if (!response.ok) {
                throw new Error(`HTTP ${response.status}: ${response.statusText}`);
            }
            
            return await response.json();
        } catch (error) {
            console.error('API request failed:', error);
            throw error;
        }
    },
    
    // Search properties
    searchProperties: async (params) => {
        const formData = new FormData();
        Object.keys(params).forEach(key => {
            formData.append(key, params[key]);
        });
        
        return await API.request('/api/search', {
            method: 'POST',
            body: formData
        });
    },
    
    // Get statistics
    getStatistics: async () => {
        return await API.request('/api/statistics');
    },
    
    // Start scraping
    startScraping: async () => {
        return await API.request('/api/scrape', {
            method: 'POST'
        });
    }
};

// Property display functions
const PropertyDisplay = {
    // Create property card HTML
    createPropertyCard: (property) => {
        const dealScore = property.deal_score || {};
        const scoreClass = dealScore.overall_score >= 80 ? 'success' : 
                          dealScore.overall_score >= 60 ? 'warning' : 'danger';
        
        return `
            <div class="col-md-6 col-lg-4 mb-4 fade-in">
                <div class="card h-100 property-card">
                    <div class="card-header d-flex justify-content-between align-items-center">
                        <span class="badge bg-${scoreClass}">Score: ${dealScore.overall_score || 0}</span>
                        <span class="badge bg-secondary">${property.deal_type}</span>
                    </div>
                    <div class="card-body">
                        <h6 class="card-title">${property.company_name}</h6>
                        <p class="card-text text-muted">
                            <i class="fas fa-map-marker-alt me-1"></i>${property.location}
                        </p>
                        <div class="row text-center">
                            <div class="col-4">
                                <strong class="property-price">£${Utils.formatNumber(property.price)}</strong>
                                <br><small class="text-muted">Price</small>
                            </div>
                            <div class="col-4">
                                <strong>${property.rooms}</strong>
                                <br><small class="text-muted">Rooms</small>
                            </div>
                            <div class="col-4">
                                <strong>£${Utils.formatNumber(dealScore.potential_savings || 0)}</strong>
                                <br><small class="text-muted">Savings</small>
                            </div>
                        </div>
                        ${property.discount_percentage ? `
                            <div class="mt-2 text-center">
                                <span class="badge bg-success">${property.discount_percentage.toFixed(1)}% OFF</span>
                            </div>
                        ` : ''}
                    </div>
                    <div class="card-footer">
                        <small class="text-muted">
                            <i class="fas fa-clock me-1"></i>
                            ${new Date(property.scraped_at).toLocaleDateString()}
                        </small>
                    </div>
                </div>
            </div>
        `;
    },
    
    // Display properties in container
    displayProperties: (properties, containerId) => {
        const container = document.getElementById(containerId);
        
        if (!properties || properties.length === 0) {
            container.innerHTML = `
                <div class="alert alert-info">
                    <i class="fas fa-info-circle me-2"></i>
                    No properties found matching your criteria.
                </div>
            `;
            return;
        }
        
        let html = '<div class="row">';
        properties.forEach(property => {
            html += PropertyDisplay.createPropertyCard(property);
        });
        html += '</div>';
        
        container.innerHTML = html;
    }
};

// Form handling
const FormHandler = {
    // Initialize search form
    initSearchForm: () => {
        const form = document.getElementById('searchForm');
        if (!form) return;
        
        // Add validation
        form.addEventListener('submit', async (e) => {
            e.preventDefault();
            
            if (!Utils.validateForm(form)) {
                Utils.showNotification('Please fill in all required fields.', 'warning');
                return;
            }
            
            const formData = new FormData(form);
            const params = Object.fromEntries(formData.entries());
            
            try {
                const resultsContainer = document.getElementById('resultsContainer');
                const resultsList = document.getElementById('resultsList');
                const loadingSpinner = document.getElementById('loadingSpinner');
                
                // Show loading
                resultsContainer.style.display = 'block';
                loadingSpinner.style.display = 'block';
                resultsList.innerHTML = '';
                
                const data = await API.searchProperties(params);
                
                if (data.status === 'success') {
                    PropertyDisplay.displayProperties(data.properties, 'resultsList');
                } else {
                    resultsList.innerHTML = `
                        <div class="alert alert-danger">
                            <i class="fas fa-exclamation-triangle me-2"></i>
                            Error: ${data.message}
                        </div>
                    `;
                }
            } catch (error) {
                Utils.showNotification('An error occurred while searching. Please try again.', 'danger');
            } finally {
                document.getElementById('loadingSpinner').style.display = 'none';
            }
        });
    },
    
    // Initialize scraping form
    initScrapeForm: () => {
        const form = document.getElementById('scrapeForm');
        if (!form) return;
        
        form.addEventListener('submit', async (e) => {
            e.preventDefault();
            
            try {
                const startBtn = document.getElementById('startScrapeBtn');
                startBtn.disabled = true;
                startBtn.innerHTML = '<i class="fas fa-spinner fa-spin me-2"></i>Starting...';
                
                const data = await API.startScraping();
                
                if (data.status === 'success') {
                    Utils.showNotification('Scraping started successfully!', 'success');
                    // The scraping page will handle the progress simulation
                } else {
                    throw new Error(data.message || 'Failed to start scraping');
                }
            } catch (error) {
                Utils.showNotification('Failed to start scraping: ' + error.message, 'danger');
                const startBtn = document.getElementById('startScrapeBtn');
                startBtn.disabled = false;
                startBtn.innerHTML = '<i class="fas fa-play me-2"></i>Start Scraping';
            }
        });
    }
};

// Statistics functions
const Statistics = {
    // Update statistics display
    updateStats: async () => {
        try {
            const data = await API.getStatistics();
            
            if (data.status === 'success') {
                const stats = data.statistics;
                
                // Update stats on home page
                const totalProperties = document.getElementById('totalProperties');
                const recentAdditions = document.getElementById('recentAdditions');
                
                if (totalProperties) {
                    totalProperties.textContent = stats.total_properties || 0;
                }
                if (recentAdditions) {
                    recentAdditions.textContent = stats.recent_additions || 0;
                }
            }
        } catch (error) {
            console.error('Failed to update statistics:', error);
        }
    },
    
    // Auto-refresh statistics
    startAutoRefresh: (interval = 30000) => {
        setInterval(() => {
            Statistics.updateStats();
        }, interval);
    }
};

// Export functions
const Export = {
    // Export search results
    exportResults: () => {
        window.open('/export', '_blank');
    },
    
    // Download CSV
    downloadCSV: (data, filename) => {
        const blob = new Blob([data], { type: 'text/csv' });
        const url = window.URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = filename;
        a.click();
        window.URL.revokeObjectURL(url);
    }
};

// Initialize application
document.addEventListener('DOMContentLoaded', function() {
    // Initialize forms
    FormHandler.initSearchForm();
    FormHandler.initScrapeForm();
    
    // Update statistics
    Statistics.updateStats();
    
    // Start auto-refresh for statistics
    Statistics.startAutoRefresh();
    
    // Add fade-in animation to cards
    const cards = document.querySelectorAll('.card');
    cards.forEach(card => {
        card.classList.add('fade-in');
    });
    
    // Initialize tooltips
    const tooltipTriggerList = [].slice.call(document.querySelectorAll('[data-bs-toggle="tooltip"]'));
    tooltipTriggerList.map(function (tooltipTriggerEl) {
        return new bootstrap.Tooltip(tooltipTriggerEl);
    });
});

// Global functions for use in templates
window.Utils = Utils;
window.API = API;
window.PropertyDisplay = PropertyDisplay;
window.exportResults = Export.exportResults; 