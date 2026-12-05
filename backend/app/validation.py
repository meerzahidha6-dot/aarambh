"""Input validation: required fields, plausible ranges and cross-field consistency.

Pure Python (no web framework) so it can be unit-tested and reused anywhere.
Invalid values are *flagged*, never silently treated as normal.
"""
from __future__ import annotations

import math
from typing import Any

REQUIRED = [
    "age", "heart_rate", "systolic_bp", "diastolic_bp",
    "resp_rate", "temp_c", "spo2", "complaint",
]

# Physiologically plausible ranges (wide on purpose: this catches data-entry
# errors such as BP = 0, not clinical abnormality).
PLAUSIBLE = {
    "age": (0, 120),
    "heart_rate": (20, 250),
    "systolic_bp": (40, 300),
    "diastolic_bp": (20, 200),
    "resp_rate": (4, 70),
    "temp_c": (30.0, 45.0),
    "spo2": (50, 100),
}

NUMERIC = list(PLAUSIBLE)


def _is_missing(v: Any) -> bool:
    if v is None:
        return True
    if isinstance(v, str) and not v.strip():
        return True
    if isinstance(v, float) and math.isnan(v):
        return True
    return False


def validate(record: dict) -> dict:
    """Return {"valid": bool, "issues": [{field, code, message}, ...]}."""
    issues: list[dict] = []

    for field in REQUIRED:
        if _is_missing(record.get(field)):
            issues.append({"field": field, "code": "missing",
                           "message": f"{field} is required"})

    numbers: dict[str, float] = {}
    for field in NUMERIC:
        v = record.get(field)
        if _is_missing(v):
            continue
        try:
            num = float(v)
        except (TypeError, ValueError):
            issues.append({"field": field, "code": "not_numeric",
                           "message": f"{field} must be a number, got {v!r}"})
            continue
        if math.isnan(num) or math.isinf(num):
            issues.append({"field": field, "code": "not_numeric",
                           "message": f"{field} must be a finite number"})
            continue
        lo, hi = PLAUSIBLE[field]
        if not lo <= num <= hi:
            issues.append({"field": field, "code": "out_of_range",
                           "message": f"{field}={num:g} is outside the plausible range {lo}-{hi}; verify and re-enter"})
            continue
        numbers[field] = num

    sbp, dbp = numbers.get("systolic_bp"), numbers.get("diastolic_bp")
    if sbp is not None and dbp is not None and dbp >= sbp:
        issues.append({"field": "diastolic_bp", "code": "inconsistent",
                       "message": "diastolic_bp must be lower than systolic_bp (values may be swapped)"})

    return {"valid": not issues, "issues": issues}
