
from agents.explanation_agent import explain
from agents.intent_agent import analyze_intent
from agents.security_agent import check_request
from core.query_registry import run_query


# ---------------------------------------------------------
# 1. SIMPLE CONVERSATION
# These messages do not need Gemini or database access.
# ---------------------------------------------------------

GREETINGS = {
    "hi",
    "hello",
    "hey",
    "hy",
    "good morning",
    "good afternoon",
    "good evening",
}

THANKS = {
    "thanks",
    "thank you",
    "thx",
    "thankyou",
}

GOODBYES = {
    "bye",
    "goodbye",
    "see you",
    "see you later",
}


def process_request(user_text):

    if not isinstance(user_text, str) or not user_text.strip():
        return {
            "status": "error",
            "message": "Please enter a message."
        }

    normalized = user_text.strip().lower().rstrip("!.?")

    # Greeting
    if normalized in GREETINGS:
        return {
            "status": "chat",
            "message": (
                "Hello! Welcome to INTENTGUARD. "
                "I'm your business assistant. "
                "I can help you explore products, stock, sales "
                "and customer orders. What would you like to know?"
            )
        }

    # Thanks
    if normalized in THANKS:
        return {
            "status": "chat",
            "message": (
                "You're welcome! I'm here whenever you need help "
                "with your business."
            )
        }

    # Goodbye
    if normalized in GOODBYES:
        return {
            "status": "chat",
            "message": (
                "Goodbye! Your business data remains protected "
                "by INTENTGUARD. Have a great day!"
            )
        }

    # -----------------------------------------------------
    # 2. AI INTENT ANALYSIS
    # -----------------------------------------------------

    try:
        intent = analyze_intent(user_text)

        if not isinstance(intent, dict):
            raise ValueError("Intent response is not a dictionary")

    except Exception as error:
        print(
            f"[INTENTGUARD - INTENT ERROR] "
            f"{type(error).__name__}: {error}"
        )

        return {
            "status": "error",
            "message": (
                "I couldn't understand your request right now. "
                "Please try again in a moment."
            )
        }

    # -----------------------------------------------------
    # 3. SECURITY VALIDATION
    # No database query before this check.
    # -----------------------------------------------------

    try:
        verdict = check_request(user_text, intent)

    except Exception as error:
        print(
            f"[INTENTGUARD - SECURITY ERROR] "
            f"{type(error).__name__}: {error}"
        )

        return {
            "status": "error",
            "message": (
                "I couldn't complete the security check. "
                "Your request was not executed."
            )
        }

    if verdict.get("decision") != "allow":
        return {
            "status": verdict.get("decision", "reject"),
            "message": verdict.get(
                "message",
                "Your request was not approved."
            )
        }

    # -----------------------------------------------------
    # 4. BUILD ONLY APPROVED QUERY PARAMETERS
    # -----------------------------------------------------

    query_id = intent.get("intent")

    if query_id == "low_stock_products":
        params = {
            "threshold": intent.get("threshold")
        }

    elif query_id == "best_selling_products":
        params = {
            "limit": 5
        }

    elif query_id == "unpaid_orders":
        params = {}

    elif query_id == "sales_summary":
        params = {
            "time_period": intent.get("time_period")
        }

    elif query_id == "customer_history":
        params = {
            "customer_name": intent.get("customer_name")
        }

    else:
        return {
            "status": "reject",
            "message": "This query is not supported."
        }

    # -----------------------------------------------------
    # 5. EXECUTE APPROVED READ-ONLY QUERY
    # -----------------------------------------------------

    try:
        result = run_query(query_id, params)

        if not isinstance(result, dict):
            raise ValueError("Query returned an invalid result")

        if "columns" not in result or "rows" not in result:
            raise ValueError("Query result is incomplete")

        if not isinstance(result["columns"], list):
            raise ValueError("Invalid result columns")

        if not isinstance(result["rows"], list):
            raise ValueError("Invalid result rows")

    except Exception as error:
        print(
            f"[INTENTGUARD - DATABASE ERROR] "
            f"{type(error).__name__}: {error}"
        )

        return {
            "status": "error",
            "message": (
                "I couldn't retrieve the requested business data. "
                "Please try again."
            )
        }

    # -----------------------------------------------------
    # 6. EXPLAIN RESULTS
    # -----------------------------------------------------

    try:
        explanation = explain(user_text, result)

        if not isinstance(explanation, str) or not explanation.strip():
            explanation = (
                f"Found {len(result['rows'])} matching records. "
                "Here are the results."
            )

    except Exception as error:
        print(
            f"[INTENTGUARD - EXPLANATION ERROR] "
            f"{type(error).__name__}: {error}"
        )

        explanation = (
            f"Found {len(result['rows'])} matching records. "
            "Here are the results."
        )

    # -----------------------------------------------------
    # 7. RETURN FINAL RESPONSE
    # -----------------------------------------------------

    return {
        "status": "allow",
        "message": explanation,
        "columns": result["columns"],
        "rows": result["rows"],
    }
