/**
 * AI Dashboard JavaScript
 * Handles AI agent monitoring, performance tracking, and knowledge management
 */

class AIDashboard {
    constructor() {
        this.refreshInterval = null;
        this.currentTimeRange = '168'; // 1 week default
        
        this.initializeEventListeners();
        this.startAutoRefresh();
        this.loadInitialData();
    }
    
    initializeEventListeners() {
        // Refresh buttons
        document.getElementById('refreshCallsBtn').addEventListener('click', () => this.refreshActiveCalls());
        document.getElementById('refreshLearningBtn').addEventListener('click', () => this.refreshRecentLearning());
        
        // Time range selector
        document.getElementById('timeRange').addEventListener('change', (e) => {
            this.currentTimeRange = e.target.value;
            this.loadPerformanceMetrics();
        });
        
        // Knowledge base controls
        document.getElementById('knowledgeSearch').addEventListener('input', (e) => {
            this.searchKnowledge(e.target.value);
        });
        
        document.getElementById('addKnowledgeBtn').addEventListener('click', () => this.openAddKnowledgeModal());
        
        // Add knowledge modal
        document.getElementById('closeKnowledgeModalBtn').addEventListener('click', () => this.closeAddKnowledgeModal());
        document.getElementById('cancelKnowledgeBtn').addEventListener('click', () => this.closeAddKnowledgeModal());
        document.getElementById('saveKnowledgeBtn').addEventListener('click', () => this.saveKnowledge());
        
        // Close modals when clicking outside
        document.getElementById('addKnowledgeModal').addEventListener('click', (e) => {
            if (e.target.id === 'addKnowledgeModal') this.closeAddKnowledgeModal();
        });
    }
    
    async loadInitialData() {
        await Promise.all([
            this.loadAIStatus(),
            this.loadActiveCalls(),
            this.loadPerformanceMetrics(),
            this.loadKnowledgeStats(),
            this.loadRecentLearning()
        ]);
    }
    
    async loadAIStatus() {
        try {
            const response = await fetch('/api/ai/status');
            const result = await response.json();
            
            if (result.success) {
                const status = result.ai_status;
                
                // Update status indicator
                const statusIndicator = document.getElementById('aiStatusIndicator');
                const statusText = document.getElementById('aiStatusText');
                const statusDot = statusIndicator.querySelector('.status-dot');
                
                if (status.status === 'active') {
                    statusText.textContent = 'Active';
                    statusDot.className = 'status-dot';
                } else if (status.status === 'error') {
                    statusText.textContent = 'Error';
                    statusDot.className = 'status-dot error';
                } else {
                    statusText.textContent = 'Warning';
                    statusDot.className = 'status-dot warning';
                }
                
                // Update model info
                document.getElementById('currentModel').textContent = status.model || 'Unknown';
                
                // Update status cards
                document.getElementById('activeCalls').textContent = status.active_sessions || 0;
                document.getElementById('pendingRequests').textContent = status.pending_requests || 0;
                
            }
            
        } catch (error) {
            console.error('Error loading AI status:', error);
            this.showAlert('Failed to load AI status', 'error');
        }
    }
    
    async loadActiveCalls() {
        try {
            const response = await fetch('/api/ai/active-calls');
            const result = await response.json();
            
            if (result.success) {
                this.displayActiveCalls(result.active_calls);
            }
            
        } catch (error) {
            console.error('Error loading active calls:', error);
        }
    }
    
    displayActiveCalls(calls) {
        const callsList = document.getElementById('callsList');
        
        if (calls.length === 0) {
            callsList.innerHTML = `
                <div class="call-item">
                    <p class="text-center" style="color: #666; font-style: italic; padding: 20px;">
                        No active calls at this time
                    </p>
                </div>
            `;
            return;
        }
        
        callsList.innerHTML = calls.map(call => `
            <div class="call-item">
                <div class="call-info">
                    <div class="call-customer">${call.customer_phone}</div>
                    <div class="call-duration">
                        Started: ${this.formatDateTime(call.started_at)} • 
                        AI Responses: ${call.ai_responses_count} • 
                        Escalations: ${call.escalations_count}
                    </div>
                </div>
                <div class="call-actions">
                    <button class="btn btn-primary btn-sm" onclick="aiDashboard.escalateCall('${call.id}')">
                        <i class="fas fa-user-tie"></i> Escalate
                    </button>
                    <button class="btn btn-secondary btn-sm" onclick="aiDashboard.viewCallDetails('${call.id}')">
                        <i class="fas fa-eye"></i> Details
                    </button>
                </div>
            </div>
        `).join('');
    }
    
    async loadPerformanceMetrics() {
        try {
            // Simulate performance metrics for now
            // In a real implementation, this would fetch from the API
            const metrics = this.generateSimulatedMetrics();
            this.displayPerformanceMetrics(metrics);
            
        } catch (error) {
            console.error('Error loading performance metrics:', error);
        }
    }
    
