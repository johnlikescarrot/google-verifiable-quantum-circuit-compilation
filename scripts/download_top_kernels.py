#!/usr/bin/env python3
"""Download top-N scoring kernels (source+metadata+outputs+logs), competition data,
leaderboard, submission history, and referenced small datasets via the Kaggle API.

Runs inside GitHub Actions (full internet). Results are committed back to the PR branch.
Large files are kept in the workflow artifact but excluded from git to respect size budgets.
"""
import csv
import io
import json
import os
import re
import shutil
import subprocess
import sys
import time
import zipfile
from pathlib import Path

COMP = "google-verifiable-quantum-circuit-compilation"
ROOT = Path(__file__).resolve().parents[1]
DL = ROOT / "downloads"
ART = ROOT / "artifact_staging"  # full-fidelity copy uploaded as workflow artifact
GIT_BUDGET_MB = float(os.environ.get("GIT_BUDGET_MB", "90"))
TOP_N = int(os.environ.get("TOP_N", "10"))

manifest = {"competition": COMP, "top_n": TOP_N, "kernels": [], "datasets": [], "errors": [], "dropped_from_git": []}


def run(cmd, timeout=1200):
    print("+ " + " ".join(str(c) for c in cmd), flush=True)
    try:
        r = subprocess.run([str(c) for c in cmd], capture_output=True, text=True, timeout=timeout)
        if r.stdout:
            print(r.stdout[:4000], flush=True)
        if r.returncode != 0:
            print("STDERR: " + r.stderr[:4000], flush=True)
        return r
    except subprocess.TimeoutExpired:
        print("TIMEOUT", flush=True)

        class R:
            returncode = 124
            stdout = ""
            stderr = "timeout"

        return R()


def save(rel, text):
    p = DL / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text)


def dirsize(p: Path):
    return sum(f.stat().st_size for f in p.rglob("*") if f.is_file())


