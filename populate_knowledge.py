#!/usr/bin/env python3
"""
Script to populate the knowledge base with common salon questions and answers.
"""

import asyncio
import sys
import os

# Add the project root to the Python path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from backend.models.database import SessionLocal
from backend.models.knowledge_base import KnowledgeEntry
from backend.services.knowledge_service import KnowledgeService

async def populate_knowledge_base():
    """Populate the knowledge base with common salon questions."""
    
    db = SessionLocal()
    knowledge_service = KnowledgeService()
    
    # Common salon questions and answers
    knowledge_entries = [
        {
            "question_pattern": "what are your hours",
            "answer": "We're open Monday through Friday from 9 AM to 7 PM, Saturday from 9 AM to 5 PM, and Sunday from 10 AM to 4 PM.",
            "category": "hours"
        },
        {
            "question_pattern": "what time do you close",
            "answer": "We close at 7 PM on weekdays, 5 PM on Saturday, and 4 PM on Sunday.",
            "category": "hours"
        },
        {
            "question_pattern": "where are you located",
            "answer": "We're located at 123 Main Street in Downtown. We're easily accessible by car and public transportation.",
            "category": "location"
        },
        {
            "question_pattern": "what is your address",
            "answer": "Our address is 123 Main Street, Downtown.",
            "category": "location"
        },
        {
            "question_pattern": "how much does a haircut cost",
            "answer": "Our haircuts start at $45 for basic cuts and $65 with styling. We also offer package deals for multiple services.",
            "category": "pricing"
        },
        {
            "question_pattern": "what services do you offer",
            "answer": "We offer a full range of salon and spa services including haircuts ($45-65), hair coloring ($80-180), manicures ($35-55), pedicures ($45-65), facials ($80-120), and massages ($100-150).",
            "category": "services"
        },
        {
            "question_pattern": "do you take walk ins",
            "answer": "Yes, we welcome walk-ins for basic services when we have availability. I'd recommend calling ahead to check, especially on weekends.",
            "category": "booking"
        },
        {
            "question_pattern": "how do i book an appointment",
            "answer": "You can book online at www.bellavistasalon.com or call us at (555) 123-4567. We recommend booking in advance for best availability.",
            "category": "booking"
        },
        {
            "question_pattern": "what is your cancellation policy",
            "answer": "We require 24-hour notice to avoid cancellation charges. If you need to reschedule, please call us at least a day in advance.",
            "category": "policies"
        },
        {
            "question_pattern": "do you accept credit cards",
            "answer": "Yes, we accept cash, credit cards, and digital payments.",
            "category": "payment"
        },
        {
            "question_pattern": "hello",
            "answer": "Hello! Welcome to Bella Vista Salon & Spa. How can I help you today? We offer haircuts, coloring, manicures, facials, and massages. Would you like to know about our services or book an appointment?",
            "category": "greeting"
        },
        {
            "question_pattern": "hi",
            "answer": "Hi there! Welcome to Bella Vista Salon & Spa. How can I assist you today? We have a full range of salon and spa services available.",
            "category": "greeting"
        },
        {
            "question_pattern": "good morning",
            "answer": "Good morning! Welcome to Bella Vista Salon & Spa. How can I help you today? We're open and ready to serve you with our full range of salon and spa services.",
            "category": "greeting"
        }
    ]
    
    try:
        print("🔄 Populating knowledge base...")
        
        for entry_data in knowledge_entries:
            # Check if entry already exists
            existing = db.query(KnowledgeEntry).filter(
                KnowledgeEntry.question_pattern == entry_data["question_pattern"]
            ).first()
            
            if not existing:
                knowledge_entry = KnowledgeEntry(
                    question_pattern=entry_data["question_pattern"],
                    answer=entry_data["answer"],
                    category=entry_data["category"],
                    confidence_score=1.0,
                    source_request_id=None,
                    supervisor_id="system",
                    times_used=0,
                    success_rate=1.0,
                    is_active=True,
                    needs_review=False
                )
                
                db.add(knowledge_entry)
                print(f"✅ Added: {entry_data['question_pattern']}")
            else:
                print(f"⏭️  Skipped (exists): {entry_data['question_pattern']}")
        
        db.commit()
        print(f"🎉 Knowledge base populated with {len(knowledge_entries)} entries!")
        
    except Exception as e:
        print(f"❌ Error populating knowledge base: {e}")
        db.rollback()
    finally:
        db.close()

if __name__ == "__main__":
    asyncio.run(populate_knowledge_base())
