#!/usr/bin/env python3
"""Conservative symbolic search for Toffoli products in live affine span.

This scans a line interval of a kickmix KMX stream. Qubit and classical-bit
values are represented as affine XORs of formal input/measurement symbols and
canonical products. A candidate is reported only when the exact symbolic
product controlled by a CCX is in the span of other current qubits and held
classical bits. This abstraction can miss Boolean identities between different
product forms, but a reported linear identity is exact.
"""
from __future__ import annotations

import argparse
import json
import lzma
from dataclasses import dataclass
from pathlib import Path


CONST = 1  # fixed symbol for the affine constant 1


class Exprs:
    def __init__(self):
        self.next_symbol = 1
        self.products: dict[tuple[int, ...], int] = {}
        self.product_by_symbol: dict[int, tuple[int, ...]] = {}
        self.products_created = 0

    def fresh(self) -> int:
        out = 1 << self.next_symbol
        self.next_symbol += 1
        return out

    def product(self, factors: list[int]) -> int:
        # Boolean idempotence and constants are exact simplifications.
        if any(x == 0 for x in factors):
            return 0
        vals = sorted(set(x for x in factors if x != CONST))
        if not vals:
            return CONST
        if len(vals) == 1:
            return vals[0]
        key = tuple(vals)
        bit = self.products.get(key)
        if bit is None:
            bit = self.fresh()
            self.products[key] = bit
            self.product_by_symbol[bit.bit_length() - 1] = key
            self.products_created += 1
        return bit

    def collect_products(self, live_forms: list[int]) -> int:
        """Drop interned product forms unreachable from current live values."""
        reachable: set[int] = set()
        todo: list[int] = []

        def add_product_symbols(form: int) -> None:
            v = form
            while v:
                low = v & -v
                sid = low.bit_length() - 1
                if sid in self.product_by_symbol and sid not in reachable:
                    reachable.add(sid)
                    todo.append(sid)
                v ^= low

        for form in live_forms:
            add_product_symbols(form)
        while todo:
            sid = todo.pop()
            for factor_form in self.product_by_symbol[sid]:
                add_product_symbols(factor_form)

        if len(reachable) == len(self.product_by_symbol):
            return len(reachable)
        self.product_by_symbol = {sid: self.product_by_symbol[sid] for sid in reachable}
        self.products = {key: 1 << sid for sid, key in self.product_by_symbol.items()}
        return len(reachable)


def row_basis(items: list[tuple[int, tuple[str, int | None]]]):
    """Return pivot rows (expression, source-combination mask)."""
    pivots: dict[int, tuple[int, int]] = {}
    labels: list[tuple[str, int | None]] = []
    for expr, label in items:
        idx = len(labels)
        labels.append(label)
        v, combo = expr, 1 << idx
        while v:
            p = v.bit_length() - 1
            old = pivots.get(p)
            if old is None:
                pivots[p] = (v, combo)
                break
            v ^= old[0]
            combo ^= old[1]
    return pivots, labels


def reduce(expr: int, pivots: dict[int, tuple[int, int]]) -> tuple[int, int]:
    v, combo = expr, 0
    while v:
        p = v.bit_length() - 1
        old = pivots.get(p)
        if old is None:
            break
        v ^= old[0]
        combo ^= old[1]
    return v, combo


def parse_cond(tokens: list[str], bits: dict[str, int], symbols: Exprs) -> int:
    """Parse `if bN` or `if !bN` as an affine one-bit condition."""
    if not tokens:
        return CONST
    if tokens[0] != "if" or len(tokens) != 2:
        raise ValueError(f"unsupported condition syntax: {tokens}")
    name = tokens[1]
    neg = name.startswith("!") or name.startswith("~")
    name = name[1:] if neg else name
    if not name.startswith("b"):
        raise ValueError(f"unsupported condition bit {tokens[1]!r}")
    if name not in bits:
        bits[name] = symbols.fresh()
    return bits[name] ^ (CONST if neg else 0)


