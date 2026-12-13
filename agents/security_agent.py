
from core.audit_logger import log_event


APPROVED_INTENTS = {
    "low_stock_products",
    "best_selling_products",
    "unpaid_orders",
    "sales_summary",
    "customer_history",
}


def _log(user_text, intent, decision, request_id=None):
    log_event({
        "event_type": "security_decision",
        "request_id": request_id,
        "request": user_text,
        "intent": intent.get("intent"),
        "operation": intent.get("operation"),
        "decision": decision,
    })


def check_request(user_text, intent, request_id=None):

    # 1. Reject invalid AI-generated output
    if intent.get("validation_failed"):
        decision = "reject"
        message = (
            "Request rejected: the AI-generated intent "
            "did not pass validation."
        )

    # 2. Block write and delete operations
    elif intent.get("blocked") or intent.get("operation") != "read":
        decision = "block"
        message = (
            "Blocked: this request tries to change or delete business data. "
            "INTENTGUARD only allows safe, read-only questions."
        )

    # 3. Reject unsupported intents
    elif intent.get("intent") not in APPROVED_INTENTS:
        decision = "reject"
        message = (
            "I can't answer that yet. Try asking about low stock, best sellers, "
            "unpaid orders, sales or a customer's order history."
        )

    # 4. Ask for clarification
    elif intent.get("needs_clarification"):
        decision = "clarify"
        message = (
            intent.get("clarification_question")
            or "Could you give me more details?"
        )

    # 5. Approve valid requests
    else:
        decision = "allow"
        message = "Request approved."

    _log(user_text, intent, decision, request_id)

    return {
        "decision": decision,
        "message": message
    }
