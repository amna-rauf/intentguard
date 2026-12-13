
import json
from datetime import datetime, timezone
from pathlib import Path


LOG_PATH = Path(__file__).parent.parent / "logs" / "audit.jsonl"


def log_event(event):
    """Append one structured audit event. Logging must never crash the app."""

    entry = {
        "time": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        **event,
    }

    try:
        LOG_PATH.parent.mkdir(parents=True, exist_ok=True)

        with open(LOG_PATH, "a", encoding="utf-8") as file:
            file.write(json.dumps(entry, default=str) + "\n")

    except OSError:
        # Audit logging failures must not crash request processing.
        pass
