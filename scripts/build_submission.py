#!/usr/bin/env python3
"""Assemble `submission.zip` from a portfolio spec and record its manifest.

A portfolio spec is a small JSON file (see `data/manifests/portfolio_*.json`):

    {
      "name": "v16",
      "members": {
        "invsqrt":  {"src": "data/assets/nasir_v15_v16/v16.zip", "member": "invsqrt.kmb"},
        "dqi":      {"src": "data/assets/nasir_v15_v16/v16.zip", "member": "dqi.kmb"},
        "dfthcsos": {"src": "data/assets/nasir_v15_v16/v16.zip", "dir": "dfthcsos"}
      },
      "provenance": { ... free text per task ... }
    }

or a directory layout (`--portfolio data/candidates/v16` holding the three
members directly).

The zip always uses the exact member names the competition expects
(`invsqrt.*`, `dqi.*`, `dfthcsos/angle_k_<n>.*`, `dfthcsos/submission.npz`),
real files (no hardlinks: the metric rejects `st_nlink > 1`), and
deterministic ordering.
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

ROOT = Path(__file__).resolve().parent.parent


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def extract_member(zip_path: Path, member: str, dest: Path) -> None:
    with zipfile.ZipFile(zip_path) as z:
        names = z.namelist()
        matches = [n for n in names if n == member or n.lstrip("./") == member]
        if not matches:
            raise KeyError(f"{member} not in {zip_path} (have: {names[:20]})")
        with z.open(matches[0]) as src, dest.open("wb") as out:
            shutil.copyfileobj(src, out)


def extract_dir(zip_path: Path, prefix: str, dest: Path) -> None:
    dest.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(zip_path) as z:
        got = 0
        for n in z.namelist():
            base = n.lstrip("./")
            if base.startswith(prefix.rstrip("/") + "/") and not base.endswith("/"):
                name = base.split("/")[-1]
                with z.open(n) as src, (dest / name).open("wb") as out:
                    shutil.copyfileobj(src, out)
                got += 1
        if not got:
            raise KeyError(f"no members under {prefix} in {zip_path}")


def collect(spec: dict, stage: Path) -> dict[str, list[Path]]:
    got: dict[str, list[Path]] = {}
    for task, m in spec["members"].items():
        src = (ROOT / m["src"]).resolve() if not Path(m["src"]).is_absolute() else Path(m["src"])
        if "member" in m:
            name = Path(m["member"]).name
            out = stage / name
            extract_member(src, m["member"], out)
            got[task] = [out]
        elif "dir" in m:
            d = stage / task
            extract_dir(src, m["dir"], d)
            got[task] = sorted(d.iterdir())
        elif "path" in m:  # plain file/dir on disk
            p = (ROOT / m["path"]).resolve()
            if p.is_dir():
                d = stage / task
                shutil.copytree(p, d)
                got[task] = sorted(d.iterdir())
            else:
                out = stage / p.name
                shutil.copyfile(p, out)
                got[task] = [out]
        else:
            raise ValueError(f"bad member spec for {task}: {m}")
    return got


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--spec", required=True, help="portfolio spec json")
    ap.add_argument("--out", default="submission.zip")
    ap.add_argument("--manifest", default="")
    args = ap.parse_args()

    spec = json.loads(Path(args.spec).read_text())
    out = (ROOT / args.out) if not Path(args.out).is_absolute() else Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)

    with tempfile.TemporaryDirectory() as tmp:
        stage = Path(tmp) / "stage"
        stage.mkdir()
        got = collect(spec, stage)
        # canonical order: invsqrt, dqi, dfthcsos/*
        order: list[tuple[str, Path]] = []
        for task in ("invsqrt", "dqi", "dfthcsos"):
            for p in sorted(got.get(task, [])):
                rel = p.relative_to(stage).as_posix()
                order.append((rel, p))
        missing = {"invsqrt", "dqi", "dfthcsos"} - set(got)
        if missing:
            print(f"WARNING: portfolio missing tasks {missing}", file=sys.stderr)
        with zipfile.ZipFile(out, "w", compression=zipfile.ZIP_DEFLATED) as z:
            for rel, p in order:
                z.write(p, arcname=rel)
        manifest = {
            "name": spec.get("name", out.stem),
            "zip": str(out),
            "zip_bytes": out.stat().st_size,
            "zip_sha256": sha256(out),
            "members": [
                {"path": rel, "bytes": p.stat().st_size, "sha256": sha256(p)}
                for rel, p in order
            ],
            "provenance": spec.get("provenance", {}),
        }
    mf = Path(args.manifest) if args.manifest else ROOT / "data/manifests" / f"portfolio_{manifest['name']}.json"
    mf.parent.mkdir(parents=True, exist_ok=True)
    mf.write_text(json.dumps(manifest, indent=2) + "\n")
    print(f"wrote {out} ({manifest['zip_bytes']:,} bytes, {len(manifest['members'])} members)")
    for m in manifest["members"]:
        print(f"  {m['bytes']:>12,}  {m['path']}  {m['sha256'][:16]}")
    print(f"manifest -> {mf}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
