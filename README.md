# Alarm Agent Service

An intelligent alarm management system built with Google ADK (Agent Development Kit) that provides conversational interfaces for creating, managing, and monitoring alarms.

## Features

- **Conversational Alarm Management**: Create, delete, and fetch alarms using natural language
- **Multiple Interfaces**: 
  - Interactive CLI for direct user interaction
  - REST API for integration with other services
- **Intelligent Agent Pipeline**: Multi-agent system with specialized roles
- **Memory Management**: Persistent conversation memory across sessions
- **Database Integration**: SQLite database for alarm storage
- **Kafka Integration**: Message streaming capabilities
- **Validation**: Built-in validation for alarm parameters

### Agent Structure
- **CoordinatorAgent**: Main orchestrator that routes requests to specialized agents
- **CreateAlarm Pipeline**: Handles alarm creation with reader and validator agents
- **DeleteAlarm Pipeline**: Manages alarm deletion with confirmation
- **FetchAlarms Pipeline**: Retrieves and formats alarm data
- **GeneralAgent**: Handles general queries and conversations

## Installation

1. **Clone the repository**
   ```bash
   git clone https://github.com/mrinallobo/alarm-agent-service.git
   cd alarm-agent-service
   ```

2. **Create virtual environment**
   ```bash
   python -m venv .venv
   .venv\Scripts\activate  # Windows
   # or
   source .venv/bin/activate  # Linux/Mac
   ```

3. **Install dependencies**
   ```bash
   pip install -r reqirements.txt
   ```

4. **Environment Setup**
   Setup a Kafka Server and Create a `.env` file in the root directory with your configuration:
   
   ```env
   # Add your environment variables here
   # GEMINI_API_KEY= 
   # DATABASE_URL=sqlite:///alarms.db
   # KAFKA_BOOTSTRAP_SERVERS=localhost:9092
   ```

## Usage

### Interactive CLI Mode

Run the main application for an interactive conversation with the alarm agent:

```bash
python main.py
```

### REST API Mode

Start the FastAPI server:

```bash
python api.py
```

The API will be available at `http://localhost:8000`

#### API Endpoints

- **POST /chat**: Send a message to the alarm agent
  ```json
  {
    "message": "Create an alarm for Mr John for Electricity when electricity reaches 200 watt and notify me via Phone",
    "session_id": "session_123",
    "user_id": "user_456"
  }
  ```

- **GET /health**: Health check endpoint

- **GET /docs**: Interactive API documentation (Swagger UI)

### Example Conversations

**Creating an Alarm:**
```
You: Create an alarm for Mr John doe when water reaches more than 200 liters and notify via email
Agent: Created an alarm for Mr John.
You: Delete all my Alarms.
Agent: Im sorry deleting all alarms is not possible please provide a parameter to filter by.
You: Delete all alarms for electricity and when it exceeds 200watt.
Agent: I have found 1 alarm with that Entry. Are you sure you wanna delete it.
You: Yes I do.
Agent: Deleted Alarm ID 98.
You: Thank you.
```

