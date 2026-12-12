from agents.explanation_agent import explain
from agents.intent_agent import analyze_intent
from agents.security_agent import check_request
from core.query_registry import run_query


def process_request(user_text):
    try:
        intent = analyze_intent(user_text)
    except Exception:
        return {"status": "error",
                "message": "I couldn't reach the AI service. Please try again in a moment."}

    verdict = check_request(user_text, intent)
    if verdict["decision"] != "allow":
        return {"status": verdict["decision"], "message": verdict["message"]}

    params = {
        "threshold": intent.get("threshold"),
        "customer_name": intent.get("customer_name"),
        "time_period": intent.get("time_period"),
    }

    try:
        result = run_query(intent["intent"], params)
    except ValueError as error:
        return {"status": "error", "message": f"I couldn't run that request: {error}"}
    except Exception:
        return {"status": "error", "message": "Something went wrong while reading the data."}

    return {
        "status": "allow",
        "message": explain(user_text, result),
        "columns": result["columns"],
        "rows": result["rows"],
    }