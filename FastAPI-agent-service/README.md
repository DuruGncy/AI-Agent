# FastAPI Agent Service

A LangGraph-powered ReAct agent service that provides billing query and payment capabilities through a WebSocket API.

## Overview

This service acts as an AI agent backend that:
- Connects to a local Ollama LLM instance
- Provides billing tools (query bills, pay bills)
- Maintains conversation history per WebSocket connection
- Integrates with an external billing API

## Architecture

```
┌─────────────────────────────────────────┐
│  FastAPI WebSocket Server (:8000)      │
├─────────────────────────────────────────┤
│  LangGraph ReAct Agent                  │
│  ├─ Ollama LLM (llama3.1:8b)           │
│  └─ Tools:                              │
│     ├─ query_bill                       │
│     ├─ query_bill_detailed              │
│     └─ pay_bill                         │
└─────────────────────────────────────────┘
         │
         ↓
┌─────────────────────────────────────────┐
│  External Billing API                   │
│  (mobile-billing-gateway-2kqo)          │
└─────────────────────────────────────────┘
```

## Prerequisites

- **Python 3.9+**
- **Ollama** running locally on port 11434
  - Model: `llama3.1:8b` (or modify in `main.py`)
- Access to the external billing API

## Installation

1. Navigate to the service directory:
   ```powershell
   cd "chat-ai-project\FastAPI-agent-service"
   ```

2. Install dependencies:
   ```powershell
   pip install fastapi uvicorn langchain-ollama langgraph websockets
   ```

3. Ensure Ollama is running:
   ```powershell
   ollama serve
   ```

4. Pull the required model (if not already available):
   ```powershell
   ollama pull llama3.1:8b
   ```

## Running the Service

### Development Mode (with auto-reload)

```powershell
python main.py
```

The service will start on `http://localhost:8000` with hot-reload enabled.

### Production Mode

```powershell
uvicorn main:app --host 0.0.0.0 --port 8000
```

## WebSocket API

### Connection

Connect to: `ws://localhost:8000/ws/agent`

### Message Protocol

All messages are JSON-formatted strings.

#### Authentication Message

Send immediately after connection:

```json
{
  "type": "auth",
  "token": "Bearer <your-jwt-token>",
  "thread_id": "optional-thread-id"
}
```

Response: `"auth_ok"`

#### User Message

```json
{
  "type": "user_message",
  "text": "What is my bill for subscriber 4 in August 2025?"
}
```

Response: Plain text response from the agent (supports Markdown)

## Available Tools

### 1. `query_bill`

Query bill summary for a subscriber.

**Parameters:**
- `subscriberNo` (string): Subscriber number (e.g., "4")
- `month` (string): Billing month in YYYY-MM format (e.g., "2025-08")

**Returns:** JSON string with bill summary including total amount due

### 2. `query_bill_detailed`

Query detailed bill breakdown with itemized charges.

**Parameters:**
- `subscriberNo` (string): Subscriber number
- `month` (string): Billing month in YYYY-MM format
- `page` (int, optional): Page number for pagination (default: 1)
- `pageSize` (int, optional): Page size for pagination (default: 10)

**Returns:** JSON string with detailed bill breakdown

### 3. `pay_bill`

Pay a bill for a subscriber.

**Parameters:**
- `subscriberNo` (string): Subscriber number
- `month` (string): Billing month in YYYY-MM format
- `amount` (float): Payment amount

**Returns:** JSON string with payment confirmation

## Agent Behavior

The agent is configured as a **ReAct (Reasoning and Acting)** agent:

1. **Receives user query** with full conversation history
2. **Reasons** about what information is needed
3. **Acts** by calling appropriate tools
4. **Observes** tool responses
5. **Responds** with a natural language answer

### Key Features

- **Conversation Memory**: Each WebSocket connection maintains its own chat history
- **Date Awareness**: Agent knows today's date (injected on connection)
- **Tool-First Approach**: Agent always uses tools for data retrieval, never makes up information
- **Retry Logic**: Built-in retry with exponential backoff for LLM calls

## Configuration

### Changing the LLM Model

Edit `main.py`:

```python
llm = ChatOllama(
    model="llama3.1:8b",  # Change this
    base_url="http://localhost:11434",
    temperature=0.1,
)
```

### Adjusting Temperature

Lower temperature (0.0-0.3) = more deterministic responses
Higher temperature (0.7-1.0) = more creative/varied responses

```python
temperature=0.1,  # Modify this value
```

### Adding New Tools

1. Define the tool in `tools.py` using the `@tool` decorator
2. Import and add it to the `tools` list in `main.py`:

```python
from tools import query_bill, query_bill_detailed, pay_bill, your_new_tool

tools = [query_bill, query_bill_detailed, pay_bill, your_new_tool]
```

## Project Structure

```
FastAPI-agent-service/
├── main.py              # Main FastAPI application and WebSocket handler
├── tools.py             # Tool definitions for billing operations
├── README.md            # This file
└── checkpoints.sqlite   # (Generated) Conversation checkpoints (if using persistence)
```

## Debugging

### Enable Debug Logging

The service includes debug print statements. To see them:

```powershell
python main.py
```

Debug output includes:
- Message types received
- Tool calls made by the agent
- LLM response metadata
- Authentication status

### Common Issues

**Issue**: Agent returns `[Agent error] No response from agent`
- **Solution**: Check that Ollama is running and the model is pulled

**Issue**: Tool errors with HTTP 401
- **Solution**: Ensure valid authentication token is sent via the `auth` message

**Issue**: Connection refused to port 8000
- **Solution**: Verify FastAPI service is running: `python main.py`

## Integration

This service is designed to work with:
- **API Gateway**: NestJS WebSocket gateway on port 3001
- **Frontend**: React application with Socket.IO client

See the main project README for full stack integration details.

## Security Considerations

⚠️ **For Development Only**

- Currently accepts connections from any origin
- Authentication tokens are passed but not validated by this service
- No rate limiting implemented
- WebSocket connections are not encrypted (use WSS in production)

## Environment Variables

Currently, configuration is hardcoded. For production, consider:

```python
import os

LLM_MODEL = os.getenv("LLM_MODEL", "llama3.1:8b")
OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
PORT = int(os.getenv("PORT", "8000"))
```

## Performance

- **Cold Start**: First request may take 2-5 seconds (model loading)
- **Warm Requests**: ~1-3 seconds per agent turn
- **Concurrent Connections**: Each WebSocket maintains separate state
- **Memory**: ~2GB for base model, increases with conversation length

## License

Private project - not licensed for public use.

