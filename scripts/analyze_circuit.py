#!/usr/bin/env python3
"""Offline structural analysis of kickmix circuits: qubits, Toffolis, T-gates, registers.

No simulation: instant. Gives the cost-relevant numbers and register layout so we can tell
what a circuit is and where its cost sits.

    python scripts/analyze_circuit.py FILE...
"""
from __future__ import annotations

import json
import pathlib
import sys

sys.path[:0] = ["work/comp/verifiers"]
try:  # Prefer the PyPI wheel (built for this image); the competition .so needs GLIBCXX 3.4.32.
    import kickmix as km  # noqa: E402
except ImportError:
    sys.path.append("work/comp/kickmix")
    import kickmix as km  # noqa: E402

BASELINES = {"invsqrt": 2076774.233715282, "dqi": 24439463583672.93, "dfthcsos": 3355599588.3155365}


def info(path: pathlib.Path) -> dict:
    c = km.Circuit.from_file(path, format=path.suffix.removeprefix("."))
    st = c.operation_statistics()
    ops = dict(st)
    out = {
        "file": path.name,
        "bytes": path.stat().st_size,
        "num_qubits": c.num_qubits,
        "num_bits": c.num_bits,
        "num_registers": c.num_registers,
        "num_ops": len(c),
        "toffoli_like": int(st.num_toffoli_like),
        "t_like": int(st.num_t_like),
        "z_pow": int(st.num_z_pow(min_clifford_hierarchy_level=4)),
        "reaction_depth": int(c.reaction_depth()),
        "op_counts": {k: v for k, v in sorted(ops.items(), key=lambda kv: -kv[1])},
        "registers": {str(k): v for k, v in list(dict(c.register_data).items())},
    }
    out["toffoli_equiv"] = out["toffoli_like"] + out["t_like"] / 4
    return out


def main() -> int:
    rows = []
    for arg in sys.argv[1:]:
        p = pathlib.Path(arg)
        if not p.exists():
            print(f"MISSING {arg}")
            continue
        try:
            r = info(p)
        except Exception as exc:  # noqa: BLE001
            print(f"FAIL {p}: {type(exc).__name__}: {exc}")
            continue
        rows.append(r)
        print(
            f"{str(p):58s} Q={r['num_qubits']:5d} bits={r['num_bits']:5d} "
            f"CCX={r['toffoli_like']:8d} T={r['t_like']:7d} ZPOW={r['z_pow']:4d} "
            f"ops={r['num_ops']:9d} depth={r['reaction_depth']:5d}"
        )
        print(f"    registers({len(r['registers'])}): {list(r['registers'].items())[:14]}")
        top = list(r["op_counts"].items())[:8]
        print(f"    ops: {top}")
    if rows:
        print("\n" + json.dumps(rows, indent=1, default=str)[:200])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
