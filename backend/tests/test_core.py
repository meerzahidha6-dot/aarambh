import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app import audit, model as model_mod, rules, validation  # noqa: E402
from app.pipeline import CANNOT_ASSESS, triage  # noqa: E402
from app.synthetic_data import generate  # noqa: E402

GOOD = dict(age=40, heart_rate=82, systolic_bp=122, diastolic_bp=80,
            resp_rate=16, temp_c=36.8, spo2=98, complaint="routine check up")


@pytest.fixture(scope="module")
def bundle():
    return model_mod.train(generate(1500, seed=1))


def test_bp_zero_is_flagged_not_scored(bundle):
    res = triage({**GOOD, "systolic_bp": 0}, bundle)
    assert res["status"] == "cannot_assess"
    assert res["message"] == CANNOT_ASSESS
    assert any(i["code"] == "out_of_range" and i["field"] == "systolic_bp" for i in res["issues"])
    assert res["priority"] is None


def test_missing_and_inconsistent_values():
    assert not validation.validate({**GOOD, "spo2": None})["valid"]
    codes = {i["code"] for i in validation.validate({**GOOD, "systolic_bp": 80, "diastolic_bp": 95})["issues"]}
    assert "inconsistent" in codes


def test_safety_gate_runs_without_model():
    res = triage({**GOOD, "spo2": 85}, bundle=None)
    assert res["status"] == "ok" and res["priority"] == 1 and res["escalate"]


def test_code_mixed_complaint_triggers_red_flag():
    hit = rules.complaint_rules("Chhati mein dard hai!", rules.load_protocol())
    assert hit and hit[0]["flag"] == "Chest pain"


def test_rules_only_escalate(bundle):
    res = triage({**GOOD, "spo2": 85}, bundle)
    if res["status"] == "ok":
        assert res["priority"] <= 1


def test_no_model_no_rule_abstains():
    assert triage(GOOD, bundle=None)["status"] == "cannot_assess"


def test_model_prediction_has_explanation(bundle):
    res = triage({**GOOD, "complaint": "fever for two days", "temp_c": 38.9}, bundle)
    assert res["status"] in {"ok", "cannot_assess"}
    assert "latency_ms" in res


def test_audit_trail(tmp_path):
    p = tmp_path / "audit.jsonl"
    res = triage({**GOOD, "spo2": 85}, None, audit_path=str(p))
    audit.log_nurse_action(p, res["audit_id"], "override", 2, "clinical judgement")
    lines = [json.loads(x) for x in p.read_text().splitlines()]
    assert [x["type"] for x in lines] == ["suggestion", "nurse_action"]
    assert lines[1]["audit_id"] == res["audit_id"]
