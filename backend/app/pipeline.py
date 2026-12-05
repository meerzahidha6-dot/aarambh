"""End-to-end triage: validate -> safety gate -> model -> abstain / escalate -> audit.

Rules of the road
  * Invalid data is never scored silently; it returns "Cannot assess".
  * Safety rules run before ML and can only escalate.
  * Low confidence, or a model that contradicts a rule by a wide margin, abstains.
  * The output is a SUGGESTION; the nurse confirms or overrides.
"""
from __future__ import annotations

import time

from . import audit, model as model_mod, rules, validation

CANNOT_ASSESS = "Cannot assess — verify vitals / nurse review"


def _result(status, **kw) -> dict:
    base = {"status": status, "priority": None, "department": None, "confidence": None,
            "red_flags": [], "explanation": [], "issues": [], "message": "",
            "escalate": False, "needs_nurse_review": True}
    base.update(kw)
    return base


def triage(record: dict, bundle: dict | None = None, protocol: dict | None = None,
           audit_path: str | None = None) -> dict:
    t0 = time.perf_counter()
    protocol = protocol or rules.load_protocol()
    cfg = protocol["model"]

    check = validation.validate(record)
    if not check["valid"]:
        # Only complaint red flags are safe to evaluate when vitals are unreliable.
        gate = rules.evaluate(record, protocol, include_vitals=False)
        res = _result("cannot_assess", issues=check["issues"], message=CANNOT_ASSESS,
                      red_flags=[h["flag"] for h in gate["hits"]],
                      escalate=gate["level"] is not None and gate["level"] <= 2,
                      department=gate["department"])
    else:
        gate = rules.evaluate(record, protocol)
        flags = [h["flag"] for h in gate["hits"]]
        pred = model_mod.predict(bundle, record) if bundle else None

        if pred is None:
            if gate["level"] is None:
                res = _result("cannot_assess", message="Cannot assess — model unavailable and no safety rule triggered")
            else:
                res = _result("ok", priority=gate["level"], department=gate["department"] or "General OPD",
                              red_flags=flags, escalate=gate["level"] <= 2,
                              message="Escalated by safety rule (model unavailable)")
        else:
            explanation = pred["top_features"]
            if gate["level"] is None and pred["confidence"] < cfg["abstain_below"]:
                res = _result("cannot_assess", confidence=pred["confidence"], explanation=explanation,
                              message="Cannot assess — model confidence too low; nurse review")
            elif gate["level"] is not None and pred["level"] - gate["level"] >= cfg["conflict_gap"]:
                res = _result("cannot_assess", confidence=pred["confidence"], red_flags=flags,
                              explanation=explanation, escalate=gate["level"] <= 2,
                              message="Cannot assess — safety rule and model disagree; nurse review")
            else:
                level = min(pred["level"], gate["level"] or 9)
                res = _result("ok", priority=level, confidence=pred["confidence"],
                              department=gate["department"] or pred["department"],
                              red_flags=flags, explanation=explanation, escalate=level <= 2,
                              message="Suggestion only — nurse confirms or overrides")

    res["latency_ms"] = round((time.perf_counter() - t0) * 1000, 2)
    if audit_path:
        res["audit_id"] = audit.log_suggestion(audit_path, record, res)
    return res
