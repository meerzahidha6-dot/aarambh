"""Synthetic stand-in for the HC-01 dataset so the prototype trains end to end.

Replace with the real supplied CSV (see train.py --data). Labels here come from a
simple severity score and are NOT clinically validated.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

# category -> (phrases, department, severity points)
COMPLAINTS = {
    "cardiac":  (["chest pain since morning", "seene mein dard aur pasina", "chhati mein dard"], "Cardiology", 3),
    "breath":   (["breathless at rest", "saans phoolna", "difficulty breathing since night"], "Emergency", 3),
    "neuro":    (["one side weakness and slurred speech", "behosh ho gaya", "seizure at home"], "Neurology", 4),
    "fever":    (["fever for two days", "bukhar aur body pain", "fever with cough"], "General OPD", 1),
    "stomach":  (["pet dard and ulti", "stomach pain since evening", "loose motions"], "Gastroenterology", 1),
    "ortho":    (["knee pain after fall", "back pain for a week", "sar dard aur chakkar"], "Orthopedics", 0),
    "routine":  (["routine check up", "medicine refill", "cold and sore throat"], "General OPD", 0),
}


def generate(n: int = 3000, seed: int = 7) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    cats = list(COMPLAINTS)
    rows = []
    for _ in range(n):
        cat = cats[rng.choice(len(cats), p=[.08, .08, .04, .25, .15, .2, .2])]
        phrases, dept, pts = COMPLAINTS[cat]
        sick = rng.random() < (0.35 if pts >= 3 else 0.12)
        sbp = rng.normal(100 if sick else 125, 14)
        row = {
            "age": int(np.clip(rng.normal(45, 18), 1, 95)),
            "heart_rate": float(np.clip(rng.normal(115 if sick else 80, 16), 30, 200)),
            "systolic_bp": float(np.clip(sbp, 60, 220)),
            "diastolic_bp": float(np.clip(sbp - rng.normal(42, 6), 35, 130)),
            "resp_rate": float(np.clip(rng.normal(26 if sick else 16, 4), 6, 50)),
            "temp_c": float(np.clip(rng.normal(38.6 if cat == "fever" else 36.9, 0.6), 34, 42)),
            "spo2": float(np.clip(rng.normal(90 if sick else 97, 3), 70, 100)),
            "complaint": str(rng.choice(phrases)),
            "department": dept,
        }
        points = pts
        points += 3 if row["spo2"] < 90 else 0
        points += 3 if row["systolic_bp"] < 90 else 0
        points += 2 if row["heart_rate"] > 130 else 0
        points += 2 if row["resp_rate"] > 28 else 0
        points += 1 if row["temp_c"] > 39.5 else 0
        level = 1 if points >= 6 else 2 if points >= 4 else 3 if points >= 2 else 4 if points >= 1 else 5
        row["triage_level"] = level
        row["emergency"] = int(level <= 2)
        rows.append(row)
    return pd.DataFrame(rows)
