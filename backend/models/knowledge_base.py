"""
Knowledge base model for storing AI-learned information.
"""
from sqlalchemy import Column, Integer, String, Text, DateTime, Float, Boolean
from sqlalchemy.sql import func
from backend.models.database import Base
import uuid


class KnowledgeEntry(Base):
    """Model for storing knowledge base entries learned from supervisor responses."""
    
    __tablename__ = "knowledge_entries"
    
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    
    # Knowledge content
    question_pattern = Column(Text, nullable=False)  # Pattern to match similar questions
    answer = Column(Text, nullable=False)  # The learned answer
    category = Column(String, nullable=True)  # e.g., "pricing", "hours", "services"
    
    # Learning metadata
    source_request_id = Column(String, nullable=True)  # ID of help request that created this
    supervisor_id = Column(String, nullable=True)  # Supervisor who provided the answer
    confidence_score = Column(Float, default=1.0)  # Confidence in this knowledge (0.0-1.0)
    
    # Usage tracking
    times_used = Column(Integer, default=0)  # How many times this knowledge was used
    success_rate = Column(Float, default=1.0)  # Success rate when this knowledge was used
    last_used = Column(DateTime(timezone=True), nullable=True)
    
    # Status
    is_active = Column(Boolean, default=True)  # Whether this knowledge is still valid
    needs_review = Column(Boolean, default=False)  # Flag for supervisor review
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    
    def __repr__(self):
        return f"<KnowledgeEntry(id={self.id}, pattern={self.question_pattern[:50]}...)>"
    
    def to_dict(self):
        """Convert to dictionary for API responses."""
        return {
            "id": self.id,
            "question_pattern": self.question_pattern,
            "answer": self.answer,
            "category": self.category,
            "source_request_id": self.source_request_id,
            "supervisor_id": self.supervisor_id,
            "confidence_score": self.confidence_score,
            "times_used": self.times_used,
            "success_rate": self.success_rate,
            "last_used": self.last_used.isoformat() if self.last_used else None,
            "is_active": self.is_active,
            "needs_review": self.needs_review,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None
        }
    
    def increment_usage(self, success: bool = True):
        """Increment usage counter and update success rate."""
        self.times_used += 1
        self.last_used = func.now()
        
        # Update success rate (simple moving average)
        if self.times_used == 1:
            self.success_rate = 1.0 if success else 0.0
        else:
            # Weighted average: 80% old rate, 20% new result
            self.success_rate = (self.success_rate * 0.8) + (1.0 if success else 0.0) * 0.2
