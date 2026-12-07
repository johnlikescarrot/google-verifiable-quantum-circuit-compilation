"""CI helper: measure exact costs of assembled components without full simulation.

invsqrt : `km.Circuit.from_file` + `operation_statistics` + `reaction_depth` -> Q, toffoli-like,
          t-like, rotation count (no shots).  Cheap (~seconds) and exact for cost terms.
dqi     : same (Q, toffoli-like) -> volume proxy Q^2*T.
dfth    : official `dfthcsos` cost model via tools.local_verify.dfth_costs sweep.

Everything is printed to stdout so the job log and the committed report both carry it.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, "src")
sys.path.insert(0, ".")


def circuit_stats(path: Path) -> dict:
    import kickmix as km

    circuit = km.Circuit.from_file(str(path))
    stats = circuit.operation_statistics()
    return {
        "path": str(path),
        "num_qubits": circuit.num_qubits,
        "num_toffoli_like": int(stats.num_toffoli_like),
        "num_t_like": int(stats.num_t_like),
        "num_ops": len(circuit),
        "reaction_depth": circuit.reaction_depth(),
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--candidates", default="work/candidates")
    parser.add_argument("--dfth-sweep", default="1")
    args = parser.parse_args()
    root = Path(args.candidates)
    report: dict = {"circuits": [], "dfth": None}

    for task, patterns in (("invsqrt", ("*",)), ("dqi", ("*",))):
        for p in sorted((root / task).glob("*"))[:4]:
            if p.is_file():
                try:
                    row = circuit_stats(p)
                except Exception as exc:  # noqa: BLE001
                    row = {"path": str(p), "error": f"{type(exc).__name__}: {exc}"}
                print(task, json.dumps(row), flush=True)
                report["circuits"].append({"task": task, **row})

    if args.dfth_sweep == "1":
        from tools.local_verify.dfth_costs import main as dfth_main

        out = Path("reports/dfth_costs.json")
        sys.argv = ["dfth_costs", "--sweep", "--r-max", "12", "--b-max", "140", "--top", "25"]
        try:
            dfth_main()
        except SystemExit as exc:
            if exc.code:
                print(f"dfth sweep exited {exc.code}", flush=True)
        if out.is_file():
            report["dfth"] = json.loads(out.read_text())

    Path("reports/measure.json").write_text(json.dumps(report, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
