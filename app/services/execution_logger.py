import json
from datetime import datetime
from app.config import settings

AUDIT_LOG_PATH = settings.workspace_dir / "atlas_audit.jsonl"


def log_execution(
    source: str,
    command: str,
    reply: str,
    status: str = "success",
    elapsed: float | None = None,
    **kwargs,
) -> None:
    settings.workspace_dir.mkdir(parents=True, exist_ok=True)
    entry = {
        "timestamp": datetime.now().isoformat(),
        "source": source,
        "status": status,
        "command": command,
        "reply": reply,
    }
    if elapsed is not None:
        entry["elapsed_seconds"] = round(float(elapsed), 3)
    for k, v in kwargs.items():
        if v is not None and k not in entry:
            entry[k] = v

    with AUDIT_LOG_PATH.open("a", encoding="utf-8") as f:
        f.write(json.dumps(entry, ensure_ascii=False) + "\n")