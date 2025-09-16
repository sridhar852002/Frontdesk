/**
 * Supervisor Dashboard JavaScript
 * Handles help request management, responses, and analytics
 */

class SupervisorDashboard {
    constructor() {
        this.currentRequest = null;
        this.currentRating = 0;
        this.refreshInterval = null;
        this.supervisorId = 'supervisor_' + Math.random().toString(36).substr(2, 9);
        
        this.initializeEventListeners();
        this.startAutoRefresh();
        this.loadInitialData();
    }
    
    initializeEventListeners() {
        // Queue controls
        document.getElementById('refreshQueueBtn').addEventListener('click', () => this.refreshQueue());
        document.getElementById('priorityFilter').addEventListener('change', () => this.filterQueue());
        
        // Request details
        document.getElementById('closeDetailsBtn').addEventListener('click', () => this.closeDetails());
        
        // Response modal
        document.getElementById('closeResponseModalBtn').addEventListener('click', () => this.closeResponseModal());
        document.getElementById('cancelResponseBtn').addEventListener('click', () => this.closeResponseModal());
        document.getElementById('submitResponseBtn').addEventListener('click', () => this.submitResponse());
        
        // Template buttons
        document.querySelectorAll('.template-btn').forEach(btn => {
            btn.addEventListener('click', (e) => this.useTemplate(e.target.dataset.template));
        });
        
        // Quality rating
        document.querySelectorAll('.quality-stars i').forEach((star, index) => {
            star.addEventListener('click', () => this.setQualityRating(index + 1));
            star.addEventListener('mouseenter', () => this.highlightQualityStars(index + 1));
        });
        
        // Analytics modal
        document.getElementById('closeAnalyticsModalBtn').addEventListener('click', () => this.closeAnalyticsModal());
        
        // Close modals when clicking outside
        document.getElementById('responseModal').addEventListener('click', (e) => {
            if (e.target.id === 'responseModal') this.closeResponseModal();
        });
        
        document.getElementById('analyticsModal').addEventListener('click', (e) => {
            if (e.target.id === 'analyticsModal') this.closeAnalyticsModal();
        });
    }
    
    async loadInitialData() {
        await this.refreshQueue();
        await this.loadStats();
    }
    
    async refreshQueue() {
        try {
            const response = await fetch('/api/supervisor/requests/pending?limit=50');
            const requests = await response.json();
            
            this.displayQueue(requests);
            this.updateHeaderStats();
            
        } catch (error) {
            console.error('Error refreshing queue:', error);
            this.showAlert('Failed to refresh queue', 'error');
        }
    }
    
    displayQueue(requests) {
        const queueList = document.getElementById('queueList');
        
        if (requests.length === 0) {
            queueList.innerHTML = `
                <div class="queue-item">
                    <p class="text-center" style="color: #666; font-style: italic; padding: 40px;">
                        No pending requests at this time
                    </p>
                </div>
            `;
            return;
        }
        
        queueList.innerHTML = requests.map(request => `
            <div class="queue-item" data-request-id="${request.id}" onclick="supervisorDashboard.selectRequest('${request.id}')">
                <div class="queue-item-header">
                    <h4 class="queue-item-title">${this.escapeHtml(request.question.substring(0, 60))}${request.question.length > 60 ? '...' : ''}</h4>
                    <span class="priority-badge priority-${this.getPriorityClass(request.priority)}">
                        ${this.getPriorityLabel(request.priority)}
                    </span>
                </div>
                <div class="queue-item-meta">
                    <span><i class="fas fa-phone"></i> ${request.customer_phone}</span>
                    <span><i class="fas fa-clock"></i> ${this.formatTimeAgo(request.created_at)}</span>
                </div>
                <div class="queue-item-question">
                    ${this.escapeHtml(request.question)}
                </div>
                <div class="queue-item-actions">
                    <button class="btn btn-primary btn-sm" onclick="event.stopPropagation(); supervisorDashboard.openResponseModal('${request.id}')">
                        <i class="fas fa-reply"></i> Respond
                    </button>
                    <button class="btn btn-secondary btn-sm" onclick="event.stopPropagation(); supervisorDashboard.viewDetails('${request.id}')">
                        <i class="fas fa-eye"></i> Details
                    </button>
                </div>
            </div>
        `).join('');
    }
    
