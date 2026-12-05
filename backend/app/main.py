"""FastAPI service.  Run:  uvicorn app.main:app --reload --port 8000"""
import os
from pathlib import Path
from typing import Literal, Optional

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from . import audit, model as model_mod, rules
from .pipeline import triage

MODEL_PATH = os.getenv("AARAMBH_MODEL", "models/triage.joblib")
AUDIT_PATH = os.getenv("AARAMBH_AUDIT", "logs/audit.jsonl")

app = FastAPI(title="AARAMBH triage decision support", version="0.1.0")
app.add_middleware(CORSMiddleware, allow_origins=["http://localhost:5173"],
                   allow_methods=["*"], allow_headers=["*"])

PROTOCOL = rules.load_protocol()
BUNDLE = model_mod.load(MODEL_PATH) if Path(MODEL_PATH).exists() else None


class Intake(BaseModel):
    # Everything is Optional/loose on purpose: validation.py reports problems as
    # data instead of the API rejecting the request with a bare 422.
    age: Optional[float] = None
    heart_rate: Optional[float] = None
    systolic_bp: Optional[float] = None
    diastolic_bp: Optional[float] = None
    resp_rate: Optional[float] = None
    temp_c: Optional[float] = None
    spo2: Optional[float] = None
    complaint: Optional[str] = None


class NurseAction(BaseModel):
    audit_id: str
    action: Literal["confirm", "override"]
    final_priority: Optional[int] = None
    note: str = ""


@app.get("/health")
def health():
    return {"ok": True, "model_loaded": BUNDLE is not None, "protocol_status": PROTOCOL["status"]}


@app.post("/triage")
def post_triage(body: Intake):
    return triage(body.model_dump(), BUNDLE, PROTOCOL, AUDIT_PATH)


@app.post("/nurse-action")
def post_nurse_action(body: NurseAction):
    audit.log_nurse_action(AUDIT_PATH, body.audit_id, body.action, body.final_priority, body.note)
    return {"logged": True}
