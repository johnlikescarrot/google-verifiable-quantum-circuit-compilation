#!/usr/bin/env python3
"""Independent packed-bit simulator for the two 1208 KMX inverse helpers.

This checker has no kickmix dependency and does not import Sol-C's checker.
Every packed bit is one of the 4096 possible GF(2^12) source values.  It
interprets the literal KMX gate stream, records HMR and guarded-phase
coefficients, and checks the manifest's physical output order.
"""
from __future__ import annotations

import hashlib
import json
import re
import sys
from collections import Counter
from pathlib import Path


ROOT = Path("/home/user/work/bundle/pkg_1208/out/work/reverse_arch/low_workspace_inverse")
OUT = Path("/home/user/work/out/research/relay1208_independent")
LANES = 1 << 12
ALL = (1 << LANES) - 1
MOD = 0x1053  # x^12 + x^6 + x^4 + x + 1, as used by the G15 GF(2^12) field.


def gf_mul(a: int, b: int) -> int:
    acc = 0
    while b:
        if b & 1:
            acc ^= a
        b >>= 1
        a <<= 1
        if a & 0x1000:
            a ^= MOD
    return acc


def gf_pow(a: int, n: int) -> int:
    out = 1
    while n:
        if n & 1:
            out = gf_mul(out, a)
        n >>= 1
        if n:
            a = gf_mul(a, a)
    return out


def qid(s: str) -> int:
    m = re.fullmatch(r"q(\d+)", s)
    if not m:
        raise ValueError(f"not a quantum wire: {s}")
    i = int(m.group(1))
    if not 0 <= i < 26:
        raise ValueError(f"wire out of declared range: {s}")
    return i


def bitmask_for_source_bit(j: int) -> int:
    m = 0
    for x in range(LANES):
        if (x >> j) & 1:
            m |= 1 << x
    return m


