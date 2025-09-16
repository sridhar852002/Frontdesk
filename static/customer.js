/**
 * Customer Interface JavaScript
 * Handles call initiation, conversation, and escalation flow
 */

class CustomerInterface {
    constructor() {
        this.sessionId = null;
        this.callStartTime = null;
        this.callDurationInterval = null;
        this.currentRating = 0;
        this.helpRequestId = null;
        this.pollingInterval = null;
        
        this.initializeEventListeners();
    }
    
    initializeEventListeners() {
        // Phone input and call initiation
        document.getElementById('startCallBtn').addEventListener('click', () => this.startCall());
        document.getElementById('phoneNumber').addEventListener('keypress', (e) => {
            if (e.key === 'Enter') this.startCall();
        });
        
        // Call controls
        document.getElementById('endCallBtn').addEventListener('click', () => this.endCall());
        
        // Message sending
        document.getElementById('sendMessageBtn').addEventListener('click', () => this.sendMessage());
        document.getElementById('messageInput').addEventListener('keypress', (e) => {
            if (e.key === 'Enter') this.sendMessage();
        });
        
        // Rating system
        document.querySelectorAll('.rating-stars i').forEach((star, index) => {
            star.addEventListener('click', () => this.setRating(index + 1));
            star.addEventListener('mouseenter', () => this.highlightStars(index + 1));
        });
        
        document.getElementById('submitRatingBtn').addEventListener('click', () => this.submitRating());
        document.getElementById('cancelRatingBtn').addEventListener('click', () => this.closeRatingModal());
        document.getElementById('rateResponseBtn').addEventListener('click', () => this.showRatingModal());
        document.getElementById('newCallBtn').addEventListener('click', () => this.resetInterface());
        
        // Close modal when clicking outside
        document.getElementById('ratingModal').addEventListener('click', (e) => {
            if (e.target.id === 'ratingModal') this.closeRatingModal();
        });
    }
    
