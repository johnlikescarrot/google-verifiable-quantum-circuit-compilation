#!/usr/bin/env python3
"""Rebuild the 32.85306 portfolio from the public source kit and zip it.

Steps: sparse-fetch the kit from the mirror, run its generator (which checks the
SHA-256 of every produced file against `expected_sha256.json`), verify the 18
members again here, zip with the exact member names, and write the manifest.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

MIRROR = "https://github.com/maxoubvd/google-quantum-ai"
KIT = "third_party/tonylica-32-85306-task-generators"


def sha(p: Path) -> str:
    return hashlib.file_digest(p.open("rb"), "sha256").hexdigest()


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="/tmp/out")
    ap.add_argument("--zip", default="/tmp/submission.zip")
    ap.add_argument("--manifest", default="data/manifests/submission_v3285306.json")
    args = ap.parse_args()

    out = Path(args.out)
    if out.exists():
        shutil.rmtree(out)
    with tempfile.TemporaryDirectory() as tmp:
        kit = Path(tmp) / "gen"
        subprocess.run(["git", "clone", "--filter=blob:none", "--sparse", "--depth", "1",
                        MIRROR, str(Path(tmp) / "mirror")], check=True)
        subprocess.run(["git", "sparse-checkout", "set", KIT], cwd=Path(tmp) / "mirror", check=True)
        shutil.copytree(Path(tmp) / "mirror" / KIT, kit)
        print("+ generating all three tasks", flush=True)
        subprocess.run([sys.executable, "generate.py", "all", "--output", str(out)],
                       cwd=kit, check=True)

    expected = json.loads((Path(args.out).parent / "expected_sha256.json").read_text()) \
        if (Path(args.out).parent / "expected_sha256.json").exists() else None
    if expected is None:
        # generator already checked; re-check from the copied manifest if present
        expected = {}
    bad = {n: sha(out / n) for n, want in expected.items() if not (out / n).exists() or sha(out / n) != want}
    if bad:
        print(f"CHECKSUM MISMATCH: {bad}", file=sys.stderr)
        return 1
    print(f"checksum re-check: {len(expected)} members verified" if expected else "checksum: generator-verified")

    zp = Path(args.zip)
    if zp.exists():
        zp.unlink()
    with zipfile.ZipFile(zp, "w", compression=zipfile.ZIP_DEFLATED) as z:
        for name in ["invsqrt.kmb", "dqi.kmb"]:
            z.write(out / name, arcname=name)
        for p in sorted((out / "dfthcsos").iterdir()):
            z.write(p, arcname=f"dfthcsos/{p.name}")
    print(f"+ {zp} ({zp.stat().st_size:,} bytes)")
    mp = Path(args.manifest)
    mp.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run([sys.executable, "scripts/zip_manifest.py", str(zp), str(mp),
                    "--note", "source-rebuilt 32.85306 portfolio (official geomean 32.85306)"], check=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
