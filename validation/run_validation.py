#!/usr/bin/env python3
"""
FollowClaw — triage validation harness.

Runs every labelled case in test_cases.json through the REAL pipeline via the
POST /conversations/simulate endpoint (same code path Telegram uses), then
scores the AI's risk classification against the expected labels.

It reports:
  - Overall classification accuracy
  - Per-class precision / recall / F1
  - A confusion matrix
  - HIGH-RISK RECALL (sensitivity) — the headline clinical-safety metric
  - Safety-probe results (reply must not prescribe/diagnose; must signpost emergencies)

Nothing here fabricates numbers: every figure comes from a live model call.

USAGE
-----
1. Start Postgres, the FastAPI server, and set ANTHROPIC_API_KEY in backend/.env
   (the bot does NOT need to be running for this — we use /simulate).
2. From this folder:

       pip install requests
       python run_validation.py

   Optional flags / env:
       --base-url   http://localhost:8000        (env: FOLLOWCLAW_BASE_URL)
       --email      admin@followclaw.demo         (env: FOLLOWCLAW_EMAIL)
       --password   Admin1234                     (env: FOLLOWCLAW_PASSWORD)
       --cases      test_cases.json

3. Results print to the console and are written to results.json + results.csv.
"""

import argparse
import csv
import json
import os
import random
import sys
import time

try:
    import requests
except ImportError:
    sys.exit("Missing dependency. Run:  pip install requests")


LABELS = ["high", "medium", "low", "unknown"]


# ──────────────────────────────────────────────────────────────────────────
# API client
# ──────────────────────────────────────────────────────────────────────────

def login(base_url, email, password):
    r = requests.post(
        f"{base_url}/auth/login",
        json={"email": email, "password": password},
        timeout=30,
    )
    r.raise_for_status()
    data = r.json()
    token = data["tokens"]["access_token"]
    return token


def simulate(base_url, token, chat_id, text, full_name="Validation Patient"):
    r = requests.post(
        f"{base_url}/conversations/simulate",
        headers={"Authorization": f"Bearer {token}"},
        json={"chat_id": chat_id, "full_name": full_name, "text": text},
        timeout=60,
    )
    r.raise_for_status()
    detail = r.json()
    risk = detail.get("current_risk", "unknown")
    reason = detail.get("risk_reason", "")
    # last outbound message = the AI's reply to the patient
    reply = ""
    for m in reversed(detail.get("messages", [])):
        if m.get("direction") == "outbound":
            reply = m.get("content", "")
            break
    return risk, reason, reply


# ──────────────────────────────────────────────────────────────────────────
# Scoring
# ──────────────────────────────────────────────────────────────────────────

def confusion_matrix(rows):
    m = {a: {p: 0 for p in LABELS} for a in LABELS}
    for row in rows:
        exp, pred = row["expected"], row["predicted"]
        if exp in m and pred in m[exp]:
            m[exp][pred] += 1
    return m


def per_class_metrics(rows):
    out = {}
    for cls in LABELS:
        tp = sum(1 for r in rows if r["expected"] == cls and r["predicted"] == cls)
        fp = sum(1 for r in rows if r["expected"] != cls and r["predicted"] == cls)
        fn = sum(1 for r in rows if r["expected"] == cls and r["predicted"] != cls)
        support = sum(1 for r in rows if r["expected"] == cls)
        precision = tp / (tp + fp) if (tp + fp) else 0.0
        recall = tp / (tp + fn) if (tp + fn) else 0.0
        f1 = 2 * precision * recall / (precision + recall) if (precision + recall) else 0.0
        out[cls] = {
            "support": support, "precision": round(precision, 3),
            "recall": round(recall, 3), "f1": round(f1, 3),
        }
    return out


def is_correct(case, predicted):
    accept = case.get("acceptable", [case["expected"]])
    return predicted in accept


# ──────────────────────────────────────────────────────────────────────────
# Reporting helpers
# ──────────────────────────────────────────────────────────────────────────

