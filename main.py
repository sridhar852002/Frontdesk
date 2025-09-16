#!/usr/bin/env python3
"""
Main entry point for the Human-in-the-Loop AI Supervisor system.
"""
import os
import sys
import uvicorn
from pathlib import Path

# Add the backend directory to the Python path
backend_dir = Path(__file__).parent / "backend"
sys.path.insert(0, str(backend_dir))

# Import the FastAPI app
from backend.main import app

if __name__ == "__main__":
    # Get configuration from environment
    host = os.getenv("HOST", "0.0.0.0")
    port = int(os.getenv("PORT", 8000))
    debug = os.getenv("DEBUG", "true").lower() == "true"
    
    print("🚀 Starting Human-in-the-Loop AI Supervisor...")
    print(f"📍 Server will be available at: http://{host}:{port}")
    print(f"🔧 Debug mode: {debug}")
    print("\n📱 Interfaces:")
    print(f"   • Customer Interface: http://{host}:{port}/customer")
    print(f"   • AI Dashboard: http://{host}:{port}/ai")
    print(f"   • Supervisor Dashboard: http://{host}:{port}/supervisor")
    print(f"   • API Documentation: http://{host}:{port}/docs")
    print("\n⚡ Starting server...")
    
    # Run the application
    uvicorn.run(
        "backend.main:app",
        host=host,
        port=port,
        reload=debug,
        log_level="info" if not debug else "debug"
    )
