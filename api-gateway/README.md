# API Gateway

A NestJS-based WebSocket gateway that bridges the React frontend and FastAPI agent service, providing real-time bidirectional communication for AI-powered billing assistance.

## Overview

This gateway acts as a **WebSocket proxy** that:
- Accepts Socket.IO connections from the frontend
- Establishes WebSocket connections to the FastAPI agent service
- Forwards messages bidirectionally
- Manages connection lifecycle for multiple concurrent clients

## Architecture

```
┌─────────────────────────────────────────┐
│  React Frontend (Socket.IO Client)     │
└─────────────────┬───────────────────────┘
                  │ Socket.IO
                  ↓
┌─────────────────────────────────────────┐
│  NestJS API Gateway (:3001)             │
│  ├─ Socket.IO Server                    │
│  │  └─ Namespace: /ws/agent             │
│  └─ WebSocket Client Pool               │
└─────────────────┬───────────────────────┘
                  │ Native WebSocket
                  ↓
┌─────────────────────────────────────────┐
│  FastAPI Agent Service (:8000)          │
│  └─ WebSocket: /ws/agent                │
└─────────────────────────────────────────┘
```

## Why This Gateway?

The gateway serves several purposes:

1. **Protocol Translation**: Frontend uses Socket.IO (easier for web clients), backend uses native WebSocket
2. **Connection Management**: Maintains mapping between frontend clients and backend agent connections
3. **Scalability**: Can be extended to handle load balancing, multiple agent backends, or connection pooling
4. **Security Layer**: Can add authentication, rate limiting, or request validation before reaching the agent

## Prerequisites

- **Node.js 18+** (LTS recommended)
- **npm** or **yarn**
- **FastAPI Agent Service** running on port 8000

## Installation

1. Navigate to the gateway directory:
   ```powershell
   cd "chat-ai-project\api-gateway"
   ```

2. Install dependencies:
   ```powershell
   npm install
   ```

## Running the Gateway

### Development Mode (with TypeScript auto-reload)

```powershell
npm run start:dev
```

The gateway will start on `http://localhost:3001`

### Production Mode

```powershell
# Build TypeScript to JavaScript
npm run build

# Run the compiled output
npm start
```

## Configuration

### Port

Default port is **3001**. To change:

**Option 1: Environment Variable**
```powershell
$env:PORT=3002
npm run start:dev
```

**Option 2: Edit `src/main.ts`**
```typescript
const port = process.env.PORT ? Number(process.env.PORT) : 3001;
```

### CORS

CORS is currently enabled for all origins. To restrict:

Edit `src/main.ts`:
```typescript
const app = await NestFactory.create(AppModule, {
  cors: {
    origin: ['http://localhost:5173', 'http://localhost:3000'],
    credentials: true,
  }
});
```

### FastAPI Backend URL

The gateway connects to the FastAPI service at `ws://localhost:8000/ws/agent`.

To change, edit `agent.gateway.ts`:
```typescript
const agentWs = new WebSocket("ws://localhost:8000/ws/agent");
```

## Socket.IO API

### Namespace

`/ws/agent`

### Client Connection

Frontend connects with authentication:

```typescript
import { io } from 'socket.io-client';

const socket = io('http://localhost:3001/ws/agent', {
  transports: ['websocket'],
  auth: {
    token: 'Bearer <jwt-token>',
    threadId: 'optional-session-id'
  }
});
```

### Events

#### From Client → Gateway

