"""Train and evaluate the baseline.

    python -m app.train                       # synthetic stand-in data
    python -m app.train --data hc01.csv       # real HC-01 CSV (same column names)
"""
import argparse

import pandas as pd
from sklearn.model_selection import train_test_split

from . import model as model_mod
from .evaluate import evaluate
from .synthetic_data import generate


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", help="CSV with vitals, complaint, triage_level, department")
    ap.add_argument("--out", default="models/triage.joblib")
    args = ap.parse_args()

    df = pd.read_csv(args.data) if args.data else generate()
    train_df, test_df = train_test_split(df, test_size=0.2, random_state=42, stratify=df["triage_level"])
    bundle = model_mod.train(train_df)
    model_mod.save(bundle, args.out)
    print(f"saved {args.out}")
    print(evaluate(test_df.head(500), bundle))


if __name__ == "__main__":
    main()