def run_one(name: str, meta: dict, raw_override: bytes | None = None) -> dict:
    path = ROOT / f"{name}.kmx"
    raw = path.read_bytes() if raw_override is None else raw_override
    digest = hashlib.sha256(raw).hexdigest()
    if raw_override is None and digest != meta["sha256"]:
        raise AssertionError(f"{name}: KMX sha256 differs from manifest")

    q = [0] * 26
    for j in range(12):
        q[j] = bitmask_for_source_bit(j)

    # A coefficient mask has one lane bit for every source value on which
    # that HMR outcome contributes a minus sign.
    phase_by_outcome: dict[str, int] = {}
    phase_without_outcome = 0
    hmr_order: list[str] = []
    counts: Counter[str] = Counter()
    for lineno, line in enumerate(raw.decode().splitlines(), 1):
        fields = line.split()
        if not fields or fields[0] == "INFO_TAG":
            continue
        op, *args = fields
        counts[op] += 1
        if op == "HMR":
            if len(args) != 2:
                raise ValueError((lineno, line))
            wire, outcome = qid(args[0]), args[1]
            if not re.fullmatch(r"b\d+", outcome) or outcome in phase_by_outcome:
                raise ValueError(f"duplicate or malformed HMR outcome at {lineno}: {line}")
            hmr_order.append(outcome)
            phase_by_outcome[outcome] = q[wire]
            q[wire] = 0
            continue

        guard = None
        if "if" in args:
            ix = args.index("if")
            if ix + 2 != len(args):
                raise ValueError((lineno, line))
            guard = args[ix + 1]
            args = args[:ix]
            if guard not in phase_by_outcome:
                raise ValueError(f"phase guard is not a prior HMR outcome at {lineno}: {line}")

        if op == "X":
            (a,) = map(qid, args)
            q[a] ^= ALL
        elif op == "CX":
            a, b = map(qid, args)
            q[b] ^= q[a]
        elif op == "CCX":
            a, b, c = map(qid, args)
            q[c] ^= q[a] & q[b]
        elif op == "SWAP":
            a, b = map(qid, args)
            q[a], q[b] = q[b], q[a]
        elif op == "CSWAP":
            control, a, b = map(qid, args)
            delta = q[control] & (q[a] ^ q[b])
            q[a] ^= delta
            q[b] ^= delta
        elif op in ("Z", "CZ", "CCZ"):
            if len(args) != {"Z": 1, "CZ": 2, "CCZ": 3}[op]:
                raise ValueError((lineno, line))
            term = ALL
            for arg in args:
                term &= q[qid(arg)]
            if guard is None:
                phase_without_outcome ^= term
            else:
                phase_by_outcome[guard] ^= term
        else:
            raise ValueError(f"unsupported KMX op at {lineno}: {line}")

    if len(hmr_order) != 11 or set(hmr_order) != {f"b{i}" for i in range(11)}:
        raise AssertionError(f"{name}: expected 11 unique outcomes b0..b10; got {hmr_order}")

    expected_map = []
    for x in range(LANES):
        expected_map.append(1 if name == "inv1" and x == 0 else (0 if x == 0 else gf_pow(x, 4094)))
    if any(gf_mul(x, expected_map[x]) != (0 if x == 0 else 1) for x in range(LANES)):
        raise AssertionError("field inverse table failed its independent multiplication check")

    input_bad = 0
    for j in range(12):
        want = bitmask_for_source_bit(j)
        input_bad += (q[j] ^ want).bit_count()

    output_bad = 0
    output_order = meta["output"]
    if len(output_order) != 12:
        raise AssertionError(f"{name}: manifest output order is not 12 wires")
    for bit, wire in enumerate(output_order):
        want = 0
        for x, y in enumerate(expected_map):
            if (y >> bit) & 1:
                want |= 1 << x
        output_bad += (q[qid(wire)] ^ want).bit_count()

    scratch_bad = sum(q[qid(wire)].bit_count() for wire in meta["clean_at_return"])
    phase_bad = phase_without_outcome.bit_count() + sum(mask.bit_count() for mask in phase_by_outcome.values())
    t_count = counts["CCX"] + counts["CCZ"] + counts["CSWAP"]
    bad = input_bad or output_bad or scratch_bad or phase_bad
    return {
        "name": name,
        "status": "PASS" if not bad else "FAIL",
        "inputs_checked": LANES,
        "source_preservation_bit_checks": LANES * 12,
        "manifest_output_order": output_order,
        "output_bit_checks": LANES * 12,
        "scratch_bits_checked": LANES * len(meta["clean_at_return"]),
        "scratch_wires": meta["clean_at_return"],
        "HMR_outcomes": hmr_order,
        "phase_coefficient_checks": LANES * (len(hmr_order) + 1),
        "phase_coefficient_mismatches": phase_bad,
        "source_mismatches": input_bad,
        "output_mismatches": output_bad,
        "scratch_mismatches": scratch_bad,
        "Toffoli_equivalent_T": t_count,
        "manifest_T": meta["T"],
        "gate_counts": dict(sorted(counts.items())),
        "sha256": digest,
        "notes": "Literal KMX simulated by this checker with 4096 packed truth-table lanes; HMR source values, guarded Z/CZ/CCZ terms, and constant phase are accumulated independently.",
    }


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    manifest = json.loads((ROOT / "manifest.json").read_text())
    results = []
    for name in ("inv0", "inv1"):
        meta = next(row for row in manifest["rows"] if row["name"] == name)
        result = run_one(name, meta)
        results.append(result)
        print(json.dumps(result, sort_keys=True), flush=True)
        (OUT / f"{name}_independent.json").write_text(json.dumps(result, indent=2) + "\n")
    # A one-control mutation must leave the value map intact and break the
    # outcome-0 phase column, demonstrating that the checker consumes the
    # literal guarded-phase operands instead of trusting the manifest.
    inv0_meta = next(row for row in manifest["rows"] if row["name"] == "inv0")
    mutated = (ROOT / "inv0.kmx").read_text()
    needle = "CZ q20 q10 if b0"
    if mutated.count(needle) != 1:
        raise AssertionError("fault-test anchor is not unique")
    mutated = mutated.replace(needle, "CZ q20 q11 if b0", 1).encode()
    fault = run_one("inv0", inv0_meta, mutated)
    fault["expected_status"] = "FAIL"
    fault["fault_description"] = "changed first conditional-CZ operand q10 to q11"
    if fault["status"] != "FAIL" or fault["output_mismatches"] or not fault["phase_coefficient_mismatches"]:
        raise AssertionError(f"phase mutation was not rejected cleanly: {fault}")
    (OUT / "fault_injection_independent.json").write_text(json.dumps(fault, indent=2) + "\n")
    summary = {
        "status": "PASS" if all(r["status"] == "PASS" for r in results) else "FAIL",
        "method": "independent packed-bit literal-KMX simulator; no Sol-C checker imports or dependencies",
        "results": results,
        "fault_injection": fault,
    }
    (OUT / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    return 0 if summary["status"] == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
