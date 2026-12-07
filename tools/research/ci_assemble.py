"""CI helper: select the cheapest verified candidate per task, assemble and verify an archive."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, "src")
sys.path.insert(0, ".")

from tools.research.research import (  # noqa: E402
    assemble,
    log,
    score_archive,
    sha256_file,
    verify_dfth,
    verify_dqi,
    verify_invsqrt,
)


def pick_dqi(cands: list[Path], *, shots: int, timeout: float) -> tuple[Path | None, float | None, list[dict]]:
    rows = []
    best, best_vol = None, None
    for c in cands:
        if not c.is_file():
            continue
        res = verify_dqi(c, shots=shots, salt="", timeout=timeout)
        j = res.get("json") or {}
        status = j.get("status")
        row = {
            "path": str(c),
            "sha256": sha256_file(c),
            "status": status,
            "num_qubits": j.get("num_qubits"),
            "toffoli_count": j.get("toffoli_count"),
            "error": j.get("error"),
        }
        if status == "PASS":
            vol = (j["num_qubits"] ** 2) * j["toffoli_count"]
            row["volume"] = vol
            if best_vol is None or vol < best_vol:
                best, best_vol = c, vol
        rows.append(row)
        log(f"dqi candidate {c.name}: {status} Q={row['num_qubits']} T={row['toffoli_count']} vol={row.get('volume')}")
    return best, best_vol, rows


def pick_invsqrt(cands: list[Path], *, shots: int, timeout: float) -> tuple[Path | None, float | None, list[dict]]:
    rows = []
    best, best_score = None, None
    for c in cands:
        if not c.is_file():
            continue
        res = verify_invsqrt(c, shots_per_x=shots, salt="", timeout=timeout)
        j = res.get("json") or {}
        row = {
            "path": str(c),
            "sha256": sha256_file(c),
            "status": j.get("status"),
            "score": j.get("score"),
            "num_qubits": j.get("num_qubits"),
            "toffoli_count": j.get("toffoli_count"),
            "error": j.get("error"),
        }
        if j.get("status") == "PASS" and (best_score is None or j["score"] < best_score):
            best, best_score = c, j["score"]
        rows.append(row)
        log(f"invsqrt candidate {c.name}: {row['status']} score={row['score']} Q={row['num_qubits']} T={row['toffoli_count']}")
    return best, best_score, rows


def pick_dfth(cands: list[Path], *, fcidump: Path | None, shots: int, timeout: float) -> tuple[Path | None, float | None, list[dict]]:
    rows = []
    best, best_score = None, None
    for d in cands:
        if not d.is_dir():
            continue
        res = verify_dfth(d, shots_per_address=shots, salt="", timeout=timeout, fcidump=fcidump)
        j = res.get("json") or {}
        row = {
            "path": str(d),
            "status": j.get("status"),
            "score": j.get("score"),
            "num_qubits": j.get("num_qubits"),
            "toffoli_count": j.get("toffoli_count"),
            "error": j.get("error"),
        }
        if j.get("status") == "PASS" and (best_score is None or j["score"] < best_score):
            best, best_score = d, j["score"]
        rows.append(row)
        log(f"dfthcsos candidate {d.name}: {row['status']} score={row['score']} Q={row['num_qubits']} T={row['toffoli_count']}")
    return best, best_score, rows


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--candidates", default="work/candidates")
    parser.add_argument("--fcidump", default="downloads/competition/verifiers/dfthcsos/FeMoCo76o113e.fcidump")
    parser.add_argument("--out-zip", default="artifacts/submission.zip")
    parser.add_argument("--summary-out", default="artifacts/verification_summary.json")
    parser.add_argument("--salts", default="")
    parser.add_argument("--invsqrt-shots", type=int, default=64)
    parser.add_argument("--dqi-shots", type=int, default=102400)
    parser.add_argument("--dfth-shots", type=int, default=64)
    parser.add_argument("--select-dqi-shots", type=int, default=4096)
    parser.add_argument("--select-dfth-shots", type=int, default=8)
    parser.add_argument("--timeout", type=float, default=7200.0)
    parser.add_argument("--max-candidates", type=int, default=8)
    args = parser.parse_args()

    root = Path(args.candidates)
    inv_list = sorted((root / "invsqrt").glob("*"))[: args.max_candidates]
    dqi_list = sorted((root / "dqi").glob("*"))[: args.max_candidates]
    dft_list = sorted([p for p in (root / "dfthcsos").glob("*") if p.is_dir()])[: args.max_candidates]
    fcidump = Path(args.fcidump) if Path(args.fcidump).is_file() else None
    log(f"candidates: inv={len(inv_list)} dqi={len(dqi_list)} dft={len(dft_list)} fcidump={bool(fcidump)}")

    best_inv, inv_score, inv_rows = pick_invsqrt(inv_list, shots=args.invsqrt_shots, timeout=args.timeout)
    best_dqi, dqi_vol, dqi_rows = pick_dqi(dqi_list, shots=args.select_dqi_shots, timeout=args.timeout)
    best_dft, dft_score, dft_rows = pick_dfth(dft_list, fcidump=fcidump, shots=args.select_dfth_shots, timeout=args.timeout)

    selection = {
        "invsqrt": str(best_inv) if best_inv else None,
        "dqi": str(best_dqi) if best_dqi else None,
        "dfthcsos": str(best_dft) if best_dft else None,
        "invsqrt_score": inv_score,
        "dqi_volume": dqi_vol,
        "dfthcsos_score": dft_score,
        "candidates": {
            "invsqrt": inv_rows,
            "dqi": dqi_rows,
            "dfthcsos": dft_rows,
        },
    }
    Path("work").mkdir(exist_ok=True)
    Path("work/selection.json").write_text(json.dumps(selection, indent=1))
    Path("reports").mkdir(exist_ok=True)
    Path("reports/selection.json").write_text(json.dumps(selection, indent=1))
    if not (best_inv and best_dqi and best_dft):
        log("no complete trio; stopping")
        return 1

    out_zip = Path(args.out_zip)
    assemble(best_inv, best_dqi, best_dft, out_zip)
    log(f"assembled {out_zip} ({out_zip.stat().st_size} bytes)")
    salts = [s.strip() for s in args.salts.split(",")] if args.salts else [""]
    summary = score_archive(
        out_zip,
        salts=salts,
        invsqrt_shots_per_x=args.invsqrt_shots,
        dqi_shots=args.dqi_shots,
        dfth_shots=args.dfth_shots,
        timeout=args.timeout,
        fcidump=fcidump,
        workdir=Path("work/score"),
    )
    Path(args.summary_out).parent.mkdir(parents=True, exist_ok=True)
    Path(args.summary_out).write_text(json.dumps(summary, indent=1))
    Path("reports/verification_summary.json").write_text(json.dumps(summary, indent=1))
    log(f"worst-salt GM {summary['worst_salt_gm']:.5f} (all pass: {summary['all_salts_pass']})")
    return 0 if summary["all_salts_pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
