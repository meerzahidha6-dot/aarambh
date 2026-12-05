"""Interpretable baseline: TF-IDF on the complaint + scaled vitals -> logistic regression.

Logistic regression is used on purpose: every prediction can be explained by
the features that pushed it, which is what a nurse needs to see.
"""
from __future__ import annotations

import joblib
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

from .text import normalize_text
from .validation import NUMERIC

TEXT_COL = "complaint"


def _make_pipeline(target_kind: str) -> Pipeline:
    features = ColumnTransformer([
        ("vitals", StandardScaler(), NUMERIC),
        ("text", TfidfVectorizer(preprocessor=normalize_text, ngram_range=(1, 2), min_df=1), TEXT_COL),
    ])
    clf = LogisticRegression(max_iter=2000, class_weight="balanced" if target_kind == "level" else None)
    return Pipeline([("features", features), ("clf", clf)])


def train(df: pd.DataFrame) -> dict:
    """df needs NUMERIC columns, `complaint`, `triage_level`, `department`."""
    X = df[NUMERIC + [TEXT_COL]]
    level_model = _make_pipeline("level").fit(X, df["triage_level"].astype(int))
    dept_model = _make_pipeline("dept").fit(X, df["department"].astype(str))
    return {"level": level_model, "department": dept_model}


def save(bundle: dict, path: str) -> None:
    joblib.dump(bundle, path)


def load(path: str) -> dict:
    return joblib.load(path)


def _row(record: dict) -> pd.DataFrame:
    return pd.DataFrame([{**{k: float(record[k]) for k in NUMERIC}, TEXT_COL: record.get(TEXT_COL, "")}])


def predict(bundle: dict, record: dict, top_k: int = 4) -> dict:
    """Return level, confidence, department and the top features behind the level."""
    X = _row(record)
    pipe = bundle["level"]
    proba = pipe.predict_proba(X)[0]
    classes = list(pipe.named_steps["clf"].classes_)
    idx = int(np.argmax(proba))
    level = int(classes[idx])

    # Explanation: contribution = standardised feature value * class coefficient.
    feats = pipe.named_steps["features"]
    names = feats.get_feature_names_out()
    x = feats.transform(X)
    x = x.toarray()[0] if hasattr(x, "toarray") else np.asarray(x)[0]
    coef = pipe.named_steps["clf"].coef_
    contrib = x * (coef[idx] if coef.shape[0] > 1 else (coef[0] if idx == 1 else -coef[0]))
    order = np.argsort(contrib)[::-1][:top_k]
    top = [{"feature": str(names[i]).split("__", 1)[-1], "weight": round(float(contrib[i]), 3)}
           for i in order if contrib[i] > 0]

    dept = str(bundle["department"].predict(X)[0])
    return {"level": level, "confidence": float(proba[idx]),
            "probabilities": {int(c): round(float(p), 3) for c, p in zip(classes, proba)},
            "department": dept, "top_features": top}