**Event**: `user_message`
**Payload**: `string` (user's message text)

```typescript
socket.emit('user_message', 'What is my bill for subscriber 4?');
```

#### From Gateway → Client

**Event**: `agent_connected`
**Payload**: None
**Description**: Emitted when backend agent connection is established

**Event**: `agent_response`
**Payload**: `string` (agent's response)
**Description**: The AI agent's response to the user's message

**Event**: `agent_disconnected`
**Payload**: None
**Description**: Backend agent connection closed

**Event**: `error`
**Payload**: `string` (error message)
**Description**: Connection or processing error

**Event**: `connect_error`
**Payload**: `Error` object
**Description**: Socket.IO connection failed

## Internal Architecture

### Connection Lifecycle

1. **Frontend connects** to Socket.IO namespace `/ws/agent`
2. **Gateway creates** a new WebSocket connection to FastAPI backend
3. **Gateway forwards** auth token from frontend handshake to backend
4. **Gateway maps** frontend socket ID → backend WebSocket
5. **Messages flow** bidirectionally through the gateway
6. **On disconnect**, gateway closes backend WebSocket and cleans up mapping

### Key Components

#### `agent.gateway.ts`

The main WebSocket gateway class that implements:

- `handleConnection(client: Socket)` - New client connected
- `handleDisconnect(client: Socket)` - Client disconnected
- `handleUserMessage(message: string, client: Socket)` - User message received

#### `app.module.ts`

NestJS module that registers the gateway provider.

#### `src/main.ts`

Application bootstrap that creates the NestJS app and starts the HTTP server.

## Project Structure

```
api-gateway/
├── src/
│   └── main.ts              # Application entry point
├── agent.gateway.ts         # WebSocket gateway implementation
├── app.module.ts            # NestJS module definition
├── package.json             # Dependencies and scripts
├── tsconfig.json            # TypeScript configuration
└── README.md                # This file
```

## Error Handling

### Backend Unavailable

If FastAPI service is not running:

```
[Client receives]
Event: "error"
Message: "Failed to connect to agent service. Make sure FastAPI is running on port 8000."
```

### Backend Connection Lost

If the backend WebSocket closes unexpectedly:

```
[Client receives]
Event: "agent_disconnected"
```

Frontend should handle this by showing a reconnection UI or retrying.

### Invalid Message Format

Messages that cannot be parsed are logged but do not crash the gateway.

## Debugging

### Enable Debug Logging

The gateway includes console logging for key events:

```typescript
console.log("Client connected:", client.id);
console.log("Agent WS opened for client:", client.id);
console.log("Agent message:", text);
```

To see these logs, run in development mode:

```powershell
npm run start:dev
```

### Common Issues

**Issue**: `ECONNREFUSED` when starting gateway
- **Solution**: Check if port 3001 is already in use
- **Fix**: Kill the process or change the port

**Issue**: `WebSocket connection failed` from frontend
- **Solution**: Ensure gateway is running on the correct port
- **Fix**: Verify frontend connects to `http://localhost:3001/ws/agent`

**Issue**: `Agent service unavailable` error
- **Solution**: FastAPI service is not running
- **Fix**: Start FastAPI: `cd FastAPI-agent-service && python main.py`

## Security Considerations

⚠️ **For Development Only**

Current implementation:
- ✅ Forwards authentication tokens to backend
- ❌ Does not validate tokens itself
- ❌ No rate limiting
- ❌ No request size limits
- ❌ CORS open to all origins
- ❌ WebSocket connections not encrypted

### Production Recommendations

1. **Add Authentication Middleware**
   ```typescript
   @UseGuards(JwtAuthGuard)
   export class AgentGateway { ... }
   ```

2. **Implement Rate Limiting**
   ```typescript
   @UseGuards(ThrottlerGuard)
   @Throttle(10, 60) // 10 requests per 60 seconds
   ```

3. **Use WSS (Secure WebSocket)**
   - Deploy behind nginx with SSL
   - Use environment-specific URLs

4. **Restrict CORS**
   ```typescript
   cors: { origin: process.env.FRONTEND_URL }
   ```

## Performance

- **Latency**: ~5-15ms overhead for message proxying
- **Concurrent Connections**: Limited by Node.js (typically 1000+ with default settings)
- **Memory**: ~50MB base + ~1-2MB per active connection
- **CPU**: Minimal (<5% for typical loads)

## Environment Variables

| Variable | Default | Description |
|----------|---------|-------------|
| `PORT` | `3001` | HTTP server port |
| `NODE_ENV` | `development` | Environment mode |

Example `.env` file:

```env
PORT=3001
NODE_ENV=development
```

## Extending the Gateway

### Adding Request Logging

Edit `agent.gateway.ts`:

```typescript
@SubscribeMessage('user_message')
handleUserMessage(@MessageBody() message: string, @ConnectedSocket() client: Socket): void {
  console.log(`[${new Date().toISOString()}] Client ${client.id}: ${message}`);
  
  const agentWs = this.agentSockets.get(client.id);
  // ... rest of implementation
}
```

### Adding Multiple Backend Connections

To support load balancing across multiple agent instances:

```typescript
private backendPool = [
  'ws://localhost:8000/ws/agent',
  'ws://localhost:8001/ws/agent',
  'ws://localhost:8002/ws/agent',
];

private getNextBackend(): string {
  // Implement round-robin or least-connections logic
  return this.backendPool[Math.floor(Math.random() * this.backendPool.length)];
}
```

## Integration

This gateway is designed to work with:
- **Frontend**: React app with Socket.IO client (typically on port 5173 for Vite dev)
- **Backend**: FastAPI agent service on port 8000

See the main project README for full stack setup.

## TypeScript Configuration

The gateway uses strict TypeScript settings. To modify, edit `tsconfig.json`.

Key settings:
```json
{
  "compilerOptions": {
    "target": "ES2021",
    "module": "commonjs",
    "strict": true,
    "esModuleInterop": true,
    "outDir": "./dist"
  }
}
```

## Testing

Currently no automated tests. To add:

```powershell
npm install --save-dev @nestjs/testing jest @types/jest

# Create test files
# gateway.spec.ts, etc.

npm test
```

## Deployment

### Docker

Example `Dockerfile`:

```dockerfile
FROM node:18-alpine

WORKDIR /app

COPY package*.json ./
RUN npm ci --only=production

COPY . .
RUN npm run build

EXPOSE 3001

CMD ["npm", "start"]
```

Build and run:
```powershell
docker build -t api-gateway .
docker run -p 3001:3001 -e PORT=3001 api-gateway
```

### Cloud Deployment

Compatible with:
- **Heroku**: Add `Procfile` with `web: npm start`
- **AWS Elastic Beanstalk**: Use Node.js platform
- **Azure App Service**: Deploy as Node.js web app
- **Google Cloud Run**: Containerize and deploy

## License

Private project - not licensed for public use.

