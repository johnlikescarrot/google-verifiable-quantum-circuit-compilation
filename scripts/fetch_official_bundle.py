#!/usr/bin/env python3
"""Fetch the *official* competition bundle (kickmix simulator, verifiers, sample
submission) from a public GitHub mirror of the Kaggle competition data.

Kaggle itself is not reachable from CI without credentials (see
docs/KAGGLE_ACCESS.md), but the bundle is redistributed verbatim in several
public repos that carry the competition's Apache-2.0 licence.  We pull it from
`maxoubvd/google-quantum-ai` (commit-pinned) which stores the unmodified
`google-verifiable-quantum-circuit-compilation/` directory, including the
`FeMoCo76o113e.fcidump` that `verifiers/dfthcsos` needs.

Output layout (git-ignored, re-creatable):

    data/comp/
        kickmix/kickmix.so            (+ LICENSE.txt)
        verifiers/{invsqrt,dqi,dfthcsos}/...
        sample_submission/{invsqrt.kmb,dqi.kmb,dfthcsos/...}

Usage:
    python scripts/fetch_official_bundle.py [--dest data/comp] [--commit SHA]
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

MIRROR = "https://github.com/maxoubvd/google-quantum-ai"
PINNED_COMMIT = "8b8630ceebbac8320b0df98533b4af6aa700782d"  # 2026-11-29
BUNDLE_DIR = "google-verifiable-quantum-circuit-compilation"
# Files larger than GitHub's limit are stored xz-compressed in the mirror.
XZ_MEMBERS = {
    "sample_submission/dqi.kmb.xz": "sample_submission/dqi.kmb",
    "verifiers/dfthcsos/FeMoCo76o113e.fcidump.xz": "verifiers/dfthcsos/FeMoCo76o113e.fcidump",
}


def run(cmd: list[str], cwd: Path | None = None) -> None:
    print("+", " ".join(cmd), flush=True)
    subprocess.run(cmd, cwd=cwd, check=True)


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dest", default="data/comp")
    ap.add_argument("--commit", default=PINNED_COMMIT)
    ap.add_argument("--mirror", default=MIRROR)
    args = ap.parse_args()

    dest = Path(args.dest).resolve()
    dest.mkdir(parents=True, exist_ok=True)

    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        run([
            "git", "clone", "--filter=blob:none", "--sparse", "--depth", "1",
            args.mirror, str(tmp / "src"),
        ])
        repo = tmp / "src"
        if args.commit and args.commit != "HEAD":
            run(["git", "fetch", "--depth", "1", "origin", args.commit], cwd=repo)
            run(["git", "checkout", "-q", args.commit], cwd=repo)
        run(["git", "sparse-checkout", "set", BUNDLE_DIR], cwd=repo)
        src = repo / BUNDLE_DIR
        if not src.is_dir():
            print(f"ERROR: {src} missing in mirror", file=sys.stderr)
            return 1
        for name in ("kickmix", "verifiers", "sample_submission"):
            dst = dest / name
            if dst.exists():
                shutil.rmtree(dst)
            shutil.copytree(src / name, dst)
        for xz_rel, plain_rel in XZ_MEMBERS.items():
            xz_path = src / xz_rel
            if not xz_path.exists():
                print(f"WARNING: missing {xz_rel}")
                continue
            out = dest / plain_rel
            out.parent.mkdir(parents=True, exist_ok=True)
            run(["xz", "-dc", str(xz_path)], cwd=None) if False else None
            with xz_path.open("rb") as fin, out.open("wb") as fout:
                subprocess.run(["xz", "-dc"], stdin=fin, stdout=fout, check=True)
            # keep the .xz next to it: the dfthcsos verifier looks for the plain
            # file, while the mirror needs the compressed copy dropped by the
            # sparse checkout (no space is wasted: the xz is kept only if small)
            if xz_path.stat().st_size < 1 << 20:
                pass
            else:
                xz_path.unlink(missing_ok=True)

    manifest = {
        "mirror": args.mirror,
        "commit": args.commit,
        "bundle_dir": BUNDLE_DIR,
        "files": {},
    }
    for p in sorted(dest.rglob("*")):
        if p.is_file():
            manifest["files"][str(p.relative_to(dest))] = {
                "bytes": p.stat().st_size,
                "sha256": sha256(p),
            }
    (dest.parent / "comp_manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    total = sum(v["bytes"] for v in manifest["files"].values())
    print(f"\nfetched {len(manifest['files'])} files, {total/1e6:.1f} MB -> {dest}")
    print(f"manifest -> {dest.parent/'comp_manifest.json'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
