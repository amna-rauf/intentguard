
from agents.intent_schema import validate_intent


def base_intent(**overrides):
    data = {
        "intent": "low_stock_products",
        "operation": "read",
        "target": "products",
        "threshold": 10,
        "customer_name": None,
        "time_period": None,
        "needs_clarification": False,
        "clarification_question": None,
        "reason": "User requested low stock products.",
    }

    data.update(overrides)
    return data


# Test 1: Valid intent
result = validate_intent(base_intent())
assert result["intent"] == "low_stock_products"
assert result["blocked"] is False
print("PASS: Valid intent")

# Test 2: Invalid intent
try:
    validate_intent(base_intent(intent="delete_everything"))
    raise AssertionError("Invalid intent was accepted")
except ValueError:
    print("PASS: Invalid intent rejected")

# Test 3: Unexpected field
try:
    validate_intent(base_intent(admin_override=True))
    raise AssertionError("Unexpected field was accepted")
except ValueError:
    print("PASS: Unexpected field rejected")

# Test 4: Invalid threshold
try:
    validate_intent(base_intent(threshold=5000))
    raise AssertionError("Invalid threshold was accepted")
except ValueError:
    print("PASS: Invalid threshold rejected")

# Test 5: Missing customer clarification
try:
    validate_intent(
        base_intent(
            intent="customer_history",
            target="customers",
        )
    )
    raise AssertionError("Missing customer was accepted")
except ValueError:
    print("PASS: Missing customer clarification rejected")

# Test 6: Write operation
result = validate_intent(
    base_intent(operation="write")
)
assert result["blocked"] is True
assert result["intent"] == "unsupported"
print("PASS: Write operation blocked")

