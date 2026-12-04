#!/usr/bin/env python3
"""Kaggle-side stages for the VQCC pipeline.

Every stage no-ops cleanly (exit 0, ``"status": "SKIPPED"``) when the two repository
secrets ``KAGGLE_USERNAME`` / ``KAGGLE_KEY`` are absent, so the workflow stays green
while the credentials are pending.

Stages
------
``probe``     authenticate and print who we are + whether the rules are accepted.
``harvest``   write the exact code-page ranking snapshot, then pull the top-N notebooks
              (source, metadata, output, log) with the Kaggle CLI, plus every output zip.
``analyze``   inventory + hash every harvested artifact, extract per-task circuits and
              verifier receipts, and emit ``reports/harvest.json``.
``submit``    submit a given ``submission.zip`` to the competition and poll the score.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import subprocess
import sys
import time
import zipfile
from pathlib import Path

COMPETITION = "google-verifiable-quantum-circuit-compilation"
COMPETITION_ID = "161954"
CODE_URL = (
    f"https://www.kaggle.com/competitions/{COMPETITION}/code"
    f"?competitionId={COMPETITION_ID}&sortBy=scoreDescending&excludeNonAccessedDatasources=true"
)


# --------------------------------------------------------------------------------------
# helpers
# --------------------------------------------------------------------------------------
def log(msg: str) -> None:
    print(f"[kaggle {time.strftime('%H:%M:%S')}] {msg}", flush=True)


def has_credentials() -> tuple[bool, str]:
    user = os.environ.get("KAGGLE_USERNAME", "").strip()
    key = os.environ.get("KAGGLE_KEY", "").strip()
    if user and key:
        # The official CLI also needs a config file; write it without ever printing it.
        cfg = Path.home() / ".kaggle"
        cfg.mkdir(parents=True, exist_ok=True)
        (cfg / "kaggle.json").write_text(json.dumps({"username": user, "key": key}))
        os.chmod(cfg / "kaggle.json", 0o600)
        return True, "KAGGLE_USERNAME and KAGGLE_KEY present"
    return False, "KAGGLE_USERNAME / KAGGLE_KEY not configured as repository secrets"


def kaggle(args: list[str], check: bool = False, timeout: int = 3600) -> subprocess.CompletedProcess:
    cmd = ["kaggle", *args]
    log("kaggle " + " ".join(args))
    proc = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
    tail = ((proc.stdout or "") + (proc.stderr or "")).strip()
    if tail:
        print("\n".join(tail.splitlines()[-12:]), flush=True)
    if check and proc.returncode != 0:
        raise SystemExit(f"kaggle {' '.join(args)} failed ({proc.returncode})")
    return proc


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for block in iter(lambda: fh.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def write_json(path: Path, data) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, default=str) + "\n")


# --------------------------------------------------------------------------------------
# probe
# --------------------------------------------------------------------------------------
def stage_probe(work: Path) -> dict:
    ok, why = has_credentials()
    out = {"credentials": ok, "detail": why}
    if not ok:
        out["status"] = "SKIPPED"
        return out
    proc = kaggle(["competitions", "list", "-s", "quantum", "--csv"])
    out["kaggle_version"] = subprocess.run(
        ["kaggle", "--version"], capture_output=True, text=True
    ).stdout.strip()
    proc = kaggle(["competitions", "files", "-c", COMPETITION])
    out["rules_accepted"] = proc.returncode == 0
    out["files_head"] = (proc.stdout or "").splitlines()[:15]
    out["status"] = "OK" if proc.returncode == 0 else "NO_ACCESS"
    return out


# --------------------------------------------------------------------------------------
# harvest
# --------------------------------------------------------------------------------------
SCORE_RE = re.compile(r"([0-9]+\.[0-9]+)")


def stage_harvest(work: Path, top_n: int = 10) -> dict:
    ok, why = has_credentials()
    if not ok:
        return {"status": "SKIPPED", "detail": why}

    raw = work / "kaggle"
    raw.mkdir(parents=True, exist_ok=True)
    report: dict = {"status": "OK", "competition": COMPETITION, "page": CODE_URL, "notebooks": []}

    # The CLI cannot reproduce the exact `sortBy=scoreDescending` page filter, so snapshot
    # both the API listing and (best effort) the HTML page for the record.
    listing = kaggle(["kernels", "list", "-c", COMPETITION, "--sort-by", "scoreDescending", "--csv"])
    (raw / "kernels_score_descending.csv").write_text(listing.stdout or "")
    rows = []
    for line in (listing.stdout or "").splitlines()[1:]:
        parts = [p.strip() for p in line.split(",")]
        if len(parts) >= 2 and "/" in parts[0]:
            rows.append({"ref": parts[0], "title": parts[1], "line": line})
            continue
        # `ref,title,...` where the title may contain commas
        m = re.match(r"^([^,]+),\"?(.*?)\"?(?:,|$)", line)
        if m and "/" in m.group(1):
            rows.append({"ref": m.group(1), "title": m.group(2), "line": line})
    log(f"kernels list returned {len(rows)} rows")

    # Try the public page HTML as well (Kaggle serves it to authenticated sessions).
    try:
        import urllib.request

        req = urllib.request.Request(CODE_URL, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=60) as resp:
            html = resp.read().decode("utf-8", "replace")
        (raw / "code_page.html").write_text(html)
        refs = sorted(set(re.findall(r'href="/code/([A-Za-z0-9_.\-]+/[A-Za-z0-9_.\-]+)"', html)))
        log(f"code page lists {len(refs)} notebook refs")
        page_rows = [{"ref": r, "source": "code_page"} for r in refs[:top_n]]
        if page_rows and not rows:
            rows = page_rows
    except Exception as exc:  # noqa: BLE001
        log(f"code page fetch failed: {exc}")

    # De-duplicate, keep order, cap at top_n.
    seen, chosen = set(), []
    for row in rows:
        ref = row["ref"].strip()
        if ref in seen:
            continue
        seen.add(ref)
        chosen.append(row)
        if len(chosen) >= top_n:
            break

    for i, row in enumerate(chosen, 1):
        ref = row["ref"]
        slug = ref.replace("/", "__")
        dest = raw / "kernels" / f"{i:02d}_{slug}"
        dest.mkdir(parents=True, exist_ok=True)
        entry = {"rank": i, "ref": ref, "title": row.get("title", ""), "dir": str(dest.relative_to(work))}
        # source (ipynb) + metadata
        kaggle(["kernels", "pull", ref, "-p", str(dest), "--metadata"])
        # output files (this is where the submission zips live)
        kaggle(["kernels", "output", ref, "-p", str(dest / "output")])
        # execution log
        kaggle(["kernels", "output", ref, "-p", str(dest / "output"), "--file-pattern", "", "--force"]) if False else None
        files = [p for p in dest.rglob("*") if p.is_file()]
        entry["files"] = [{"path": str(p.relative_to(dest)), "bytes": p.stat().st_size, "sha256": sha256(p)}
                          for p in files]
        # Any submission.zip inside the notebook directory wins.
        for p in files:
            if p.name == "submission.zip":
                entry["submission_zip"] = {"path": str(p.relative_to(work)), "sha256": sha256(p),
                                           "bytes": p.stat().st_size}
        report["notebooks"].append(entry)
        log(f"#{i} {ref}: {len(files)} files")

    # Frontier bundles referenced by the public frontier records (Apache-2.0 datasets).
    for slug in (
        "aaronflouro/vqcc-33-62172-bundle",
        "konradbhopenottaken/qcc-light-mu-selector-dqi",
        "manwithacat/vqcc-hedge-wizardry",
    ):
        dest = raw / "datasets" / slug.replace("/", "__")
        dest.mkdir(parents=True, exist_ok=True)
        proc = kaggle(["datasets", "download", slug, "-p", str(dest), "--unzip"])
        report.setdefault("datasets", {})[slug] = {
            "ok": proc.returncode == 0,
            "files": [
                {"path": str(p.relative_to(dest)), "bytes": p.stat().st_size, "sha256": sha256(p)}
                for p in sorted(dest.rglob("*")) if p.is_file()
            ],
        }
    write_json(work / "kaggle" / "harvest.json", report)
    return report


# --------------------------------------------------------------------------------------
# analyze
# --------------------------------------------------------------------------------------
def stage_analyze(work: Path) -> dict:
    raw = work / "kaggle"
    if not raw.exists():
        return {"status": "SKIPPED", "detail": "no harvest directory"}
    report: dict = {"status": "OK", "candidates": []}
    for zp in sorted(raw.rglob("*.zip")):
        if zp.stat().st_size < 1_000_000:
            continue
        try:
            with zipfile.ZipFile(zp) as zf:
                names = zf.namelist()
        except Exception as exc:  # noqa: BLE001
            report["candidates"].append({"zip": str(zp), "error": str(exc)})
            continue
        has_inv = any(n.endswith(("invsqrt.kmb", "invsqrt.kmx")) for n in names)
        has_dqi = any(n.endswith(("dqi.kmb", "dqi.kmx")) for n in names)
        has_chem = any(n.startswith("dfthcsos/") and n.endswith("submission.npz") for n in names)
        report["candidates"].append({
            "zip": str(zp.relative_to(work)),
            "bytes": zp.stat().st_size,
            "sha256": sha256(zp),
            "members": len(names),
            "complete_triple": bool(has_inv and has_dqi and has_chem),
            "sample": names[:6],
        })
        log(f"{zp.name}: complete={has_inv and has_dqi and has_chem} ({len(names)} members)")
    write_json(work / "kaggle" / "analyze.json", report)
    return report


# --------------------------------------------------------------------------------------
# submit
# --------------------------------------------------------------------------------------
def stage_submit(work: Path, zip_path: str, message: str, wait: bool = True) -> dict:
    ok, why = has_credentials()
    if not ok:
        return {"status": "SKIPPED", "detail": why}
    zp = Path(zip_path)
    if not zp.is_file():
        raise SystemExit(f"submission zip not found: {zp}")
    proc = kaggle(["competitions", "submit", "-c", COMPETITION, "-f", str(zp), "-m", message], check=True)
    out = {"status": "SUBMITTED", "zip": str(zp), "sha256": sha256(zp), "bytes": zp.stat().st_size,
           "stdout": (proc.stdout or "").strip()[-2000:]}
    deadline = time.time() + 3600
    while wait and time.time() < deadline:
        time.sleep(60)
        subs = kaggle(["competitions", "submissions", "-c", COMPETITION, "--csv"])
        lines = (subs.stdout or "").strip().splitlines()
        out["submissions_head"] = lines[:3]
        if len(lines) > 1:
            latest = lines[1].split(",")
            out["latest"] = latest
            status = ",".join(latest[3:4])
            log(f"latest submission row: {latest}")
            if "COMPLETE" in ",".join(latest) or "ERROR" in ",".join(latest):
                break
    write_json(work / "kaggle" / "submission.json", out)
    return out


def main() -> None:
    import argparse

    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("stage", choices=["probe", "harvest", "analyze", "submit"])
    ap.add_argument("--work", required=True)
    ap.add_argument("--top-n", type=int, default=10)
    ap.add_argument("--zip", default="work/out/submission.zip")
    ap.add_argument("--message", default="vqcc pipeline")
    ap.add_argument("--no-wait", action="store_true")
    args = ap.parse_args()
    work = Path(args.work)
    work.mkdir(parents=True, exist_ok=True)
    if args.stage == "probe":
        result = stage_probe(work)
    elif args.stage == "harvest":
        result = stage_harvest(work, args.top_n)
    elif args.stage == "analyze":
        result = stage_analyze(work)
    else:
        result = stage_submit(work, args.zip, args.message, wait=not args.no_wait)
    print(json.dumps(result, indent=2, default=str)[:8000])


if __name__ == "__main__":
    main()
