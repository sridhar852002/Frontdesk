"""
Main API routes for customer and AI interactions.
"""
from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from sqlalchemy.orm import Session
from typing import Optional, Dict, Any
from pydantic import BaseModel
from datetime import datetime

from backend.models.database import get_db
from backend.services.ai_service import AIService
from backend.services.livekit_service import LiveKitService
from backend.models import CustomerSession, HelpRequest
from backend.models.help_request import RequestStatus


router = APIRouter()

# Initialize services
ai_service = AIService()
livekit_service = LiveKitService()


# Pydantic models for request/response
class CallRequest(BaseModel):
    customer_phone: str
    customer_name: Optional[str] = None


class MessageRequest(BaseModel):
    message: str
    customer_phone: str
    session_id: Optional[str] = None


class CallResponse(BaseModel):
    success: bool
    session_id: str
    room_info: Optional[Dict[str, Any]] = None
    message: Optional[str] = None


class MessageResponse(BaseModel):
    success: bool
    response: str
    escalated: bool
    help_request_id: Optional[str] = None
    confidence: float
    source: str
    session_id: str


# Customer Interface APIs

@router.post("/calls/initiate", response_model=CallResponse)
async def initiate_call(
    request: CallRequest,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db)
):
    """Initiate a new call session."""
    try:
        # Create customer session
        session = CustomerSession(
            customer_phone=request.customer_phone,
            customer_name=request.customer_name,
            status="active"
        )
        db.add(session)
        db.commit()
        db.refresh(session)
        
        # Create LiveKit room
        room_name = f"call_{session.id}"
        room_result = await livekit_service.create_room(room_name)
        
        # Join room as AI agent
        join_result = await livekit_service.join_room(
            room_name=room_name,
            participant_name="ai_agent",
            participant_type="ai"
        )
        
        # Log call initiation
        print(f"📞 Call initiated: {request.customer_phone} -> Session {session.id}")
        
        return CallResponse(
            success=True,
            session_id=session.id,
            room_info=room_result.get("room"),
            message="Call connected successfully"
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to initiate call: {str(e)}")


@router.post("/calls/{call_id}/message", response_model=MessageResponse)
async def send_message(
    call_id: str,
    request: MessageRequest,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db)
):
    """Send message to AI agent during a call."""
    try:
        # Get or create session
        session = db.query(CustomerSession).filter(
            CustomerSession.id == call_id
        ).first()
        
        if not session:
            raise HTTPException(status_code=404, detail="Call session not found")
        
        # Process message with AI
        ai_response = await ai_service.process_customer_message(
            message=request.message,
            customer_phone=request.customer_phone,
            session_id=call_id,
            db=db
        )
        
        # Update conversation history
        import json
        if session.conversation_history:
            history = json.loads(session.conversation_history)
        else:
            history = []
        
        history.append({
            "timestamp": datetime.utcnow().isoformat(),
            "customer": request.message,
            "ai": ai_response["response"],
            "escalated": ai_response["escalated"]
        })
        
        session.conversation_history = json.dumps(history)
        session.last_activity = datetime.utcnow()
        db.commit()
        
        return MessageResponse(
            success=True,
            response=ai_response["response"],
            escalated=ai_response["escalated"],
            help_request_id=ai_response.get("help_request_id"),
            confidence=ai_response["confidence"],
            source=ai_response["source"],
            session_id=call_id
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to process message: {str(e)}")


@router.get("/calls/{call_id}/status")
async def get_call_status(call_id: str, db: Session = Depends(get_db)):
    """Get status of a call session."""
    try:
        session = db.query(CustomerSession).filter(
            CustomerSession.id == call_id
        ).first()
        
        if not session:
            raise HTTPException(status_code=404, detail="Call session not found")
        
        return {
            "success": True,
            "session": session.to_dict(),
            "status": session.status
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get call status: {str(e)}")


@router.post("/calls/{call_id}/end")
async def end_call(call_id: str, db: Session = Depends(get_db)):
    """End a call session."""
    try:
        session = db.query(CustomerSession).filter(
            CustomerSession.id == call_id
        ).first()
        
        if not session:
            raise HTTPException(status_code=404, detail="Call session not found")
        
        # Update session status
        session.status = "completed"
        session.ended_at = datetime.utcnow()
        db.commit()
        
        # Leave LiveKit room
        room_name = f"call_{call_id}"
        await livekit_service.leave_room(room_name, "ai_agent")
        
        print(f"📞 Call ended: {session.customer_phone} -> Session {call_id}")
        
        return {
            "success": True,
            "message": "Call ended successfully",
            "session_id": call_id
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to end call: {str(e)}")


# AI Agent APIs

@router.get("/ai/status")
async def get_ai_status(db: Session = Depends(get_db)):
    """Get AI agent status and metrics."""
    try:
        status = await ai_service.get_ai_status(db)
        return {
            "success": True,
            "ai_status": status
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get AI status: {str(e)}")


@router.get("/ai/active-calls")
async def get_active_calls(db: Session = Depends(get_db)):
    """Get currently active calls."""
    try:
        active_sessions = db.query(CustomerSession).filter(
            CustomerSession.status == "active"
        ).all()
        
        return {
            "success": True,
            "active_calls": [session.to_dict() for session in active_sessions],
            "count": len(active_sessions)
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get active calls: {str(e)}")


@router.post("/ai/escalate/{call_id}")
async def manual_escalate(call_id: str, db: Session = Depends(get_db)):
    """Manually escalate a call to supervisor."""
    try:
        session = db.query(CustomerSession).filter(
            CustomerSession.id == call_id
        ).first()
        
        if not session:
            raise HTTPException(status_code=404, detail="Call session not found")
        
        # Create help request for manual escalation
        help_request = HelpRequest(
            customer_phone=session.customer_phone,
            customer_session_id=call_id,
            question="Manual escalation requested",
            context="AI agent manually escalated this call",
            status=RequestStatus.PENDING
        )
        
        db.add(help_request)
        db.commit()
        db.refresh(help_request)
        
        # Notify supervisor
        from backend.services.notification_service import NotificationService
        notification_service = NotificationService()
        await notification_service.notify_supervisor(help_request)
        
        return {
            "success": True,
            "message": "Call escalated to supervisor",
            "help_request_id": help_request.id
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to escalate call: {str(e)}")


# Knowledge Base APIs

@router.get("/knowledge/search")
async def search_knowledge(q: str, db: Session = Depends(get_db)):
    """Search knowledge base for answers."""
    try:
        from backend.services.knowledge_service import KnowledgeService
        knowledge_service = KnowledgeService()
        
        result = await knowledge_service.find_answer(q, db)
        
        return {
            "success": True,
            "query": q,
            "result": result
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to search knowledge: {str(e)}")


@router.get("/knowledge/stats")
async def get_knowledge_stats(db: Session = Depends(get_db)):
    """Get knowledge base statistics."""
    try:
        from backend.services.knowledge_service import KnowledgeService
        knowledge_service = KnowledgeService()
        
        stats = await knowledge_service.get_knowledge_stats(db)
        
        return {
            "success": True,
            "stats": stats
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get knowledge stats: {str(e)}")


# Customer History APIs

@router.get("/customer/{phone}/history")
async def get_customer_history(phone: str, db: Session = Depends(get_db)):
    """Get customer's interaction history."""
    try:
        sessions = db.query(CustomerSession).filter(
            CustomerSession.customer_phone == phone
        ).order_by(CustomerSession.started_at.desc()).limit(10).all()
        
        return {
            "success": True,
            "customer_phone": phone,
            "sessions": [session.to_dict() for session in sessions]
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get customer history: {str(e)}")


@router.post("/customer/feedback")
async def submit_feedback(
    session_id: str,
    satisfaction: int,
    feedback: Optional[str] = None,
    db: Session = Depends(get_db)
):
    """Submit customer feedback."""
    try:
        session = db.query(CustomerSession).filter(
            CustomerSession.id == session_id
        ).first()
        
        if not session:
            raise HTTPException(status_code=404, detail="Session not found")
        
        session.customer_satisfaction = satisfaction
        session.feedback = feedback
        db.commit()
        
        return {
            "success": True,
            "message": "Feedback submitted successfully"
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to submit feedback: {str(e)}")
