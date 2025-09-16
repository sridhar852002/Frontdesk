"""
Supervisor API routes for handling help requests and escalations.
"""
from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from sqlalchemy.orm import Session
from typing import Optional, List, Dict, Any
from pydantic import BaseModel
from datetime import datetime, timedelta

from backend.models.database import get_db
from backend.models import HelpRequest, CustomerSession, KnowledgeEntry
from backend.models.help_request import RequestStatus
from backend.services.ai_service import AIService
from backend.services.notification_service import NotificationService


router = APIRouter()

# Initialize services
ai_service = AIService()
notification_service = NotificationService()


# Pydantic models
class SupervisorResponse(BaseModel):
    help_request_id: str
    supervisor_response: str
    supervisor_id: str
    response_quality: Optional[int] = None


class HelpRequestResponse(BaseModel):
    id: str
    customer_phone: str
    question: str
    context: Optional[str]
    status: str
    priority: int
    created_at: str
    timeout_at: Optional[str]
    customer_session_id: Optional[str]


class SupervisorStats(BaseModel):
    total_requests: int
    pending_requests: int
    resolved_today: int
    average_response_time: float
    customer_satisfaction: float


# Supervisor Dashboard APIs

@router.get("/requests/pending", response_model=List[HelpRequestResponse])
async def get_pending_requests(
    limit: int = 20,
    priority: Optional[int] = None,
    db: Session = Depends(get_db)
):
    """Get pending help requests for supervisor."""
    try:
        query = db.query(HelpRequest).filter(
            HelpRequest.status == RequestStatus.PENDING
        )
        
        if priority:
            query = query.filter(HelpRequest.priority >= priority)
        
        requests = query.order_by(
            HelpRequest.priority.desc(),
            HelpRequest.created_at.asc()
        ).limit(limit).all()
        
        return [HelpRequestResponse(**request.to_dict()) for request in requests]
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get pending requests: {str(e)}")


