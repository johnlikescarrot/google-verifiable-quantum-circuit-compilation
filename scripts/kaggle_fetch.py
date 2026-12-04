#!/usr/bin/env python3
"""Kaggle side of the pipeline: list the top-scoring public notebooks, pull their
outputs (submission.zip with the actual circuits), and optionally submit.

Why a separate script: Kaggle needs credentials.  The repository has none (the
agent cannot create them), so every function here degrades gracefully and the
caller decides.  When the repository owner adds `KAGGLE_USERNAME` + `KAGGLE_KEY`
(or a `KGAT_` token) as Actions secrets, `scripts/kaggle.yml` runs this
automatically and the whole pipeline becomes hands-off.

Commands
--------
    python scripts/kaggle_fetch.py whoami
    python scripts/kaggle_fetch.py list-top --n 10 [--out data/manifests/top_notebooks.json]
    python scripts/kaggle_fetch.py pull TOP10 [--dest data/assets/kaggle_outputs]
    python scripts/kaggle_fetch.py data   [--dest data/comp]     # competition bundle
    python scripts/kaggle_fetch.py submit submission.zip -m "msg"
    python scripts/kaggle_fetch.py scores

`list-top` mirrors the URL
  .../code?competitionId=161954&sortBy=scoreDescending&excludeNonAccessedDatasources=true
by using the authenticated API (`kaggle kernels list --competition ... --sort-by
scoreDescending`), which returns the same ordering without scraping.
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
COMP = "google-verifiable-quantum-circuit-compilation"
COMP_ID = 161954


def have_creds() -> bool:
    if os.environ.get("KAGGLE_USERNAME") and os.environ.get("KAGGLE_KEY"):
        return True
    if os.environ.get("KAGGLE_API_TOKEN"):
        return True
    return (Path.home() / ".kaggle" / "kaggle.json").exists() or \
           (Path.home() / ".kaggle" / "access_token").exists()


def kaggle(*args: str, check: bool = True) -> subprocess.CompletedProcess:
    cmd = [sys.executable, "-m", "kaggle", *args]
    print("+", " ".join(cmd), flush=True)
    return subprocess.run(cmd, capture_output=True, text=True, check=False)


def need_creds(what: str) -> None:
    if not have_creds():
        print(json.dumps({
            "status": "NO_CREDENTIALS",
            "needed": ["KAGGLE_USERNAME", "KAGGLE_KEY"] ,
            "what": what,
            "hint": "Add them as repository secrets; see docs/KAGGLE_ACCESS.md",
        }, indent=2))
        raise SystemExit(3)


def whoami() -> int:
    if not have_creds():
        print(json.dumps({"status": "NO_CREDENTIALS"}, indent=2))
        return 3
    p = kaggle("config", "view")
    print(p.stdout or p.stderr)
    return 0


def list_top(n: int, out: str) -> int:
    need_creds("list public notebooks")
    p = kaggle("kernels", "list", "--competition", COMP, "--sort-by", "scoreDescending",
               "--page-size", str(max(n, 20)), "--csv")
    if p.returncode != 0:
        print(p.stderr[-2000:], file=sys.stderr)
        return p.returncode
    import csv
    import io
    rows = list(csv.DictReader(io.StringIO(p.stdout)))
    # the CSV has: ref,title,author,lastRunTime,totalVotes,score
    top = rows[:n]
    doc = {"competition": COMP, "competition_id": COMP_ID, "order": "scoreDescending",
           "count": len(top), "notebooks": top}
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    Path(out).write_text(json.dumps(doc, indent=2) + "\n")
    for r in top:
        print(f"  {r.get('score') or r.get('Score'):>12}  {r.get('ref') or r.get('Ref')}")
    print(f"-> {out}")
    return 0


def pull(top_json: str, dest: str) -> int:
    need_creds("pull notebook outputs")
    doc = json.loads(Path(top_json).read_text())
    destp = Path(dest)
    destp.mkdir(parents=True, exist_ok=True)
    got = []
    for r in doc["notebooks"]:
        ref = r.get("ref") or r.get("Ref")
        safe = ref.replace("/", "__")
        outdir = destp / safe
        if (outdir / "submission.zip").exists():
            got.append({"ref": ref, "status": "cached"})
            continue
        outdir.mkdir(parents=True, exist_ok=True)
        p = kaggle("kernels", "output", ref, "-p", str(outdir))
        got.append({"ref": ref, "rc": p.returncode,
                    "files": sorted(x.name for x in outdir.rglob("*") if x.is_file())[:20]})
        print(json.dumps(got[-1])[:400], flush=True)
    (destp / "pull_report.json").write_text(json.dumps(got, indent=2) + "\n")
    ok = sum(1 for g in got if g.get("rc", 0) == 0)
    print(f"pulled {ok}/{len(got)} notebook outputs -> {destp}")
    return 0 if ok else 1


def download_data(dest: str) -> int:
    need_creds("download competition data")
    destp = Path(dest)
    destp.mkdir(parents=True, exist_ok=True)
    p = kaggle("competitions", "download", "-c", COMP, "-p", str(destp))
    if p.returncode != 0:
        print(p.stderr[-2000:], file=sys.stderr)
        return p.returncode
    for z in destp.glob("*.zip"):
        shutil.unpack_archive(str(z), str(destp))
    xz = destp / "sample_submission" / "dqi.kmb.xz"
    if xz.exists():
        with xz.open("rb") as fin, (xz.with_suffix("")).open("wb") as fout:
            subprocess.run(["xz", "-dc"], stdin=fin, stdout=fout, check=True)
    print(f"competition data -> {destp}")
    return 0


def submit(zip_path: str, message: str) -> int:
    need_creds("submit")
    p = kaggle("competitions", "submit", "-c", COMP, "-f", zip_path, "-m", message)
    print(p.stdout or p.stderr)
    return p.returncode


def scores() -> int:
    need_creds("list submissions")
    p = kaggle("competitions", "submissions", "-c", COMP, "--csv")
    print(p.stdout or p.stderr)
    return p.returncode


def main() -> int:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("whoami")
    lt = sub.add_parser("list-top")
    lt.add_argument("--n", type=int, default=10)
    lt.add_argument("--out", default="data/manifests/top_notebooks.json")
    pl = sub.add_parser("pull")
    pl.add_argument("top_json")
    pl.add_argument("--dest", default="data/assets/kaggle_outputs")
    dl = sub.add_parser("data")
    dl.add_argument("--dest", default="data/comp")
    sb = sub.add_parser("submit")
    sb.add_argument("zip")
    sb.add_argument("-m", "--message", default="agent submission")
    sub.add_parser("scores")
    a = ap.parse_args()

    if a.cmd == "whoami":  return whoami()
    if a.cmd == "list-top": return list_top(a.n, a.out)
    if a.cmd == "pull":     return pull(a.top_json, a.dest)
    if a.cmd == "data":     return download_data(a.dest)
    if a.cmd == "submit":   return submit(a.zip, a.message)
    if a.cmd == "scores":   return scores()
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