    async selectRequest(requestId) {
        // Remove previous selection
        document.querySelectorAll('.queue-item').forEach(item => {
            item.classList.remove('selected');
        });
        
        // Add selection to current item
        const selectedItem = document.querySelector(`[data-request-id="${requestId}"]`);
        if (selectedItem) {
            selectedItem.classList.add('selected');
        }
        
        await this.loadRequestDetails(requestId);
    }
    
    async loadRequestDetails(requestId) {
        try {
            const response = await fetch(`/api/supervisor/requests/${requestId}`);
            const result = await response.json();
            
            if (result.success) {
                this.currentRequest = result.help_request;
                this.displayRequestDetails(result);
            }
            
        } catch (error) {
            console.error('Error loading request details:', error);
            this.showAlert('Failed to load request details', 'error');
        }
    }
    
    displayRequestDetails(data) {
        const detailsContent = document.getElementById('detailsContent');
        const request = data.help_request;
        const session = data.customer_session;
        
        detailsContent.innerHTML = `
            <div class="request-detail-item">
                <div class="request-detail-label">Customer Phone</div>
                <div class="request-detail-value">${request.customer_phone}</div>
            </div>
            
            <div class="request-detail-item">
                <div class="request-detail-label">Question</div>
                <div class="request-detail-value">${this.escapeHtml(request.question)}</div>
            </div>
            
            <div class="request-detail-item">
                <div class="request-detail-label">Context</div>
                <div class="request-detail-value">${this.escapeHtml(request.context || 'No additional context')}</div>
            </div>
            
            <div class="request-detail-item">
                <div class="request-detail-label">Priority</div>
                <div class="request-detail-value">
                    <span class="priority-badge priority-${this.getPriorityClass(request.priority)}">
                        ${this.getPriorityLabel(request.priority)}
                    </span>
                </div>
            </div>
            
            <div class="request-detail-item">
                <div class="request-detail-label">Created</div>
                <div class="request-detail-value">${this.formatDateTime(request.created_at)}</div>
            </div>
            
            ${request.timeout_at ? `
            <div class="request-detail-item">
                <div class="request-detail-label">Timeout</div>
                <div class="request-detail-value">${this.formatDateTime(request.timeout_at)}</div>
            </div>
            ` : ''}
            
            ${session ? `
            <div class="customer-context">
                <h4>Customer Session Context</h4>
                <p><strong>Session ID:</strong> ${session.id}</p>
                <p><strong>Started:</strong> ${this.formatDateTime(session.started_at)}</p>
                <p><strong>AI Responses:</strong> ${session.ai_responses_count}</p>
                <p><strong>Escalations:</strong> ${session.escalations_count}</p>
                ${session.conversation_history ? `
                <p><strong>Conversation:</strong></p>
                <div style="background: white; padding: 10px; border-radius: 5px; max-height: 200px; overflow-y: auto;">
                    ${this.formatConversationHistory(session.conversation_history)}
                </div>
                ` : ''}
            </div>
            ` : ''}
            
            <div class="request-actions" style="margin-top: 20px;">
                <button class="btn btn-primary" onclick="supervisorDashboard.openResponseModal('${request.id}')">
                    <i class="fas fa-reply"></i> Respond to Request
                </button>
                <button class="btn btn-secondary" onclick="supervisorDashboard.markAsUnresolved('${request.id}')">
                    <i class="fas fa-times"></i> Mark as Unresolved
                </button>
            </div>
        `;
    }
    
    async openResponseModal(requestId) {
        if (!this.currentRequest || this.currentRequest.id !== requestId) {
            await this.loadRequestDetails(requestId);
        }
        
        if (this.currentRequest) {
            document.getElementById('modalRequestQuestion').textContent = this.currentRequest.question;
            document.getElementById('modalRequestCustomer').textContent = this.currentRequest.customer_phone;
            document.getElementById('modalRequestTime').textContent = this.formatTimeAgo(this.currentRequest.created_at);
            
            document.getElementById('supervisorResponse').value = '';
            this.currentRating = 0;
            this.updateQualityStars();
            
            document.getElementById('responseModal').classList.remove('hidden');
        }
    }
    
