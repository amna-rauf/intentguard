import json
from datetime import datetime
from pathlib import Path

LOG_PATH = Path(__file__).parent.parent / "logs" / "audit.jsonl"

APPROVED_INTENTS = {
    "low_stock_products",
    "best_selling_products",
    "unpaid_orders",
    "sales_summary",
    "customer_history",
}


def _log(user_text, intent, decision):
    entry = {
        "time": datetime.now().isoformat(timespec="seconds"),
        "request": user_text,
        "intent": intent.get("intent"),
        "operation": intent.get("operation"),
        "decision": decision,
    }
    try:
        LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
        with open(LOG_PATH, "a", encoding="utf-8") as file:
            file.write(json.dumps(entry) + "\n")
    except OSError:
        pass  # logging must never crash the app


def check_request(user_text, intent):
    if intent.get("blocked") or intent.get("operation") != "read":
        decision = "block"
        message = (
            "Blocked: this request tries to change or delete business data. "
            "INTENTGUARD only allows safe, read-only questions."
        )
    elif intent.get("intent") not in APPROVED_INTENTS:
        decision = "reject"
        message = (
            "I can't answer that yet. Try asking about low stock, best sellers, "
            "unpaid orders, sales or a customer's order history."
        )
    elif intent.get("needs_clarification"):
        decision = "clarify"
        message = intent.get("clarification_question") or "Could you give me more details?"
    else:
        decision = "allow"
        message = "Request approved."

    _log(user_text, intent, decision)
    return {"decision": decision, "message": message}