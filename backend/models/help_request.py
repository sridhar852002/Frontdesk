"""
Help request model for tracking AI escalations to human supervisors.
"""
from sqlalchemy import Column, Integer, String, Text, DateTime, Enum, ForeignKey
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from backend.models.database import Base
import enum
import uuid


class RequestStatus(str, enum.Enum):
    """Status of a help request."""
    PENDING = "pending"
    RESOLVED = "resolved"
    UNRESOLVED = "unresolved"
    TIMEOUT = "timeout"


class HelpRequest(Base):
    """Model for help requests when AI needs human supervisor assistance."""
    
    __tablename__ = "help_requests"
    
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    customer_phone = Column(String, nullable=False, index=True)
    customer_session_id = Column(String, ForeignKey("customer_sessions.id"), nullable=True)
    
    # Request details
    question = Column(Text, nullable=False)
    context = Column(Text, nullable=True)  # Additional context about the conversation
    ai_confidence = Column(Integer, nullable=True)  # AI's confidence in its inability to answer
    
    # Status and lifecycle
    status = Column(Enum(RequestStatus), default=RequestStatus.PENDING, nullable=False)
    priority = Column(Integer, default=1)  # 1=normal, 2=high, 3=urgent
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    assigned_at = Column(DateTime(timezone=True), nullable=True)
    resolved_at = Column(DateTime(timezone=True), nullable=True)
    timeout_at = Column(DateTime(timezone=True), nullable=True)
    
    # Supervisor response
    supervisor_id = Column(String, nullable=True)  # ID of supervisor who handled it
    supervisor_response = Column(Text, nullable=True)
    response_quality = Column(Integer, nullable=True)  # 1-5 rating
    
    # Follow-up
    customer_notified = Column(String, default="false")  # "true", "false", "failed"
    customer_satisfaction = Column(Integer, nullable=True)  # 1-5 rating
    
    # Relationships
    customer_session = relationship("CustomerSession", back_populates="help_requests")
    
    def __repr__(self):
        return f"<HelpRequest(id={self.id}, status={self.status}, phone={self.customer_phone})>"
    
    def to_dict(self):
        """Convert to dictionary for API responses."""
        return {
            "id": self.id,
            "customer_phone": self.customer_phone,
            "customer_session_id": self.customer_session_id,
            "question": self.question,
            "context": self.context,
            "ai_confidence": self.ai_confidence,
            "status": self.status,
            "priority": self.priority,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "assigned_at": self.assigned_at.isoformat() if self.assigned_at else None,
            "resolved_at": self.resolved_at.isoformat() if self.resolved_at else None,
            "timeout_at": self.timeout_at.isoformat() if self.timeout_at else None,
            "supervisor_id": self.supervisor_id,
            "supervisor_response": self.supervisor_response,
            "response_quality": self.response_quality,
            "customer_notified": self.customer_notified,
            "customer_satisfaction": self.customer_satisfaction
        }