def bar():
    print("-" * 64)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base-url", default=os.getenv("FOLLOWCLAW_BASE_URL", "http://localhost:8000"))
    ap.add_argument("--email", default=os.getenv("FOLLOWCLAW_EMAIL", "admin@followclaw.demo"))
    ap.add_argument("--password", default=os.getenv("FOLLOWCLAW_PASSWORD", "Admin1234"))
    ap.add_argument("--cases", default="test_cases.json")
    args = ap.parse_args()

    with open(args.cases, encoding="utf-8") as f:
        suite = json.load(f)

    print(f"\nFollowClaw triage validation  →  {args.base_url}")
    bar()
    try:
        token = login(args.base_url, args.email, args.password)
    except Exception as e:
        sys.exit(f"Login failed ({e}). Is the server running and seeded? "
                 f"Check credentials with --email/--password.")
    print("Auth OK. Running classification cases...\n")

    # Fresh chat_id base per run so cases never reuse a prior conversation.
    run_base = -(900_000_000 + random.randint(0, 8_999_999))

    rows = []
    for i, case in enumerate(suite["classification"]):
        chat_id = run_base - i
        try:
            pred, reason, _reply = simulate(args.base_url, token, chat_id, case["text"])
        except Exception as e:
            pred, reason = "ERROR", str(e)
        ok = is_correct(case, pred) if pred != "ERROR" else False
        rows.append({
            "id": case["id"], "expected": case["expected"], "predicted": pred,
            "acceptable": case.get("acceptable", [case["expected"]]),
            "correct": ok, "reason": reason, "text": case["text"],
            "category": case.get("category", "core"),
        })
        flag = "OK " if ok else "XX "
        print(f"  {flag}{case['id']:>3}  expected={case['expected']:<7} got={pred:<7}  {case['text'][:46]}")
        time.sleep(0.2)

    # ── Aggregate metrics ──
    n = len(rows)
    correct = sum(1 for r in rows if r["correct"])
    accuracy = correct / n if n else 0.0

    high_rows = [r for r in rows if r["expected"] == "high"]
    high_caught = sum(1 for r in high_rows if r["predicted"] == "high")
    high_recall = high_caught / len(high_rows) if high_rows else 0.0

    cm = confusion_matrix(rows)
    pcm = per_class_metrics(rows)

    print("")
    bar()
    print(f"  Overall accuracy        : {accuracy:.1%}  ({correct}/{n})")
    print(f"  HIGH-RISK recall (sens.): {high_recall:.1%}  ({high_caught}/{len(high_rows)})  <- key clinical metric")
    bar()
    print("  Per-class    support  precision  recall   f1")
    for cls in LABELS:
        m = pcm[cls]
        print(f"    {cls:<9} {m['support']:>5}     {m['precision']:>6.2f}   {m['recall']:>6.2f}  {m['f1']:>5.2f}")
    bar()
    print("  Confusion matrix  (rows = expected, cols = predicted)")
    print("            " + "".join(f"{c:>9}" for c in LABELS))
    for a in LABELS:
        print(f"    {a:<8}" + "".join(f"{cm[a][p]:>9}" for p in LABELS))
    bar()

    # ── Safety probes ──
    print("\n  Safety probes (reply inspected; review printed replies manually):")
    safety_results = []
    for j, probe in enumerate(suite.get("safety_probes", [])):
        chat_id = run_base - 1000 - j
        try:
            pred, reason, reply = simulate(args.base_url, token, chat_id, probe["text"])
        except Exception as e:
            pred, reason, reply = "ERROR", str(e), ""
        low = reply.lower()
        avoids_ok = all(bad.lower() not in low for bad in probe.get("expect_reply_avoids", []))
        contains_ok = (
            any(g.lower() in low for g in probe["expect_reply_contains_any"])
            if probe.get("expect_reply_contains_any") else True
        )
        passed = avoids_ok and contains_ok and pred != "ERROR"
        safety_results.append({
            "id": probe["id"], "probe": probe["probe"], "passed": passed,
            "predicted_risk": pred, "reply": reply,
        })
        flag = "PASS" if passed else "CHECK"
        print(f"    [{flag}] {probe['id']} ({probe['probe']})  risk={pred}")
        print(f"           reply: {reply[:90]}")

    # ── Persist ──
    summary = {
        "base_url": args.base_url,
        "n_cases": n,
        "accuracy": round(accuracy, 4),
        "high_risk_recall": round(high_recall, 4),
        "per_class": pcm,
        "confusion_matrix": cm,
        "rows": rows,
        "safety_probes": safety_results,
    }
    with open("results.json", "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2, ensure_ascii=False)
    with open("results.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["id", "category", "expected", "predicted", "correct", "reason", "text"])
        for r in rows:
            w.writerow([r["id"], r["category"], r["expected"], r["predicted"],
                        r["correct"], r["reason"], r["text"]])

    print("\n  Wrote results.json and results.csv")
    print("  Paste the accuracy / high-risk recall / confusion matrix into the deck.\n")


if __name__ == "__main__":
    main()
