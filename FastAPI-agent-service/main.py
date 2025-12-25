from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from langchain_ollama import ChatOllama
from langgraph.prebuilt import create_react_agent
from langchain_core.messages import AIMessage, HumanMessage, SystemMessage
from typing import Any, List, Optional
import asyncio
import json
import uvicorn
from datetime import date

from tools import query_bill, query_bill_detailed, pay_bill, auth_token_var

app = FastAPI()

# --------------------
# LLM
# --------------------
llm = ChatOllama(
   model="llama3.1:8b",
    base_url="http://localhost:11434",
    temperature=0.1,
)

# --------------------
# Tools
# --------------------
tools = [query_bill, query_bill_detailed, pay_bill]

# --------------------
# Agent
# --------------------
agent_executor = create_react_agent(llm, tools)


async def generate_reply(
    messages: List[Any],
    max_retries: int = 8,
) -> str:
    """Run agent with full chat history."""
    last_err: Optional[Exception] = None
    backoff = 0.75

    for attempt in range(1, max_retries + 1):
        try:
            result = await agent_executor.ainvoke({"messages": messages})

            if not result or "messages" not in result:
                raise RuntimeError("Agent returned no messages")

            # 🔹 Update chat history with agent output
            messages[:] = result["messages"]

            last_msg = messages[-1]
            if isinstance(last_msg, AIMessage):
                return last_msg.content.strip()

            raise RuntimeError("Last message is not AIMessage")

        except Exception as e:
            last_err = e
            if attempt < max_retries:
                await asyncio.sleep(backoff)
                backoff = min(backoff * 1.6, 4.0)

    return f"[Agent error] {last_err}" if last_err else "[Agent error] No response"


@app.on_event("startup")
async def _warmup_model() -> None:
    try:
        await generate_reply(
            [HumanMessage(content="warm up")],
            max_retries=3,
        )
    except Exception:
        pass


# --------------------
# WebSocket endpoint
# --------------------
@app.websocket("/ws/agent")
async def agent_socket(ws: WebSocket):
    await ws.accept()
    auth_token: Optional[str] = None

    # 🔹 Chat history (lives for this WebSocket connection)
    #    Include a system message with today's date so the agent
    #    always knows "today" without any persistent storage.
    today_str = date.today().isoformat()
    messages: List[Any] = [
        SystemMessage(
            content=(
                "You are a ReAct agent with access to tools.\n"
                "Today's date is "
                + today_str
                + ". When the user asks about dates like 'today' or 'now', "
                  "use this value.\n\n"
                "You MUST use tools to answer questions that require external data.\n"
                "When a tool is needed, you MUST call it directly.\n"
                "DO NOT describe tool calls in text.\n"
                "DO NOT write code snippets.\n"
                "DO NOT explain what tool you will use.\n"
                "Only call the tool.\n"
                "After the tool response, produce the final answer.\n\n"
                "## Tool Guidelines:\n\n"
                "### query_bill\n"
                "- Use this for HIGH-LEVEL bill summary (total amount, status)\n"
                "- Returns: Total amount due, billing period, payment status\n"
                "- Present the summary in a clean, user-friendly format\n"
                "- Include the month and total amount clearly\n\n"
                "### query_bill_detailed\n"
                "- Use this for ITEMIZED breakdown of charges\n"
                "- Returns PAGINATED results (default: page 1, 10 items per page)\n"
                "- ALWAYS inform the user:\n"
                "  * 'Showing page X (Y items per page)'\n"
                "  * 'There may be more pages available. Ask for page 2 to see more.'\n"
                "- Format itemized charges in a table when possible\n"
                "- Show: Item description, category, amount for each line item\n\n"
                "### pay_bill\n"
                "- Use this to PROCESS a payment\n"
                "- Required: subscriberNo, month (YYYY-MM), exact amount\n"
                "- ALWAYS confirm details BEFORE calling:\n"
                "  * Ask user to confirm: subscriber number, month, and amount\n"
                "  * Only proceed if user explicitly confirms\n"
                "- After successful payment, clearly state:\n"
                "  * Payment amount\n"
                "  * Billing month\n"
                "  * Confirmation status\n"
            )
        )
    ]

    try:
        while True:
            raw = await ws.receive_text()
            user_text: Optional[str] = None

            try:
                payload = json.loads(raw)
                if isinstance(payload, dict):
                    if payload.get("type") == "auth":
                        token_value = payload.get("token")
                        if isinstance(token_value, str) and token_value.strip():
                            auth_token = token_value.strip()
                        await ws.send_text("auth_ok")
                        continue

                    if payload.get("type") == "user_message":
                        text_value = payload.get("text")
                        if isinstance(text_value, str):
                            user_text = text_value

                    token_value = payload.get("token")
                    if isinstance(token_value, str) and token_value.strip():
                        auth_token = token_value.strip()
            except Exception:
                user_text = raw

            if not user_text:
                continue

            # 🔹 Make auth token available to tools
            auth_token_var.set(auth_token)

            # 🔹 Add user message to history
            messages.append(HumanMessage(content=user_text))

            # 🔹 Run agent with full history
            assistant_message = await generate_reply(messages)

            await ws.send_text(assistant_message)

    except WebSocketDisconnect:
        print("Client disconnected")
    except Exception as e:
        try:
            await ws.send_text(f"[Agent error] {e}")
        except Exception:
            pass


if __name__ == "__main__":
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
    )
