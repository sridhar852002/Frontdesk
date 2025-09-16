"""
Main AI service that orchestrates AI interactions and escalations.
"""
import asyncio
from typing import Optional, Dict, Any, List
from datetime import datetime, timedelta
from sqlalchemy.orm import Session
from backend.models import HelpRequest, CustomerSession, KnowledgeEntry, AIMetrics
from backend.models.help_request import RequestStatus
from backend.services.groq_service import GroqService
from backend.services.knowledge_service import KnowledgeService
from backend.services.notification_service import NotificationService
from backend.config import settings, SalonConfig


class AIService:
    """Main AI service for handling customer interactions and escalations."""
    
    def __init__(self):
        """Initialize AI service with dependencies."""
        self.groq_service = GroqService()
        self.knowledge_service = KnowledgeService()
        self.notification_service = NotificationService()
        self.business_context = SalonConfig.BUSINESS_INFO
        
    async def process_customer_message(
        self, 
        message: str, 
        customer_phone: str,
        session_id: Optional[str] = None,
        db: Optional[Session] = None
    ) -> Dict[str, Any]:
        """
        Process a customer message and determine response or escalation.
        
        Args:
            message: Customer's message
            customer_phone: Customer's phone number
            session_id: Current session ID
            db: Database session
            
        Returns:
            Dict with response, escalation info, and metadata
        """
        try:
            # Get or create customer session
            if not session_id and db:
                session = await self._get_or_create_session(customer_phone, db)
                session_id = session.id
            else:
                session = None
            
            # Check knowledge base first
            knowledge_response = await self.knowledge_service.find_answer(message, db)
            
            if knowledge_response["found"]:
                # Use knowledge base answer
                response = knowledge_response["answer"]
                confidence = knowledge_response["confidence"]
                source = "knowledge_base"
                
                # Update knowledge usage
                if db:
                    await self.knowledge_service.increment_usage(
                        knowledge_response["entry_id"], 
                        success=True, 
                        db=db
                    )
            else:
                # Use Groq AI to generate response
                groq_response = await self.groq_service.generate_response(
                    message, 
                    context=self.business_context
                )
                
                response = groq_response["response"]
                confidence = groq_response["confidence"]
                source = "ai_generated"
            
            # Check if we should escalate - be more aggressive for demo
            if source == "knowledge_base":
                # If we found an answer in knowledge base, don't escalate based on keywords
                should_escalate = confidence < 0.2 or self._should_escalate(response)
            else:
                # For AI-generated responses, be more aggressive
                should_escalate = confidence < 0.5 or self._should_escalate(response) or any(keyword in message.lower() for keyword in ["recommend", "advice", "help me choose", "what do you think", "what would you", "suggest", "opinion"])
            
            if should_escalate:
                # Create help request
                help_request = await self._create_help_request(
                    customer_phone=customer_phone,
                    question=message,
                    context=f"AI confidence: {confidence}, Source: {source}",
                    session_id=session_id,
                    db=db
                )
                
                # Notify supervisor
                await self.notification_service.notify_supervisor(help_request)
                
                # Update session
                if session and db:
                    session.escalations_count += 1
                    session.last_activity = datetime.utcnow()
                    db.commit()
                
                return {
                    "response": "Let me check with my supervisor and get back to you.",
                    "escalated": True,
                    "help_request_id": help_request.id if help_request else None,
                    "confidence": confidence,
                    "source": source,
                    "session_id": session_id
                }
            else:
                # Update session with successful response
                if session and db:
                    session.ai_responses_count += 1
                    session.last_activity = datetime.utcnow()
                    db.commit()
                
                return {
                    "response": response,
                    "escalated": False,
                    "help_request_id": None,
                    "confidence": confidence,
                    "source": source,
                    "session_id": session_id
                }
                
        except Exception as e:
            # Fallback to escalation on error
            help_request = await self._create_help_request(
                customer_phone=customer_phone,
                question=message,
                context=f"Error in AI processing: {str(e)}",
                session_id=session_id,
                db=db
            )
            
            return {
                "response": "I'm sorry, I'm having trouble processing that right now. Let me check with my supervisor and get back to you.",
                "escalated": True,
                "help_request_id": help_request.id if help_request else None,
                "confidence": 0.0,
                "source": "error_fallback",
                "session_id": session_id,
                "error": str(e)
            }
    
    async def handle_supervisor_response(
        self, 
        help_request_id: str, 
        supervisor_response: str,
        supervisor_id: str,
        db: Session
    ) -> Dict[str, Any]:
        """
        Handle supervisor response and update knowledge base.
        
        Args:
            help_request_id: ID of the help request
            supervisor_response: Supervisor's answer
            supervisor_id: ID of the supervisor
            db: Database session
            
        Returns:
            Dict with processing results
        """
        try:
            # Get help request
            help_request = db.query(HelpRequest).filter(
                HelpRequest.id == help_request_id
            ).first()
            
            if not help_request:
                return {"success": False, "error": "Help request not found"}
            
            # Update help request
            help_request.status = RequestStatus.RESOLVED
            help_request.supervisor_response = supervisor_response
            help_request.supervisor_id = supervisor_id
            help_request.resolved_at = datetime.utcnow()
            
            # Add to knowledge base
            knowledge_entry = await self.knowledge_service.add_knowledge(
                question=help_request.question,
                answer=supervisor_response,
                source_request_id=help_request_id,
                supervisor_id=supervisor_id,
                db=db
            )
            
            # Notify customer
            await self.notification_service.notify_customer(
                help_request.customer_phone,
                supervisor_response
            )
            
            # Update help request
            help_request.customer_notified = "true"
            db.commit()
            
            return {
                "success": True,
                "knowledge_entry_id": knowledge_entry.id if knowledge_entry else None,
                "customer_notified": True
            }
            
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    def _should_escalate(self, response: str) -> bool:
        """
        Determine if response indicates escalation is needed.
        
        Args:
            response: AI's response
            
        Returns:
            True if escalation is needed
        """
        escalation_indicators = [
            "let me check with my supervisor",
            "i don't know",
            "i'm not sure",
            "i'll need to ask",
            "let me get back to you",
            "i can't help with that"
        ]
        
        response_lower = response.lower()
        return any(indicator in response_lower for indicator in escalation_indicators)
    
    async def _get_or_create_session(
        self, 
        customer_phone: str, 
        db: Session
    ) -> CustomerSession:
        """Get existing active session or create new one."""
        # Look for active session
        session = db.query(CustomerSession).filter(
            CustomerSession.customer_phone == customer_phone,
            CustomerSession.status == "active"
        ).first()
        
        if not session:
            # Create new session
            session = CustomerSession(
                customer_phone=customer_phone,
                status="active"
            )
            db.add(session)
            db.commit()
            db.refresh(session)
        
        return session
    
    async def _create_help_request(
        self,
        customer_phone: str,
        question: str,
        context: str,
        session_id: Optional[str] = None,
        db: Optional[Session] = None
    ) -> Optional[HelpRequest]:
        """Create a new help request."""
        if not db:
            return None
            
        help_request = HelpRequest(
            customer_phone=customer_phone,
            customer_session_id=session_id,
            question=question,
            context=context,
            status=RequestStatus.PENDING,
            timeout_at=datetime.utcnow() + timedelta(minutes=settings.request_timeout_minutes)
        )
        
        db.add(help_request)
        db.commit()
        db.refresh(help_request)
        
        return help_request
    
    async def get_ai_status(self, db: Session) -> Dict[str, Any]:
        """Get current AI status and metrics."""
        try:
            # Get active sessions count
            active_sessions = db.query(CustomerSession).filter(
                CustomerSession.status == "active"
            ).count()
            
            # Get pending help requests
            pending_requests = db.query(HelpRequest).filter(
                HelpRequest.status == RequestStatus.PENDING
            ).count()
            
            # Get recent metrics
            recent_metrics = db.query(AIMetrics).filter(
                AIMetrics.recorded_at >= datetime.utcnow() - timedelta(hours=1)
            ).all()
            
            return {
                "status": "active",
                "active_sessions": active_sessions,
                "pending_requests": pending_requests,
                "recent_metrics": [m.to_dict() for m in recent_metrics],
                "model": self.groq_service.model,
                "business_context_loaded": bool(self.business_context)
            }
            
        except Exception as e:
            return {
                "status": "error",
                "error": str(e)
            }
