import {
  WebSocketGateway,
  WebSocketServer,
  SubscribeMessage,
  OnGatewayConnection,
  OnGatewayDisconnect,
  MessageBody,
  ConnectedSocket,
} from "@nestjs/websockets";
import { Server, Socket } from "socket.io";
import WebSocket from "ws";

@WebSocketGateway({
  namespace: "/ws/agent",
  cors: {
    origin: "*", // lock this down later
  },
})
export class AgentGateway implements OnGatewayConnection, OnGatewayDisconnect {
  @WebSocketServer()
  server!: Server;

  // Map frontend socket → backend agent socket
  private agentSockets = new Map<string, WebSocket>();

  // -----------------------
  // Client connects
  // -----------------------
  async handleConnection(client: Socket) {
    console.log("Client connected:", client.id);

    const token = (client.handshake as any)?.auth?.token;
    const threadId = (client.handshake as any)?.auth?.threadId;

    // Open WebSocket to FastAPI agent service
    const agentWs = new WebSocket("ws://localhost:8000/ws/agent");

    agentWs.on("open", () => {
      console.log("Agent WS opened for client:", client.id);

      // Send bearer token once; FastAPI stores it per connection.
      if (typeof token === "string" && token.trim()) {
        agentWs.send(
          JSON.stringify({ type: "auth", token, thread_id: threadId })
        );
      }

      client.emit("agent_connected");
    });

    agentWs.on("message", (data) => {
      const text = data.toString();
      console.log("Agent message:", text);
      if (text === "auth_ok") return;
      client.emit("agent_response", text);
    });

    agentWs.on("error", (err) => {
      console.error("Agent WS error:", err);
      client.emit(
        "error",
        "Failed to connect to agent service. Make sure FastAPI is running on port 8000."
      );
    });

    agentWs.on("close", () => {
      console.log("Agent WS closed for client:", client.id);
      this.agentSockets.delete(client.id);
      client.emit("agent_disconnected");
    });

    this.agentSockets.set(client.id, agentWs);
  }

  // -----------------------
  // Client disconnects
  // -----------------------
  handleDisconnect(client: Socket) {
    console.log("Client disconnected:", client.id);

    const agentWs = this.agentSockets.get(client.id);
    agentWs?.close();
    this.agentSockets.delete(client.id);
  }

  // -----------------------
  // Message from frontend
  // -----------------------
  @SubscribeMessage("user_message")
  handleUserMessage(
    @MessageBody() message: string,
    @ConnectedSocket() client: Socket
  ): void {
    const agentWs = this.agentSockets.get(client.id);

    if (!agentWs || agentWs.readyState !== WebSocket.OPEN) {
      client.emit("error", "Agent service unavailable");
      return;
    }

    agentWs.send(JSON.stringify({ type: "user_message", text: message }));
  }
}
