"""
AI metrics model for tracking AI performance and learning progress.
"""
from sqlalchemy import Column, Integer, String, DateTime, Float, Boolean
from sqlalchemy.sql import func
from backend.models.database import Base
import uuid


class AIMetrics(Base):
    """Model for tracking AI performance metrics."""
    
    __tablename__ = "ai_metrics"
    
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    
    # Metric details
    metric_name = Column(String, nullable=False)  # e.g., "response_time", "escalation_rate"
    metric_value = Column(Float, nullable=False)
    metric_unit = Column(String, nullable=True)  # e.g., "seconds", "percentage"
    
    # Context
    session_id = Column(String, nullable=True)  # Associated session
    request_id = Column(String, nullable=True)  # Associated help request
    customer_phone = Column(String, nullable=True)  # Associated customer
    
    # Time period
    period_start = Column(DateTime(timezone=True), nullable=True)
    period_end = Column(DateTime(timezone=True), nullable=True)
    
    # Metadata
    tags = Column(String, nullable=True)  # JSON string of additional tags
    is_aggregated = Column(Boolean, default=False)  # Whether this is a calculated metric
    
    # Timestamps
    recorded_at = Column(DateTime(timezone=True), server_default=func.now())
    
    def __repr__(self):
        return f"<AIMetrics(name={self.metric_name}, value={self.metric_value})>"
    
    def to_dict(self):
        """Convert to dictionary for API responses."""
        return {
            "id": self.id,
            "metric_name": self.metric_name,
            "metric_value": self.metric_value,
            "metric_unit": self.metric_unit,
            "session_id": self.session_id,
            "request_id": self.request_id,
            "customer_phone": self.customer_phone,
            "period_start": self.period_start.isoformat() if self.period_start else None,
            "period_end": self.period_end.isoformat() if self.period_end else None,
            "tags": self.tags,
            "is_aggregated": self.is_aggregated,
            "recorded_at": self.recorded_at.isoformat() if self.recorded_at else None
        }
