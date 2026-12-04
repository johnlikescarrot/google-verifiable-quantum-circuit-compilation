"""Exact value-dependency audit of the three tagged unconvert head_phase scopes."""
from __future__ import annotations

import json
import lzma
import re
from pathlib import Path

STREAM = Path("/home/user/work/bundle/dqi_sections/unconvert.kmx.xz")
Q_RE = re.compile(r"\bq(\d+)\b")
results = []
scope = None
stack: list[str] = []


def xor_into(dst: set[frozenset[int]], src: set[frozenset[int]]) -> None:
    for term in src:
        if term in dst:
            dst.remove(term)
        else:
            dst.add(term)


def multiply_linear(a: set[frozenset[int]], b: set[frozenset[int]]) -> set[frozenset[int]]:
    out: set[frozenset[int]] = set()
    for aa in a:
        for bb in b:
            term = aa | bb
            if term in out:
                out.remove(term)
            else:
                out.add(term)
    return out


def new_scope(line_no: int) -> dict:
    # Each physical qubit begins as its own Boolean variable. A monomial is
    # encoded by the set of its variable indices; empty set is the constant 1.
    return {
        "start": line_no,
        "poly": [{frozenset((q,))} for q in range(892)],
        "ops": {},
        "ccx_controls_nonlinear": [],
        "cz_with_nonlinear_data": [],
        "measurements": [],
        "max_degree": 1,
    }


with lzma.open(STREAM, "rt") as stream:
    for line_no, line in enumerate(stream, 1):
        if line.startswith("INFO_TAG "):
            value = line.split('"', 1)[1].rsplit('"', 1)[0]
            if value.startswith("@enter:"):
                name = value[7:]
                stack.append(name)
                if name == "head_phase":
                    scope = new_scope(line_no)
            elif value.startswith("@exit:"):
                name = value[6:]
                if name == "head_phase" and scope is not None:
                    scope["end"] = line_no
                    # Count product-dependent data remaining in live registers.
                    live = []
                    for q, p in enumerate(scope["poly"]):
                        if any(len(term) >= 2 for term in p):
                            live.append(q)
                    scope["live_nonlinear_qubits_at_exit"] = live
                    results.append(scope)
                    scope = None
                if stack and stack[-1] == name:
                    stack.pop()
            continue
        if scope is None:
            continue

        parts = line.split()
        if not parts:
            continue
        op = parts[0]
        scope["ops"][op] = scope["ops"].get(op, 0) + 1
        qs = [int(v) for v in Q_RE.findall(line)]
        state = scope["poly"]

        if op == "X" and qs:
            const = frozenset()
            p = state[qs[0]]
            if const in p:
                p.remove(const)
            else:
                p.add(const)
        elif op == "CX" and len(qs) >= 2:
            xor_into(state[qs[1]], state[qs[0]])
        elif op == "SWAP" and len(qs) >= 2:
            state[qs[0]], state[qs[1]] = state[qs[1]], state[qs[0]]
        elif op == "CCX" and len(qs) >= 3:
            c1, c2, target = qs[:3]
            if any(len(term) >= 2 for q in (c1, c2) for term in state[q]):
                scope["ccx_controls_nonlinear"].append({"line": line_no, "gate": line.rstrip()})
            prod = multiply_linear(state[c1], state[c2])
            if any(len(term) > 2 for term in prod):
                scope["max_degree"] = max(scope["max_degree"], max(len(t) for t in prod))
            xor_into(state[target], prod)
            scope["max_degree"] = max(scope["max_degree"], max((len(t) for t in state[target]), default=0))
        elif op == "HMR" and qs:
            q = qs[0]
            p = state[q]
            degrees = [len(term) for term in p]
            scope["measurements"].append({
                "line": line_no,
                "qubit": q,
                "classical": parts[2] if len(parts) > 2 else None,
                "polynomial_terms": len(p),
                "max_degree": max(degrees, default=0),
                "nonlinear_terms": sum(d >= 2 for d in degrees),
            })
            state[q] = set()
        elif op == "CZ" and len(qs) >= 2:
            tainted = [q for q in qs[:2] if any(len(term) >= 2 for term in state[q])]
            if tainted:
                scope["cz_with_nonlinear_data"].append({
                    "line": line_no, "gate": line.rstrip(), "tainted_qubits": tainted,
                })

for row in results:
    row["ops"].pop("INFO_TAG", None)
    row.pop("poly", None)
    print(json.dumps({
        "start": row["start"], "end": row["end"], "ops": row["ops"],
        "ccx_nonlinear_controls": len(row["ccx_controls_nonlinear"]),
        "cz_nonlinear_data": len(row["cz_with_nonlinear_data"]),
        "measurement_count": len(row["measurements"]),
        "measurement_nonlinear_terms": sum(m["nonlinear_terms"] for m in row["measurements"]),
        "live_nonlinear_qubits_at_exit": row["live_nonlinear_qubits_at_exit"],
    }))

out = Path(__file__).with_name("head_phase_audit.json")
out.write_text(json.dumps(results, indent=2) + "\n")
