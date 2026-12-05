import { useState } from "react";

const FIELDS = [
  ["age", "Age (years)"],
  ["heart_rate", "Heart rate (bpm)"],
  ["systolic_bp", "Systolic BP (mmHg)"],
  ["diastolic_bp", "Diastolic BP (mmHg)"],
  ["resp_rate", "Resp. rate (/min)"],
  ["temp_c", "Temperature (°C)"],
  ["spo2", "SpO₂ (%)"],
];
const LEVEL_NAMES = { 1: "Immediate", 2: "Very urgent", 3: "Urgent", 4: "Less urgent", 5: "Non-urgent" };
const empty = Object.fromEntries([...FIELDS.map(([k]) => [k, ""]), ["complaint", ""]]);

export default function App() {
  const [form, setForm] = useState(empty);
  const [result, setResult] = useState(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [logged, setLogged] = useState("");
  const [override, setOverride] = useState(3);

  const set = (k) => (e) => setForm({ ...form, [k]: e.target.value });

  async function submit(e) {
    e.preventDefault();
    setBusy(true); setError(""); setLogged("");
    const body = Object.fromEntries(
      Object.entries(form).map(([k, v]) => [k, k === "complaint" ? v : v === "" ? null : Number(v)])
    );
    try {
      const r = await fetch("/api/triage", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });
      if (!r.ok) throw new Error(`Server returned ${r.status}`);
      setResult(await r.json());
    } catch (err) {
      setError(err.message); setResult(null);
    } finally { setBusy(false); }
  }

  async function nurseAction(action) {
    const r = await fetch("/api/nurse-action", {
      method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ audit_id: result.audit_id, action, final_priority: action === "confirm" ? result.priority : Number(override) }),
    });
    setLogged(r.ok ? `Nurse ${action === "confirm" ? "confirmation" : "override"} logged.` : "Could not log action.");
  }

  const ok = result?.status === "ok";
  return (
    <main>
      <header>
        <h1>AARAMBH <span>OPD triage decision support</span></h1>
        <p>Suggestion only. The nurse makes the final decision.</p>
      </header>

      <div className="grid">
        <form onSubmit={submit} className="card">
          <h2>Intake</h2>
          <div className="fields">
            {FIELDS.map(([k, label]) => (
              <label key={k}>{label}
                <input type="number" step="any" value={form[k]} onChange={set(k)} />
              </label>
            ))}
          </div>
          <label>Complaint (English / Hindi-English)
            <textarea rows={3} value={form.complaint} onChange={set("complaint")} placeholder="e.g. seene mein dard since morning" />
          </label>
          <button disabled={busy}>{busy ? "Assessing…" : "Get suggestion"}</button>
          {error && <p className="err">{error}</p>}
        </form>

        <section className="card">
          <h2>Suggestion</h2>
          {!result && <p className="muted">Enter the intake and press “Get suggestion”.</p>}
          {result && (
            <>
              <div className={`badge ${ok ? `p${result.priority}` : "na"}`}>
                {ok ? `Priority ${result.priority} — ${LEVEL_NAMES[result.priority]}` : "Cannot assess"}
              </div>
              <p>{result.message}</p>
              {result.department && <p><b>Suggested department:</b> {result.department}</p>}
              {result.escalate && <p className="warn">⚠ Escalate for immediate nurse review</p>}
              {result.issues.length > 0 && (<><h3>Data problems</h3><ul>{result.issues.map((i, n) => <li key={n}>{i.message}</li>)}</ul></>)}
              {result.red_flags.length > 0 && (<><h3>Red flags</h3><ul>{result.red_flags.map((f) => <li key={f}>{f}</li>)}</ul></>)}
              {result.explanation.length > 0 && (<><h3>Why (top features)</h3><ul>{result.explanation.map((x) => <li key={x.feature}>{x.feature} <em>({x.weight})</em></li>)}</ul></>)}
              <p className="muted">Latency {result.latency_ms} ms{result.confidence != null && ` · model confidence ${(result.confidence * 100).toFixed(0)}%`}</p>

              {result.audit_id && (
                <div className="actions">
                  {ok && <button onClick={() => nurseAction("confirm")}>Confirm</button>}
                  <select value={override} onChange={(e) => setOverride(e.target.value)}>
                    {[1, 2, 3, 4, 5].map((n) => <option key={n} value={n}>{n} — {LEVEL_NAMES[n]}</option>)}
                  </select>
                  <button className="secondary" onClick={() => nurseAction("override")}>Override</button>
                  {logged && <span className="muted">{logged}</span>}
                </div>
              )}
            </>
          )}
        </section>
      </div>
    </main>
  );
}