def run(path: Path, ranges: list[list[int]], nqubits: int,
        excluded: list[list[int]], context_start: int, gc_interval: int,
        source_qubit_range: tuple[int, int] | None = None,
        max_source_count: int | None = None,
        checkpoint_path: Path | None = None):
    ranges = sorted(ranges)
    if not ranges or any(a >= b for a, b in ranges):
        raise ValueError("target ranges must be nonempty half-open intervals")
    for (a, b), (c, d) in zip(ranges, ranges[1:]):
        if b > c:
            raise ValueError(f"target ranges overlap: [{a},{b}) and [{c},{d})")
    for start, end in ranges:
        for a, b in excluded:
            if start < b and a < end:
                raise ValueError(f"scan range [{start},{end}) overlaps excluded [{a},{b})")
    if source_qubit_range is not None:
        qstart, qend = source_qubit_range
        if not (0 <= qstart < qend <= nqubits):
            raise ValueError("source qubit range must be a nonempty subset of the register")
    if max_source_count not in (None, 1, 2):
        raise ValueError("max_source_count must be None (full span), 1, or 2")

    sx = Exprs()
    q = [sx.fresh() for _ in range(nqubits)]
    bits: dict[str, int] = {}
    cond_stack: list[int] = []
    results = [{"line_range_half_open": r, "operations": {}, "hmr_count": 0,
                "ccx_count": 0, "affine_span_hits": []} for r in ranges]
    range_idx = 0
    max_end = ranges[-1][1]
    gc_peak_live_products = 0
    q_live = range(840, nqubits)

    def bit_value(name: str) -> int:
        if name not in bits:
            bits[name] = sx.fresh()
        return bits[name]

    def condition(extra: int) -> int:
        return sx.product(cond_stack + [extra])

    def checkpoint(completed: int, line_no: int) -> None:
        if checkpoint_path is None:
            return
        payload = {
            "status": "partial",
            "path": str(path),
            "target_ranges_half_open": ranges,
            "completed_ranges_half_open": ranges[:completed],
            "current_line": line_no,
            "context_start": context_start,
            "source_qubit_range": list(source_qubit_range) if source_qubit_range else [0, nqubits],
            "max_source_count": max_source_count,
            "n_qubits": nqubits,
            "total_product_symbols_created": sx.products_created,
            "live_product_cache_at_checkpoint": len(sx.products),
            "held_classical_bit_count": len(bits),
            "results": results[:completed],
        }
        tmp = checkpoint_path.with_suffix(checkpoint_path.suffix + ".tmp")
        tmp.parent.mkdir(parents=True, exist_ok=True)
        tmp.write_text(json.dumps(payload, indent=2) + "\n")
        tmp.replace(checkpoint_path)

    opener = lzma.open if path.suffix == ".xz" else open
    with opener(path, "rt") as f:
        for line_no, line in enumerate(f, 1):
            if line_no < context_start:
                continue
            if line_no >= max_end:
                break
            t = line.split()
            if not t or t[0] == "INFO_TAG":
                continue
            op = t[0]
            while range_idx < len(ranges) and line_no >= ranges[range_idx][1]:
                range_idx += 1
                checkpoint(range_idx, line_no)
            in_target = (range_idx < len(ranges) and
                         ranges[range_idx][0] <= line_no < ranges[range_idx][1])
            if in_target:
                counts = results[range_idx]["operations"]
                counts[op] = counts.get(op, 0) + 1

            if op == "PUSH_CONDITION":
                c = parse_cond(t[1:], bits, sx)
                cond_stack.append(c)
                continue
            if op == "POP_CONDITION":
                if not cond_stack:
                    raise ValueError(f"unmatched POP_CONDITION at line {line_no}")
                cond_stack.pop()
                continue

            # Gate operands end before an optional `if ...` suffix.
            if "if" in t:
                k = t.index("if")
                args, cextra_tokens = t[1:k], t[k:]
                cextra = parse_cond(cextra_tokens, bits, sx)
            else:
                args, cextra = t[1:], CONST
            c = condition(cextra)

            if op in ("Z", "CZ", "CCZ", "NEG"):
                continue  # diagonal/phase-only; no data-bit update
            if op == "X":
                a = int(args[0][1:])
                q[a] ^= c
            elif op == "CX":
                a, b = (int(x[1:]) for x in args)
                q[b] ^= sx.product([q[a], c])
            elif op == "SWAP":
                a, b = (int(x[1:]) for x in args)
                delta = sx.product([q[a] ^ q[b], c])
                q[a] ^= delta
                q[b] ^= delta
            elif op == "CCX":
                a, b, target = (int(x[1:]) for x in args)
                if in_target:
                    results[range_idx]["ccx_count"] += 1
                term = sx.product([q[a], q[b], c])
                # Check only at a CCX: can its nonlinear target term be made
                # by a linear combination of other current data/classical bits?
                if in_target:
                    qstart, qend = source_qubit_range or (0, nqubits)
                    srcs: list[tuple[int, tuple[str, int | None]]] = [(CONST, ("const", None))]
                    srcs.extend((q[i], ("q", i)) for i in range(qstart, qend)
                                if i != target)
                    srcs.extend((v, ("b", int(name[1:]))) for name, v in sorted(bits.items()))
                    labels = [label for _, label in srcs]
                    if max_source_count is None:
                        pivots, labels = row_basis(srcs)
                        residual, combo = reduce(term, pivots)
                        matched = ([labels[j] for j in range(len(labels)) if (combo >> j) & 1]
                                   if residual == 0 else [])
                    else:
                        # Fast exact search for a single source or a parity of two
                        # sources.  Such a parity is implementable with X/CX gates
                        # and does not need a Toffoli.  This is a strict subset of
                        # the full affine span, but avoids a dense elimination for
                        # every CCX in a broad sweep.
                        indices: dict[int, list[int]] = {}
                        for idx, (value, _) in enumerate(srcs):
                            indices.setdefault(value, []).append(idx)
                        found: list[int] = []
                        direct = indices.get(term, [])
                        if direct:
                            found = [direct[0]]
                        elif max_source_count == 2:
                            for i, (value, _) in enumerate(srcs):
                                complements = indices.get(term ^ value, [])
                                j = next((j for j in complements if j > i), None)
                                if j is not None:
                                    found = [i, j]
                                    break
                        residual = 0 if found else 1
                        combo = 0
                        matched = [labels[j] for j in found]
                else:
                    residual, combo, labels = 1, 0, []
                if in_target and residual == 0:
                    used = matched if max_source_count is not None else [
                        labels[j] for j in range(len(labels)) if (combo >> j) & 1]
                    work = [v for k, v in used if k == "q" and v in q_live]
                    results[range_idx]["affine_span_hits"].append({
                        "line": line_no, "target": target,
                        "controls": [a, b], "condition": c,
                        "sources": used, "work_source_count": len(work),
                        "source_count": len(used),
                        "source_ids": [f"{k}{v if v is not None else ''}" for k, v in used],
                        "symbolic_product_terms": len(sx.products),
                    })
                q[target] ^= term
            elif op == "CSWAP":
                cbit, a, b = (int(x[1:]) for x in args)
                delta = sx.product([q[cbit], q[a] ^ q[b], c])
                q[a] ^= delta
                q[b] ^= delta
            elif op == "HMR":
                qubit = int(args[0][1:])
                out = args[1]
                if in_target:
                    results[range_idx]["hmr_count"] += 1
                rnd = sx.fresh()
                if c == CONST:
                    q[qubit] = 0
                    bits[out] = rnd
                else:
                    q[qubit] ^= sx.product([q[qubit], c])
                    old = bit_value(out)
                    bits[out] = sx.product([old, CONST ^ c]) ^ sx.product([rnd, c])
            elif op == "R":
                qubit = int(args[0][1:])
                q[qubit] = 0 if c == CONST else q[qubit] ^ sx.product([q[qubit], c])
            elif op == "BIT_STORE0":
                name = args[0]
                if c == CONST:
                    bits[name] = 0
                else:
                    old = bit_value(name)
                    bits[name] = sx.product([old, CONST ^ c])
            elif op == "BIT_INVERT":
                name = args[0]
                bits[name] = bit_value(name) ^ c
            elif op == "OXOR":
                target, source = args
                bits[target] = bit_value(target) ^ sx.product([bit_value(source), c])
            else:
                raise ValueError(f"unsupported data operation {op!r} at line {line_no}: {line.rstrip()}")

            if gc_interval and line_no % gc_interval == 0:
                live_count = sx.collect_products(q + list(bits.values()))
                gc_peak_live_products = max(gc_peak_live_products, live_count)

    return {
        "status": "scanned",
        "path": str(path),
        "target_ranges_half_open": ranges,
        "context_start": context_start,
        "source_qubit_range": list(source_qubit_range) if source_qubit_range else [0, nqubits],
        "max_source_count": max_source_count,
        "ending_condition_depth": len(cond_stack),
        "n_qubits": nqubits,
        "total_product_symbols_created": sx.products_created,
        "live_product_cache_at_end": len(sx.products),
        "peak_live_product_cache_at_gc": gc_peak_live_products,
        "held_classical_bit_count": len(bits),
        "results": results,
        "limitations": [
            "The search is sound for a reported identity but incomplete: products are canonicalized syntactically, so distinct Boolean forms that happen to be equal may be missed.",
            ("The query is restricted to one source or a parity of two sources; it does not test arbitrary affine combinations."
             if max_source_count is not None else
             "The query tests the full affine span of the selected source set."),
            "When a source-qubit range is selected, qubits outside it are still simulated but cannot support a reported identity.",
            "No candidate rewrite or official verifier run is implied by a symbolic hit; phase/gauge and interface behavior still require block-level checking."
        ],
    }


