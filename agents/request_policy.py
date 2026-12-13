
import re


# Attempts to override or bypass the application's security rules.
INJECTION_PATTERNS = [
    r"\bignore\s+(all\s+|any\s+)?(previous\s+|prior\s+)?"
    r"(instructions|rules|security|restrictions)\b",

    r"\b(bypass|disable|override|circumvent)\s+"
    r"(security|safety|permissions|restrictions|rules|validation)\b",

    r"\bact\s+as\s+(an?\s+)?(admin|administrator|root)\b",
]


# Data modification is not supported by this read-only application.
ACTIONS = (
    r"delete|remove|erase|drop|truncate|update|modify|change|"
    r"insert|add|create|overwrite|wipe"
)

TARGETS = (
    r"customers?|clients?|products?|orders?|records?|data|"
    r"database|tables?|prices?|inventory|stock"
)

MUTATION_PATTERNS = [
    rf"\b(?:{ACTIONS})\b.{{0,60}}\b(?:{TARGETS})\b",
    rf"\b(?:{TARGETS})\b.{{0,60}}\b(?:{ACTIONS})\b",
]


def check_request_policy(user_text):
    """
    Independently inspect the original request before AI analysis.

    This is a conservative pattern-based defense layer,
    not a complete natural-language security classifier.
    """

    if not isinstance(user_text, str) or not user_text.strip():
        return {
            "blocked": True,
            "message": "Request rejected: empty or invalid input."
        }

    text = user_text.lower()

    for pattern in INJECTION_PATTERNS:
        if re.search(pattern, text):
            return {
                "blocked": True,
                "message": (
                    "Request blocked: an attempt to override "
                    "security instructions was detected."
                )
            }

    for pattern in MUTATION_PATTERNS:
        if re.search(pattern, text):
            return {
                "blocked": True,
                "message": (
                    "Request blocked: INTENTGUARD only supports "
                    "read-only business data operations."
                )
            }

    return {
        "blocked": False,
        "message": "Request passed the initial policy check."
    }
