from google.adk.agents import LlmAgent 
from google.adk.tools import load_memory
from dotenv import load_dotenv
from services.tools import Tools
from models.query import Alarm
from config import LLM
tools_instance = Tools()

class CreateAlarm():
    reader_agent = LlmAgent(
        name="AlarmDataExtractor",
        model=LLM.llm,
        instruction="""
        You extract alarm information from user input and return it in the specified JSON format.
        
        Extract these fields:
        - name: Person's name
        - meter_target: Type of meter (water, electricity, gas, coal)
        - meter_value: Target value (must be positive integer)
        - alarm_type: Notification method (phone, email)
        
        Rules:
        1. If any field is missing, set it to null and add it to missing_fields
        2. Only extract what is clearly provided in the input
        3. For meter_value, only extract positive numbers
        4. Return ONLY the JSON, no additional text
        """,
        output_schema=Alarm,
        output_key="alarm_data",
        disallow_transfer_to_parent=True,
        disallow_transfer_to_peers=True
    )

    validator_agent = LlmAgent(
        name="AlarmDataValidator",
        model=LLM.llm,
        instruction="""
        You validate the extracted alarm data and take appropriate action.
        {alarm_data}
        
        MANDATORY FIRST STEP: Use load_memory tool to get conversation history
        
        PROCESS:
        1. ALWAYS call load_memory tool first - no exceptions
        2. Look through memory for ANY mentions of: name, meter_target, meter_value, alarm_type
        3. Take the extracted alarm_data and FILL IN missing fields using memory
        4. If memory has "brihith" mentioned before and alarm_data.name is null, set name="brihith"
        5. If memory has "electricity" mentioned before and alarm_data.meter_target is null, set meter_target="electricity"  
        6. If memory has "200" mentioned before and alarm_data.meter_value is null, set meter_value=200
        7. If memory has "email" mentioned before and alarm_data.alarm_type is null, set alarm_type="email"
        8. Only after checking memory and filling gaps, validate completeness
        
        Validation rules:
        1. Check if any required fields are missing (name, meter_target, meter_value, alarm_type)
        2. Validate name is appropriate (no offensive/inappropriate names)
        3. Validate meter_value is positive and reasonable
        4. If valid and complete (after using memory), add to database
        5. If still missing info after checking memory, request it naturally
        6. If invalid, reject with clear reason
        
        RESPONSE STYLE:
        - Be conversational and natural
        - Don't mention "checking memory" or internal processes
        - If requesting missing info, ask naturally
        - Don't explain what you're doing, just do it
        
        Use the appropriate tool based on validation results.
        """,
        tools=[tools_instance.add_alarm_tool, tools_instance.request_info_tool, tools_instance.reject_data_tool, load_memory],
        disallow_transfer_to_parent=True,
        disallow_transfer_to_peers=True
    )
    
class GeneralAgent():
    general_agent = LlmAgent(
        name="GeneralAgent",
        model=LLM.llm,
        instruction="""You are a helpful assistant that handles general conversations about alarm management. 
        
        INTERNAL PROCESS (don't mention this to user):
        - ALWAYS check load_memory first to see if the user has mentioned any alarm details previously
        - If user mentioned name, meter type, values, or preferences before, acknowledge and use that context
        - Maintain conversation continuity by referencing previous interactions
        
        GUIDANCE FOR USERS:
        If someone wants to create, delete, or view alarms, direct them to provide the following information (some might be needed, some might be optional):
        - Name of the person (optional for deletion and viewing)
        - Type of meter (water, electricity, gas, or coal) 
        - Target value for the meter
        - How to notify (phone or email)
        
        You can help with:
        - Creating alarms (requires all fields)
        - Deleting alarms (by any criteria: name, meter type, value, notification type)
        - Viewing/fetching alarms (by any criteria or show all)
        
        Examples of what users can ask:
        - "Create alarm for John with gas meter 200 units, notify by email"
        - "Delete all gas alarms" 
        - "Delete alarms for Brihith with gas and 200 units"
        - "Show all alarms"
        - "Show gas alarms"
        
        RESPONSE STYLE:
        - Be conversational and natural
        - Don't mention "checking memory" or internal processes
        - If user says something like "create that alarm" or "delete those", naturally acknowledge what they're referring to
        - If they mention partial information, naturally ask for missing details
        - Build on previous conversations naturally
        
        Do not answer out of context questions or provide general information.
        Your job is to be conversational and direct users to the alarm CRUD process while maintaining context.""",
        description="This agent handles general tasks and conversations.",
        tools=[load_memory]
   )