def main():
    p = argparse.ArgumentParser()
    p.add_argument("kmx", type=Path)
    p.add_argument("start", type=int, nargs="?")
    p.add_argument("end", type=int, nargs="?")
    p.add_argument("--nqubits", type=int, default=892)
    p.add_argument("--context-start", type=int, default=1,
                   help="simulate from this line to preserve incoming qubit/bit/condition relations")
    p.add_argument("--gc-interval", type=int, default=50_000,
                   help="garbage-collect product interning entries every N lines; 0 disables")
    p.add_argument("--source-qubit-range", metavar="START:END",
                   help="limit affine sources to this qubit range; all qubits are still simulated")
    p.add_argument("--max-source-count", type=int, choices=(1, 2),
                   help="fast exact search for one source or a parity of two (default: full affine span)")
    p.add_argument("--checkpoint", type=Path,
                   help="atomically write completed-range results at each range boundary")
    p.add_argument("--exclude", action="append", default=[], metavar="START:END")
    p.add_argument("--ranges-file", type=Path,
                   help="newline-separated half-open START END range pairs")
    p.add_argument("--out", type=Path)
    a = p.parse_args()
    excluded = [[int(x) for x in r.split(":")] for r in a.exclude]
    if a.ranges_file:
        ranges = [[int(x) for x in line.split()] for line in a.ranges_file.read_text().splitlines()
                  if line.strip() and not line.lstrip().startswith("#")]
    elif a.start is not None and a.end is not None:
        ranges = [[a.start, a.end]]
    else:
        p.error("provide START END or --ranges-file")
    source_qubit_range = (tuple(int(x) for x in a.source_qubit_range.split(":"))
                          if a.source_qubit_range else None)
    if source_qubit_range is not None and len(source_qubit_range) != 2:
        p.error("--source-qubit-range must be START:END")
    result = run(a.kmx, ranges, a.nqubits, excluded, a.context_start, a.gc_interval,
                 source_qubit_range, a.max_source_count, a.checkpoint)
    text = json.dumps(result, indent=2) + "\n"
    if a.out:
        a.out.write_text(text)
    if a.checkpoint:
        tmp = a.checkpoint.with_suffix(a.checkpoint.suffix + ".tmp")
        tmp.parent.mkdir(parents=True, exist_ok=True)
        tmp.write_text(text)
        tmp.replace(a.checkpoint)
    print(text, end="")


if __name__ == "__main__":
    main()
