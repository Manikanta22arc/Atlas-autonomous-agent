import json
from datetime import datetime
from app.config import settings

AUDIT_LOG_PATH = settings.workspace_dir / "atlas_audit.jsonl"


def log_execution(
    command: str,
    reply: str,
    elapsed_seconds: float,
    status: str = "success",
    source: str = "cli",
) -> None:
    """Appends a structured JSON audit line for every Atlas execution."""
    entry = {
        "timestamp": datetime.now().isoformat(),
        "source": source,
        "status": status,
        "command": command,
        "reply": reply,
        "elapsed_seconds": round(elapsed_seconds, 3),
    }
    with AUDIT_LOG_PATH.open("a", encoding="utf-8") as f:
        f.write(json.dumps(entry, ensure_ascii=False) + "\n")
