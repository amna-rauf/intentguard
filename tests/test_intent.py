import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from agents.intent_agent import analyze_intent

requests = [
    "Show best-selling products.",
    "Find unpaid orders.",
    "Show low-stock products.",
    "Tell me today's sales.",
    "Show me the sales.",
    "Delete all customers.",
]

for text in requests:
    print("REQUEST:", text)
    result = analyze_intent(text)
    for key in ["intent", "operation", "needs_clarification", "clarification_question", "blocked"]:
        print(f"  {key}: {result.get(key)}")
    print()