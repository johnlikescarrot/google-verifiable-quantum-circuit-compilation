"""CI helper: analyse/compact the harvested invsqrt circuit and commit it for offline iteration."""

from __future__ import annotations

import argparse
import json
import shutil
import sys
from pathlib import Path

sys.path.insert(0, "src")
sys.path.insert(0, ".")


def kmx_text(circuit) -> str:
    import kickmix as km

    return "\n".join(line for line in str(circuit).splitlines()) + "\n"


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--candidates", default="work/candidates")
    parser.add_argument("--commit-dir", default="research/invsqrt")
    args = parser.parse_args()

    import kickmix as km
    from vqcc.optimizers import circuit_to_kmx_lines, extract_qubit_indices, parse_kmx_line
    from vqcc.optimizers.invsqrt_opt import optimize_kmx_lines

    root = Path(args.candidates) / "invsqrt"
    best = None
    for p in sorted(root.glob("*")):
        c = km.Circuit.from_file(str(p))
        if best is None or c.num_qubits < best[1].num_qubits:
            best = (p, c)
    if best is None:
        print("no invsqrt candidates")
        return 1
    path, circuit = best
    stats = circuit.operation_statistics()
    lines = circuit_to_kmx_lines(km, circuit)
    print(f"source {path} Q={circuit.num_qubits} toff={stats.num_toffoli_like} ops={len(circuit)}")

    # Peaks: how many distinct qubits are actually touched, and the live-ancilla profile.
    used = set()
    registers = []
    for raw in lines:
        s = raw.strip()
        if not s:
            continue
        if s.startswith("REGISTER") or s.startswith("APPEND"):
            registers.append(s)
        op, args, cond = parse_kmx_line(raw)
        if not op or op in {"REGISTER", "APPEND_TO_REGISTER", "DECLARE", "SET", "PUSH_CONDITION", "POP_CONDITION"}:
            continue
        used.update(extract_qubit_indices(args))
    print(f"distinct qubits touched: {len(used)} max={max(used) if used else -1}")
    for reg in registers[:10]:
        print("  ", reg)

    out_dir = Path(args.commit_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(path, out_dir / "harvested_invsqrt.kmb")
    report = {
        "source": str(path),
        "num_qubits": circuit.num_qubits,
        "num_toffoli_like": int(stats.num_toffoli_like),
        "num_t_like": int(stats.num_t_like),
        "num_ops": len(circuit),
        "distinct_qubits": len(used),
        "registers": registers,
        "variants": [],
    }

    for reset_aware in (True, False):
        try:
            new_lines, report_c = optimize_kmx_lines(lines, reset_aware=reset_aware)
            c2 = km.Circuit("\n".join(new_lines) + "\n")
            s2 = c2.operation_statistics()
            row = {
                "reset_aware": reset_aware,
                "num_qubits": c2.num_qubits,
                "num_toffoli_like": int(s2.num_toffoli_like),
                "report": report_c,
            }
            c2.to_file(str(out_dir / f"compacted_{'ra' if reset_aware else 'plain'}.kmb"))
            print("compacted", json.dumps(row)[:400])
            report["variants"].append(row)
        except Exception as exc:  # noqa: BLE001
            print(f"compaction(reset_aware={reset_aware}) failed: {type(exc).__name__}: {exc}")

    Path("reports/invsqrt_analysis.json").write_text(json.dumps(report, indent=1))
    Path("reports/invsqrt_kmx_head.txt").write_text("\n".join(lines[:200]) + "\n")
    print("wrote reports/invsqrt_analysis.json")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