@router.get("/requests/{request_id}")
async def get_help_request(request_id: str, db: Session = Depends(get_db)):
    """Get specific help request details."""
    try:
        help_request = db.query(HelpRequest).filter(
            HelpRequest.id == request_id
        ).first()
        
        if not help_request:
            raise HTTPException(status_code=404, detail="Help request not found")
        
        # Get customer session if available
        customer_session = None
        if help_request.customer_session_id:
            customer_session = db.query(CustomerSession).filter(
                CustomerSession.id == help_request.customer_session_id
            ).first()
        
        return {
            "success": True,
            "help_request": help_request.to_dict(),
            "customer_session": customer_session.to_dict() if customer_session else None
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get help request: {str(e)}")


@router.post("/requests/{request_id}/respond")
async def respond_to_request(
    request_id: str,
    response: SupervisorResponse,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db)
):
    """Submit supervisor response to a help request."""
    try:
        help_request = db.query(HelpRequest).filter(
            HelpRequest.id == request_id
        ).first()
        
        if not help_request:
            raise HTTPException(status_code=404, detail="Help request not found")
        
        if help_request.status != RequestStatus.PENDING:
            raise HTTPException(status_code=400, detail="Request is no longer pending")
        
        # Handle supervisor response
        result = await ai_service.handle_supervisor_response(
            help_request_id=request_id,
            supervisor_response=response.supervisor_response,
            supervisor_id=response.supervisor_id,
            db=db
        )
        
        if not result["success"]:
            raise HTTPException(status_code=500, detail=result["error"])
        
        # Update response quality if provided
        if response.response_quality:
            help_request.response_quality = response.response_quality
            db.commit()
        
        return {
            "success": True,
            "message": "Response submitted successfully",
            "knowledge_entry_id": result.get("knowledge_entry_id"),
            "customer_notified": result.get("customer_notified", False)
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to respond to request: {str(e)}")


@router.put("/requests/{request_id}/status")
async def update_request_status(
    request_id: str,
    status: str,
    supervisor_id: str,
    db: Session = Depends(get_db)
):
    """Update help request status."""
    try:
        help_request = db.query(HelpRequest).filter(
            HelpRequest.id == request_id
        ).first()
        
        if not help_request:
            raise HTTPException(status_code=404, detail="Help request not found")
        
        # Validate status
        valid_statuses = [s.value for s in RequestStatus]
        if status not in valid_statuses:
            raise HTTPException(status_code=400, detail=f"Invalid status. Must be one of: {valid_statuses}")
        
        # Update status
        help_request.status = RequestStatus(status)
        help_request.supervisor_id = supervisor_id
        
        if status == RequestStatus.RESOLVED:
            help_request.resolved_at = datetime.utcnow()
        elif status == RequestStatus.UNRESOLVED:
            help_request.resolved_at = datetime.utcnow()
        
        db.commit()
        
        return {
            "success": True,
            "message": f"Request status updated to {status}",
            "request_id": request_id
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to update request status: {str(e)}")


@router.get("/requests/history")
async def get_request_history(
    limit: int = 50,
    status: Optional[str] = None,
    supervisor_id: Optional[str] = None,
    db: Session = Depends(get_db)
):
    """Get help request history."""
    try:
        query = db.query(HelpRequest)
        
        if status:
            query = query.filter(HelpRequest.status == status)
        
        if supervisor_id:
            query = query.filter(HelpRequest.supervisor_id == supervisor_id)
        
        requests = query.order_by(
            HelpRequest.created_at.desc()
        ).limit(limit).all()
        
        return {
            "success": True,
            "requests": [request.to_dict() for request in requests],
            "count": len(requests)
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get request history: {str(e)}")


# Supervisor Analytics APIs

@router.get("/analytics/stats", response_model=SupervisorStats)
async def get_supervisor_stats(
    supervisor_id: Optional[str] = None,
    days: int = 7,
    db: Session = Depends(get_db)
):
    """Get supervisor performance statistics."""
    try:
        # Date range
        start_date = datetime.utcnow() - timedelta(days=days)
        
        # Base query
        query = db.query(HelpRequest)
        if supervisor_id:
            query = query.filter(HelpRequest.supervisor_id == supervisor_id)
        
        # Total requests
        total_requests = query.count()
        
        # Pending requests
        pending_requests = query.filter(
            HelpRequest.status == RequestStatus.PENDING
        ).count()
        
        # Resolved today
        resolved_today = query.filter(
            HelpRequest.status == RequestStatus.RESOLVED,
            HelpRequest.resolved_at >= start_date
        ).count()
        
        # Average response time
        resolved_requests = query.filter(
            HelpRequest.status == RequestStatus.RESOLVED,
            HelpRequest.resolved_at.isnot(None)
        ).all()
        
        if resolved_requests:
            response_times = []
            for req in resolved_requests:
                if req.resolved_at and req.created_at:
                    response_time = (req.resolved_at - req.created_at).total_seconds() / 60  # minutes
                    response_times.append(response_time)
            
            average_response_time = sum(response_times) / len(response_times) if response_times else 0
        else:
            average_response_time = 0
        
        # Customer satisfaction
        satisfied_requests = query.filter(
            HelpRequest.customer_satisfaction.isnot(None),
            HelpRequest.customer_satisfaction >= 4
        ).count()
        
        total_with_satisfaction = query.filter(
            HelpRequest.customer_satisfaction.isnot(None)
        ).count()
        
        customer_satisfaction = (satisfied_requests / total_with_satisfaction * 100) if total_with_satisfaction > 0 else 0
        
        return SupervisorStats(
            total_requests=total_requests,
            pending_requests=pending_requests,
            resolved_today=resolved_today,
            average_response_time=average_response_time,
            customer_satisfaction=customer_satisfaction
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get supervisor stats: {str(e)}")


@router.get("/analytics/performance")
async def get_performance_analytics(
    supervisor_id: Optional[str] = None,
    days: int = 30,
    db: Session = Depends(get_db)
):
    """Get detailed performance analytics."""
    try:
        start_date = datetime.utcnow() - timedelta(days=days)
        
        # Get requests in date range
        query = db.query(HelpRequest).filter(
            HelpRequest.created_at >= start_date
        )
        
        if supervisor_id:
            query = query.filter(HelpRequest.supervisor_id == supervisor_id)
        
        requests = query.all()
        
        # Calculate metrics
        metrics = {
            "total_requests": len(requests),
            "resolved_requests": len([r for r in requests if r.status == RequestStatus.RESOLVED]),
            "unresolved_requests": len([r for r in requests if r.status == RequestStatus.UNRESOLVED]),
            "timeout_requests": len([r for r in requests if r.status == RequestStatus.TIMEOUT]),
            "average_response_time_minutes": 0,
            "customer_satisfaction_avg": 0,
            "requests_by_hour": {},
            "requests_by_category": {}
        }
        
        # Response time analysis
        resolved_with_times = [r for r in requests if r.resolved_at and r.created_at and r.status == RequestStatus.RESOLVED]
        if resolved_with_times:
            response_times = [(r.resolved_at - r.created_at).total_seconds() / 60 for r in resolved_with_times]
            metrics["average_response_time_minutes"] = sum(response_times) / len(response_times)
        
        # Customer satisfaction
        satisfied_requests = [r for r in requests if r.customer_satisfaction is not None]
        if satisfied_requests:
            metrics["customer_satisfaction_avg"] = sum(r.customer_satisfaction for r in satisfied_requests) / len(satisfied_requests)
        
        # Hourly distribution
        for request in requests:
            hour = request.created_at.hour
            metrics["requests_by_hour"][hour] = metrics["requests_by_hour"].get(hour, 0) + 1
        
        return {
            "success": True,
            "analytics": metrics,
            "date_range": {
                "start": start_date.isoformat(),
                "end": datetime.utcnow().isoformat(),
                "days": days
            }
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get performance analytics: {str(e)}")


# Knowledge Base Management APIs

@router.get("/knowledge/entries")
async def get_knowledge_entries(
    category: Optional[str] = None,
    limit: int = 50,
    db: Session = Depends(get_db)
):
    """Get knowledge base entries for supervisor review."""
    try:
        query = db.query(KnowledgeEntry).filter(KnowledgeEntry.is_active == True)
        
        if category:
            query = query.filter(KnowledgeEntry.category == category)
        
        entries = query.order_by(
            KnowledgeEntry.created_at.desc()
        ).limit(limit).all()
        
        return {
            "success": True,
            "entries": [entry.to_dict() for entry in entries],
            "count": len(entries)
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get knowledge entries: {str(e)}")


@router.put("/knowledge/{entry_id}/review")
async def review_knowledge_entry(
    entry_id: str,
    is_approved: bool,
    supervisor_id: str,
    db: Session = Depends(get_db)
):
    """Review and approve/reject knowledge entry."""
    try:
        entry = db.query(KnowledgeEntry).filter(
            KnowledgeEntry.id == entry_id
        ).first()
        
        if not entry:
            raise HTTPException(status_code=404, detail="Knowledge entry not found")
        
        if is_approved:
            entry.needs_review = False
            entry.confidence_score = min(1.0, entry.confidence_score + 0.1)
        else:
            entry.is_active = False
            entry.needs_review = False
        
        db.commit()
        
        return {
            "success": True,
            "message": f"Knowledge entry {'approved' if is_approved else 'rejected'}",
            "entry_id": entry_id
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to review knowledge entry: {str(e)}")


@router.delete("/knowledge/{entry_id}")
async def delete_knowledge_entry(
    entry_id: str,
    db: Session = Depends(get_db)
):
    """Delete a knowledge entry."""
    try:
        entry = db.query(KnowledgeEntry).filter(
            KnowledgeEntry.id == entry_id
        ).first()
        
        if not entry:
            raise HTTPException(status_code=404, detail="Knowledge entry not found")
        
        # Soft delete by setting is_active to False
        entry.is_active = False
        db.commit()
        
        return {
            "success": True,
            "message": "Knowledge entry deleted successfully"
        }
        
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"Failed to delete knowledge entry: {str(e)}")


# System Management APIs

@router.post("/system/alert")
async def send_system_alert(
    alert_type: str,
    message: str,
    severity: str = "info",
    background_tasks: BackgroundTasks = None
):
    """Send system-wide alert."""
    try:
        result = await notification_service.send_system_alert(
            alert_type=alert_type,
            message=message,
            severity=severity
        )
        
        return {
            "success": result["success"],
            "message": "Alert sent successfully" if result["success"] else "Failed to send alert",
            "alert_type": alert_type,
            "severity": severity
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to send system alert: {str(e)}")
