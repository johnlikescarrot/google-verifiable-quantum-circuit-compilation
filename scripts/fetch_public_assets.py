#!/usr/bin/env python3
"""Fetch every *public circuit asset* we can reach from a GitHub-only egress.

Background
----------
The competition asks for three kickmix circuits (`invsqrt`, `dqi`,
`dfthcsos/`).  The leaderboard is built out of public notebooks whose outputs
are `submission.zip` archives.  Kaggle blocks anonymous/datacenter access
(401 / reCAPTCHA, see docs/KAGGLE_ACCESS.md), so this script harvests the same
circuits from where they *are* reachable:

  1. `maxoubvd/google-quantum-ai`  - official bundle + the public generator kits
     (tonylica 32.85306, ThemBones v2) + vendored frontier sets.
  2. `nasir26/vqcc-kaggle`         - GitHub *release* assets: complete verified
     `submission.zip` files.
  3. `Inzainos/quantum-circuit-compilation` - sample data + invsqrt sweeps.

Everything lands in `data/assets/<source>/...` (git-ignored) plus
`data/assets/inventory.json` (sha256, size, task) so analysis and verification
can be reasoned about without re-downloading.  Circuit files are stored as-is
(the generator kits ship `.kmx`, which the verifiers accept directly).

Usage:
    python scripts/fetch_public_assets.py [--only a,b] [--skip-clones] [--no-inventory]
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

SOURCES = {
    "official_bundle": {
        "kind": "repo",
        "url": "https://github.com/maxoubvd/google-quantum-ai",
        "commit": "8b8630ceebbac8320b0df98533b4af6aa700782d",
        "paths": ["google-verifiable-quantum-circuit-compilation"],
        "note": "official kickmix.so, verifiers, sample submission (Apache-2.0)",
    },
    "nasir_v15_v16": {
        "kind": "release",
        "repo": "nasir26/vqcc-kaggle",
        "tag": "submissions-2026-11-19",
        "assets": ["v15.zip", "v16.zip", "SHA256SUMS.txt"],
        "note": "public-score 28.19/28.20 portfolios",
    },
    "nasir_v1_v2": {
        "kind": "release",
        "repo": "nasir26/vqcc-kaggle",
        "tag": "submissions-2026-10-29",
        "assets": ["2026-10-29_v1.zip", "2026-10-29_v2.zip"],
        "note": "earlier 22.77/22.78 portfolios",
    },
    "tonylica_generators": {
        "kind": "repo",
        "url": "https://github.com/maxoubvd/google-quantum-ai",
        "commit": "8b8630ceebbac8320b0df98533b4af6aa700782d",
        "paths": ["third_party/tonylica-32-85306-task-generators"],
        "note": "source kit for the 32.85306 portfolio (Apache-2.0)",
    },
    "thembones_generators": {
        "kind": "repo",
        "url": "https://github.com/maxoubvd/google-quantum-ai",
        "commit": "8b8630ceebbac8320b0df98533b4af6aa700782d",
        "paths": ["third_party/thembones-milestone-generators-v2"],
        "note": "ThemBones v2 kit: invsqrt generator + chemistry loaders (Apache-2.0)",
    },
    "maxoubvd_frontier": {
        "kind": "repo",
        "url": "https://github.com/maxoubvd/google-quantum-ai",
        "commit": "8b8630ceebbac8320b0df98533b4af6aa700782d",
        "paths": ["third_party/public-frontier-2026-11-19",
                  "third_party/public-frontier-2026-11-21",
                  "third_party/public-frontier-2026-11-29",
                  "third_party/syed3000-vqcc-own-circuit-portfolio-v12",
                  "generators"],
        "note": "vendored frontier pins + Syed v12 generators",
    },
    "inzainos": {
        "kind": "repo",
        "url": "https://github.com/Inzainos/quantum-circuit-compilation",
        "paths": ["submission", "data/invsqrt-sweep", "verifiers"],
        "note": "sample data, v34 invsqrt sweep, verifiers",
    },
    # Populated by the official Kaggle lane once credentials exist.
    "kaggle_outputs": {
        "kind": "local",
        "note": "scripts/kaggle_fetch.py pull -> top-10 notebook outputs",
    },
}

TASK_HINTS = (("invsqrt", "invsqrt"), ("dqi", "dqi"), ("dfthc", "dfthcsos"),
              ("angle_k", "dfthcsos"), ("chem", "dfthcsos"))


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
    """Many sources share one mirror, so cache the git dir and reuse it."""
    if dest.exists():
        marker = dest / ".vqcc-paths"
        want = "\n".join(sorted(paths))
        if marker.exists() and marker.read_text() == want:
            print(f"  (cached) {dest}")
            return
    dest.parent.mkdir(parents=True, exist_ok=True)
    if not (dest / ".git").exists():
        if dest.exists():
            subprocess.run(["git", "-C", str(dest), "sparse-checkout", "set", *paths], check=True)
            (dest / ".vqcc-paths").write_text("\n".join(sorted(paths)) + "\n")
            return
        run(["git", "clone", "--filter=blob:none", "--sparse", "--depth", "1", url, str(dest)])
        if commit and commit != "HEAD":
            run(["git", "fetch", "--depth", "1", "origin", commit], cwd=dest)
            run(["git", "checkout", "-q", commit], cwd=dest)
    run(["git", "sparse-checkout", "set", *paths], cwd=dest)
    (dest / ".vqcc-paths").write_text("\n".join(sorted(paths)) + "\n")


def fetch_release(repo: str, tag: str, assets: list[str], dest: Path) -> None:
    dest.mkdir(parents=True, exist_ok=True)
    for a in assets:
        out = dest / a
        if out.exists() and out.stat().st_size > 0:
            print(f"  (cached) {out}")
            continue
        run(["gh", "release", "download", tag, "-R", repo, "-p", a,
             "--dir", str(dest), "--clobber"])


def classify(rel: str) -> list[str]:
    low = rel.lower()
    return sorted({task for needle, task in TASK_HINTS if needle in low})


def build_inventory() -> dict:
    inv: dict = {"sources": SOURCES, "files": {}}
    for p in sorted(ASSETS.rglob("*")):
        if not p.is_file() or ".git" in p.parts or p.name == ".vqcc-paths":
            continue
        rel = str(p.relative_to(ASSETS))
        suffix = p.suffix.lower()
        if suffix not in {".kmb", ".kmx", ".xz", ".zip", ".npz", ".so"}:
            continue
        try:
            digest = sha256(p)
        except OSError:
            continue
        inv["files"][rel] = {"bytes": p.stat().st_size, "sha256": digest,
                             "kind": suffix.lstrip("."), "tasks": classify(rel)}
    (ASSETS / "inventory.json").write_text(json.dumps(inv, indent=2) + "\n")
    return inv


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", default="")
    ap.add_argument("--skip-clones", action="store_true")
    ap.add_argument("--no-inventory", action="store_true")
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
        if args.skip_clones or src["kind"] == "local":
            continue
        if src["kind"] == "repo":
            clone_sparse(src["url"], src.get("commit"), src["paths"], dest)
        elif src["kind"] == "release":
            fetch_release(src["repo"], src["tag"], src["assets"], dest)
        else:
            print(f"unknown kind {src['kind']}", file=sys.stderr)
            return 2

    if args.no_inventory:
        return 0
    inv = build_inventory()
    circuits = {k: v for k, v in inv["files"].items() if v["kind"] in {"kmb", "kmx", "zip"}}
    print(f"\ninventory: {len(inv['files'])} files, {len(circuits)} circuit archives")
    for k, v in sorted(circuits.items(), key=lambda kv: -kv[1]["bytes"])[:12]:
        print(f"  {v['bytes']:>12,}  {','.join(v['tasks']) or '-':9s}  {k}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