    closeResponseModal() {
        document.getElementById('responseModal').classList.add('hidden');
    }
    
    useTemplate(templateType) {
        const templates = {
            pricing: "Thank you for asking about our pricing. Here are our current rates:\n\n• Haircut: $45-85\n• Hair coloring: $80-150\n• Highlights: $100-180\n• Manicures: $35-55\n• Pedicures: $45-65\n• Facials: $80-120\n• Massages: $100-150\n\nWould you like to book any of these services?",
            hours: "Our salon hours are:\n\n• Monday-Friday: 9:00 AM - 7:00 PM\n• Saturday: 9:00 AM - 5:00 PM\n• Sunday: 10:00 AM - 4:00 PM\n\nWe're located at 123 Main Street in Downtown. Feel free to call us at (555) 123-4567 for more information!",
            availability: "I'd be happy to help you check our availability. For the most up-to-date schedule, I recommend calling us directly at (555) 123-4567 or visiting our website at www.bellavistasalon.com to book online.\n\nWe do accept walk-ins for basic services when we have availability, especially on weekdays.",
            location: "We're located at:\n\n123 Main Street\nDowntown\n\nWe're easily accessible by car and public transportation. There's street parking available, and we're just a few blocks from the main shopping district. Would you like directions or information about parking?",
            policies: "Here are our main policies:\n\n• Appointments: We recommend booking in advance, but welcome walk-ins when available\n• Cancellation: 24-hour notice required to avoid charges\n• Senior Discount: 10% off on Tuesdays\n• Student Discount: 15% off on Thursdays with valid ID\n\nIs there a specific policy you'd like more information about?"
        };
        
        const textarea = document.getElementById('supervisorResponse');
        textarea.value = templates[templateType] || '';
        textarea.focus();
    }
    
    setQualityRating(rating) {
        this.currentRating = rating;
        this.updateQualityStars();
    }
    
    highlightQualityStars(rating) {
        const stars = document.querySelectorAll('.quality-stars i');
        stars.forEach((star, index) => {
            if (index < rating) {
                star.classList.add('active');
            } else {
                star.classList.remove('active');
            }
        });
    }
    
    updateQualityStars() {
        const stars = document.querySelectorAll('.quality-stars i');
        stars.forEach((star, index) => {
            if (index < this.currentRating) {
                star.classList.add('active');
            } else {
                star.classList.remove('active');
            }
        });
    }
    
