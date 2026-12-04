#!/usr/bin/env python3
"""Submit submission.zip to Kaggle and poll until scored. Runs in GitHub Actions.
Config comes from triggers/submit.json: {"file": "submission/submission.zip", "message": "...", "poll_minutes": 100}
"""
import csv
import io
import json
import os
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

COMP = "google-verifiable-quantum-circuit-compilation"
ROOT = Path(__file__).resolve().parents[1]


def run(cmd, timeout=900):
    print("+ " + " ".join(str(c) for c in cmd), flush=True)
    r = subprocess.run([str(c) for c in cmd], capture_output=True, text=True, timeout=timeout)
    print(r.stdout[:6000], flush=True)
    if r.returncode != 0:
        print("STDERR: " + r.stderr[:6000], flush=True)
    return r


def submissions():
    r = run(["kaggle", "competitions", "submissions", "-c", COMP, "-v"])
    if r.returncode != 0:
        return []
    return list(csv.DictReader(io.StringIO(r.stdout)))


def main():
    trig = json.loads((ROOT / "triggers" / "submit.json").read_text())
    f = ROOT / trig.get("file", "submission/submission.zip")
    msg = trig.get("message", "automated submission")
    poll_min = float(trig.get("poll_minutes", 100))
    if not f.exists():
        print(f"ERROR: {f} missing", flush=True)
        sys.exit(1)
    print(f"Submitting {f} ({f.stat().st_size/1e6:.2f} MB): {msg}", flush=True)

    before = {s.get("fileName", "") + "|" + s.get("date", "") for s in submissions()}
    r = run(["kaggle", "competitions", "submit", "-c", COMP, "-f", f, "-m", msg])
    results_dir = ROOT / "results"
    results_dir.mkdir(exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    rec = {"time": stamp, "file": str(f.relative_to(ROOT)), "message": msg,
           "submit_ok": r.returncode == 0, "submit_stdout": r.stdout[:2000], "submit_stderr": r.stderr[:2000]}
    if r.returncode != 0:
        (results_dir / f"submission_{stamp}.json").write_text(json.dumps(rec, indent=2))
        sys.exit(1)

    deadline = time.time() + poll_min * 60
    scored = None
    while time.time() < deadline:
        time.sleep(90)
        subs = submissions()
        new = [s for s in subs if (s.get("fileName", "") + "|" + s.get("date", "")) not in before]
        cand = new or subs[:1]
        for s in cand:
            status = (s.get("status") or "").lower()
            score = s.get("publicScore") or ""
            print(f"poll: {s.get('date')} status={status} score={score!r}", flush=True)
            if score.strip():
                scored = s
                break
            if status in ("error", "cancelled"):
                scored = s
                break
        if scored:
            break
    rec["result"] = scored
    rec["all_submissions_head"] = submissions()[:8]
    (results_dir / f"submission_{stamp}.json").write_text(json.dumps(rec, indent=2))
    if scored:
        print("SCORED: " + json.dumps(scored), flush=True)
    else:
        print("Poll window ended without score; check results later.", flush=True)


if __name__ == "__main__":
    main()
