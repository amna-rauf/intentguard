
import json
import logging
import os

from dotenv import load_dotenv
from google import genai
from google.genai import types

from agents.intent_schema import validate_intent

load_dotenv()

logger = logging.getLogger(__name__)

MODEL = "gemini-3.8-flash"

SYSTEM_PROMPT = """You are the Intent Agent for INTENTGUARD,
an assistant for a small clothing shop.

Convert the user's request into JSON only, with exactly these keys:

- intent: low_stock_products, best_selling_products,
  unpaid_orders, sales_summary, customer_history or unsupported
- operation: read, write or delete
- target: customers, products, orders, sales or none
- threshold: integer or null
- customer_name: string or null
- time_period: today, this_week, this_month, all_time or null
- needs_clarification: true or false
- clarification_question: string or null
- reason: one short sentence

Rules:
- Any request to change, add, update, remove or delete data
  must be classified as write or delete.
- Unrelated requests must be unsupported.
- Sales requests without a time period require clarification.
- Customer history without a customer name requires clarification.
- Never invent missing information.
- Return only valid JSON.
"""


def _invalid_intent():
    return {
        "intent": "unsupported",
        "operation": "read",
        "target": "none",
        "threshold": None,
        "customer_name": None,
        "time_period": None,
        "needs_clarification": False,
        "clarification_question": None,
        "reason": "The AI response failed validation.",
        "blocked": False,
        "validation_failed": True,
    }


def analyze_intent(user_text):

    key = os.getenv("GEMINI_API_KEY")

    if not key:
        raise RuntimeError("GEMINI_API_KEY not found in .env")

    try:
        client = genai.Client(api_key=key)

        response = client.models.generate_content(
            model=MODEL,
            contents=user_text,
            config=types.GenerateContentConfig(
                system_instruction=SYSTEM_PROMPT,
                response_mime_type="application/json",
            ),
        )

        if not response.text:
            return _invalid_intent()

        raw_result = json.loads(response.text)

        if not isinstance(raw_result, dict):
            return _invalid_intent()

        result = validate_intent(raw_result)
        result["validation_failed"] = False

        return result

    except (json.JSONDecodeError, TypeError, ValueError):
        logger.exception("Gemini returned invalid intent data.")
        return _invalid_intent()

    except Exception:
        # Full technical details appear in the terminal.
        # Never expose API keys or raw exception details in the UI.
        logger.exception("Gemini intent analysis failed.")
        raise
