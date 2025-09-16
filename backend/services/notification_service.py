"""
Notification service for sending alerts and messages.
"""
import asyncio
import json
from typing import Optional, Dict, Any
from datetime import datetime
from backend.models import HelpRequest
from backend.config import settings


class NotificationService:
    """Service for handling notifications and communications."""
    
    def __init__(self):
        """Initialize notification service."""
        self.slack_token = settings.slack_bot_token
        self.discord_webhook = settings.discord_webhook_url
        self.sendgrid_key = settings.sendgrid_api_key
        self.sendgrid_from = settings.sendgrid_from_email
    
    async def notify_supervisor(self, help_request: HelpRequest) -> Dict[str, Any]:
        """
        Notify supervisor about new help request.
        
        Args:
            help_request: The help request that needs attention
            
        Returns:
            Dict with notification results
        """
        try:
            # Create notification message
            message = self._create_supervisor_notification(help_request)
            
            # Send to console (for development)
            print(f"\n🔔 SUPERVISOR NOTIFICATION:")
            print(f"📞 Customer: {help_request.customer_phone}")
            print(f"❓ Question: {help_request.question}")
            print(f"⏰ Time: {help_request.created_at}")
            print(f"🆔 Request ID: {help_request.id}")
            print(f"📝 Context: {help_request.context}")
            print("-" * 50)
            
            # Try to send to Slack if configured
            slack_result = await self._send_slack_notification(message)
            
            # Try to send to Discord if configured
            discord_result = await self._send_discord_notification(message)
            
            return {
                "success": True,
                "console_logged": True,
                "slack_sent": slack_result.get("success", False),
                "discord_sent": discord_result.get("success", False),
                "message": message
            }
            
        except Exception as e:
            return {
                "success": False,
                "error": str(e)
            }
    
    async def notify_customer(
        self, 
        customer_phone: str, 
        message: str
    ) -> Dict[str, Any]:
        """
        Notify customer with supervisor's response.
        
        Args:
            customer_phone: Customer's phone number
            message: Message to send to customer
            
        Returns:
            Dict with notification results
        """
        try:
            # Create customer message
            customer_message = f"Hi! Here's the answer from our supervisor: {message}"
            
            # Log to console (for development)
            print(f"\n📱 CUSTOMER NOTIFICATION:")
            print(f"📞 To: {customer_phone}")
            print(f"💬 Message: {customer_message}")
            print("-" * 50)
            
            # In a real implementation, you would:
            # - Send SMS via Twilio
            # - Send email via SendGrid
            # - Send push notification
            # - Update customer portal
            
            # For now, we'll simulate success
            return {
                "success": True,
                "method": "console_log",
                "message": customer_message,
                "customer_phone": customer_phone
            }
            
        except Exception as e:
            return {
                "success": False,
                "error": str(e)
            }
    
    async def send_escalation_alert(
        self, 
        help_request: HelpRequest,
        alert_type: str = "new_request"
    ) -> Dict[str, Any]:
        """
        Send escalation alert to supervisors.
        
        Args:
            help_request: The help request
            alert_type: Type of alert (new_request, timeout, urgent)
            
        Returns:
            Dict with alert results
        """
        try:
            if alert_type == "new_request":
                message = f"🚨 New help request from {help_request.customer_phone}"
            elif alert_type == "timeout":
                message = f"⏰ Help request timeout for {help_request.customer_phone}"
            elif alert_type == "urgent":
                message = f"🔥 URGENT: Help request needs immediate attention"
            else:
                message = f"📋 Help request update for {help_request.customer_phone}"
            
            # Add request details
            message += f"\nQuestion: {help_request.question}"
            message += f"\nRequest ID: {help_request.id}"
            message += f"\nTime: {help_request.created_at}"
            
            # Send notifications
            results = []
            
            # Console log
            print(f"\n🚨 ESCALATION ALERT: {alert_type.upper()}")
            print(message)
            print("-" * 50)
            
            # Slack notification
            if self.slack_token:
                slack_result = await self._send_slack_notification(message)
                results.append(("slack", slack_result))
            
            # Discord notification
            if self.discord_webhook:
                discord_result = await self._send_discord_notification(message)
                results.append(("discord", discord_result))
            
            return {
                "success": True,
                "alert_type": alert_type,
                "results": results
            }
            
        except Exception as e:
            return {
                "success": False,
                "error": str(e)
            }
    
    def _create_supervisor_notification(self, help_request: HelpRequest) -> str:
        """Create formatted notification message for supervisor."""
        message = f"""
🔔 NEW HELP REQUEST

📞 Customer: {help_request.customer_phone}
❓ Question: {help_request.question}
⏰ Time: {help_request.created_at.strftime('%Y-%m-%d %H:%M:%S')}
🆔 Request ID: {help_request.id}

📝 Context: {help_request.context}

Please respond at: http://localhost:8000/supervisor
        """.strip()
        
        return message
    
    async def _send_slack_notification(self, message: str) -> Dict[str, Any]:
        """Send notification to Slack (if configured)."""
        if not self.slack_token:
            return {"success": False, "reason": "Slack not configured"}
        
        try:
            # In a real implementation, you would use the Slack SDK
            # For now, we'll just log that it would be sent
            print(f"📤 Would send to Slack: {message[:100]}...")
            
            return {
                "success": True,
                "method": "slack",
                "message": "Slack notification simulated"
            }
            
        except Exception as e:
            return {
                "success": False,
                "error": str(e)
            }
    
    async def _send_discord_notification(self, message: str) -> Dict[str, Any]:
        """Send notification to Discord (if configured)."""
        if not self.discord_webhook:
            return {"success": False, "reason": "Discord not configured"}
        
        try:
            # In a real implementation, you would send HTTP POST to Discord webhook
            # For now, we'll just log that it would be sent
            print(f"📤 Would send to Discord: {message[:100]}...")
            
            return {
                "success": True,
                "method": "discord",
                "message": "Discord notification simulated"
            }
            
        except Exception as e:
            return {
                "success": False,
                "error": str(e)
            }
    
    async def send_system_alert(
        self, 
        alert_type: str, 
        message: str,
        severity: str = "info"
    ) -> Dict[str, Any]:
        """
        Send system-wide alert.
        
        Args:
            alert_type: Type of alert
            message: Alert message
            severity: Alert severity (info, warning, error, critical)
            
        Returns:
            Dict with alert results
        """
        try:
            severity_emoji = {
                "info": "ℹ️",
                "warning": "⚠️", 
                "error": "❌",
                "critical": "🚨"
            }
            
            emoji = severity_emoji.get(severity, "ℹ️")
            alert_message = f"{emoji} SYSTEM ALERT: {alert_type.upper()}\n{message}"
            
            print(f"\n{alert_message}")
            print("-" * 50)
            
            return {
                "success": True,
                "severity": severity,
                "message": alert_message
            }
            
        except Exception as e:
            return {
                "success": False,
                "error": str(e)
            }
