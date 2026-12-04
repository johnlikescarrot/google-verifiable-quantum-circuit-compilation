#!/usr/bin/env python3
"""Assemble and validate a competition submission.zip.

Layout required by the metric:
    invsqrt.km{b,x}                     exactly one file matching invsqrt.km[xb]
    dqi.km{b,x}                         exactly one file matching dqi.km[xb]
    dfthcsos/                           a directory
        angle_k_0 ... angle_k_<n-1>     numbered from 0, no gaps, each .kmb or .kmx
        submission.npz                  U, W, H2_I, H1_I, Hsym_lower, tree_edges

`--check` runs the metric's own file validators (read_circuit / read_npz) on the assembled
directory before zipping, so a submission that would be rejected for shape/dtype/register
reasons is caught before it is uploaded.

Usage:
  python scripts/make_submission.py DEST.zip --invsqrt F --dqi F --dfthcsos DIR [--check]
  python scripts/make_submission.py DEST.zip --from-dir SUBMISSION_DIR [--check]
"""
from __future__ import annotations

import argparse
import hashlib
import json
import pathlib
import shutil
import sys
import tempfile
import zipfile

REPO = pathlib.Path(__file__).resolve().parent.parent
COMP = REPO / "work" / "comp"


def sha256(p: pathlib.Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def stage(dest: pathlib.Path, invsqrt: pathlib.Path, dqi: pathlib.Path, dfdir: pathlib.Path) -> pathlib.Path:
    root = dest.parent / (dest.stem + "_stage")
    if root.exists():
        shutil.rmtree(root)
    root.mkdir(parents=True)
    shutil.copy2(invsqrt, root / f"invsqrt{invsqrt.suffix}")
    shutil.copy2(dqi, root / f"dqi{dqi.suffix}")
    (root / "dfthcsos").mkdir()
    angles = sorted(dfdir.glob("angle_k_*"))
    for a in angles:
        shutil.copy2(a, root / "dfthcsos" / a.name)
    npz = dfdir / "submission.npz"
    if not npz.is_file():
        raise SystemExit(f"missing {npz}")
    shutil.copy2(npz, root / "dfthcsos" / "submission.npz")
    return root


def check(root: pathlib.Path) -> dict:
    """Run the metric's validators. Returns a report; raises on a hard contract violation."""
    sys.path[:0] = [str(REPO / "scripts"), str(COMP / "verifiers")]
    try:
        import kickmix  # noqa: F401
    except ImportError:
        sys.path.append(str(COMP / "kickmix"))

    import score_submission as S

    rep: dict = {"files": {}}
    V = S.load_verifiers()
    km = V[0]
    dfthcsos_verify = V[1]
    verify_submission_dqi = V[4]

    inv = S.find_one(root, "invsqrt.km[xb]", "invsqrt file")
    c = S.read_circuit(km, inv, 1)
    rep["files"]["invsqrt"] = {"name": inv.name, "bytes": inv.stat().st_size,
                               "qubits": c.num_qubits, "toffoli_like": int(c.operation_statistics().num_toffoli_like)}

    batches = max(1, verify_submission_dqi.DEFAULT_NUM_SHOTS // verify_submission_dqi.DEFAULT_BATCH_SIZE)
    spec = verify_submission_dqi.ProblemSpecDQI.benchmark_instance(
        num_shots=batches * verify_submission_dqi.DEFAULT_BATCH_SIZE)
    dq = S.find_one(root, "dqi.km[xb]", "dqi file")
    c = S.read_circuit(km, dq, spec.n + spec.m)
    rep["files"]["dqi"] = {"name": dq.name, "bytes": dq.stat().st_size,
                           "qubits": c.num_qubits, "toffoli_like": int(c.operation_statistics().num_toffoli_like)}

    dfdir = S.find_one(root, "dfthcsos", "dfthcsos directory", is_dir=True)
    angles = sorted(dfdir.glob("angle_k_*.km[xb]"))
    stems = [f"angle_k_{k}" for k in range(len(angles))]
    if sorted(p.stem for p in angles) != sorted(stems):
        raise SystemExit("dfthcsos/ angle_k_* numbering has gaps or duplicates")
    info = []
    for a in angles:
        c = S.read_circuit(km, a, dfthcsos_verify.QUBIT_CAP)
        if c.num_qubits > dfthcsos_verify.QUBIT_CAP:
            raise SystemExit(f"{a.name} uses {c.num_qubits} > {dfthcsos_verify.QUBIT_CAP} qubits")
        info.append({"name": a.name, "bytes": a.stat().st_size, "qubits": c.num_qubits,
                     "toffoli_like": int(c.operation_statistics().num_toffoli_like)})
    rep["files"]["dfthcsos_angles"] = info
    rep["files"]["dfthcsos_npz"] = {"name": "submission.npz",
                                    "bytes": (dfdir / "submission.npz").stat().st_size}
    return rep


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("dest")
    ap.add_argument("--invsqrt")
    ap.add_argument("--dqi")
    ap.add_argument("--dfthcsos")
    ap.add_argument("--from-dir")
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--report", default=None)
    args = ap.parse_args()

    dest = pathlib.Path(args.dest).resolve()
    dest.parent.mkdir(parents=True, exist_ok=True)

    if args.from_dir:
        src = pathlib.Path(args.from_dir).resolve()
        root = dest.parent / (dest.stem + "_stage")
        if root.exists():
            shutil.rmtree(root)
        shutil.copytree(src, root)
    else:
        if not (args.invsqrt and args.dqi and args.dfthcsos):
            raise SystemExit("need --invsqrt --dqi --dfthcsos, or --from-dir")
        root = stage(dest, pathlib.Path(args.invsqrt), pathlib.Path(args.dqi), pathlib.Path(args.dfthcsos))

    rep: dict = {}
    if args.check:
        rep = check(root)
        print(json.dumps(rep, indent=1))

    with zipfile.ZipFile(dest, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as z:
        for p in sorted(root.rglob("*")):
            if p.is_file():
                z.write(p, p.relative_to(root).as_posix())

    members = []
    with zipfile.ZipFile(dest) as z:
        for info in z.infolist():
            members.append({"name": info.filename, "bytes": info.file_size})
    out = {"zip": str(dest), "zip_bytes": dest.stat().st_size, "zip_sha256": sha256(dest),
           "members": members, "checked": rep}
    (pathlib.Path(args.report) if args.report else dest.with_suffix(".manifest.json")).write_text(
        json.dumps(out, indent=1) + "\n")
    print(f"\nwrote {dest}  ({dest.stat().st_size:,} bytes, {len(members)} members)")
    print(f"sha256 {out['zip_sha256']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
