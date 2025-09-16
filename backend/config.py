"""
Configuration settings for the Human-in-the-Loop AI Supervisor system.
"""
import os
from typing import Optional
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""
    
    # App Configuration
    app_name: str = "Human-in-the-Loop AI Supervisor"
    debug: bool = True
    port: int = 8000
    secret_key: str = "your-secret-key-change-in-production"
    
    # Database
    database_url: str = "sqlite:///./app.db"
    
    # AI Services
    groq_api_key: str = ""
    groq_model: str = "llama-3.1-70b-versatile"
    
    # LiveKit Configuration
    livekit_api_key: str = ""
    livekit_api_secret: str = ""
    livekit_url: str = ""
    
    # Optional External Services
    twilio_account_sid: Optional[str] = None
    twilio_auth_token: Optional[str] = None
    twilio_phone_number: Optional[str] = None
    
    # Notifications
    slack_bot_token: Optional[str] = None
    discord_webhook_url: Optional[str] = None
    sendgrid_api_key: Optional[str] = None
    sendgrid_from_email: Optional[str] = None
    
    # Redis (optional)
    redis_url: Optional[str] = None
    
    # AI Configuration
    ai_max_tokens: int = 150
    ai_temperature: float = 0.7
    ai_timeout: int = 5
    
    # Request Configuration
    request_timeout_minutes: int = 30
    max_concurrent_calls: int = 10
    
    class Config:
        env_file = ".env"
        case_sensitive = False
        extra = "ignore"


# Global settings instance
settings = Settings()


class GroqConfig:
    """Groq-specific configuration."""
    
    @staticmethod
    def get_model_settings(model: str) -> dict:
        """Get model-specific settings."""
        model_settings = {
            "llama-3.1-70b-versatile": {
                "max_tokens": 200,
                "temperature": 0.7,
                "description": "Best for general conversation"
            },
            "llama-3.1-8b-instant": {
                "max_tokens": 100,
                "temperature": 0.8,
                "description": "Fastest, good for simple responses"
            },
            "mixtral-8x7b-32768": {
                "max_tokens": 150,
                "temperature": 0.6,
                "description": "Good balance of speed and quality"
            },
            "gemma-7b-it": {
                "max_tokens": 120,
                "temperature": 0.7,
                "description": "Lightweight, fast responses"
            }
        }
        return model_settings.get(model, model_settings["llama-3.1-70b-versatile"])


class SalonConfig:
    """Salon business information for AI prompts."""
    
    BUSINESS_INFO = """
    You are a helpful AI receptionist for "Bella Vista Salon & Spa", a premium beauty salon.
    
    Business Details:
    - Name: Bella Vista Salon & Spa
    - Address: 123 Main Street, Downtown
    - Phone: (555) 123-4567
    - Hours: Monday-Friday 9AM-7PM, Saturday 9AM-5PM, Sunday 10AM-4PM
    - Website: www.bellavistasalon.com
    
    Services:
    - Haircuts and styling ($45-85)
    - Hair coloring ($80-150)
    - Highlights ($100-180)
    - Manicures ($35-55)
    - Pedicures ($45-65)
    - Facials ($80-120)
    - Massages ($100-150)
    - Waxing ($25-75)
    
    Policies:
    - Appointments required for all services
    - 24-hour cancellation policy
    - Walk-ins welcome for basic services when available
    - Senior discount: 10% off on Tuesdays
    - Student discount: 15% off on Thursdays with valid ID
    
    Common Questions:
    - "Do you have availability today?" - Check our online booking or call us
    - "What are your prices?" - Prices vary by service, I can provide specific pricing
    - "Do you take walk-ins?" - Yes, for basic services when we have availability
    - "What's your cancellation policy?" - 24-hour notice required to avoid charges
    
    If you don't know something specific, politely say: "Let me check with my supervisor and get back to you."
    """
