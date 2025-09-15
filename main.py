import sqlite3
import asyncio
from typing import Literal, Optional, List
from pydantic import BaseModel, Field

from google.adk.agents import LlmAgent, SequentialAgent
from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService
from google.adk.memory import InMemoryMemoryService
from google.genai.types import Content, Part
from google.adk.models.lite_llm import LiteLlm
from google.adk.tools import FunctionTool
from google.adk.tools import load_memory
from dotenv import load_dotenv
from database.manager import Database
from kafkaa.manager import KafkaManager

from agents.base_agent import chat_agent
APP_NAME = "alarm_system"
USER_ID = "user_123"

session_service = InMemorySessionService()
memory_service = InMemoryMemoryService()
runner = Runner(
    agent=chat_agent,
    app_name=APP_NAME,
    session_service=session_service,
    memory_service=memory_service
)

async def run_interactive_session(session_id: str):
    """Run an interactive session where user can input multiple queries"""
    print(f"\n--- Starting interactive session '{session_id}' ---")
    print("Type 'exit' or 'quit' to end the session")
    
    await session_service.create_session(app_name=APP_NAME, user_id=USER_ID, session_id=session_id)

    while True:
        user_input = input("\nYou: ")
        if user_input.lower() in ["exit", "quit"]:
            print("Ending session.")
            break

        await process_user_input(user_input, session_id)

async def process_user_input(user_input: str, session_id: str):
    """Process a single user input"""
    content = Content(parts=[Part(text=user_input)], role="user")
    
    events = runner.run_async(user_id=USER_ID, session_id=session_id, new_message=content)
    
    async for event in events:
        if event.is_final_response() and event.content and event.content.parts:
            response = event.content.parts[0].text
            print(f"Assistant: {response}")
            
            if "SUCCESS:" in response:
                show_latest_alarm()

def show_latest_alarm():
    """Display the latest alarm from database"""
    try:
        db = Database()
        db.show_latest_alarm()
    except sqlite3.Error as e:
        print(f"Database query error: {e}")

async def run_test_queries():
    """Run predefined test queries"""
    test_cases = [
        {
            "query": "Please create an alarm for John for electricity usage. The target is 2500 kWh, and notify by email.",
            "session": "test_valid_complete"
        },
        {
            "query": "I need an alarm for gas usage for Mr. Chen.",
            "session": "test_missing_info"
        },
        {
            "query": "Set a water alarm for osama with a value of 50 and notify by phone.",
            "session": "test_invalid_name"
        },
        {
            "query": "Set an alarm for Alice. The meter value is -100. Notify by email.",
            "session": "test_invalid_value"
        },
        {
            "query": "Hello, how are you today?",
            "session": "test_general_chat"
        }
    ]
    
    for i, test_case in enumerate(test_cases, 1):
        print(f"\n{'='*50}")
        print(f"TEST CASE {i}: {test_case['session']}")
        print(f"Query: {test_case['query']}")
        print(f"{'='*50}")
        
        await session_service.create_session(
            app_name=APP_NAME, 
            user_id=USER_ID, 
            session_id=test_case['session']
        )
        
        await process_user_input(test_case['query'], test_case['session'])

async def main():
    """Main function - choose between interactive mode or test mode"""
    print("Alarm Management System")
    print("1. Interactive mode")
    print("2. Run test cases")
    
    try:
        choice = input("Choose mode (1 or 2): ").strip()
        
        if choice == "1":
            await run_interactive_session("interactive_session")
        else:
            await run_test_queries()
            
    except KeyboardInterrupt:
        print("\nProgram interrupted by user")
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    try:
        asyncio.run(main())
    finally:
        Database().conn.close()
        KafkaManager().close()
        print("Database and Kafka connection closed.")