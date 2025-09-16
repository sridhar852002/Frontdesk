"""
LiveKit service for real-time audio/video communication.
"""
import asyncio
import jwt
import time
from typing import Optional, Dict, Any
from backend.config import settings


class LiveKitService:
    """Service for managing LiveKit real-time communication."""
    
    def __init__(self):
        """Initialize LiveKit service."""
        self.api_key = settings.livekit_api_key
        self.api_secret = settings.livekit_api_secret
        self.url = settings.livekit_url
        
        if not all([self.api_key, self.api_secret, self.url]):
            print("⚠️ LiveKit credentials not configured. Using simulation mode.")
            self.simulation_mode = True
        else:
            self.simulation_mode = False
            print("✅ LiveKit credentials configured. Using real LiveKit Cloud service.")
    
    async def create_room(self, room_name: str) -> Dict[str, Any]:
        """
        Create a new LiveKit room for a call session.
        
        Args:
            room_name: Name for the room
            
        Returns:
            Dict with room creation results
        """
        if self.simulation_mode:
            return await self._simulate_room_creation(room_name)
        
        try:
            # Generate access token for the room
            token = self._generate_access_token(room_name, "ai_agent")
            
            room_info = {
                "room_name": room_name,
                "room_url": self.url,
                "token": token,
                "status": "created"
            }
            
            print(f"🏠 Created LiveKit room: {room_name}")
            print(f"🔗 Room URL: {self.url}")
            print(f"🎫 Token generated for ai_agent")
            
            return {
                "success": True,
                "room": room_info
            }
            
        except Exception as e:
            print(f"❌ Error creating LiveKit room: {e}")
            return {
                "success": False,
                "error": str(e)
            }
    
    async def join_room(
        self, 
        room_name: str, 
        participant_name: str,
        participant_type: str = "customer"
    ) -> Dict[str, Any]:
        """
        Join a LiveKit room as a participant.
        
        Args:
            room_name: Name of the room to join
            participant_name: Name of the participant
            participant_type: Type of participant (customer, ai, supervisor)
            
        Returns:
            Dict with join results
        """
        if self.simulation_mode:
            return await self._simulate_join_room(room_name, participant_name, participant_type)
        
        try:
            # Generate access token for the participant
            token = self._generate_access_token(room_name, participant_name)
            
            join_info = {
                "room_name": room_name,
                "participant_name": participant_name,
                "participant_type": participant_type,
                "token": token,
                "status": "joined"
            }
            
            print(f"👤 {participant_name} joined room {room_name} as {participant_type}")
            print(f"🎫 Token generated for {participant_name}")
            
            return {
                "success": True,
                "join_info": join_info
            }
            
        except Exception as e:
            print(f"❌ Error joining LiveKit room: {e}")
            return {
                "success": False,
                "error": str(e)
            }
    
    async def leave_room(
        self, 
        room_name: str, 
        participant_name: str
    ) -> Dict[str, Any]:
        """
        Leave a LiveKit room.
        
        Args:
            room_name: Name of the room to leave
            participant_name: Name of the participant leaving
            
        Returns:
            Dict with leave results
        """
        if self.simulation_mode:
            return await self._simulate_leave_room(room_name, participant_name)
        
        try:
            print(f"👋 {participant_name} left room {room_name}")
            
            return {
                "success": True,
                "room_name": room_name,
                "participant_name": participant_name
            }
            
        except Exception as e:
            return {
                "success": False,
                "error": str(e)
            }
    
    async def get_room_status(self, room_name: str) -> Dict[str, Any]:
        """
        Get status of a LiveKit room.
        
        Args:
            room_name: Name of the room
            
        Returns:
            Dict with room status
        """
        if self.simulation_mode:
            return await self._simulate_room_status(room_name)
        
        try:
            # In a real implementation, you would query LiveKit API
            status = {
                "room_name": room_name,
                "participants": 2,  # Simulated
                "status": "active",
                "created_at": "2025-01-15T10:30:00Z"
            }
            
            return {
                "success": True,
                "status": status
            }
            
        except Exception as e:
            return {
                "success": False,
                "error": str(e)
            }
    
    async def _simulate_room_creation(self, room_name: str) -> Dict[str, Any]:
        """Simulate room creation for development."""
        print(f"🏠 [SIMULATION] Created room: {room_name}")
        
        return {
            "success": True,
            "room": {
                "room_name": room_name,
                "room_url": f"simulated://room/{room_name}",
                "token": f"sim_token_{room_name}",
                "status": "created"
            },
            "simulation": True
        }
    
    async def _simulate_join_room(
        self, 
        room_name: str, 
        participant_name: str,
        participant_type: str
    ) -> Dict[str, Any]:
        """Simulate joining a room for development."""
        print(f"👤 [SIMULATION] {participant_name} joined {room_name} as {participant_type}")
        
        return {
            "success": True,
            "join_info": {
                "room_name": room_name,
                "participant_name": participant_name,
                "participant_type": participant_type,
                "token": f"sim_token_{participant_name}",
                "status": "joined"
            },
            "simulation": True
        }
    
    async def _simulate_leave_room(
        self, 
        room_name: str, 
        participant_name: str
    ) -> Dict[str, Any]:
        """Simulate leaving a room for development."""
        print(f"👋 [SIMULATION] {participant_name} left {room_name}")
        
        return {
            "success": True,
            "room_name": room_name,
            "participant_name": participant_name,
            "simulation": True
        }
    
    def _generate_access_token(self, room_name: str, participant_name: str) -> str:
        """
        Generate LiveKit access token for a participant.
        
        Args:
            room_name: Name of the room
            participant_name: Name of the participant
            
        Returns:
            JWT access token
        """
        # Token payload according to LiveKit documentation
        payload = {
            "iss": self.api_key,
            "sub": participant_name,
            "iat": int(time.time()),
            "exp": int(time.time()) + 3600,  # 1 hour expiration
            "room": room_name,
            "video": {
                "room": room_name,
                "roomJoin": True,
                "roomCreate": True,
                "roomList": True,
                "roomRecord": True,
                "roomAdmin": True,
                "canPublish": True,
                "canSubscribe": True,
                "canPublishData": True,
                "canUpdateOwnMetadata": True,
                "canUpdateMetadata": True
            }
        }
        
        # Generate JWT token
        token = jwt.encode(payload, self.api_secret, algorithm="HS256")
        return token
    
    async def _simulate_room_status(self, room_name: str) -> Dict[str, Any]:
        """Simulate room status for development."""
        return {
            "success": True,
            "status": {
                "room_name": room_name,
                "participants": 1,
                "status": "active",
                "created_at": "2025-01-15T10:30:00Z"
            },
            "simulation": True
        }
