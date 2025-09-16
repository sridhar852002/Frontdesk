"""
Groq AI service for fast, high-quality AI responses.
"""
import os
import asyncio
from typing import Optional, Dict, Any
from groq import Groq
from backend.config import settings, GroqConfig


class GroqService:
    """Service for interacting with Groq AI API."""
    
    def __init__(self):
        """Initialize Groq client."""
        if not settings.groq_api_key:
            raise ValueError("GROQ_API_KEY is required")
        
        self.client = Groq(api_key=settings.groq_api_key)
        self.model = settings.groq_model
        self.model_settings = GroqConfig.get_model_settings(self.model)
        
    async def generate_response(
        self, 
        message: str, 
        context: str = "",
        conversation_history: Optional[list] = None
    ) -> Dict[str, Any]:
        """
        Generate AI response using Groq.
        
        Args:
            message: User's message
            context: Additional context (e.g., business info)
            conversation_history: Previous conversation messages
            
        Returns:
            Dict with response, confidence, and metadata
        """
        try:
            # Build conversation messages
            messages = [
                {
                    "role": "system", 
                    "content": f"{context}\n\nYou are a helpful salon receptionist for Bella Vista Salon & Spa. Be friendly, professional, and helpful. You can ONLY answer very basic, straightforward questions about:\n- Hours (Mon-Fri 9AM-7PM, Sat 9AM-5PM, Sun 10AM-4PM)\n- Location (123 Main Street, Downtown)\n- Basic services (haircuts, coloring, manicures, facials, massages)\n- Basic pricing ranges\n- Booking phone number (555-123-4567)\n- Basic policies (24hr cancellation notice)\n\nIMPORTANT: Be conservative and helpful. For ANY question that requires personal judgment, recommendations, advice, or human expertise, politely say 'Let me check with my supervisor and get back to you.' This includes:\n- Hair styling recommendations\n- Color consultations or advice\n- Personal recommendations\n- Complex booking requests\n- Product recommendations\n- Treatment advice\n- Any question asking 'what do you think' or 'what would you recommend'\n- Questions about what would look good on someone\n- Wedding or special event styling\n- Hair care advice\n- Any subjective or personal questions\n\nOnly provide basic factual information. For everything else, escalate to supervisor."
                }
            ]
            
            # Add conversation history if provided
            if conversation_history:
                messages.extend(conversation_history[-6:])  # Last 6 messages for context
            
            # Add current message
            messages.append({"role": "user", "content": message})
            
            # Generate response
            response = await asyncio.to_thread(
                self.client.chat.completions.create,
                model=self.model,
                messages=messages,
                max_tokens=self.model_settings["max_tokens"],
                temperature=self.model_settings["temperature"],
                timeout=settings.ai_timeout
            )
            
            ai_response = response.choices[0].message.content
            confidence = self._calculate_confidence(ai_response, message)
            
            return {
                "response": ai_response,
                "confidence": confidence,
                "model": self.model,
                "tokens_used": response.usage.total_tokens if response.usage else 0,
                "success": True
            }
            
        except Exception as e:
            return {
                "response": "I'm sorry, I'm having trouble processing that right now. Let me check with my supervisor and get back to you.",
                "confidence": 0.0,
                "model": self.model,
                "tokens_used": 0,
                "success": False,
                "error": str(e)
            }
    
    async def classify_question(self, question: str) -> Dict[str, Any]:
        """
        Classify the type of question to determine if AI can handle it.
        
        Args:
            question: The customer's question
            
        Returns:
            Dict with classification results
        """
        try:
            classification_prompt = f"""
            Classify this customer question into one of these categories:
            - "known": AI can answer confidently
            - "unknown": AI needs human supervisor help
            - "escalation": Complex issue requiring human intervention
            
            Question: "{question}"
            
            Respond with just the category name.
            """
            
            response = await asyncio.to_thread(
                self.client.chat.completions.create,
                model=self.model,
                messages=[{"role": "user", "content": classification_prompt}],
                max_tokens=10,
                temperature=0.1
            )
            
            classification = response.choices[0].message.content.strip().lower()
            
            # Map to confidence score
            confidence_map = {
                "known": 0.9,
                "unknown": 0.3,
                "escalation": 0.1
            }
            
            return {
                "category": classification,
                "confidence": confidence_map.get(classification, 0.5),
                "success": True
            }
            
        except Exception as e:
            return {
                "category": "unknown",
                "confidence": 0.0,
                "success": False,
                "error": str(e)
            }
    
    def _calculate_confidence(self, response: str, original_question: str) -> float:
        """
        Calculate confidence score for AI response.
        
        Args:
            response: AI's response
            original_question: Original customer question
            
        Returns:
            Confidence score between 0.0 and 1.0
        """
        confidence = 0.8  # High base confidence for salon questions
        
        # Increase confidence for salon-specific information
        salon_keywords = ['$', 'price', 'cost', 'hour', 'time', 'location', 'address', 'appointment', 'booking', 'service', 'haircut', 'manicure', 'facial', 'massage', 'salon', 'spa']
        response_lower = response.lower()
        question_lower = original_question.lower()
        
        if any(keyword in response_lower for keyword in salon_keywords):
            confidence += 0.1
        
        # Increase confidence for common salon questions and greetings
        common_questions = ['what', 'how much', 'when', 'where', 'hours', 'services', 'pricing', 'location', 'book', 'appointment', 'available']
        greetings = ['hi', 'hello', 'hey', 'good morning', 'good afternoon', 'good evening']
        
        if any(q in question_lower for q in common_questions):
            confidence += 0.1
        
        if any(g in question_lower for g in greetings):
            confidence += 0.2  # High confidence for greetings
        
        # Lower confidence for escalation phrases
        escalation_phrases = [
            "let me check with my supervisor",
            "i don't know",
            "i'm not sure",
            "i'll need to ask",
            "let me get back to you"
        ]
        
        for phrase in escalation_phrases:
            if phrase in response_lower:
                confidence -= 0.4
                break
        
        # Lower confidence for very short responses
        if len(response.split()) < 5:
            confidence -= 0.2
        
        # Lower confidence for questions in response
        if "?" in response:
            confidence -= 0.1
        
        return max(0.0, min(1.0, confidence))
    
    async def extract_question_pattern(self, question: str) -> str:
        """
        Extract a pattern from a question for knowledge base storage.
        
        Args:
            question: The original question
            
        Returns:
            Simplified pattern for matching similar questions
        """
        try:
            # Simple keyword extraction as fallback
            words = question.lower().split()
            keywords = [w for w in words if len(w) > 3 and w not in ["what", "how", "when", "where", "why", "does", "have", "are", "is", "can", "will", "you", "your", "for", "my", "the", "and", "or", "but"]]
            
            if keywords:
                return " ".join(keywords[:3])
            else:
                # If no keywords, use the original question (cleaned)
                return question.lower().strip()
            
        except Exception as e:
            # Ultimate fallback
            return question.lower().strip()