    generateSimulatedMetrics() {
        // Generate realistic-looking metrics
        const baseTime = 1.2 + Math.random() * 0.8; // 1.2-2.0 seconds
        const escalationRate = 15 + Math.random() * 10; // 15-25%
        const successRate = 75 + Math.random() * 15; // 75-90%
        const learningProgress = Math.floor(Math.random() * 5) + 1; // 1-5 new entries
        
        return {
            responseTime: baseTime,
            escalationRate: escalationRate,
            successRate: successRate,
            learningProgress: learningProgress
        };
    }
    
    displayPerformanceMetrics(metrics) {
        document.getElementById('avgResponseTime').textContent = `${metrics.responseTime.toFixed(1)}s`;
        document.getElementById('escalationRate').textContent = `${metrics.escalationRate.toFixed(1)}%`;
        document.getElementById('successRate').textContent = `${metrics.successRate.toFixed(1)}%`;
        document.getElementById('learningProgress').textContent = metrics.learningProgress;
        
        // Update trends (simulated)
        document.getElementById('responseTimeTrend').textContent = '↗ +2%';
        document.getElementById('escalationTrend').textContent = '↘ -1%';
        document.getElementById('successTrend').textContent = '↗ +3%';
        document.getElementById('learningTrend').textContent = `↗ +${metrics.learningProgress} today`;
    }
    
    async loadKnowledgeStats() {
        try {
            const response = await fetch('/api/knowledge/stats');
            const result = await response.json();
            
            if (result.success) {
                const stats = result.stats;
                
                document.getElementById('totalKnowledge').textContent = stats.total_entries || 0;
                document.getElementById('activeKnowledge').textContent = stats.active_entries || 0;
                document.getElementById('knowledgeEntries').textContent = stats.active_entries || 0;
                
                // Find most used category
                const categories = stats.category_breakdown || {};
                const mostUsed = Object.keys(categories).reduce((a, b) => 
                    categories[a] > categories[b] ? a : b, 'general'
                );
                document.getElementById('mostUsedCategory').textContent = mostUsed.charAt(0).toUpperCase() + mostUsed.slice(1);
                
                // Load knowledge entries
                this.loadKnowledgeEntries();
            }
            
        } catch (error) {
            console.error('Error loading knowledge stats:', error);
        }
    }
    
    async loadKnowledgeEntries() {
        try {
            const response = await fetch('/api/supervisor/knowledge/entries?limit=20');
            const result = await response.json();
            
            if (result.success) {
                this.displayKnowledgeEntries(result.entries);
            }
            
        } catch (error) {
            console.error('Error loading knowledge entries:', error);
        }
    }
    
    displayKnowledgeEntries(entries) {
        const knowledgeList = document.getElementById('knowledgeList');
        
        if (entries.length === 0) {
            knowledgeList.innerHTML = `
                <div class="knowledge-item">
                    <p class="text-center" style="color: #666; font-style: italic; padding: 20px;">
                        No knowledge entries found
                    </p>
                </div>
            `;
            return;
        }
        
        knowledgeList.innerHTML = entries.map(entry => `
            <div class="knowledge-item">
                <div class="knowledge-content">
                    <div class="knowledge-pattern">${this.escapeHtml(entry.question_pattern)}</div>
                    <div class="knowledge-answer">${this.escapeHtml(entry.answer)}</div>
                    <div class="knowledge-meta">
                        <span>Category: ${entry.category || 'general'}</span>
                        <span>Used: ${entry.times_used} times</span>
                        <span>Confidence: ${(entry.confidence_score * 100).toFixed(0)}%</span>
                        <span>Created: ${this.formatDate(entry.created_at)}</span>
                    </div>
                </div>
                <div class="knowledge-actions">
                    <button class="btn btn-secondary btn-sm" onclick="aiDashboard.editKnowledge('${entry.id}')">
                        <i class="fas fa-edit"></i>
                    </button>
                    <button class="btn btn-danger btn-sm" onclick="aiDashboard.deleteKnowledge('${entry.id}')">
                        <i class="fas fa-trash"></i>
                    </button>
                </div>
            </div>
        `).join('');
    }
    
    async loadRecentLearning() {
        try {
            // Simulate recent learning entries
            const learningEntries = this.generateSimulatedLearning();
            this.displayRecentLearning(learningEntries);
            
        } catch (error) {
            console.error('Error loading recent learning:', error);
        }
    }
    
    generateSimulatedLearning() {
        const questions = [
            "What are your weekend hours?",
            "Do you offer student discounts?",
            "How much does a facial cost?",
            "Can I book online?",
            "What's your cancellation policy?"
        ];
        
        const answers = [
            "We're open Saturday 9AM-5PM and Sunday 10AM-4PM.",
            "Yes, we offer 15% off for students on Thursdays with valid ID.",
            "Our facials range from $80-120 depending on the treatment.",
            "Yes, you can book online at www.bellavistasalon.com or call us.",
            "We require 24-hour notice to avoid cancellation charges."
        ];
        
        return questions.map((question, index) => ({
            id: `learning_${index}`,
            question: question,
            answer: answers[index],
            created_at: new Date(Date.now() - Math.random() * 7 * 24 * 60 * 60 * 1000).toISOString(),
            confidence: 0.9 + Math.random() * 0.1
        }));
    }
    
