"""
Customer session model for tracking customer interactions.
"""
from sqlalchemy import Column, Integer, String, Text, DateTime, Boolean, ForeignKey
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from backend.models.database import Base
import uuid


class CustomerSession(Base):
    """Model for tracking customer call sessions."""
    
    __tablename__ = "customer_sessions"
    
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    customer_phone = Column(String, nullable=False, index=True)
    
    # Session details
    session_type = Column(String, default="call")  # "call", "chat", "escalation"
    status = Column(String, default="active")  # "active", "completed", "escalated", "timeout"
    
    # Timestamps
    started_at = Column(DateTime(timezone=True), server_default=func.now())
    ended_at = Column(DateTime(timezone=True), nullable=True)
    last_activity = Column(DateTime(timezone=True), server_default=func.now())
    
    # Session data
    conversation_history = Column(Text, nullable=True)  # JSON string of conversation
    ai_responses_count = Column(Integer, default=0)
    escalations_count = Column(Integer, default=0)
    
    # Customer info
    customer_name = Column(String, nullable=True)
    customer_preferences = Column(Text, nullable=True)  # JSON string of preferences
    
    # Satisfaction
    customer_satisfaction = Column(Integer, nullable=True)  # 1-5 rating
    feedback = Column(Text, nullable=True)
    
    # Relationships
    help_requests = relationship("HelpRequest", back_populates="customer_session")
    
    def __repr__(self):
        return f"<CustomerSession(id={self.id}, phone={self.customer_phone}, status={self.status})>"
    
    def to_dict(self):
        """Convert to dictionary for API responses."""
        return {
            "id": self.id,
            "customer_phone": self.customer_phone,
            "session_type": self.session_type,
            "status": self.status,
            "started_at": self.started_at.isoformat() if self.started_at else None,
            "ended_at": self.ended_at.isoformat() if self.ended_at else None,
            "last_activity": self.last_activity.isoformat() if self.last_activity else None,
            "conversation_history": self.conversation_history,
            "ai_responses_count": self.ai_responses_count,
            "escalations_count": self.escalations_count,
            "customer_name": self.customer_name,
            "customer_preferences": self.customer_preferences,
            "customer_satisfaction": self.customer_satisfaction,
            "feedback": self.feedback
        }