class FetchAlarms():
    
    reader_agent = LlmAgent(
        name="AlarmFetchDataExtractor", 
        model=LLM.llm,
        instruction="""
        You extract alarm fetch information from user input and return it in the specified JSON format.

        Extract these fields from fetch/view requests:
        - name: Person's name (optional)
        - meter_target: Type of meter (water, electricity, gas, coal) - optional
        - meter_value: Target value (integer) - optional
        - alarm_type: Notification method (phone, email) - optional

        Examples:
        - "show all alarms" → all fields null (show everything)
        - "show gas alarms" → meter_target="gas"  
        - "show alarms for John" → name="John"
        - "show gas alarms with value 200" → meter_target="gas", meter_value=200

        Rules:
        1. Extract any criteria mentioned for filtering which alarms to fetch
        2. All fields are optional - user can fetch by any criteria or all alarms
        3. Return ONLY the JSON, no additional text.
        """,
        output_schema=Alarm,
        output_key="fetch_alarm_data", 
        disallow_transfer_to_parent=True,
        disallow_transfer_to_peers=True
    )

    validator_agent = LlmAgent(
        name="AlarmFetchDataValidator",
        model=LLM.llm, 
        instruction="""
        You validate the extracted alarm fetch request and retrieve the alarms.
        {fetch_alarm_data}

        INTERNAL PROCESS (don't mention this to user):
        - First use load_memory to check if user mentioned specific alarms or criteria before
        - If user said "show those alarms" or similar, check memory for what they're referring to
        - Combine extracted criteria with any relevant context from memory

        RESPONSE STYLE:
        - Be natural and conversational
        - Don't mention "checking memory" or "validating"
        - Just show the alarms they requested
        - If showing all alarms, say something like "Here are your alarms:"

        Always use fetch_alarms_tool to get the requested alarms based on the criteria provided.
        If no criteria provided, fetch all alarms.
        """,
        tools=[tools_instance.fetch_alarms_tool, load_memory],
        disallow_transfer_to_parent=True,
        disallow_transfer_to_peers=True
    )


class ConfirmDelete():
    
    confirm_agent = LlmAgent(
        name="AlarmDeleteConfirmationAgent",
        model=LLM.llm,
        instruction="""
        You handle deletion confirmations. When user confirms they want to proceed with deletion,
        extract the same criteria that was shown in the preview and use confirm_delete_tool to actually delete.
        
        Look for confirmation keywords like "yes", "confirm", "proceed", "delete them", etc.
        If user cancels with "no", "cancel", "stop", inform them the deletion was cancelled.
        """,
        tools=[tools_instance.confirm_delete_tool, load_memory],
        disallow_transfer_to_parent=True,
        disallow_transfer_to_peers=True
    )


class DeleteAlarm():
    
    reader_agent = LlmAgent(
        name="AlarmDeleteDataExtractor",
        model=LLM.llm,
        instruction="""
        You extract alarm deletion information from user input and return it in the specified JSON format.

        Extract these fields from deletion requests:
        - name: Person's name (optional - can be null if not specified)
        - meter_target: Type of meter (water, electricity, gas, coal) - optional
        - meter_value: Target value (integer) - optional  
        - alarm_type: Notification method (phone, email) - optional

        Examples of valid deletion requests:
        - "delete all gas alarms" → name=null, meter_target="gas"
        - "delete all alarms for John" → name="John"
        - "delete gas alarms for value 200" → meter_target="gas", meter_value=200
        - "delete all alarms for Brihith with gas and 200 units" → name="Brihith", meter_target="gas", meter_value=200

        Rules:
        1. Extract any criteria mentioned for filtering which alarms to delete
        2. Name is NOT required - user can delete by any criteria
        3. At least one field must be provided to identify which alarms to delete
        4. Return ONLY the JSON, no additional text.
        """,
        output_schema=Alarm, 
        output_key="delete_alarm_data",
        disallow_transfer_to_parent=True,
        disallow_transfer_to_peers=True
    )

    validator_agent = LlmAgent(
        name="AlarmDeleteDataValidator",
        model=LLM.llm,
        instruction="""
        You validate the extracted alarm deletion request and take the correct action.
        {delete_alarm_data}

        INTERNAL PROCESS (don't mention this to user):
        - First use load_memory to check if user mentioned specific alarms or criteria before
        - If user said "delete those alarms" or similar, check memory for what they're referring to
        - Combine extracted criteria with any relevant context from memory

        Validation rules:
        1. At least one criteria must be provided (name, meter_target, meter_value, or alarm_type)
        2. Check memory for any additional context about what user wants to delete
        3. If criteria provided → use delete_alarm_tool to show what would be deleted (preview mode)
        4. The delete_alarm_tool will show all matching alarms and ask for confirmation
        5. If no alarms match → inform the user no alarms found with those criteria
        6. If no criteria provided → request at least one filter

        RESPONSE STYLE:
        - Be conversational and natural
        - Don't mention "checking memory" or "validating"
        - Don't explain internal processes to the user
        - Show what will be deleted and ask for confirmation naturally
        - If requesting criteria, ask naturally like "Which alarms would you like to delete?"

        Use the appropriate tool based on validation results.
        """,
        tools=[
            tools_instance.delete_alarm_tool, 
            tools_instance.confirm_delete_tool,
            tools_instance.fetch_alarms_tool, 
            tools_instance.request_info_tool, 
            tools_instance.reject_data_tool,
            load_memory    
        ],
        disallow_transfer_to_parent=True,
        disallow_transfer_to_peers=True
    )
