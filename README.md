# Chat AI Project

An intelligent AI-powered billing assistant with real-time chat capabilities. This project consists of three microservices working together to provide conversational AI for billing queries and payments.

[![GitHub Repository](https://img.shields.io/badge/GitHub-DuruGncy%2FAI--Agent-blue?logo=github)](https://github.com/DuruGncy/AI-Agent)

## Overview

This system enables users to interact with an AI agent through a modern chat interface to:
- 📊 Query billing information and detailed statements
- 💳 Make bill payments
- 🤖 Get intelligent responses powered by LangGraph ReAct agent
- 📝 View responses with rich Markdown formatting (tables, bold text, etc.)
- 🔐 Secure authentication with JWT tokens

## System Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                  React Frontend (:5173)                         │
│  ┌───────────────────────────────────────────────────────────┐ │
│  │ • Socket.IO Client                                        │ │
│  │ • React Markdown with GFM                                 │ │
│  │ • JWT Authentication                                      │ │
│  │ • Real-time Chat UI                                       │ │
│  └───────────────────────────────────────────────────────────┘ │
└────────────────────────────┬────────────────────────────────────┘
                             │ Socket.IO
                             ↓
┌─────────────────────────────────────────────────────────────────┐
│                  NestJS API Gateway (:3001)                     │
│  ┌───────────────────────────────────────────────────────────┐ │
│  │ • Socket.IO Server (/ws/agent namespace)                  │ │
│  │ • WebSocket Client Pool                                   │ │
│  │ • Bidirectional Message Proxy                             │ │
│  │ • Connection Lifecycle Management                         │ │
│  └───────────────────────────────────────────────────────────┘ │
└────────────────────────────┬────────────────────────────────────┘
                             │ Native WebSocket
                             ↓
┌─────────────────────────────────────────────────────────────────┐
│                FastAPI Agent Service (:8000)                    │
│  ┌───────────────────────────────────────────────────────────┐ │
│  │ • LangGraph ReAct Agent                                   │ │
│  │ • Ollama LLM (llama3.1:8b)                                │ │
│  │ • Conversation History (per session)                      │ │
│  │ • Billing Tools:                                          │ │
│  │   - query_bill                                            │ │
│  │   - query_bill_detailed                                   │ │
│  │   - pay_bill                                              │ │
│  └───────────────────────────────────────────────────────────┘ │
└────────────────────────────┬────────────────────────────────────┘
                             │ HTTP REST API
                             ↓
┌─────────────────────────────────────────────────────────────────┐
│            External Billing API (Render.com)                    │
│              mobile-billing-gateway-2kqo                        │
└─────────────────────────────────────────────────────────────────┘
```

## Technology Stack

### Frontend
- **React 19.2.0** - UI framework
- **TypeScript 5.9.3** - Type safety
- **Vite 7.2.4** - Build tool & dev server
- **Socket.IO Client 4.8.1** - Real-time communication
- **React Markdown** - Markdown rendering with GFM tables

### API Gateway
- **NestJS 10+** - Node.js framework
- **Socket.IO Server** - WebSocket server
- **Native WebSocket Client** - Backend connection

### Agent Service
- **FastAPI 0.115.6** - Python web framework
- **LangGraph** - Agent orchestration
- **LangChain** - LLM integration
- **Ollama** - Local LLM runtime (llama3.1:8b)
- **Python 3.12+** - Runtime

## Prerequisites

Before running this project, ensure you have:

- **Node.js 18+** (for frontend and gateway)
- **Python 3.12+** (for agent service)
- **Ollama** installed with `llama3.1:8b` model
- **Git** for version control

## Quick Start

### 1. Start Ollama

```powershell
# Pull the model (first time only)
ollama pull llama3.1:8b

# Verify Ollama is running
ollama list
```

### 2. Start FastAPI Agent Service

```powershell
cd "chat-ai-project\FastAPI-agent-service"

# Create virtual environment (first time only)
python -m venv venv

# Activate virtual environment
.\venv\Scripts\Activate.ps1

# Install dependencies
pip install -r requirements.txt

# Start the service
uvicorn main:app --host 0.0.0.0 --port 8000
```

Service runs at: `http://localhost:8000`

### 3. Start API Gateway

```powershell
cd "chat-ai-project\api-gateway"

# Install dependencies (first time only)
npm install

# Start the gateway
npm run start:dev
```

Gateway runs at: `http://localhost:3001`

### 4. Start Frontend

```powershell
cd "chat-ai-project\ai-agent-chat-frontend"

# Install dependencies (first time only)
npm install

# Start development server
npm run dev
```

Frontend runs at: `http://localhost:5173`

## Usage

1. **Open Browser**: Navigate to `http://localhost:5173`
2. **Login**: Use valid credentials from the billing API
3. **Start Chatting**: Ask questions like:
   - "What is my bill for January?"
   - "Show me detailed bill for subscriber 12345"
   - "Pay my bill for February"

## Project Structure

```
chat-ai-project/
├── README.md                          # This file
│
├── ai-agent-chat-frontend/            # React frontend
│   ├── src/
│   │   ├── App.tsx                    # Main component
│   │   ├── App.css                    # Styles
│   │   └── main.tsx                   # Entry point
│   ├── package.json
│   ├── vite.config.ts
│   └── README.md                      # Frontend docs
│
├── api-gateway/                       # NestJS gateway
│   ├── src/
│   │   ├── agent.gateway.ts           # WebSocket gateway
│   │   └── main.ts                    # Entry point
│   ├── services/
│   │   └── llm.service.js             # (Legacy, may be unused)
│   ├── package.json
│   └── README.md                      # Gateway docs
│
└── FastAPI-agent-service/             # Python AI agent
    ├── main.py                        # FastAPI + LangGraph agent
    ├── tools.py                       # Billing tools
    ├── requirements.txt
    └── README.md                      # Agent service docs
```

## Features

### Authentication
- JWT token-based authentication
- Token stored in `localStorage`
- Secure handshake via Socket.IO auth

### Conversation Management
- **Per-session history**: Each WebSocket connection maintains its own message history
- **No persistence**: Messages exist only in memory during the session
- **Date awareness**: Agent knows the current date for context

### AI Agent Capabilities
- **ReAct Pattern**: Reasoning and action loop for intelligent responses
- **Tool Calling**: Structured API calls to billing backend
- **Error Handling**: Graceful degradation on API failures
- **Markdown Output**: Formatted responses with tables and emphasis

### Real-time Communication
- **Persistent Connection**: Socket.IO maintains connection during session
- **Bidirectional**: User messages and agent responses flow seamlessly
- **Connection Recovery**: Auto-reconnect on network issues

## Configuration

### Environment Variables

#### Frontend (Optional)
Create `.env` files for different environments:

```env
# .env.development
VITE_GATEWAY_URL=http://localhost:3001/ws/agent
VITE_AUTH_API=https://mobile-billing-gateway-2kqo.onrender.com/api/v1/auth/login
```

#### Gateway
No environment variables required for basic setup.

#### Agent Service
Configure in `main.py`:
- `OLLAMA_BASE_URL` (default: `http://localhost:11434`)
- `MODEL_NAME` (default: `llama3.1:8b`)
- `TEMPERATURE` (default: `0.1`)
- `BILLING_API_BASE` (default: `https://mobile-billing-gateway-2kqo.onrender.com`)

## API Documentation

### Frontend → Gateway

**Socket.IO Namespace**: `/ws/agent`

**Events**:
- `user_message` (emit): Send user text to agent
- `agent_response` (on): Receive AI response
- `agent_connected` (on): Backend connection established
- `error` (on): Error occurred

### Gateway → Agent Service

**WebSocket Endpoint**: `ws://localhost:8000/ws/agent`

**Authentication**: First message must be:
```json
{
  "type": "auth",
  "token": "Bearer <JWT>",
  "threadId": "<uuid>"
}
```

**Message Format**:
```json
{
  "type": "user_message",
  "text": "What is my bill?"
}
```

### Agent Service → Billing API

**Base URL**: `https://mobile-billing-gateway-2kqo.onrender.com`

**Endpoints**:
- `GET /api/v1/bills/summary?subscriberNo={}&month={}` - Bill summary
- `GET /api/v1/bills/detailed?subscriberNo={}&month={}&page={}&pageSize={}` - Detailed bill
- `POST /api/v1/bills/pay?subscriberNo={}&month={}&amount={}` - Pay bill

## Security Considerations

⚠️ **Current State**: Development/Demo

**Implemented**:
- ✅ JWT authentication
- ✅ Bearer token transmission
- ✅ Socket.IO handshake auth

**Missing (for Production)**:
- ❌ Token refresh mechanism
- ❌ Rate limiting
- ❌ Input sanitization
- ❌ HTTPS enforcement
- ❌ CORS configuration
- ❌ Session timeout handling

### Production Recommendations

1. **Use HTTPS** for all services
2. **Enable CORS** with strict origin policies
3. **Add Rate Limiting** on gateway and agent service
4. **Implement Token Refresh** logic
5. **Add Input Validation** on all layers
6. **Use Secrets Manager** for API keys and tokens
7. **Add Monitoring** with tools like Sentry or DataDog
8. **Implement Logging** with structured logs

## Troubleshooting

### Common Issues

#### "Cannot connect to Ollama"
**Solution**: 
```powershell
# Check if Ollama is running
ollama list

# Start Ollama service if not running
ollama serve
```

#### "WebSocket connection failed"
**Checklist**:
1. ✅ FastAPI service running on port 8000
2. ✅ Gateway running on port 3001
3. ✅ No firewall blocking WebSocket connections
4. ✅ Check browser console for errors

#### "Login failed"
**Solutions**:
- Verify billing API is accessible
- Check username/password are correct
- Inspect network tab for 401/403 responses

#### "Agent not responding"
**Debug Steps**:
1. Check FastAPI logs for errors
2. Verify Ollama model is loaded: `ollama list`
3. Test billing API endpoints directly with curl
4. Check gateway logs for WebSocket errors

### Port Conflicts

If ports are already in use:

**Frontend** (change in `vite.config.ts`):
```typescript
server: { port: 3000 }
```

**Gateway** (change in `main.ts`):
```typescript
app.listen(3002);
```

**Agent Service** (change startup command):
```powershell
uvicorn main:app --port 8001
```

## Development

### Running in Development Mode

All services support hot-reload:

```powershell
# Frontend (HMR enabled)
npm run dev

# Gateway (NestJS watch mode)
npm run start:dev

# Agent Service (auto-reload)
uvicorn main:app --reload
```

### Code Formatting

**Frontend & Gateway**:
```powershell
npm run lint
npm run lint -- --fix
```

**Agent Service**:
```powershell
# Install formatter
pip install black

# Format code
black .
```

### Testing

Currently no automated tests. To add:

**Frontend**:
```powershell
npm install --save-dev @testing-library/react vitest
```

**Agent Service**:
```powershell
pip install pytest pytest-asyncio
```

## Deployment

### Frontend
Build and deploy as static site:
```powershell
npm run build
# Deploy dist/ folder to Vercel, Netlify, etc.
```

### Gateway (NestJS)
```powershell
npm run build
npm run start:prod
# Deploy to Heroku, Railway, AWS, etc.
```

### Agent Service (FastAPI)
```powershell
# Using Docker
docker build -t agent-service .
docker run -p 8000:8000 agent-service

# Or deploy to cloud with uvicorn
uvicorn main:app --host 0.0.0.0 --port $PORT
```

### Docker Compose (Future)

Consider creating `docker-compose.yml` for easy deployment:

```yaml
version: '3.8'
services:
  frontend:
    build: ./ai-agent-chat-frontend
    ports: ["5173:5173"]
  
  gateway:
    build: ./api-gateway
    ports: ["3001:3001"]
  
  agent:
    build: ./FastAPI-agent-service
    ports: ["8000:8000"]
    environment:
      - OLLAMA_BASE_URL=http://host.docker.internal:11434
```

## Performance

### Expected Latencies
- **Frontend → Gateway**: 10-50ms
- **Gateway → Agent**: 20-100ms
- **Agent Processing**: 500-2000ms (depends on LLM)
- **Total Response Time**: 1-3 seconds

### Optimization Tips
1. **Use GPU** for Ollama (5-10x faster inference)
2. **Reduce temperature** for faster, more deterministic responses
3. **Implement caching** for repeated queries
4. **Add message queuing** for high-concurrency scenarios

## Monitoring

Consider adding:
- **Health checks** on all services (`/health` endpoints)
- **Prometheus metrics** for performance tracking
- **Structured logging** with correlation IDs
- **Error tracking** with Sentry

## Contributing

This is a private project. For team members:

1. Create feature branch: `git checkout -b feature/my-feature`
2. Make changes and test locally
3. Commit with descriptive messages
4. Push and create pull request

## Known Limitations

- ⚠️ No multi-user support (single session per frontend instance)
- ⚠️ No conversation persistence (messages lost on refresh)
- ⚠️ No file upload support
- ⚠️ English-only interface
- ⚠️ Requires local Ollama instance
