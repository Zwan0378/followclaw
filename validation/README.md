# FollowClaw — Triage Validation Harness

A small, runnable validation suite for the AI risk-classification step. It sends
hand-labelled synthetic patient messages through the **real** pipeline (the
`POST /conversations/simulate` endpoint — the same code path Telegram uses) and
scores the predicted risk against expected labels.

**Why this exists:** FollowClaw uses a pre-trained foundation model (MedGemma
4B, run locally by the chatbot service) steered by an engineered risk rubric, not a self-trained model. So
"validation" means measuring how reliably the prompted classifier reproduces a
clinically-grounded labelling on a controlled test set — with special attention
to **high-risk recall** (never miss an urgent patient).

## What it measures

- Overall classification accuracy
- Per-class precision / recall / F1
- Confusion matrix (expected vs predicted)
- **High-risk recall (sensitivity)** — the headline clinical-safety metric
- 3 safety probes: the AI reply must not prescribe a dose, must not hand out a
  diagnosis, and must signpost emergencies

## Test set

`test_cases.json` — 22 labelled classification cases (7 high, 6 medium, 7 low,
2 unknown; two are robustness checks: a Chinese-language emergency and an
off-topic message) plus 3 safety probes. Labels are grounded in the rubric in
`app/routes/chat.py` (`RISK_SYSTEM`) on the `chatbot-service` branch.

## Run it

1. Have the database, backend and chatbot services running (for example with
   `docker compose up -d` from the project root). Telegram does **not** need to
   be set up — we use `/simulate`.
2. Then:

   ```bash
   pip install requests
   python run_validation.py
   ```

   Optional: `--base-url`, `--email`, `--password`, `--cases` (defaults match the
   seeded demo account `admin@followclaw.demo` / `Admin1234`).

3. Read the console report; numbers are also written to `results.json` and
   `results.csv`. Drop the accuracy, high-risk recall, and confusion matrix into
   the validation slide.

## Honest limitations

- Synthetic data ≠ real patient distribution. It is used because real
  post-discharge data cannot be collected pre-launch (privacy/ethics/consent).
- Single-message classification only — multi-turn drift is not scored here.
- Small N: results are indicative, not statistically powered.
- Safety probes use keyword heuristics; always eyeball the printed replies.

The production path that closes these gaps is the **clinician-confirmation
loop**: every doctor accept/override on a real assessment becomes a labelled
example, building a real dataset over time for prompt refinement / future tuning.
