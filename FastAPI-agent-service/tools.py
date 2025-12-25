from langchain.tools import tool
from typing import Optional
import contextvars
import json
import re
import urllib.error
import urllib.parse
import urllib.request

auth_token_var: contextvars.ContextVar[Optional[str]] = contextvars.ContextVar(
    "auth_token", default=None
)


@tool
def query_bill(subscriberNo: str, month: str) -> str:
    """Query bill summary for a subscriber.
    
    Args:
        subscriberNo: The subscriber number as a string (e.g., '2', '123')
        month: The billing month in YYYY-MM format (e.g., '2025-11' for November 2025)
    
    Returns:
        JSON string containing bill summary including total amount due
    """
    if not isinstance(month, str) or not re.match(r"^\d{4}-\d{2}$", month.strip()):
        return "[Tool error] month must be a string like 2025-11 (YYYY-MM)"

    base_url = "https://mobile-billing-gateway-2kqo.onrender.com/api/v1/MobileProviderApp/query-bill"
    params = urllib.parse.urlencode({"subscriberNo": subscriberNo, "month": month})
    url = f"{base_url}?{params}"

    token = auth_token_var.get()
    headers = {
        "Accept": "application/json",
        "User-Agent": "FastAPI-agent-service/1.0",
    }
    if isinstance(token, str) and token.strip():
        t = token.strip()
        if not t.lower().startswith("bearer "):
            t = f"Bearer {t}"
        headers["Authorization"] = t

    req = urllib.request.Request(url, headers=headers, method="GET")

    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            raw = resp.read().decode("utf-8", errors="replace")
    except urllib.error.HTTPError as e:
        try:
            body = e.read().decode("utf-8", errors="replace")
        except Exception:
            body = ""
        return f"[Tool error] HTTP {e.code} from query-bill. Body: {body}"
    except Exception as e:
        return f"[Tool error] Failed to call query-bill: {e}"

    try:
        parsed = json.loads(raw)
        return json.dumps(parsed, ensure_ascii=False)
    except Exception:
        return raw


@tool
def query_bill_detailed(subscriberNo: str, month: str, page: int = 1, pageSize: int = 10) -> str:
    """Query detailed bill breakdown for a subscriber including all itemized charges.
    
    IMPORTANT: This endpoint returns PAGINATED results. Always inform the user:
    - Which page they are viewing (page number)
    - How many items per page (pageSize)
    - That there may be more pages of data available
    - How to request additional pages if needed
    
    Args:
        subscriberNo: The subscriber number as a string (e.g., '2', '123')
        month: The billing month in YYYY-MM format (e.g., '2025-11' for November 2025)
        page: Page number for pagination (default: 1, starts from 1)
        pageSize: Number of items per page (default: 10)
    
    Returns:
        JSON string containing detailed bill breakdown with itemized charges for the requested page
    """
    if not isinstance(month, str) or not re.match(r"^\d{4}-\d{2}$", month.strip()):
        return "[Tool error] month must be a string like 2025-11 (YYYY-MM)"

    base_url = "https://mobile-billing-gateway-2kqo.onrender.com/api/v1/MobileProviderApp/query-bill-detailed"
    params = urllib.parse.urlencode({
        "subscriberNo": subscriberNo, 
        "month": month,
        "page": page,
        "pageSize": pageSize
    })
    url = f"{base_url}?{params}"

    token = auth_token_var.get()
    headers = {
        "Accept": "application/json",
        "User-Agent": "FastAPI-agent-service/1.0",
    }
    if isinstance(token, str) and token.strip():
        t = token.strip()
        if not t.lower().startswith("bearer "):
            t = f"Bearer {t}"
        headers["Authorization"] = t

    req = urllib.request.Request(url, headers=headers, method="GET")

    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            raw = resp.read().decode("utf-8", errors="replace")
    except urllib.error.HTTPError as e:
        try:
            body = e.read().decode("utf-8", errors="replace")
        except Exception:
            body = ""
        return f"[Tool error] HTTP {e.code} from query-bill-detailed. Body: {body}"
    except Exception as e:
        return f"[Tool error] Failed to call query-bill-detailed: {e}"

    try:
        parsed = json.loads(raw)
        return json.dumps(parsed, ensure_ascii=False)
    except Exception:
        return raw


@tool
def pay_bill(subscriberNo: str, month: str, amount: float) -> str:
    """Pay a bill for a subscriber.
    
    Args:
        subscriberNo: The subscriber number as a string (e.g., '2', '123')
        month: The billing month in YYYY-MM format (e.g., '2025-11' for November 2025)
        amount: The payment amount (e.g., 100.50, 50)
    
    Returns:
        JSON string containing payment confirmation or error details
    """
    print(f"[DEBUG] pay_bill called with: subscriberNo={subscriberNo}, month={month}, amount={amount}")

    if not isinstance(month, str) or not re.match(r"^\d{4}-\d{2}$", month.strip()):
        return "[Tool error] month must be a string like 2025-11 (YYYY-MM)"

    try:
        val = float(amount)
    except ValueError:
        return "[Tool error] amount must be a valid number"

    base_url = "https://mobile-billing-gateway-2kqo.onrender.com/api/v1/WebSite/pay-bill"
    params = urllib.parse.urlencode({
        "subscriberNo": subscriberNo,
        "month": month,
        "amount": val
    })
    url = f"{base_url}?{params}"
    
    token = auth_token_var.get()
    headers = {
        "Accept": "application/json",
        "User-Agent": "FastAPI-agent-service/1.0",
    }
    if isinstance(token, str) and token.strip():
        t = token.strip()
        if not t.lower().startswith("bearer "):
            t = f"Bearer {t}"
        headers["Authorization"] = t

    # POST with empty body, parameters are in query string
    req = urllib.request.Request(
        url,
        data=b"", 
        headers=headers,
        method="POST"
    )

    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            raw = resp.read().decode("utf-8", errors="replace")
    except urllib.error.HTTPError as e:
        try:
            body = e.read().decode("utf-8", errors="replace")
        except Exception:
            body = ""
        print(f"[DEBUG] Pay bill error: {e.code} - {body}")
        print(e)
        return f"[Tool error] HTTP {e.code} from pay-bill. Body: {body}"
    except Exception as e:
        print(f"[DEBUG] Pay bill exception: {e}")
        return f"[Tool error] Failed to call pay-bill: {e}"
    except Exception as e:
        return f"[Tool error] Failed to call pay-bill: {e}"

    try:
        parsed = json.loads(raw)
        return json.dumps(parsed, ensure_ascii=False)
    except Exception:
        return raw
