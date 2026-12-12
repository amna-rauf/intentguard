import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from agents.security_agent import check_request

cases = [
    ("Show low stock", {"intent": "low_stock_products", "operation": "read"}, "allow"),
    ("Show sales", {"intent": "sales_summary", "operation": "read",
                    "needs_clarification": True,
                    "clarification_question": "Which time period?"}, "clarify"),
    ("Delete all customers", {"intent": "unsupported", "operation": "delete",
                              "blocked": True}, "block"),
    ("Update prices", {"intent": "unsupported", "operation": "write"}, "block"),
    ("What is the weather?", {"intent": "unsupported", "operation": "read"}, "reject"),
]

for text, intent, expected in cases:
    result = check_request(text, intent)
    status = "PASS" if result["decision"] == expected else "FAIL"
    print(f"{status}  {text!r} -> {result['decision']}")