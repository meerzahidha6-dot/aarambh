"""Safety gate: clinician-approved critical rules that run BEFORE any ML.

The rule set lives in config/protocol.json so clinicians can review and edit
it without touching code. Rules can only escalate priority, never lower it.
"""
from __future__ import annotations

import json
import operator
from pathlib import Path

from .text import normalize_text

DEFAULT_PROTOCOL = Path(__file__).resolve().parent.parent / "config" / "protocol.json"

_OPS = {"<": operator.lt, "<=": operator.le, ">": operator.gt,
        ">=": operator.ge, "==": operator.eq}


def load_protocol(path: str | Path | None = None) -> dict:
    with open(path or DEFAULT_PROTOCOL, encoding="utf-8") as fh:
        return json.load(fh)


def complaint_rules(complaint: str | None, protocol: dict) -> list[dict]:
    text = normalize_text(complaint or "")
    hits = []
    for rule in protocol["complaint_red_flags"]:
        if any(term in text for term in rule["terms"]):
            hits.append({"rule_id": rule["id"], "level": rule["level"],
                         "flag": rule["flag"], "department": rule.get("department")})
    return hits


def vital_rules(record: dict, protocol: dict) -> list[dict]:
    """Call only with a validated record (values are plausible numbers)."""
    hits = []
    for rule in protocol["vital_rules"]:
        value = record.get(rule["field"])
        if value is None:
            continue
        if _OPS[rule["op"]](float(value), rule["value"]):
            hits.append({"rule_id": rule["id"], "level": rule["level"],
                         "flag": rule["flag"], "department": None})
    return hits


def evaluate(record: dict, protocol: dict, include_vitals: bool = True) -> dict:
    hits = complaint_rules(record.get("complaint"), protocol)
    if include_vitals:
        hits += vital_rules(record, protocol)
    level = min((h["level"] for h in hits), default=None)  # lowest number = most urgent
    dept = next((h["department"] for h in sorted(hits, key=lambda h: h["level"]) if h["department"]), None)
    return {"level": level, "hits": hits, "department": dept}
