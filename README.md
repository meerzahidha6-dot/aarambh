# AARAMBH — nurse-in-the-loop OPD triage assistant (HC-01)

Prototype of the workflow in the Infosys hackathon deck:

```
intake -> validate -> safety gate (rules, before ML) -> interpretable model
       -> abstain on uncertainty/conflict -> nurse confirms or overrides -> audit log
```

| Layer | Stack |
|---|---|
| UI | React + Vite |
| API | Python, FastAPI |
| Data | Pandas |
| Model | Scikit-learn (TF-IDF + logistic regression, explainable) |
| Text | Lightweight code-mixed normalisation (`app/text.py`) |
| Safety | Rules in `config/protocol.json`, JSONL audit log, evaluation metrics |

## Run it

```bash
# backend
cd backend
pip install -r requirements.txt
python -m pytest -q              # core logic tests
python -m app.train              # trains on synthetic data, prints safety metrics
uvicorn app.main:app --reload --port 8000

# frontend (second terminal)
cd frontend
npm install
npm run dev                      # http://localhost:5173
```

Use the real HC-01 data with `python -m app.train --data hc01.csv`
(columns: age, heart_rate, systolic_bp, diastolic_bp, resp_rate, temp_c, spo2,
complaint, triage_level, department). Rename columns in the CSV or in
`validation.py` if the supplied file differs.

## API

- `POST /triage` — body: the eight intake fields (any may be null; problems are returned as data).
- `POST /nurse-action` — `{audit_id, action: "confirm"|"override", final_priority, note}`.
- `GET /health`.

## Design rules (match the deck)

1. Invalid or missing data returns **Cannot assess**, never a silent score (e.g. BP = 0).
2. Safety rules run **before** ML and can only escalate priority.
3. Low model confidence, or a model that disagrees with a rule by 2+ levels, abstains.
4. Output is a suggestion; every suggestion and nurse action is appended to `logs/audit.jsonl`.

## Honest limitations

- `config/protocol.json` thresholds are **illustrative placeholders**. Replace them with the
  supplied rubric or a clinician-approved protocol before any real use.
- The bundled training data is **synthetic** and labels come from a toy score. Do not report
  its metrics as clinical validation; do not claim real-patient validation.
- `app/evaluate.py` uses an assumed cost (20 per under-triaged emergency). Swap in the
  brief's exact weighted-score formula.
- No autonomous diagnosis or treatment recommendation.
