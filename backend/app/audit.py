"""Append-only JSONL audit trail: rule hits, suggestion, and the nurse's action."""
from __future__ import annotations

import json
import threading
import uuid
from datetime import datetime, timezone
from pathlib import Path

_lock = threading.Lock()


def _append(path: str | Path, entry: dict) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with _lock, open(path, "a", encoding="utf-8") as fh:
        fh.write(json.dumps(entry, ensure_ascii=False) + "\n")


def log_suggestion(path: str | Path, record: dict, result: dict) -> str:
    audit_id = uuid.uuid4().hex
    _append(path, {"type": "suggestion", "audit_id": audit_id,
                   "ts": datetime.now(timezone.utc).isoformat(),
                   "input": record, "result": result})
    return audit_id


def log_nurse_action(path: str | Path, audit_id: str, action: str,
                     final_priority: int | None = None, note: str = "") -> None:
    if action not in {"confirm", "override"}:
        raise ValueError("action must be 'confirm' or 'override'")
    _append(path, {"type": "nurse_action", "audit_id": audit_id,
                   "ts": datetime.now(timezone.utc).isoformat(),
                   "action": action, "final_priority": final_priority, "note": note})
