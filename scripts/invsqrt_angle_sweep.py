"""Sweep phase-rotation quantisation of an invsqrt generator and score it exactly.

Motivation (competition cost model, verifier source):
  * a rotation whose angle sits on the Clifford grid is free;
  * a rotation with angle phi ~ 0 (the tiny binary-fraction "carry" exponents) costs
    ``0.56 log2(1/eps) + 5.3`` T gates, i.e. ~20-24 T = 5-6 Toffoli-equivalents, and
    *all* such rotations share the leftover tolerance budget, so the common ``eps`` shrinks
    with their count (the dominant cost);
  * a rotation with a genuinely non-Clifford angle (e.g. phi = 1/3) costs ~2.4 T each.

The trade: keeping a tiny exponent as-is costs ~4x its face value, while snapping it to the
nearest coarse quarter costs an accuracy hit that is *quadratic* in the snap error (the
Toffoli-like term ``Q * (T + sum(rot_cost) + T/4)``).  This script measures the true score of
each candidate with the official verifier and keeps the best.

Usage:
  python scripts/invsqrt_angle_sweep.py --work /tmp/work --gen <generator dir> --out work/invsqrt_best.kmb
"""
from __future__ import annotations

import argparse
import io
import json
import sys
from pathlib import Path


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--work", required=True, help="dir holding verifiers/ and engine/")
    ap.add_argument("--gen", required=True, help="tonylica invsqrt generator directory")
    ap.add_argument("--out", default=None, help="where to copy the best .kmb")
    ap.add_argument("--shots-per-x", type=int, default=1)
    ap.add_argument("--report", default=None)
    args = ap.parse_args()

    work = Path(args.work).resolve()
    gen = Path(args.gen).resolve()
    sys.path.insert(0, str(work / "engine"))
    sys.path.insert(0, str(gen))
    import importlib.util

    spec = importlib.util.spec_from_file_location("v_invsqrt", work / "verifiers" / "invsqrt" / "verify_submission_invsqrt.py")
    v = importlib.util.module_from_spec(spec)
    sys.modules["v_invsqrt"] = v
    spec.loader.exec_module(v)
    build = importlib.util.spec_from_file_location("invsqrt_build", gen / "build.py")
    b = importlib.util.module_from_spec(build)
    sys.modules["invsqrt_build"] = b
    build.loader.exec_module(b)
    import kickmix as km

    results = []

    def score(circuit, label, shots):
        sp = v.ProblemSpecInvSqrt.for_n_p(10, shots_per_x=shots)
        batch = 12 if shots == 1 else 256
        try:
            rep = v.verify(circuit, sp, batch_size=batch)
            return {"label": label, "status": rep["status"], "score": rep["score"],
                    "toffoli_equivalent": rep["toffoli_equivalent"],
                    "rotation_count": rep["rotation_count"], "rotation_eps": rep["rotation_eps"],
                    "num_qubits": rep["num_qubits"],
                    "t_count": rep["t_count"]}
        except Exception as exc:  # noqa: BLE001
            return {"label": label, "status": "FAIL", "error": f"{type(exc).__name__}: {exc}"}

    # 1) as shipped
    base = b.build_circuit() if hasattr(b, "build_circuit") else None
    if base is None:
        raise SystemExit("generator exposes no build_circuit()")
    results.append(score(base, "as shipped", args.shots_per_x))

    # 2) quantise every Z_POW angle in `base_v90.kmx` to a coarse grid, rebuild, re-score.
    src = (gen / "base_v90.kmx")
    if not src.exists():
        raise SystemExit(f"missing {src}")
    # Candidate grids: keep phi on {0, 1/4, 1/2} (all Clifford) or on eighths/sixteenths.
    grids = {
        "quarters": [0.0, 0.25, 0.5, 0.75, 1.0],
        "eighths": [0.0, 0.125, 0.25, 0.375, 0.5, 0.625, 0.75, 0.875, 1.0],
        "thirds": [0.0, 1 / 3, 0.5, 2 / 3, 1.0],
        "halves_and_third": [0.0, 1 / 3, 0.5, 2 / 3, 1.0],
    }
    text = src.read_text()
    for name, grid in grids.items():
        out_lines = []
        for line in text.splitlines():
            if line.startswith("Z_POW "):
                parts = line.split()
                reg, val = parts[1], float(parts[2])
                best = min(grid, key=lambda g: abs(((val - g + 0.5) % 1.0) - 0.5))
                out_lines.append(f"Z_POW {reg} {best!r}")
            else:
                out_lines.append(line)
        cand_path = gen / f"_sweep_{name}.kmx"
        cand_path.write_text("\n".join(out_lines) + "\n")
        try:
            # Rebuild through the generator so the divider/carry/repair passes also run on
            # the quantised angles; base_v90.kmx alone is not the shipped circuit.
            b.PATH = cand_path
            circ = b.build_circuit()
        except Exception as exc:  # noqa: BLE001
            results.append({"label": f"grid {name}", "status": "BUILD_FAIL", "error": f"{type(exc).__name__}: {exc}"})
            continue
        rep = score(circ, f"grid {name}", args.shots_per_x)
        if rep.get("status") == "PASS":
            blob = io.BytesIO(); circ.to_file(blob, format="kmb"); rep["circuit_bytes"] = blob.getvalue()
        results.append(rep)
        cand_path.unlink(missing_ok=True)

    ok = [r for r in results if r.get("status") == "PASS"]
    ok.sort(key=lambda r: r["score"])
    print("\n%-22s %8s %10s %8s %8s %10s" % ("label", "status", "score", "T-eq", "n_rot", "eps"))
    for r in results:
        print("%-22s %8s %10s %8s %8s %10s" % (
            r["label"], r["status"],
            f"{r['score']:.3f}" if "score" in r else "-",
            f"{r['toffoli_equivalent']:.3f}" if "toffoli_equivalent" in r else "-",
            r.get("rotation_count", "-"),
            f"{r['rotation_eps']:.2e}" if r.get("rotation_eps") else "-",
        ))
    if ok:
        print(f"\nBEST: {ok[0]['label']} score={ok[0]['score']:.3f} "
              f"({results[0].get('score', 0)/ok[0]['score']:.4f}x better than shipped)")
    if args.report:
        slim = [{k: v for k, v in r.items() if k != "circuit_bytes"} for r in results]
        Path(args.report).write_text(json.dumps(slim, indent=2) + "\n")
    if args.out and ok and ok[0].get("circuit_bytes"):
        Path(args.out).write_bytes(ok[0]["circuit_bytes"])
        print(f"wrote {args.out}")
    return results


if __name__ == "__main__":
    main()
