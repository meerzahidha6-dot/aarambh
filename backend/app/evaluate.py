"""Safety-first evaluation: emergency recall, under-triage, weighted score, abstention, latency.

ASSUMPTION: the brief's exact weighted-score formula is not reproduced here. This
uses cost = 20 per under-triaged emergency, |level error| otherwise; swap in the
official formula when you have it.
"""
from __future__ import annotations

import time

import pandas as pd

from .pipeline import triage

UNDER_TRIAGE_PENALTY = 20


def evaluate(df: pd.DataFrame, bundle, protocol=None) -> dict:
    n = len(df)
    emergencies = under = abstained = caught = 0
    cost = 0.0
    latencies = []
    for rec in df.to_dict("records"):
        true = int(rec["triage_level"])
        t0 = time.perf_counter()
        res = triage(rec, bundle, protocol)
        latencies.append(time.perf_counter() - t0)
        is_em = true <= 2
        emergencies += is_em
        if res["status"] == "cannot_assess":
            abstained += 1
            # Abstaining routes the case to a nurse; escalated ones count as caught.
            caught += int(is_em and res["escalate"])
            continue
        pred = res["priority"]
        if is_em and pred > 2:
            under += 1
            cost += UNDER_TRIAGE_PENALTY
        else:
            cost += abs(pred - true)
        caught += int(is_em and pred <= 2)
    return {
        "cases": n,
        "emergency_recall": round(caught / emergencies, 4) if emergencies else None,
        "under_triage_count": under,
        "weighted_cost_per_case": round(cost / n, 4),
        "abstention_rate": round(abstained / n, 4),
        "mean_latency_ms": round(1000 * sum(latencies) / n, 2),
    }