    async submitResponse() {
        const response = document.getElementById('supervisorResponse').value.trim();
        
        if (!response) {
            this.showAlert('Please enter a response', 'warning');
            return;
        }
        
        if (!this.currentRequest) {
            this.showAlert('No request selected', 'error');
            return;
        }
        
        try {
            const submitResponse = await fetch(`/api/supervisor/requests/${this.currentRequest.id}/respond`, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({
                    help_request_id: this.currentRequest.id,
                    supervisor_response: response,
                    supervisor_id: this.supervisorId,
                    response_quality: this.currentRating || null
                })
            });
            
            const result = await submitResponse.json();
            
            if (result.success) {
                this.showAlert('Response sent successfully!', 'success');
                this.closeResponseModal();
                await this.refreshQueue();
                this.closeDetails();
            } else {
                throw new Error(result.message || 'Failed to submit response');
            }
            
        } catch (error) {
            console.error('Error submitting response:', error);
            this.showAlert('Failed to submit response', 'error');
        }
    }
    
    async markAsUnresolved(requestId) {
        if (!confirm('Are you sure you want to mark this request as unresolved?')) {
            return;
        }
        
        try {
            const response = await fetch(`/api/supervisor/requests/${requestId}/status`, {
                method: 'PUT',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({
                    status: 'unresolved',
                    supervisor_id: this.supervisorId
                })
            });
            
            const result = await response.json();
            
            if (result.success) {
                this.showAlert('Request marked as unresolved', 'success');
                await this.refreshQueue();
                this.closeDetails();
            } else {
                throw new Error(result.message || 'Failed to update status');
            }
            
        } catch (error) {
            console.error('Error updating status:', error);
            this.showAlert('Failed to update request status', 'error');
        }
    }
    
    closeDetails() {
        document.getElementById('requestDetails').style.display = 'none';
        document.querySelectorAll('.queue-item').forEach(item => {
            item.classList.remove('selected');
        });
        this.currentRequest = null;
    }
    
    async loadStats() {
        try {
            const response = await fetch('/api/supervisor/analytics/stats');
            const stats = await response.json();
            
            document.getElementById('pendingCount').textContent = stats.pending_requests;
            document.getElementById('resolvedToday').textContent = stats.resolved_today;
            document.getElementById('avgResponseTime').textContent = `${Math.round(stats.average_response_time)}m`;
            
        } catch (error) {
            console.error('Error loading stats:', error);
        }
    }
    
    updateHeaderStats() {
        // This would be called after refreshing the queue
        // The actual stats are loaded separately
    }
    
    startAutoRefresh() {
        // Refresh queue every 30 seconds
        this.refreshInterval = setInterval(() => {
            this.refreshQueue();
        }, 30000);
    }
    
    stopAutoRefresh() {
        if (this.refreshInterval) {
            clearInterval(this.refreshInterval);
            this.refreshInterval = null;
        }
    }
    
    showAlert(message, type = 'info') {
        const alertsContainer = document.getElementById('systemAlerts');
        const alertId = 'alert_' + Date.now();
        
        const alert = document.createElement('div');
        alert.id = alertId;
        alert.className = `alert ${type}`;
        
        alert.innerHTML = `
            <div class="alert-header">
                <h4 class="alert-title">${type.charAt(0).toUpperCase() + type.slice(1)}</h4>
                <button class="alert-close" onclick="this.parentElement.parentElement.remove()">×</button>
            </div>
            <p class="alert-message">${message}</p>
        `;
        
        alertsContainer.appendChild(alert);
        
        // Auto-remove after 5 seconds
        setTimeout(() => {
            const alertElement = document.getElementById(alertId);
            if (alertElement) {
                alertElement.remove();
            }
        }, 5000);
    }
    
    // Utility functions
    escapeHtml(text) {
        const div = document.createElement('div');
        div.textContent = text;
        return div.innerHTML;
    }
    
    formatTimeAgo(dateString) {
        const date = new Date(dateString);
        const now = new Date();
        const diffMs = now - date;
        const diffMins = Math.floor(diffMs / 60000);
        const diffHours = Math.floor(diffMins / 60);
        const diffDays = Math.floor(diffHours / 24);
        
        if (diffMins < 1) return 'Just now';
        if (diffMins < 60) return `${diffMins}m ago`;
        if (diffHours < 24) return `${diffHours}h ago`;
        return `${diffDays}d ago`;
    }
    
    formatDateTime(dateString) {
        const date = new Date(dateString);
        return date.toLocaleString();
    }
    
    getPriorityClass(priority) {
        if (priority >= 3) return 'urgent';
        if (priority >= 2) return 'high';
        return 'normal';
    }
    
    getPriorityLabel(priority) {
        if (priority >= 3) return 'Urgent';
        if (priority >= 2) return 'High';
        return 'Normal';
    }
    
    formatConversationHistory(historyJson) {
        try {
            const history = JSON.parse(historyJson);
            return history.map(entry => `
                <div style="margin-bottom: 10px; padding: 8px; background: #f8f9fa; border-radius: 4px;">
                    <strong>${entry.customer}:</strong> ${this.escapeHtml(entry.customer)}<br>
                    <strong>AI:</strong> ${this.escapeHtml(entry.ai)}
                </div>
            `).join('');
        } catch (error) {
            return 'Unable to parse conversation history';
        }
    }
}

// Initialize the supervisor dashboard when the page loads
let supervisorDashboard;
document.addEventListener('DOMContentLoaded', () => {
    supervisorDashboard = new SupervisorDashboard();
});

// Clean up when page unloads
window.addEventListener('beforeunload', () => {
    if (supervisorDashboard) {
        supervisorDashboard.stopAutoRefresh();
    }
});
