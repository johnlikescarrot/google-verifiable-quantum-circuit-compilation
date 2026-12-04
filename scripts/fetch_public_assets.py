#!/usr/bin/env python3
"""Fetch every *public circuit asset* we can reach from a GitHub-only egress.

Background
----------
The competition asks for three kickmix circuits (`invsqrt`, `dqi`,
`dfthcsos/`).  The leaderboard top is built out of public notebooks whose
outputs are `submission.zip` archives.  Kaggle blocks anonymous/datacenter
access (401 / reCAPTCHA, see docs/KAGGLE_ACCESS.md), so this script harvests
the same circuits from the places they *are* reachable:

  1. `maxoubvd/google-quantum-ai`           - official bundle, sample submission,
                                              vendored public circuit trees.
  2. `nasir26/vqcc-kaggle`                  - GitHub *release* assets: complete
                                              verified `submission.zip` files
                                              (v15/v16, 2026-11-19).
  3. Any repo listed in `assets/sources.json` whose tree contains `.kmb/.kmx`.

Everything lands in `data/assets/<source>/...` (git-ignored) together with a
machine-readable inventory `data/assets/inventory.json` carrying sha256, size,
and the task each circuit claims to serve, so the analysis + verification steps
can be reasoned about without re-downloading.

Usage:
    python scripts/fetch_public_assets.py [--only name1,name2] [--jobs N]
"""
from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "data" / "assets"

# ---------------------------------------------------------------------------
# Sources.  `kind` is "repo" (git checkout of selected paths) or "release".
# ---------------------------------------------------------------------------
SOURCES = {
    # Official competition bundle mirror (kickmix, verifiers, sample submission)
    "official_bundle": {
        "kind": "repo",
        "url": "https://github.com/maxoubvd/google-quantum-ai",
        "commit": "8b8630ceebbac8320b0df98533b4af6aa700782d",
        "paths": ["google-verifiable-quantum-circuit-compilation"],
        "note": "official kickmix.so, verifiers, sample submission (Apache-2.0)",
    },
    # Complete verified submission zips published as release assets
    "nasir_v15_v16": {
        "kind": "release",
        "repo": "nasir26/vqcc-kaggle",
        "tag": "submissions-2026-11-19",
        "assets": ["v15.zip", "v16.zip", "SHA256SUMS.txt"],
        "note": "public-score 28.19/28.20 portfolios, Apache-2.0 members",
    },
    "nasir_v1_v2": {
        "kind": "release",
        "repo": "nasir26/vqcc-kaggle",
        "tag": "submissions-2026-10-29",
        "assets": ["2026-10-29_v1.zip", "2026-10-29_v2.zip"],
        "note": "earlier 22.77/22.78 portfolios",
    },
    # Public circuit trees (kmb/kmx) vendored in public repos
    "maxoubvd_third_party": {
        "kind": "repo",
        "url": "https://github.com/maxoubvd/google-quantum-ai",
        "commit": "8b8630ceebbac8320b0df98533b4af6aa700782d",
        "paths": ["third_party", "generators"],
        "note": "vendored public frontier sets + task generators",
    },
    "inzainos": {
        "kind": "repo",
        "url": "https://github.com/Inzainos/quantum-circuit-compilation",
        "paths": ["submission", "data/invsqrt-sweep", "verifiers"],
        "note": "full sample data, v34 invsqrt sweep, verifiers",
    },
}

TASK_HINTS = (
    ("invsqrt", "invsqrt"),
    ("dqi", "dqi"),
    ("dfthc", "dfthcsos"),
    ("angle_k", "dfthcsos"),
    ("chem", "dfthcsos"),
)


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def run(cmd: list[str], cwd: Path | None = None, check: bool = True) -> subprocess.CompletedProcess:
    print("+", " ".join(cmd), flush=True)
    return subprocess.run(cmd, cwd=cwd, check=check)


def clone_sparse(url: str, commit: str | None, paths: list[str], dest: Path) -> None:
    if dest.exists():
        print(f"  (exists) {dest}")
        return
    dest.parent.mkdir(parents=True, exist_ok=True)
    run(["git", "clone", "--filter=blob:none", "--sparse", "--depth", "1", url, str(dest)])
    if commit and commit != "HEAD":
        run(["git", "fetch", "--depth", "1", "origin", commit], cwd=dest)
        run(["git", "checkout", "-q", commit], cwd=dest)
    run(["git", "sparse-checkout", "set", *paths], cwd=dest)


def fetch_release(repo: str, tag: str, assets: list[str], dest: Path) -> None:
    dest.mkdir(parents=True, exist_ok=True)
    for a in assets:
        out = dest / a
        if out.exists() and out.stat().st_size > 0:
            print(f"  (exists) {out}")
            continue
        run(["gh", "release", "download", tag, "-R", repo, "-p", a,
             "--dir", str(dest), "--clobber"])


def classify(rel: str) -> list[str]:
    low = rel.lower()
    return [task for needle, task in TASK_HINTS if needle in low]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", default="", help="comma separated source names")
    ap.add_argument("--skip-clones", action="store_true", help="only refresh inventory")
    args = ap.parse_args()

    wanted = [s for s in (args.only.split(",") if args.only else SOURCES) if s]
    unknown = [s for s in wanted if s not in SOURCES]
    if unknown:
        print(f"unknown sources: {unknown}", file=sys.stderr)
        return 2

    for name in wanted:
        src = SOURCES[name]
        dest = ASSETS / name
        print(f"\n=== {name}: {src['note']}")
        if args.skip_clones:
            continue
        if src["kind"] == "repo":
            clone_sparse(src["url"], src.get("commit"), src["paths"], dest)
        elif src["kind"] == "release":
            fetch_release(src["repo"], src["tag"], src["assets"], dest)
        else:
            print(f"unknown kind {src['kind']}", file=sys.stderr)
            return 2

    # ------------------------------------------------------------------
    # Inventory of every circuit-like file we now have.
    # ------------------------------------------------------------------
    inv: dict[str, dict] = {"sources": SOURCES, "files": {}}
    for p in sorted(ASSETS.rglob("*")):
        if not p.is_file():
            continue
        if ".git" in p.parts:
            continue
        rel = str(p.relative_to(ASSETS))
        suffix = p.suffix.lower()
        if suffix not in {".kmb", ".kmx", ".xz", ".zip", ".npz", ".so", ".py", ".txt", ".md", ".json"}:
            continue
        try:
            digest = sha256(p)
        except OSError:
            continue
        inv["files"][rel] = {
            "bytes": p.stat().st_size,
            "sha256": digest,
            "kind": suffix.lstrip("."),
            "tasks": classify(rel),
        }
    out = ASSETS / "inventory.json"
    out.write_text(json.dumps(inv, indent=2) + "\n")
    circuits = {k: v for k, v in inv["files"].items() if v["kind"] in {"kmb", "kmx", "zip"}}
    print(f"\ninventory: {len(inv['files'])} files, {len(circuits)} circuit archives -> {out}")
    for k, v in sorted(circuits.items(), key=lambda kv: -kv[1]["bytes"])[:25]:
        print(f"  {v['bytes']:>12,}  {','.join(v['tasks']) or '-':10s}  {k}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
