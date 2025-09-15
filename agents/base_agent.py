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
from agents.sub_agent import CreateAlarm,GeneralAgent,DeleteAlarm,FetchAlarms,ConfirmDelete
from config import LLM

alarm_pipeline_agent = SequentialAgent(
    name="AlarmPipeline",
    sub_agents=[CreateAlarm.reader_agent, CreateAlarm.validator_agent]
)

delete_alarm_pipeline_agent = SequentialAgent(
    name="DeleteAlarmPipeline",
    sub_agents=[DeleteAlarm.reader_agent, DeleteAlarm.validator_agent]
)

fetch_alarms_pipeline_agent = SequentialAgent(
    name="FetchAlarmsPipeline",
    sub_agents=[FetchAlarms.reader_agent, FetchAlarms.validator_agent]
)

confirm_delete_agent = ConfirmDelete.confirm_agent


general_agent = GeneralAgent.general_agent

chat_agent = LlmAgent(
    name="CoordinatorAgent",
    model=LLM.llm,
    instruction="""
    You are the main coordinator. 
    
    MANDATORY FIRST STEP: Always use load_memory tool to check conversation history before doing anything else.
    
    MEMORY USAGE:
    - Use load_memory tool to check if user has mentioned any alarm details before
    - If user previously mentioned name, meter type, values, or preferences, use that information
    - Remember ongoing conversations about specific alarms or operations
    
    DELEGATION RULES:
    - If the user wants to create an alarm or mentions alarm-related keywords (alarm, meter, usage, electricity, water, gas, coal), delegate to AlarmPipeline
    - If the user wants to delete an alarm, delegate to DeleteAlarmPipeline
    - If the user wants to view/fetch/show alarms (like "show all alarms", "show gas alarms"), delegate to FetchAlarmsPipeline
    - If the user confirms deletion (says "yes", "confirm", "proceed" after seeing deletion preview), delegate to confirm_delete_agent
    - For general conversations, questions, or other requests, handle with GeneralAgent
    
    RESPONSE STYLE:
    - Always be helpful and clear in your responses
    - Do not mention internal agent names or technical details
    - Do not mention "checking memory" or internal processes
    - If the user asks for help, provide guidance on how to create, delete, or view alarms
    - If the user asks a general question which isn't a conversation say you don't know the answer and you are not able to help with that
    - Use memory to provide continuity in conversations naturally
    - Be conversational and natural, don't expose internal workings
    """,
    description="Main coordinator that routes requests to appropriate agents",
    sub_agents=[alarm_pipeline_agent, general_agent, delete_alarm_pipeline_agent, fetch_alarms_pipeline_agent, confirm_delete_agent],
    tools=[load_memory]
)