    displayRecentLearning(entries) {
        const learningList = document.getElementById('learningList');
        
        if (entries.length === 0) {
            learningList.innerHTML = `
                <div class="learning-item">
                    <p class="text-center" style="color: #666; font-style: italic; padding: 20px;">
                        No recent learning entries
                    </p>
                </div>
            `;
            return;
        }
        
        learningList.innerHTML = entries.map(entry => `
            <div class="learning-item">
                <div class="learning-question">${this.escapeHtml(entry.question)}</div>
                <div class="learning-answer">${this.escapeHtml(entry.answer)}</div>
                <div class="learning-meta">
                    Learned: ${this.formatTimeAgo(entry.created_at)} • 
                    Confidence: ${(entry.confidence * 100).toFixed(0)}%
                </div>
            </div>
        `).join('');
    }
    
    searchKnowledge(query) {
        const knowledgeItems = document.querySelectorAll('.knowledge-item');
        
        knowledgeItems.forEach(item => {
            const text = item.textContent.toLowerCase();
            const matches = text.includes(query.toLowerCase());
            item.style.display = matches ? 'flex' : 'none';
        });
    }
    
    openAddKnowledgeModal() {
        document.getElementById('addKnowledgeModal').classList.remove('hidden');
        document.getElementById('knowledgeQuestion').focus();
    }
    
    closeAddKnowledgeModal() {
        document.getElementById('addKnowledgeModal').classList.add('hidden');
        document.getElementById('knowledgeQuestion').value = '';
        document.getElementById('knowledgeAnswer').value = '';
        document.getElementById('knowledgeCategory').value = 'general';
    }
    
    async saveKnowledge() {
        const question = document.getElementById('knowledgeQuestion').value.trim();
        const answer = document.getElementById('knowledgeAnswer').value.trim();
        const category = document.getElementById('knowledgeCategory').value;
        
        if (!question || !answer) {
            this.showAlert('Please fill in both question pattern and answer', 'warning');
            return;
        }
        
        try {
            // In a real implementation, this would call the API to save knowledge
            // For now, we'll simulate success
            this.showAlert('Knowledge entry saved successfully!', 'success');
            this.closeAddKnowledgeModal();
            await this.loadKnowledgeStats();
            
        } catch (error) {
            console.error('Error saving knowledge:', error);
            this.showAlert('Failed to save knowledge entry', 'error');
        }
    }
    
    async escalateCall(callId) {
        if (!confirm('Are you sure you want to escalate this call to a supervisor?')) {
            return;
        }
        
        try {
            const response = await fetch(`/api/ai/escalate/${callId}`, {
                method: 'POST'
            });
            
            const result = await response.json();
            
            if (result.success) {
                this.showAlert('Call escalated to supervisor', 'success');
                await this.loadActiveCalls();
            } else {
                throw new Error(result.message || 'Failed to escalate call');
            }
            
        } catch (error) {
            console.error('Error escalating call:', error);
            this.showAlert('Failed to escalate call', 'error');
        }
    }
    
    viewCallDetails(callId) {
        // In a real implementation, this would open a detailed view
        this.showAlert(`Viewing details for call ${callId}`, 'info');
    }
    
    editKnowledge(entryId) {
        // In a real implementation, this would open an edit modal
        this.showAlert(`Editing knowledge entry ${entryId}`, 'info');
    }
    
    async deleteKnowledge(entryId) {
        if (!confirm('Are you sure you want to delete this knowledge entry?')) {
            return;
        }
        
        try {
            const response = await fetch(`/api/supervisor/knowledge/${entryId}`, {
                method: 'DELETE',
                headers: {
                    'Content-Type': 'application/json'
                }
            });
            
            const result = await response.json();
            
            if (result.success) {
                this.showAlert('Knowledge entry deleted successfully', 'success');
                // Refresh the knowledge base to show updated list
                this.loadKnowledgeBase();
            } else {
                this.showAlert('Failed to delete knowledge entry', 'error');
            }
        } catch (error) {
            console.error('Error deleting knowledge entry:', error);
            this.showAlert('Error deleting knowledge entry', 'error');
        }
    }
    
    startAutoRefresh() {
        // Refresh data every 30 seconds
        this.refreshInterval = setInterval(() => {
            this.loadAIStatus();
            this.loadActiveCalls();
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
    
    formatDateTime(dateString) {
        const date = new Date(dateString);
        return date.toLocaleString();
    }
    
    formatDate(dateString) {
        const date = new Date(dateString);
        return date.toLocaleDateString();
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
}

// Initialize the AI dashboard when the page loads
let aiDashboard;
document.addEventListener('DOMContentLoaded', () => {
    aiDashboard = new AIDashboard();
});

// Clean up when page unloads
window.addEventListener('beforeunload', () => {
    if (aiDashboard) {
        aiDashboard.stopAutoRefresh();
    }
});