def main():
    DL.mkdir(exist_ok=True)
    ART.mkdir(exist_ok=True)
    trig = {}
    tp = ROOT / "triggers" / "download.json"
    if tp.exists():
        trig = json.loads(tp.read_text())
    top_n = int(trig.get("top_n", TOP_N))

    # ---- 1. kernel list sorted by score descending ----
    r = run(["kaggle", "kernels", "list", "--competition", COMP, "--sort-by", "scoreDescending",
             "--page-size", "100", "-v"])
    if r.returncode != 0:
        manifest["errors"].append("kernels list: " + r.stderr[:1000])
        save("manifest.json", json.dumps(manifest, indent=2))
        sys.exit(1)
    save("kernels_list.csv", r.stdout)
    rows = list(csv.DictReader(io.StringIO(r.stdout)))
    print(f"{len(rows)} kernels listed; taking top {top_n}", flush=True)
    top = rows[:top_n]

    # ---- 2. pull each kernel: source + metadata + outputs(+log) ----
    for i, k in enumerate(top):
        ref = k.get("ref") or k.get("Ref")
        if not ref:
            continue
        slug = ref.replace("/", "__")
        kdir = DL / "kernels" / f"{i+1:02d}_{slug}"
        kdir.mkdir(parents=True, exist_ok=True)
        entry = {"rank": i + 1, "ref": ref, "title": k.get("title", ""), "dir": str(kdir.relative_to(ROOT))}
        r1 = run(["kaggle", "kernels", "pull", ref, "-p", kdir, "-m"])
        entry["pull_ok"] = r1.returncode == 0
        if r1.returncode != 0:
            manifest["errors"].append(f"pull {ref}: {r1.stderr[:500]}")
        time.sleep(1)
        outdir = kdir / "output"
        outdir.mkdir(exist_ok=True)
        r2 = run(["kaggle", "kernels", "output", ref, "-p", outdir], timeout=1800)
        entry["output_ok"] = r2.returncode == 0
        if r2.returncode != 0:
            manifest["errors"].append(f"output {ref}: {r2.stderr[:500]}")
        entry["output_files"] = sorted(
            str(f.relative_to(kdir)) + f" ({f.stat().st_size} B)" for f in outdir.rglob("*") if f.is_file()
        )
        manifest["kernels"].append(entry)
        save("manifest.json", json.dumps(manifest, indent=2))
        time.sleep(1)

    # ---- 3. competition files list + download ----
    r = run(["kaggle", "competitions", "files", "-c", COMP, "-v"])
    if r.returncode == 0:
        save("competition_files.csv", r.stdout)
    cdir = DL / "competition_data"
    cdir.mkdir(exist_ok=True)
    r = run(["kaggle", "competitions", "download", "-c", COMP, "-p", cdir], timeout=2400)
    if r.returncode == 0:
        for z in cdir.glob("*.zip"):
            try:
                with zipfile.ZipFile(z) as zf:
                    zf.extractall(cdir)
                # keep zip only in artifact staging
                shutil.move(str(z), ART / z.name)
            except Exception as e:
                manifest["errors"].append(f"unzip {z.name}: {e}")
    else:
        manifest["errors"].append("competition download: " + r.stderr[:1000])

    # ---- 4. leaderboard + our submissions ----
    lbdir = DL / "leaderboard"
    lbdir.mkdir(exist_ok=True)
    r = run(["kaggle", "competitions", "leaderboard", "-c", COMP, "-d", "-p", lbdir])
    if r.returncode == 0:
        for z in lbdir.glob("*.zip"):
            try:
                with zipfile.ZipFile(z) as zf:
                    zf.extractall(lbdir)
                z.unlink()
            except Exception as e:
                manifest["errors"].append(f"lb unzip: {e}")
    r = run(["kaggle", "competitions", "submissions", "-c", COMP, "-v"])
    if r.returncode == 0:
        save("our_submissions.csv", r.stdout)
    else:
        manifest["errors"].append("submissions: " + r.stderr[:500])

    # ---- 5. datasets referenced by top kernels (small ones auto-download) ----
    seen = set()
    for entry in manifest["kernels"]:
        kdir = ROOT / entry["dir"]
        for meta in kdir.glob("kernel-metadata.json"):
            try:
                md = json.loads(meta.read_text())
            except Exception:
                continue
            for ds in md.get("dataset_sources", []) + md.get("datasetDataSources", []):
                if ds in seen:
                    continue
                seen.add(ds)
                dsinfo = {"ref": ds, "used_by": entry["ref"]}
                rf = run(["kaggle", "datasets", "files", "-d", ds, "-v"])
                if rf.returncode != 0:
                    dsinfo["error"] = rf.stderr[:300]
                    manifest["datasets"].append(dsinfo)
                    continue
                ddir = DL / "datasets" / ds.replace("/", "__")
                ddir.mkdir(parents=True, exist_ok=True)
                (ddir / "files.csv").write_text(rf.stdout)
                dsinfo["files_csv"] = rf.stdout[:2000]
                rd = run(["kaggle", "datasets", "download", "-d", ds, "-p", ddir, "--unzip"], timeout=1800)
                dsinfo["download_ok"] = rd.returncode == 0
                if rd.returncode != 0:
                    dsinfo["error"] = rd.stderr[:300]
                manifest["datasets"].append(dsinfo)
                save("manifest.json", json.dumps(manifest, indent=2))

    # ---- 6. extra datasets requested in trigger ----
    for ds in trig.get("extra_datasets", []):
        if ds in seen:
            continue
        seen.add(ds)
        ddir = DL / "datasets" / ds.replace("/", "__")
        ddir.mkdir(parents=True, exist_ok=True)
        rd = run(["kaggle", "datasets", "download", "-d", ds, "-p", ddir, "--unzip"], timeout=1800)
        manifest["datasets"].append({"ref": ds, "download_ok": rd.returncode == 0,
                                     "error": rd.stderr[:300] if rd.returncode else None})

    save("manifest.json", json.dumps(manifest, indent=2))

    # ---- 7. full-fidelity artifact copy, then git size budget ----
    shutil.copytree(DL, ART / "downloads", dirs_exist_ok=True)
    total = dirsize(DL)
    print(f"downloads total: {total/1e6:.1f} MB (budget {GIT_BUDGET_MB} MB)", flush=True)
    if total > GIT_BUDGET_MB * 1e6:
        # drop largest files unless they match keep-patterns
        keep_pat = re.compile(r"(verif|\.py$|\.ipynb$|\.json$|\.csv$|\.md$|\.log$|\.txt$|sample_submission|manifest)", re.I)
        files = sorted((f for f in DL.rglob("*") if f.is_file()), key=lambda f: f.stat().st_size, reverse=True)
        for f in files:
            if dirsize(DL) <= GIT_BUDGET_MB * 1e6:
                break
            if keep_pat.search(str(f.relative_to(DL))):
                continue
            sz = f.stat().st_size
            manifest["dropped_from_git"].append({"file": str(f.relative_to(DL)), "bytes": sz})
            f.unlink()
        save("manifest.json", json.dumps(manifest, indent=2))
    print("DONE", flush=True)


if __name__ == "__main__":
    main()
