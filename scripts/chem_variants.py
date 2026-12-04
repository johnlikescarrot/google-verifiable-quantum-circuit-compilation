#!/usr/bin/env python3
"""Build dfthcsos variants by mixing published loader families and re-verifying.

Motivation (measured on the two public generator kits):

    32.85306 kit: loaders k0..k14 = 3,225 Toffolis per pass  (total T 13,430)
    ThemBones kit: loaders k13,k14 = 236 T instead of 256/245 (per kit README)

The loaders are byte-identical between the two kits for indices
0,1,2,3,8,9,10,11,12 (both descend from the ThemBones `chem/loaders_kmx`), so
swapping the cheaper k13/k14 into the 32.85306 set is licence-clean.  Whether it
*passes* (each loader must reproduce the same angle words) is decided by the
official verifier, which this script runs.

Usage:
    python scripts/chem_variants.py --check
    python scripts/chem_variants.py --build out/chem_hybrid
"""
from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def find_kits() -> dict[str, Path]:
    """Locate the two vendored generator kits inside the fetched assets."""
    out: dict[str, Path] = {}
    import os
    roots = [ROOT / "data" / "assets"]
    # follow a cached clone's sparse checkout list when the directories are absent
    for d in (ROOT / "data" / "assets").iterdir() if (ROOT / "data" / "assets").exists() else []:
        try:
            proc = subprocess.run(["git", "-C", str(d), "rev-parse", "--show-toplevel"],
                                  capture_output=True, text=True)
            if proc.returncode == 0:
                roots.append(d)
        except Exception:
            pass
    for root in roots:
        for cand in root.rglob("tonylica-32-85306-task-generators"):
            if cand.is_dir() and (cand / "chemistry").is_dir():
                out.setdefault("tonylica", cand)
        for cand in root.rglob("thembones-milestone-generators-v2"):
            if cand.is_dir() and (cand / "chem").is_dir():
                out.setdefault("thembones", cand)
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--build", default="")
    args = ap.parse_args()

    kits = find_kits()
    if not {"tonylica", "thembones"} <= set(kits):
        print(f"kits not found (looked under data/assets): {list(kits)}", file=sys.stderr)
        missing = {"tonylica", "thembones"} - set(kits)
        print(f"missing: {missing}", file=sys.stderr)
        return 2

    t = kits["tonylica"] / "chemistry"
    b = kits["thembones"] / "chem"
    rows = []
    for k in range(15):
        a = t / "loaders_kmx" / f"angle_k_{k}.kmx"
        c = b / "loaders_kmx" / f"angle_k_{k}.kmx"
        rows.append({
            "k": k,
            "tonylica_sha": sha(a)[:16] if a.exists() else None,
            "thembones_sha": sha(c)[:16] if c.exists() else None,
            "same": (a.exists() and c.exists() and sha(a) == sha(c)),
            "tonylica_bytes": a.stat().st_size if a.exists() else None,
            "thembones_bytes": c.stat().st_size if c.exists() else None,
        })
    for r in rows:
        print(f"  k{r['k']:02d} same={str(r['same']):5s} "
              f"tonylica {r['thembones_bytes'] and ''}{r['tonylica_bytes']} "
              f"thembones {r['thembones_bytes']}")

    # decide which family is cheaper for the swappable indices
    print("\ncheaper family per index (static Toffolis):")
    cheap = {}
    try:
        import sys as _s
        _s.path.insert(0, str(ROOT / "data" / "comp" / "kickmix"))
        import kickmix as km
        for k in range(15):
            toff = {}
            for fam, base in (("tonylica", t), ("thembones", b)):
                p = base / "loaders_kmx" / f"angle_k_{k}.kmx"
                if not p.exists():
                    p = base / "loaders_kmx" / f"angle_k_{k}.kmb"
                if p.exists():
                    try:
                        toff[fam] = km.Circuit.from_file(str(p)).operation_statistics().num_toffoli_like
                    except Exception:
                        pass
            if len(toff) == 2 and toff["tonylica"] != toff["thembones"]:
                best = min(toff, key=toff.get)
                cheap[k] = best
                print(f"  k{k:02d}: tonylica {toff['tonylica']} thembones {toff['thembones']} -> {best}")
    except ImportError:
        print("  (kickmix not importable; skipping census)")
    (ROOT / "data" / "manifests").mkdir(parents=True, exist_ok=True)
    (ROOT / "data" / "manifests" / "chem_cheap_kits.json").write_text(json.dumps(cheap, indent=2) + "\n")

    if args.build:
        out = Path(args.build)
        if out.exists():
            shutil.rmtree(out)
        out.mkdir(parents=True)
        # copy the full tonylica chemistry submission, then swap the k13/k14
        # sources from ThemBones (only where they differ) and re-run its builder
        work = out.parent / (out.name + "_src")
        if work.exists():
            shutil.rmtree(work)
        shutil.copytree(t, work)
        swapped = []
        for k in (13, 14):
            src = b / "loaders_kmx" / f"angle_k_{k}.kmx"
            dst = work / "loaders_kmx" / f"angle_k_{k}.kmx"
            if src.exists() and sha(src) != sha(dst):
                shutil.copyfile(src, dst)
                swapped.append(k)
        print(f"swapped loaders: {swapped}")
        kms = ROOT / "data" / "comp" / "kickmix" / "kickmix.so"
        if not kms.exists():
            print(f"missing {kms} (run scripts/fetch_official_bundle.py)", file=sys.stderr)
            return 2
        import os
        env = dict(os.environ)
        env["PYTHONPATH"] = str(kms.parent) + (":" + env["PYTHONPATH"] if env.get("PYTHONPATH") else "")
        proc = subprocess.run([sys.executable, "build.py", str(out)], cwd=work, env=env,
                              capture_output=True, text=True)
        print(proc.stdout[-2000:])
        print(proc.stderr[-2000:], file=sys.stderr)
        if proc.returncode != 0:
            return 1
        json.dump({"swapped": swapped, "rows": rows},
                  (out.parent / (out.name + "_swaps.json")).open("w"), indent=1)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
