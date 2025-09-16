"""
Knowledge service for managing AI knowledge base and learning.
"""
import re
from typing import Optional, Dict, Any, List
from sqlalchemy.orm import Session
from sqlalchemy import and_, or_
from backend.models import KnowledgeEntry
from backend.services.groq_service import GroqService


class KnowledgeService:
    """Service for managing knowledge base and learning."""
    
    def __init__(self):
        """Initialize knowledge service."""
        self.groq_service = GroqService()
    
    async def find_answer(self, question: str, db: Session) -> Dict[str, Any]:
        """
        Find answer in knowledge base for a given question.
        
        Args:
            question: Customer's question
            db: Database session
            
        Returns:
            Dict with answer info or not found
        """
        try:
            # Get all active knowledge entries
            knowledge_entries = db.query(KnowledgeEntry).filter(
                KnowledgeEntry.is_active == True
            ).all()
            
            best_match = None
            best_score = 0.0
            
            for entry in knowledge_entries:
                score = self._calculate_similarity(question, entry.question_pattern)
                # Threshold for matching - learned entries can have lower threshold
                threshold = 0.3 if entry.source_request_id else 0.4  # Learned entries can have lower threshold
                if score > best_score and score > threshold:
                    best_match = entry
                    best_score = score
            
            if best_match:
                return {
                    "found": True,
                    "answer": best_match.answer,
                    "confidence": best_score * best_match.confidence_score,
                    "entry_id": best_match.id,
                    "category": best_match.category,
                    "times_used": best_match.times_used
                }
            else:
                return {
                    "found": False,
                    "answer": None,
                    "confidence": 0.0,
                    "entry_id": None
                }
                
        except Exception as e:
            return {
                "found": False,
                "answer": None,
                "confidence": 0.0,
                "entry_id": None,
                "error": str(e)
            }
    
    async def add_knowledge(
        self,
        question: str,
        answer: str,
        source_request_id: Optional[str] = None,
        supervisor_id: Optional[str] = None,
        db: Optional[Session] = None
    ) -> Optional[KnowledgeEntry]:
        """
        Add new knowledge to the knowledge base.
        
        Args:
            question: Original question
            answer: Supervisor's answer
            source_request_id: ID of help request that created this
            supervisor_id: ID of supervisor who provided answer
            db: Database session
            
        Returns:
            Created knowledge entry or None
        """
        if not db:
            return None
            
        try:
            # Extract question pattern using Groq
            question_pattern = await self.groq_service.extract_question_pattern(question)
            
            # Determine category
            category = self._categorize_question(question)
            
            # Check if similar knowledge already exists (exact match only)
            existing = db.query(KnowledgeEntry).filter(
                and_(
                    KnowledgeEntry.question_pattern == question_pattern,
                    KnowledgeEntry.is_active == True
                )
            ).first()
            
            if existing:
                # Update existing entry
                existing.answer = answer
                existing.confidence_score = min(1.0, existing.confidence_score + 0.1)
                existing.needs_review = False
                db.commit()
                return existing
            else:
                # Create new entry
                knowledge_entry = KnowledgeEntry(
                    question_pattern=question_pattern,
                    answer=answer,
                    category=category,
                    source_request_id=source_request_id,
                    supervisor_id=supervisor_id,
                    confidence_score=1.0
                )
                
                db.add(knowledge_entry)
                db.commit()
                db.refresh(knowledge_entry)
                
                return knowledge_entry
                
        except Exception as e:
            print(f"Error adding knowledge: {e}")
            return None
    
    async def increment_usage(
        self, 
        entry_id: str, 
        success: bool, 
        db: Session
    ) -> bool:
        """
        Increment usage counter for a knowledge entry.
        
        Args:
            entry_id: ID of knowledge entry
            success: Whether the usage was successful
            db: Database session
            
        Returns:
            True if successful
        """
        try:
            entry = db.query(KnowledgeEntry).filter(
                KnowledgeEntry.id == entry_id
            ).first()
            
            if entry:
                entry.increment_usage(success)
                db.commit()
                return True
            return False
            
        except Exception as e:
            print(f"Error incrementing usage: {e}")
            return False
    
    def _calculate_similarity(self, question1: str, question2: str) -> float:
        """
        Calculate similarity between two questions.
        
        Args:
            question1: First question
            question2: Second question
            
        Returns:
            Similarity score between 0.0 and 1.0
        """
        # Normalize questions
        q1 = question1.lower().strip()
        q2 = question2.lower().strip()
        
        # Exact match
        if q1 == q2:
            return 1.0
        
        # Check if one contains the other (but be more strict for learned entries)
        if q1 in q2 or q2 in q1:
            # If it's a very short match, be more conservative
            if len(q1) < 10 or len(q2) < 10:
                return 0.6
            return 0.8
        
        # Word-based similarity
        words1 = set(re.findall(r'\b\w+\b', q1))
        words2 = set(re.findall(r'\b\w+\b', q2))
        
        if not words1 or not words2:
            return 0.0
        
        intersection = words1.intersection(words2)
        union = words1.union(words2)
        
        jaccard_similarity = len(intersection) / len(union) if union else 0.0
        
        # Boost score if key words match (like "services", "available", etc.)
        key_words = {'services', 'service', 'available', 'have', 'offer', 'provide'}
        key_intersection = intersection.intersection(key_words)
        if key_intersection:
            jaccard_similarity += 0.2  # Boost for key word matches
        
        return min(jaccard_similarity, 1.0)  # Cap at 1.0
    
    def _categorize_question(self, question: str) -> str:
        """
        Categorize a question based on its content.
        
        Args:
            question: The question to categorize
            
        Returns:
            Category string
        """
        question_lower = question.lower()
        
        # Pricing questions
        if any(word in question_lower for word in ["price", "cost", "how much", "fee", "charge"]):
            return "pricing"
        
        # Hours questions
        if any(word in question_lower for word in ["hour", "open", "close", "time", "when"]):
            return "hours"
        
        # Services questions
        if any(word in question_lower for word in ["service", "haircut", "color", "massage", "facial"]):
            return "services"
        
        # Availability questions
        if any(word in question_lower for word in ["available", "appointment", "book", "schedule"]):
            return "availability"
        
        # Location questions
        if any(word in question_lower for word in ["where", "address", "location", "directions"]):
            return "location"
        
        # Policy questions
        if any(word in question_lower for word in ["cancel", "policy", "refund", "reschedule"]):
            return "policies"
        
        return "general"
    
    async def get_knowledge_stats(self, db: Session) -> Dict[str, Any]:
        """
        Get knowledge base statistics.
        
        Args:
            db: Database session
            
        Returns:
            Dict with knowledge base stats
        """
        try:
            total_entries = db.query(KnowledgeEntry).count()
            active_entries = db.query(KnowledgeEntry).filter(
                KnowledgeEntry.is_active == True
            ).count()
            
            # Category breakdown
            categories = db.query(KnowledgeEntry.category).filter(
                KnowledgeEntry.is_active == True
            ).all()
            
            category_counts = {}
            for cat in categories:
                category = cat[0] or "general"
                category_counts[category] = category_counts.get(category, 0) + 1
            
            # Most used knowledge
            most_used = db.query(KnowledgeEntry).filter(
                KnowledgeEntry.is_active == True
            ).order_by(KnowledgeEntry.times_used.desc()).limit(5).all()
            
            return {
                "total_entries": total_entries,
                "active_entries": active_entries,
                "category_breakdown": category_counts,
                "most_used": [entry.to_dict() for entry in most_used]
            }
            
        except Exception as e:
            return {
                "error": str(e)
            }