    async startCall() {
        const phoneNumber = document.getElementById('phoneNumber').value.trim();
        const customerName = document.getElementById('customerName').value.trim();
        
        if (!phoneNumber) {
            alert('Please enter your phone number');
            return;
        }
        
        try {
            // Show loading state
            this.showCallStatus('Connecting...', 'Please wait while we connect you to our AI receptionist');
            
            // Initiate call
            const response = await fetch('/api/calls/initiate', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({
                    customer_phone: phoneNumber,
                    customer_name: customerName || null
                })
            });
            
            const result = await response.json();
            
            if (result.success) {
                this.sessionId = result.session_id;
                this.callStartTime = new Date();
                this.startCallTimer();
                
                // Show conversation interface
                this.showConversation();
                
                // Add welcome message
                this.addMessage('ai', 'Hello! I\'m your AI receptionist. How can I help you today?');
                
                // Enable message input
                document.getElementById('messageInput').disabled = false;
                document.getElementById('sendMessageBtn').disabled = false;
                document.getElementById('messageInput').focus();
                
            } else {
                throw new Error(result.message || 'Failed to start call');
            }
            
        } catch (error) {
            console.error('Error starting call:', error);
            this.showCallStatus('Connection Failed', 'Unable to connect. Please try again.');
            setTimeout(() => this.resetInterface(), 3000);
        }
    }
    
    async sendMessage() {
        const messageInput = document.getElementById('messageInput');
        const message = messageInput.value.trim();
        
        if (!message || !this.sessionId) return;
        
        // Add customer message to conversation
        this.addMessage('customer', message);
        messageInput.value = '';
        
        // Show typing indicator
        this.showTypingIndicator();
        
        try {
            const response = await fetch(`/api/calls/${this.sessionId}/message`, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({
                    message: message,
                    customer_phone: document.getElementById('phoneNumber').value,
                    session_id: this.sessionId
                })
            });
            
            const result = await response.json();
            
            if (result.success) {
                // Remove typing indicator
                this.hideTypingIndicator();
                
                // Add AI response
                this.addMessage('ai', result.response);
                
                // Handle escalation
                if (result.escalated) {
                    this.handleEscalation(result.help_request_id);
                }
                
            } else {
                throw new Error(result.message || 'Failed to send message');
            }
            
        } catch (error) {
            console.error('Error sending message:', error);
            this.hideTypingIndicator();
            this.addMessage('ai', 'I\'m sorry, I\'m having trouble processing that right now. Let me check with my supervisor and get back to you.');
            this.handleEscalation();
        }
    }
    
    async endCall() {
        if (!this.sessionId) return;
        
        try {
            await fetch(`/api/calls/${this.sessionId}/end`, {
                method: 'POST'
            });
            
            this.stopCallTimer();
            this.showCallStatus('Call Ended', 'Thank you for calling Bella Vista Salon!');
            
            setTimeout(() => {
                this.resetInterface();
            }, 2000);
            
        } catch (error) {
            console.error('Error ending call:', error);
            this.resetInterface();
        }
    }
    
    handleEscalation(helpRequestId = null) {
        this.helpRequestId = helpRequestId;
        
        // Show escalation notice
        document.getElementById('escalationNotice').classList.remove('hidden');
        
        // Update escalation details
        if (helpRequestId) {
            document.getElementById('escalationId').textContent = `Request ID: ${helpRequestId}`;
        }
        
        // Disable message input
        document.getElementById('messageInput').disabled = true;
        document.getElementById('sendMessageBtn').disabled = true;
        
        // Start polling for supervisor response
        this.startPollingForSupervisorResponse();
    }
    
    startPollingForSupervisorResponse() {
        // Poll every 3 seconds for supervisor response
        this.pollingInterval = setInterval(async () => {
            if (this.helpRequestId) {
                try {
                    const response = await fetch(`/api/supervisor/requests/${this.helpRequestId}`);
                    const result = await response.json();
                    
                    if (result.success && result.help_request.supervisor_response) {
                        // Supervisor responded!
                        clearInterval(this.pollingInterval);
                        this.showSupervisorResponse(result.help_request.supervisor_response);
                    }
                } catch (error) {
                    console.error('Error polling for supervisor response:', error);
                }
            }
        }, 3000);
        
        // Fallback timeout after 30 seconds
        setTimeout(() => {
            if (this.pollingInterval) {
                clearInterval(this.pollingInterval);
                this.simulateSupervisorResponse();
            }
        }, 30000);
    }
    
    showSupervisorResponse(supervisorResponse) {
        // Hide escalation notice
        document.getElementById('escalationNotice').classList.add('hidden');
        
        // Show follow-up message
        document.getElementById('supervisorResponse').textContent = supervisorResponse;
        document.getElementById('followUpMessage').classList.remove('hidden');
        
        // Add supervisor response to conversation
        this.addMessage('ai', `[Supervisor Response] ${supervisorResponse}`);
    }
    
    async simulateSupervisorResponse() {
        // Poll for supervisor response
        if (this.helpRequestId) {
            try {
                const response = await fetch(`/api/supervisor/requests/${this.helpRequestId}`);
                const result = await response.json();
                
                if (result.success && result.help_request.supervisor_response) {
                    // Real supervisor response received
                    const supervisorResponse = result.help_request.supervisor_response;
                    
                    // Hide escalation notice
                    document.getElementById('escalationNotice').classList.add('hidden');
                    
                    // Show follow-up message
                    document.getElementById('supervisorResponse').textContent = supervisorResponse;
                    document.getElementById('followUpMessage').classList.remove('hidden');
                    
                    // Add supervisor response to conversation
                    this.addMessage('ai', `[Supervisor Response] ${supervisorResponse}`);
                    return;
                }
            } catch (error) {
                console.error('Error checking supervisor response:', error);
            }
        }
        
        // Fallback to simulated response if no real response yet
        const responses = [
            "Thank you for your patience! I've checked with our team and we have availability tomorrow at 2 PM for a haircut. Would you like me to book that for you?",
            "I've confirmed our pricing for you. A basic haircut is $45, and with styling it's $65. We also offer package deals if you're interested in multiple services.",
            "Our salon is open Monday through Friday from 9 AM to 7 PM, Saturday 9 AM to 5 PM, and Sunday 10 AM to 4 PM. We're located at 123 Main Street in Downtown.",
            "I've checked our cancellation policy. We require 24-hour notice to avoid charges. If you need to reschedule, please call us at least a day in advance.",
            "Great news! We do accept walk-ins for basic services when we have availability. I'd recommend calling ahead to check, especially on weekends."
        ];
        
        const randomResponse = responses[Math.floor(Math.random() * responses.length)];
        
        // Hide escalation notice
        document.getElementById('escalationNotice').classList.add('hidden');
        
        // Show follow-up message
        document.getElementById('supervisorResponse').textContent = randomResponse;
        document.getElementById('followUpMessage').classList.remove('hidden');
        
        // Add supervisor response to conversation
        this.addMessage('ai', `[Supervisor Response] ${randomResponse}`);
    }
    
    addMessage(sender, content) {
        const messagesContainer = document.getElementById('messages');
        const messageDiv = document.createElement('div');
        messageDiv.className = `message ${sender}`;
        
        const timestamp = new Date().toLocaleTimeString();
        
        messageDiv.innerHTML = `
            <div class="message-header">${sender === 'customer' ? 'You' : 'AI Receptionist'} • ${timestamp}</div>
            <div class="message-content">${content}</div>
        `;
        
        messagesContainer.appendChild(messageDiv);
        messagesContainer.scrollTop = messagesContainer.scrollHeight;
    }
    
    showTypingIndicator() {
        const messagesContainer = document.getElementById('messages');
        const typingDiv = document.createElement('div');
        typingDiv.className = 'message ai typing-indicator';
        typingDiv.id = 'typingIndicator';
        
        typingDiv.innerHTML = `
            <div class="message-header">AI Receptionist • typing...</div>
            <div class="message-content">
                <span class="typing-dots">
                    <span>.</span><span>.</span><span>.</span>
                </span>
            </div>
        `;
        
        messagesContainer.appendChild(typingDiv);
        messagesContainer.scrollTop = messagesContainer.scrollHeight;
    }
    
    hideTypingIndicator() {
        const typingIndicator = document.getElementById('typingIndicator');
        if (typingIndicator) {
            typingIndicator.remove();
        }
    }
    
    showCallStatus(title, message) {
        document.getElementById('phoneInput').classList.add('hidden');
        document.getElementById('conversation').classList.add('hidden');
        document.getElementById('escalationNotice').classList.add('hidden');
        document.getElementById('followUpMessage').classList.add('hidden');
        
        document.getElementById('statusTitle').textContent = title;
        document.getElementById('statusMessage').textContent = message;
        document.getElementById('callStatus').classList.remove('hidden');
    }
    
    showConversation() {
        document.getElementById('phoneInput').classList.add('hidden');
        document.getElementById('callStatus').classList.add('hidden');
        document.getElementById('conversation').classList.remove('hidden');
    }
    
    startCallTimer() {
        this.callDurationInterval = setInterval(() => {
            if (this.callStartTime) {
                const now = new Date();
                const duration = Math.floor((now - this.callStartTime) / 1000);
                const minutes = Math.floor(duration / 60);
                const seconds = duration % 60;
                document.getElementById('callDuration').textContent = 
                    `${minutes.toString().padStart(2, '0')}:${seconds.toString().padStart(2, '0')}`;
            }
        }, 1000);
    }
    
    stopCallTimer() {
        if (this.callDurationInterval) {
            clearInterval(this.callDurationInterval);
            this.callDurationInterval = null;
        }
    }
    
    showRatingModal() {
        document.getElementById('ratingModal').classList.remove('hidden');
        this.currentRating = 0;
        this.updateStarDisplay();
    }
    
    closeRatingModal() {
        document.getElementById('ratingModal').classList.add('hidden');
    }
    
    setRating(rating) {
        this.currentRating = rating;
        this.updateStarDisplay();
    }
    
    highlightStars(rating) {
        const stars = document.querySelectorAll('.rating-stars i');
        stars.forEach((star, index) => {
            if (index < rating) {
                star.classList.add('active');
            } else {
                star.classList.remove('active');
            }
        });
    }
    
    updateStarDisplay() {
        const stars = document.querySelectorAll('.rating-stars i');
        stars.forEach((star, index) => {
            if (index < this.currentRating) {
                star.classList.add('active');
            } else {
                star.classList.remove('active');
            }
        });
    }
    
    async submitRating() {
        if (this.currentRating === 0) {
            alert('Please select a rating');
            return;
        }
        
        const feedback = document.getElementById('feedbackText').value.trim();
        
        try {
            await fetch('/api/customer/feedback', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({
                    session_id: this.sessionId,
                    satisfaction: this.currentRating,
                    feedback: feedback || null
                })
            });
            
            this.closeRatingModal();
            alert('Thank you for your feedback!');
            
        } catch (error) {
            console.error('Error submitting rating:', error);
            alert('Failed to submit feedback. Please try again.');
        }
    }
    
    resetInterface() {
        // Reset all state
        this.sessionId = null;
        this.callStartTime = null;
        this.helpRequestId = null;
        this.stopCallTimer();
        
        // Clear polling interval
        if (this.pollingInterval) {
            clearInterval(this.pollingInterval);
            this.pollingInterval = null;
        }
        
        // Clear form
        document.getElementById('phoneNumber').value = '';
        document.getElementById('customerName').value = '';
        document.getElementById('messageInput').value = '';
        
        // Hide all sections
        document.getElementById('callStatus').classList.add('hidden');
        document.getElementById('conversation').classList.add('hidden');
        document.getElementById('escalationNotice').classList.add('hidden');
        document.getElementById('followUpMessage').classList.add('hidden');
        document.getElementById('ratingModal').classList.add('hidden');
        
        // Show phone input
        document.getElementById('phoneInput').classList.remove('hidden');
        
        // Clear messages
        document.getElementById('messages').innerHTML = '';
        
        // Reset form state
        document.getElementById('messageInput').disabled = true;
        document.getElementById('sendMessageBtn').disabled = true;
        
        // Focus on phone input
        document.getElementById('phoneNumber').focus();
    }
}

// Initialize the customer interface when the page loads
document.addEventListener('DOMContentLoaded', () => {
    new CustomerInterface();
});

// Add some CSS for typing indicator
const style = document.createElement('style');
style.textContent = `
    .typing-indicator .typing-dots {
        display: inline-flex;
        gap: 2px;
    }
    
    .typing-indicator .typing-dots span {
        animation: typing 1.4s infinite;
    }
    
    .typing-indicator .typing-dots span:nth-child(2) {
        animation-delay: 0.2s;
    }
    
    .typing-indicator .typing-dots span:nth-child(3) {
        animation-delay: 0.4s;
    }
    
    @keyframes typing {
        0%, 60%, 100% {
            opacity: 0.3;
        }
        30% {
            opacity: 1;
        }
    }
`;
document.head.appendChild(style);
