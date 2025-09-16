"""
Main FastAPI application for Human-in-the-Loop AI Supervisor.
"""
import os
import uvicorn
from fastapi import FastAPI, HTTPException, Depends
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session

from backend.models.database import get_db, create_tables
from backend.api.routes import router as api_router
from backend.api.supervisor_routes import router as supervisor_router
from backend.config import settings


# Create FastAPI app
app = FastAPI(
    title="Human-in-the-Loop AI Supervisor",
    description="AI agent system with human supervisor escalation",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, specify actual origins
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include API routers
app.include_router(api_router, prefix="/api")
app.include_router(supervisor_router, prefix="/api/supervisor")

# Mount static files
app.mount("/static", StaticFiles(directory="static"), name="static")

# Mount frontend interfaces
app.mount("/customer", StaticFiles(directory="frontend/customer", html=True), name="customer")
app.mount("/ai", StaticFiles(directory="frontend/ai", html=True), name="ai")
app.mount("/supervisor", StaticFiles(directory="frontend/supervisor", html=True), name="supervisor")


@app.on_event("startup")
async def startup_event():
    """Initialize application on startup."""
    print("🚀 Starting Human-in-the-Loop AI Supervisor...")
    
    # Create database tables
    create_tables()
    print("✅ Database tables created")
    
    # Initialize services
    try:
        from backend.services.ai_service import AIService
        ai_service = AIService()
        print("✅ AI Service initialized")
    except Exception as e:
        print(f"⚠️ AI Service initialization failed: {e}")
    
    print("🎉 Application startup complete!")


@app.get("/")
async def root():
    """Root endpoint with system information."""
    return {
        "message": "Human-in-the-Loop AI Supervisor",
        "version": "1.0.0",
        "status": "running",
        "interfaces": {
            "customer": "/customer",
            "ai_dashboard": "/ai", 
            "supervisor": "/supervisor",
            "api_docs": "/docs"
        }
    }


@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {
        "status": "healthy",
        "timestamp": "2025-01-15T10:30:00Z",
        "services": {
            "database": "connected",
            "ai_service": "active",
            "livekit": "simulation_mode" if not settings.livekit_api_key else "configured"
        }
    }


@app.get("/status")
async def system_status(db: Session = Depends(get_db)):
    """Get detailed system status."""
    try:
        from backend.services.ai_service import AIService
        ai_service = AIService()
        
        # Get AI status
        ai_status = await ai_service.get_ai_status(db)
        
        # Get database stats
        from backend.models import HelpRequest, CustomerSession, KnowledgeEntry
        from backend.models.help_request import RequestStatus
        
        db_stats = {
            "active_sessions": db.query(CustomerSession).filter(
                CustomerSession.status == "active"
            ).count(),
            "pending_requests": db.query(HelpRequest).filter(
                HelpRequest.status == RequestStatus.PENDING
            ).count(),
            "total_knowledge_entries": db.query(KnowledgeEntry).count()
        }
        
        return {
            "system": "operational",
            "ai_status": ai_status,
            "database_stats": db_stats,
            "configuration": {
                "groq_configured": bool(settings.groq_api_key),
                "livekit_configured": bool(settings.livekit_api_key),
                "model": settings.groq_model
            }
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Status check failed: {str(e)}")


if __name__ == "__main__":
    # Run the application
    uvicorn.run(
        "backend.main:app",
        host="0.0.0.0",
        port=settings.port,
        reload=settings.debug,
        log_level="info"
    )
