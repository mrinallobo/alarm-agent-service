#!/usr/bin/env python3

"""
FastAPI REST API for the Alarm Management System
Provides HTTP endpoints to interact with the alarm system
"""

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import Optional, Dict, Any
import asyncio
import uvicorn
from contextlib import asynccontextmanager

from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService
from google.adk.memory import InMemoryMemoryService
from google.genai.types import Content, Part

from agents.base_agent import chat_agent
from database.manager import Database
from kafkaa.manager import KafkaManager

# API Models
class ChatRequest(BaseModel):
    message: str
    session_id: str
    user_id: str

class ChatResponse(BaseModel):
    response: str
    session_id: str
    user_id: str

class SessionRequest(BaseModel):
    session_id: str
    user_id: str

class SessionResponse(BaseModel):
    message: str
    session_id: str
    user_id: str

# Global variables - Initialize services the same way as main.py
APP_NAME = "alarm_system"
session_service = InMemorySessionService()
memory_service = InMemoryMemoryService()
runner = Runner(
    agent=chat_agent,
    app_name=APP_NAME,
    session_service=session_service,
    memory_service=memory_service
)

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Manage application lifecycle"""
    # Startup - Services already initialized like main.py
    print("Alarm Management API started successfully!")
    print("Memory and session services initialized (same as main.py)")
    
    yield
    
    # Shutdown
    try:
        if hasattr(Database(), 'conn'):
            Database().conn.close()
        KafkaManager().close()
        print("Database and Kafka connections closed.")
    except Exception as e:
        print(f"Error during shutdown: {e}")

# Create FastAPI app
app = FastAPI(
    title="Alarm Management System API",
    description="REST API for managing alarms with conversational AI interface",
    version="1.0.0",
    lifespan=lifespan
)

@app.get("/")
async def root():
    """Health check endpoint"""
    return {
        "message": "Alarm Management System API is running!",
        "version": "1.0.0",
        "endpoints": {
            "create_session": "POST /session/create",
            "chat": "POST /chat",
            "health": "GET /health"
        }
    }

@app.get("/health")
async def health_check():
    """Detailed health check"""
    try:
        # Test database connection
        db = Database()
        db.cursor.execute("SELECT COUNT(*) FROM alarms")
        alarm_count = db.cursor.fetchone()[0]
        
        # Check if services are properly initialized
        services_status = {
            "session_service": "active" if session_service else "inactive",
            "memory_service": "active" if memory_service else "inactive", 
            "runner": "active" if runner else "inactive"
        }
        
        # Additional service details
        if session_service:
            services_status["session_service_type"] = type(session_service).__name__
        if memory_service:
            services_status["memory_service_type"] = type(memory_service).__name__
        if runner:
            services_status["runner_agent"] = runner.agent.name if hasattr(runner.agent, 'name') else "unknown"
        
        return {
            "status": "healthy",
            "database": "connected",
            "total_alarms": alarm_count,
            "services": services_status,
            "app_name": APP_NAME
        }
    except Exception as e:
        print(f"Health check error: {e}")
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"Health check failed: {str(e)}")

@app.post("/session/create", response_model=SessionResponse)
async def create_session(request: SessionRequest):
    """Create a new chat session - same as main.py pattern"""
    try:
        # Create session exactly like main.py does
        await session_service.create_session(
            app_name=APP_NAME,
            user_id=request.user_id,
            session_id=request.session_id
        )
        print(f"Session created: {request.session_id} for user: {request.user_id}")
        
        return SessionResponse(
            message=f"Session '{request.session_id}' created successfully for user '{request.user_id}'",
            session_id=request.session_id,
            user_id=request.user_id
        )
    except Exception as e:
        # If session already exists, that's okay
        print(f"Session handling: {str(e)}")
        return SessionResponse(
            message=f"Session '{request.session_id}' ready for user '{request.user_id}'",
            session_id=request.session_id,
            user_id=request.user_id
        )

@app.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):
    """Send a message to the alarm system and get a response"""
    try:
        # Session handling like main.py - only create if it doesn't exist
        print(f"� Processing message: '{request.message}' for session: {request.session_id}")
        
        # Process the message using the exact same method as main.py
        content = Content(parts=[Part(text=request.message)], role="user")
        
        events = runner.run_async(
            user_id=request.user_id,
            session_id=request.session_id,
            new_message=content
        )
        
        # Collect responses exactly like main.py does
        response_text = ""
        async for event in events:
            if event.is_final_response() and event.content and event.content.parts:
                response_text = event.content.parts[0].text
                print(f"Got response: {response_text[:100]}...")
                # Don't break - continue to get the final coordinator response
        
        if not response_text:
            response_text = "I apologize, but I couldn't process your request properly. Please try again."
            print("No response received from agents")
        else:
            print(f"Final response ready: {len(response_text)} characters")
        
        return ChatResponse(
            response=response_text,
            session_id=request.session_id,
            user_id=request.user_id
        )
        
    except Exception as e:
        print(f"Chat processing error: {str(e)}")
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"Chat processing failed: {str(e)}")

@app.get("/alarms")
async def get_all_alarms():
    """Get all alarms from the database"""
    try:
        db = Database()
        db.cursor.execute("SELECT id, name, meter_target, meter_value, alarm_type FROM alarms")
        results = db.cursor.fetchall()
        
        alarms = []
        for row in results:
            alarms.append({
                "id": row[0],
                "name": row[1],
                "meter_target": row[2],
                "meter_value": row[3],
                "alarm_type": row[4]
            })
        
        return {
            "total_count": len(alarms),
            "alarms": alarms
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to fetch alarms: {str(e)}")

@app.delete("/alarms")
async def delete_all_alarms():
    """Delete all alarms (for testing purposes)"""
    try:
        db = Database()
        db.cursor.execute("DELETE FROM alarms")
        db.conn.commit()
        deleted_count = db.cursor.rowcount
        
        return {
            "message": f"Successfully deleted {deleted_count} alarms",
            "deleted_count": deleted_count
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to delete alarms: {str(e)}")

# Development server
if __name__ == "__main__":
    print("Starting Alarm Management API server...")
    print("API Documentation will be available at: http://localhost:8000/docs")
    print("Interactive API explorer at: http://localhost:8000/redoc")
    
    uvicorn.run(
        "api:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )
