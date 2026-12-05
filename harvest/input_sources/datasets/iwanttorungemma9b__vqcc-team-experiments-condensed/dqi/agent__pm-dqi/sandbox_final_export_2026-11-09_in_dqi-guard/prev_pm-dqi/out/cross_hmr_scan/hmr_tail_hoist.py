#!/usr/bin/env python3
"""Find and apply exact HMR hoists across target-only X/CX/CCX tails.

For an unconditional X-basis measurement/reset HMR(q,b), any reversible write
X_q^F immediately before the measurement can be moved after the HMR as the
measurement-conditioned phase (-1)^(b F).  X/CX/CCX target writes therefore
become (respectively) a global phase, conditional Z, or conditional CZ.  The
scanner permits arbitrary intervening operations disjoint from q and existing
classical conditions, but rejects a move if q has another interaction, the HMR
is conditional, or its result bit is read/overwritten inside the moved range.

This is an exact algebraic rewrite; the static Toffoli estimate is the number
of CCX target writes replaced.  The emitter preserves the original conditions
and inserts the new measurement-bit condition with PUSH/POP_CONDITION.
"""
from __future__ import annotations

import argparse
import json
import lzma
import re
from collections import defaultdict
from dataclasses import dataclass, field
from pathlib import Path


BIT_RE = re.compile(r"!?b\d+")


@dataclass
class Gate:
    line: int
    raw: str
    op: str
    args: tuple[str, ...]
    stack: tuple[str, ...]
    stack_lines: tuple[int, ...]
    suffix: tuple[str, ...] = ()


@dataclass
class Tail:
    gates: list[Gate] = field(default_factory=list)
    last_barrier_line: int = 0


def input_open(path: Path):
    return lzma.open(path, "rt", encoding="utf-8", newline="") if path.suffix == ".xz" else path.open("rt", encoding="utf-8", newline="")


def parse_conditions(tokens: list[str], stack: list[tuple[str, int]]):
    if "if" not in tokens:
        return ()
    i = tokens.index("if")
    return tuple(tokens[i + 1 :])


def gate_qargs(args: tuple[str, ...]) -> list[int]:
    return [int(x[1:]) for x in args if re.fullmatch(r"q\d+", x)]


def scan(path: Path) -> dict:
    tails: dict[int, Tail] = defaultdict(Tail)
    last_bit_read: dict[str, int] = defaultdict(int)
    last_bit_write: dict[str, int] = defaultdict(int)
    cond_stack: list[tuple[str, int]] = []
    candidates: list[dict] = []
    hmr_seen = 0
    target_writes = 0
    rejected = defaultdict(int)

    with input_open(path) as f:
        for line_no, raw in enumerate(f, 1):
            t = raw.split()
            if not t or t[0] == "INFO_TAG" or t[0] in ("APPEND_TO_REGISTER", "REGISTER"):
                continue
            op = t[0]
            if op == "PUSH_CONDITION":
                if len(t) != 3 or t[1] != "if":
                    raise ValueError(f"unsupported PUSH_CONDITION at {line_no}: {raw.rstrip()}")
                cond_stack.append((t[2], line_no))
                for b in BIT_RE.findall(t[2]):
                    last_bit_read[b.lstrip("!")] = line_no
                continue
            if op == "POP_CONDITION":
                if not cond_stack:
                    raise ValueError(f"unmatched POP_CONDITION at {line_no}")
                cond_stack.pop()
                continue

            if "if" in t:
                i = t.index("if")
                args = tuple(t[1:i])
                suffix = tuple(t[i + 1 :])
            else:
                args = tuple(t[1:])
                suffix = ()
            stack_bits = tuple(x[0] for x in cond_stack)
            stack_lines = tuple(x[1] for x in cond_stack)
            for b in BIT_RE.findall(raw):
                name = b.lstrip("!")
                # HMR's second operand writes a classical measurement result.
                if op == "HMR" and len(args) >= 2 and args[1] == name:
                    continue
                last_bit_read[name] = line_no

            if op == "HMR":
                hmr_seen += 1
                if len(args) < 2 or not re.fullmatch(r"q\d+", args[0]) or not re.fullmatch(r"b\d+", args[1]):
                    raise ValueError(f"unsupported HMR syntax at {line_no}: {raw.rstrip()}")
                q, bit = int(args[0][1:]), args[1]
                tail = tails[q]
                if tail.gates:
                    # A recycled measurement name may still be read or
                    # overwritten after some q-target writes. Keep that
                    # prefix in place and move HMR only across the suffix
                    # after the last old-value use/write.
                    last_old_bit_event = max(last_bit_read[bit], last_bit_write[bit])
                    suffix_index = next((i for i, g in enumerate(tail.gates)
                                         if g.line > last_old_bit_event), len(tail.gates))
                    tail_suffix = tail.gates[suffix_index:]
                    ccx_count = sum(g.op == "CCX" for g in tail_suffix)
                    unconditional = not stack_bits and not suffix
                    if not unconditional:
                        rejected["conditional_hmr"] += 1
                    elif not tail_suffix:
                        rejected["no_target_write_after_measurement_bit_last_use"] += 1
                    elif ccx_count == 0:
                        rejected["no_ccx_in_tail"] += 1
                    else:
                        first = tail_suffix[0]
                        insert_before = first.line
                        if first.stack_lines:
                            insert_before = first.stack_lines[0]
                        if any(g.line >= insert_before for g in tail.gates[:suffix_index]):
                            rejected["would_cross_unchanged_target_prefix"] += 1
                        elif tail.last_barrier_line >= insert_before:
                            rejected["would_cross_non_target_q_interaction"] += 1
                        elif last_bit_read[bit] >= insert_before or last_bit_write[bit] >= insert_before:
                            # A previous value under this recycled classical name would
                            # be observed earlier after hoisting the HMR.
                            rejected["measurement_bit_reused_in_moved_range"] += 1
                        else:
                            candidates.append({
                                "hmr_line": line_no,
                                "qubit": q,
                                "bit": bit,
                                "insert_before_line": insert_before,
                                "first_target_line": first.line,
                                "target_lines": [g.line for g in tail_suffix],
                                "target_ops": [g.op for g in tail_suffix],
                                "target_gates": [
                                    {"line": g.line, "op": g.op, "args": list(g.args),
                                     "stack": list(g.stack), "suffix": list(g.suffix)}
                                    for g in tail_suffix
                                ],
                                "saved_static_T_estimate": ccx_count,
                                "unchanged_target_prefix_count": suffix_index,
                                "conditional_target_gates": sum(bool(g.stack or g.suffix) for g in tail_suffix),
                            })
                # HMR closes q's tail.  The output name is assigned at this line.
                tail.gates.clear()
                tail.last_barrier_line = line_no
                last_bit_write[bit] = line_no
                continue

            # Identify only the three reversible target-write forms accepted by
            # the Kraus identity.  Any other touch is a boundary for that q.
            target_q = None
            if op == "X" and len(args) >= 1 and re.fullmatch(r"q\d+", args[0]):
                target_q = int(args[0][1:])
            elif op == "CX" and len(args) >= 2 and re.fullmatch(r"q\d+", args[1]):
                target_q = int(args[1][1:])
            elif op == "CCX" and len(args) >= 3 and re.fullmatch(r"q\d+", args[2]):
                target_q = int(args[2][1:])
            qargs = gate_qargs(args)
            if target_q is not None:
                g = Gate(line_no, raw, op, args, stack_bits, stack_lines, suffix)
                tails[target_q].gates.append(g)
                target_writes += 1
                for q in set(qargs) - {target_q}:
                    tails[q].gates.clear()
                    tails[q].last_barrier_line = line_no
            else:
                for q in set(qargs):
                    tails[q].gates.clear()
                    tails[q].last_barrier_line = line_no

    by_op = defaultdict(int)
    total_saved = 0
    for c in candidates:
        total_saved += c["saved_static_T_estimate"]
        for op in c["target_ops"]:
            by_op[op] += 1
    return {
        "input": str(path),
        "status": "screened_exact_target_only_hoists",
        "hmr_count": hmr_seen,
        "target_write_count": target_writes,
        "candidate_count": len(candidates),
        "candidate_ccx_count": sum(c["target_ops"].count("CCX") for c in candidates),
        "candidate_cx_count": sum(c["target_ops"].count("CX") for c in candidates),
        "candidate_x_count": sum(c["target_ops"].count("X") for c in candidates),
        "estimated_static_T_saving": total_saved,
        "rejections": dict(rejected),
        "candidates": candidates,
        "limitations": [
            "The stream scanner is deliberately conservative: any non-target interaction with the measured qubit ends its candidate tail.",
            "The emitter must be followed by official verification; this scan only certifies the local Kraus identity and bit-name liveness conditions.",
        ],
    }


