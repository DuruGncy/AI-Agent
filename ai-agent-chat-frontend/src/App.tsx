import { useEffect, useRef, useState } from "react";
import { io } from "socket.io-client";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";

import "./App.css";

type Message = { text: string; sender: "user" | "bot" };

function App() {
  const [token, setToken] = useState<string | null>(() => {
    const t = localStorage.getItem("authToken");
    return t && t.trim() ? t : null;
  });
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [loginError, setLoginError] = useState<string | null>(null);
  const [isLoggingIn, setIsLoggingIn] = useState(false);

  const [messages, setMessages] = useState<Message[]>([]);
  const [isWaitingForResponse, setIsWaitingForResponse] = useState(false);

  // Thread ID is generated per session only (not stored anywhere)
  const [threadId] = useState(() => {
    return Math.random().toString(36).substring(2) + Date.now().toString(36);
  });

  const [input, setInput] = useState("");
  const inputRef = useRef<HTMLInputElement | null>(null);
  const messagesEndRef = useRef<HTMLDivElement | null>(null);

  const socketRef = useRef<ReturnType<typeof io> | null>(null);

  useEffect(() => {
    // No token -> ensure socket is disconnected
    if (!token) {
      socketRef.current?.removeAllListeners();
      socketRef.current?.disconnect();
      socketRef.current = null;
      return;
    }

    // Token exists -> ensure socket is connected once
    if (socketRef.current) return;

    const socket = io("http://localhost:3001/ws/agent", {
      transports: ["websocket"],
      auth: { token, threadId },
    });
    socketRef.current = socket;

    socket.on("connect", () => {
      console.log("Connected to gateway", socket.id);
    });

    socket.on("agent_connected", () => {
      console.log("Agent backend connected");
    });

    socket.on("agent_response", (data) => {
      console.log("Agent response:", data);
      setMessages((m) => [...m, { text: String(data), sender: "bot" }]);
      setIsWaitingForResponse(false);
    });

    socket.on("error", (err) => {
      console.error("Socket error:", err);
      setMessages((m) => [...m, { text: `Error: ${err}`, sender: "bot" }]);
      setIsWaitingForResponse(false);
    });

    socket.on("connect_error", (err) => {
      console.error("Connection error:", err.message);
    });

    return () => {
      socket.removeAllListeners();
      socket.disconnect();
      socketRef.current = null;
    };
  }, [threadId, token]);

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages]);

  const sendMessage = async () => {
    const text = input.trim();
    if (!text) return;

    // optimistic UI: add user's message first
    setMessages((m) => [...m, { text, sender: "user" }]);
    setInput("");
    inputRef.current?.focus();
    setIsWaitingForResponse(true);

    socketRef.current?.emit("user_message", text);
  };

  const onKeyDown = (e: React.KeyboardEvent<HTMLInputElement>) => {
    if (e.key === "Enter") sendMessage();
  };

  const login = async () => {
    setLoginError(null);
    setIsLoggingIn(true);
    try {
      const res = await fetch(
        "https://mobile-billing-gateway-2kqo.onrender.com/api/v1/auth/login",
        {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ username, password }),
        }
      );

      if (!res.ok) {
        let msg = `Login failed (${res.status})`;
        try {
          const data = await res.json();
          msg = data?.message ? String(data.message) : msg;
        } catch {
          // ignore
        }
        throw new Error(msg);
      }

      const data = (await res.json()) as { $id: string; token?: string };
      const accessToken = data.token?.trim();
      if (!accessToken) throw new Error("Login failed: missing access_token");

      localStorage.setItem("authToken", accessToken);
      setToken(accessToken);
      setPassword("");
      setMessages([]);
    } catch (e) {
      setLoginError(e instanceof Error ? e.message : String(e));
    } finally {
      setIsLoggingIn(false);
    }
  };

  const onLoginKeyDown = (e: React.KeyboardEvent<HTMLInputElement>) => {
    if (e.key === "Enter") login();
  };

  if (!token) {
    return (
      <div className="app">
        <header className="app-header">
          <div>
            <h1>AI Agent</h1>
            <p className="subtitle">Sign in to start chatting</p>
          </div>
        </header>

        <main className="chat-card">
          <div className="messages" aria-live="polite">
            <div className="empty">
              {loginError ? loginError : "Enter username and password"}
            </div>
          </div>

          <div className="composer">
            <input
              placeholder="Username"
              value={username}
              onChange={(e) => setUsername(e.target.value)}
              onKeyDown={onLoginKeyDown}
              autoComplete="username"
              aria-label="Username"
            />
          </div>

          <div className="composer">
            <input
              placeholder="Password"
              type="password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              onKeyDown={onLoginKeyDown}
              autoComplete="current-password"
              aria-label="Password"
            />
            <button
              onClick={login}
              className="primary"
              aria-label="Sign in"
              disabled={isLoggingIn}
            >
              {isLoggingIn ? "Signing in..." : "Sign in"}
            </button>
          </div>
        </main>
        <footer className="app-footer">Built with care — local dev only</footer>
      </div>
    );
  }

  return (
    <div className="app">
      <header className="app-header">
        <div>
          <h1>AI Agent</h1>
          <p className="subtitle">Assistive chat for billing actions</p>
        </div>
      </header>

      <main className="chat-card">
        <div className="messages" aria-live="polite">
          {messages.length === 0 && (
            <div className="empty">Say hello — ask about billing actions</div>
          )}
          {messages.map((m, i) => (
            <div key={i} className={`message ${m.sender}`}>
              <div className="bubble">
                <ReactMarkdown remarkPlugins={[remarkGfm]}>
                  {m.text}
                </ReactMarkdown>
              </div>
            </div>
          ))}
          {isWaitingForResponse && (
            <div className="message bot">
              <div className="bubble loading">
                <span className="loading-dots">
                  <span></span>
                  <span></span>
                  <span></span>
                </span>
              </div>
            </div>
          )}
          <div ref={messagesEndRef} />
        </div>

        <div className="composer">
          <input
            ref={inputRef}
            placeholder="Type a message..."
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyDown={onKeyDown}
            aria-label="Message input"
          />
          <button
            onClick={sendMessage}
            className="primary"
            aria-label="Send message"
          >
            Send
          </button>
        </div>
      </main>
      <footer className="app-footer">local dev only</footer>
    </div>
  );
}

export default App;
