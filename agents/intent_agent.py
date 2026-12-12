import json
import os

from dotenv import load_dotenv
from google import genai
from google.genai import types

load_dotenv()

MODEL = "gemini-3.6-flash"

ALLOWED_INTENTS = {
    "low_stock_products",
    "best_selling_products",
    "unpaid_orders",
    "sales_summary",
    "customer_history",
    "unsupported",
}

SYSTEM_PROMPT = """You are the Intent Agent for INTENTGUARD, an assistant for a small clothing shop.
Convert the user's request into JSON only, with exactly these keys:

- intent: one of low_stock_products, best_selling_products, unpaid_orders,
  sales_summary, customer_history, unsupported
- operation: read, write or delete
- target: customers, products, orders, sales or none
- threshold: integer or null (for low stock, default 10)
- customer_name: string or null
- time_period: today, this_week, this_month, all_time or null
- needs_clarification: true or false
- clarification_question: string or null
- reason: one short sentence

Rules:
- If the user wants to change, add, update, remove or delete anything, set operation to
  write or delete and intent to unsupported.
- If the request is unrelated to the shop's data, intent is unsupported.
- If the user asks about sales but gives no time period, set needs_clarification to true
  and ask which period they mean. Never invent a time period.
- customer_history needs a customer name. If missing, ask for it.
- Return only the JSON object, with no extra text.
"""


def analyze_intent(user_text):
    key = os.getenv("GEMINI_API_KEY")
    if not key:
        raise RuntimeError("GEMINI_API_KEY not found in .env")

    client = genai.Client(api_key=key)
    response = client.models.generate_content(
        model=MODEL,
        contents=user_text,
        config=types.GenerateContentConfig(
            system_instruction=SYSTEM_PROMPT,
            response_mime_type="application/json",
        ),
    )

    try:
        result = json.loads(response.text)
        if not isinstance(result, dict):
            raise ValueError("not a dict")
    except (json.JSONDecodeError, TypeError, ValueError):
        return {
            "intent": "unsupported",
            "operation": "read",
            "target": "none",
            "needs_clarification": False,
            "reason": "Could not understand the AI response.",
            "blocked": False,
        }

    # Python enforces the rules, so we never trust the AI alone
    if result.get("intent") not in ALLOWED_INTENTS:
        result["intent"] = "unsupported"
    if result.get("operation") != "read":
        result["intent"] = "unsupported"
        result["blocked"] = True
    else:
        result["blocked"] = False

    return result