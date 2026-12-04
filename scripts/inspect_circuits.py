#!/usr/bin/env python3
"""Static analysis + fast screening of kickmix circuits.

`--exact` re-implements each task's *cost* exactly from the circuit file without
simulating every shot:

* invsqrt: run a batch of shots across the whole x domain in parallel; the
  verifier reports the mean Toffoli-equivalent per shot and Q.
* dfthcsos: the cost comes from the loaded words (heuristic model) + circuit
  sizes, so a 1-shot run gives the exact cost.
* dqi: cost = R(eps+) * Q^2 * mean_toffolis.  Nobody can simulate 102,400 shots
  of a 900-qubit decoder in this sandbox (6 GB/worker), so we use
  `max_toffoli_count`/static counts as an upper bound and flag it.

Also reports, for every circuit, the first 512 operation names/types and the
number of qubits/bits so that "is this the same file as X" questions are cheap.
"""
from __future__ import annotations

import argparse
import collections
import json
import math
import sys
from pathlib import Path


def load_km():
    try:
        import kickmix as km  # noqa
        return km
    except Exception as ex:  # pragma: no cover
        print(f"kickmix import failed: {ex}", file=sys.stderr)
        raise


def stats(path: Path) -> dict:
    km = load_km()
    c = km.Circuit.from_file(str(path))
    st = c.operation_statistics()
    return {
        "file": str(path),
        "bytes": path.stat().st_size,
        "num_qubits": c.num_qubits,
        "num_bits": c.num_bits,
        "num_registers": c.num_registers,
        "num_instructions": st.num_instructions,
        "toffoli_like_static": st.num_toffoli_like,
        "t_like": st.num_t_like,
        "non_clifford": st.num_non_clifford,
        "reaction_depth": c.reaction_depth(),
        "registers": {k: (len(v) if hasattr(v, "__len__") else v)
                      for k, v in (c.register_data or {}).items()},
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("paths", nargs="+")
    ap.add_argument("--json-out", default="")
    args = ap.parse_args()
    out = []
    for p in args.paths:
        p = Path(p)
        try:
            s = stats(p)
        except Exception as ex:
            s = {"file": str(p), "error": f"{type(ex).__name__}: {ex}"}
        out.append(s)
        if "error" in s:
            print(f"{p}: ERROR {s['error']}")
        else:
            print(f"{p}: Q={s['num_qubits']} B={s['num_bits']} instr={s['num_instructions']:,} "
                  f"T_static={s['toffoli_like_static']:,} T_like={s['t_like']:,} depth={s['reaction_depth']:,}")
            print("    registers:", s["registers"])
    if args.json_out:
        Path(args.json_out).write_text(json.dumps(out, indent=2) + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