def emit(src: Path, dst: Path, result: dict) -> dict:
    inserts: dict[int, list[str]] = defaultdict(list)
    moved_hmrs: set[int] = set()
    replacements: dict[int, tuple[str, str]] = {}
    used_target_lines: set[int] = set()
    for c in result["candidates"]:
        hmr = f"HMR q{c['qubit']} {c['bit']}\n"
        inserts[c["insert_before_line"]].append(hmr)
        moved_hmrs.add(c["hmr_line"])
        for g in c["target_gates"]:
            ln, op, args = g["line"], g["op"], g["args"]
            if ln in used_target_lines:
                raise ValueError(f"overlapping candidate target line {ln}")
            used_target_lines.add(ln)
            if op == "X":
                replacements[ln] = ("", "drop target X as branch-global phase")
            elif op == "CX":
                phase_op, phase_args = "Z", [args[0]]
                original_suffix = (" if " + " ".join(g["suffix"])) if g["suffix"] else ""
                replacements[ln] = (
                    f"PUSH_CONDITION if {c['bit']}\n{phase_op} {phase_args[0]}{original_suffix}\nPOP_CONDITION\n",
                    "CX target write -> measurement-conditioned Z",
                )
            elif op == "CCX":
                phase_op, phase_args = "CZ", args[:2]
                original_suffix = (" if " + " ".join(g["suffix"])) if g["suffix"] else ""
                replacements[ln] = (
                    f"PUSH_CONDITION if {c['bit']}\n{phase_op} {' '.join(phase_args)}{original_suffix}\nPOP_CONDITION\n",
                    "CCX target write -> measurement-conditioned CZ",
                )
            else:
                raise ValueError(f"unsupported replacement {op} at {ln}")

    opener = lzma.open if src.suffix == ".xz" else open
    emitted_lines = 0
    with opener(src, "rt", encoding="utf-8", newline="") as fin, dst.open("wt", encoding="utf-8", newline="") as fout:
        for line_no, raw in enumerate(fin, 1):
            for hmr in inserts.get(line_no, ()):
                fout.write(hmr)
            if line_no in moved_hmrs:
                continue
            if line_no in replacements:
                fout.write(replacements[line_no][0])
            else:
                fout.write(raw)
            emitted_lines += 1
    return {
        "candidate_count": len(result["candidates"]),
        "moved_hmr_count": len(moved_hmrs),
        "rewritten_target_gate_count": len(used_target_lines),
        "dropped_x_count": sum(1 for x in replacements.values() if not x[0]),
        "candidate_static_T_saving_estimate": result["estimated_static_T_saving"],
        "output": str(dst),
        "emitted_source_lines": emitted_lines,
    }


def main():
    p = argparse.ArgumentParser()
    p.add_argument("input", type=Path)
    p.add_argument("--out", type=Path, required=True, help="scan JSON")
    p.add_argument("--rewrite", type=Path, help="also emit rewritten KMX")
    a = p.parse_args()
    r = scan(a.input)
    a.out.parent.mkdir(parents=True, exist_ok=True)
    if a.rewrite:
        r["rewrite"] = emit(a.input, a.rewrite, r)
    a.out.write_text(json.dumps(r, indent=2) + "\n")
    print(json.dumps({k: r[k] for k in (
        "hmr_count", "target_write_count", "candidate_count", "candidate_ccx_count",
        "candidate_cx_count", "candidate_x_count", "estimated_static_T_saving", "rejections",
    )}, indent=2))


if __name__ == "__main__":
    main()
