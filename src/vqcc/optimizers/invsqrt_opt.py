"""Benchmark I (`invsqrt`) circuit optimizer.

Implements:
1. Exact cutting-plane LP minimax rotation re-tuning & greedy rotation dropping
   maximizing `min_margin = min_x (tol(x) - |error(x)|)` to minimize rotation
   synthesis T-cost `n_rot * (0.56 * log2(1/eps) + 5.3)`.
2. Algebraic self-inverse gate cancellation & zero-angle Z_POW elimination.
3. Ancilla qubit compaction protecting the 22-qubit `x` register.
"""

from __future__ import annotations

import hashlib
import math
import re
import shutil
import time
from decimal import Decimal, localcontext
from fractions import Fraction
from pathlib import Path
from typing import Any, Callable, Sequence

import numpy as np
from scipy.optimize import linprog

from vqcc.optimizers import (
    KickmixUnavailableError,
    OptimizerResult,
    binary_kmb_commute_cx,
    cancel_adjacent_self_inverse_lines,
    circuit_to_kmx_lines,
    compact_ancilla_qubits,
    extract_qubit_indices,
    import_kickmix,
    parse_kmx_line,
    sha256_file,
)

MASK64 = (1 << 64) - 1
DEFAULT_MAX_X = 3_133_452
DEFAULT_WIDTH = 22


def z_class(half_turns: Fraction) -> str:
    """Classify a Z_POW exponent (in half turns) matching the official verifier."""
    if half_turns % Fraction(1, 2) == 0:
        return "clifford"
    if half_turns % Fraction(1, 4) == 0:
        return "t"
    return "rotation"


def rotation_t_cost(n_rot: int, margin_units: float) -> float:
    """Verifier rotation T-count: n_rot * (0.56 * log2(1/eps) + 5.3)."""
    if n_rot <= 0:
        return 0.0
    if margin_units <= 0.0 or not math.isfinite(margin_units):
        return float("inf")
    eps = math.pi * float(margin_units) / (2.0**64 * float(n_rot))
    if eps <= 0.0:
        return float("inf")
    return float(n_rot) * (0.56 * math.log2(1.0 / eps) + 5.3)


def frac_to_decimal(fr: Fraction) -> str:
    """Decimal string of a Fraction: exact for dyadic rationals, high-precision for general rationals."""
    n, d = fr.numerator, fr.denominator
    if d <= 0:
        raise ValueError(f"Denominator must be positive, got {fr}")
    if (d & (d - 1)) == 0:
        sign = "-" if n < 0 else ""
        n = abs(n)
        k = d.bit_length() - 1
        ip, rem = divmod(n, d)
        if rem == 0:
            return f"{sign}{ip}.0"
        digits = rem * (5**k)
        s = str(digits).rjust(k, "0").rstrip("0")
        return f"{sign}{ip}.{s}"
    with localcontext() as ctx:
        ctx.prec = 28
        val = Decimal(n) / Decimal(d)
        txt = format(val, "f")
        if "." in txt:
            txt = txt.rstrip("0").rstrip(".")
        return txt if "." in txt else f"{txt}.0"


def find_rotation_sites(lines: Sequence[str]) -> tuple[list[tuple[int, int, Fraction]], bool]:
    """Return (unconditioned generic Z_POW sites [(line_idx, qubit_id, half_turns)], has_conditioned_rot)."""
    sites: list[tuple[int, int, Fraction]] = []
    has_conditioned = False
    for i, raw in enumerate(lines):
        op, args, cond = parse_kmx_line(raw)
        if op == "Z_POW" and len(args) >= 2:
            ht = Fraction(args[1])
            if z_class(ht) == "rotation":
                if cond:
                    has_conditioned = True
                elif args[0].startswith("q"):
                    sites.append((i, int(args[0][1:]), ht))
    return sites, has_conditioned


_BIT_TOKEN_RE = re.compile(r"^b(\d+)$")
_QUBIT_TOKEN_RE = re.compile(r"^q(\d+)$")

_SELF_INVERSE_OPS = frozenset({
    "X",
    "Z",
    "CX",
    "CNOT",
    "CZ",
    "SWAP",
    "CCX",
    "CCZ",
    "CSWAP",
})
_BARRIER_OPS = frozenset({
    "REGISTER",
    "APPEND_TO_REGISTER",
    "PUSH_CONDITION",
    "POP_CONDITION",
    "MARK",
    "HMR",
    "R",
    "M",
})


def _normalize_half_turns(ht: Fraction) -> Fraction:
    """Reduce half-turn exponent modulo 2 into (-1, 1]."""
    rem = ht % 2
    if rem > 1:
        rem -= 2
    return rem


def _parse_bit_id(tok: str) -> int | None:
    m = _BIT_TOKEN_RE.match(tok.strip())
    return int(m.group(1)) if m else None


def _parse_cond_bit(cond: str) -> int | None:
    if not cond:
        return None
    parts = cond.split()
    if len(parts) == 2 and parts[0] == "if":
        return _parse_bit_id(parts[1])
    return None


def _find_matching_pop(parsed: Sequence[tuple[str, str, list[str], str]], start_idx: int) -> int:
    depth = 0
    for idx in range(start_idx, len(parsed)):
        op = parsed[idx][1]
        if op == "PUSH_CONDITION":
            depth += 1
        elif op == "POP_CONDITION":
            depth -= 1
            if depth == 0:
                return idx
    return len(parsed) - 1


def _bit_written_in_range(
    parsed: Sequence[tuple[str, str, list[str], str]],
    bit_id: int,
    start_idx: int,
    end_idx: int,
) -> bool:
    for idx in range(start_idx, end_idx + 1):
        _, op, args, _ = parsed[idx]
        if op in {"BIT_STORE0", "BIT_STORE1"} and args and _parse_bit_id(args[0]) == bit_id:
            return True
        if op in {"HMR", "M"} and len(args) >= 2 and _parse_bit_id(args[1]) == bit_id:
            return True
    return False


def _format_kmx_op(op: str, args: Sequence[str], cond: str) -> str:
    body = " ".join([op, *args])
    return f"{body} {cond}".strip() if cond else body


def prune_dead_classical_branches(lines: Sequence[str]) -> tuple[list[str], int]:
    """Propagate classical bit constants from BIT_STORE0/1 and prune dead branches."""
    parsed = [(raw.strip(), *parse_kmx_line(raw.strip())) for raw in lines if raw.strip()]
    if not parsed:
        return [], 0

    # Classical bits start at 0; None denotes an unknown runtime measurement value.
    state: dict[int, int | None] = {}
    # Stack entries: (kind, payload) where kind in {"DEAD", "UNWRAP", "JOIN"}
    scope_stack: list[tuple[str, Any]] = []
    out: list[str] = []
    pruned = 0

    for idx, (raw, op, args, cond) in enumerate(parsed):
        if op == "PUSH_CONDITION":
            if scope_stack and scope_stack[-1][0] == "DEAD":
                scope_stack.append(("DEAD", None))
                pruned += 1
                continue
            cbit = _parse_cond_bit(cond)
            if cbit is None:
                scope_stack.append(("JOIN", dict(state)))
                out.append(raw)
                continue
            cval = state.get(cbit, 0)
            if cval == 0:
                scope_stack.append(("DEAD", None))
                pruned += 1
                continue
            if cval == 1:
                pop_idx = _find_matching_pop(parsed, idx)
                if not _bit_written_in_range(parsed, cbit, idx + 1, pop_idx - 1):
                    scope_stack.append(("UNWRAP", None))
                    pruned += 1
                    continue
            # Unknown or mutable inside block: enter speculative taken branch and join on POP.
            pre_state = dict(state)
            state[cbit] = 1
            scope_stack.append(("JOIN", pre_state))
            out.append(raw)
            continue

        if op == "POP_CONDITION":
            if not scope_stack:
                out.append(raw)
                continue
            kind, payload = scope_stack.pop()
            if kind == "DEAD":
                pruned += 1
                continue
            if kind == "UNWRAP":
                pruned += 1
                continue
            # kind == "JOIN": merge taken branch state with pre-branch state
            pre_state = payload
            merged: dict[int, int | None] = {}
            for b_id in set(pre_state) | set(state):
                v_pre = pre_state.get(b_id, 0)
                v_now = state.get(b_id, 0)
                merged[b_id] = v_pre if v_pre == v_now else None
            state = merged
            out.append(raw)
            continue

        if scope_stack and scope_stack[-1][0] == "DEAD":
            if op in {"REGISTER", "APPEND_TO_REGISTER"}:
                out.append(raw)
            else:
                pruned += 1
            continue

        # Line-level condition (`... if bK`)
        line_cond = cond
        if cond:
            cbit = _parse_cond_bit(cond)
            if cbit is not None:
                cval = state.get(cbit, 0)
                if cval == 0:
                    pruned += 1
                    continue
                if cval == 1:
                    line_cond = ""

        # Update classical bit abstract state
        if op == "BIT_STORE0" and args:
            tbit = _parse_bit_id(args[0])
            if tbit is not None:
                state[tbit] = 0 if not line_cond else (0 if state.get(tbit, 0) == 0 else None)
        elif op == "BIT_STORE1" and args:
            tbit = _parse_bit_id(args[0])
            if tbit is not None:
                state[tbit] = 1 if not line_cond else (1 if state.get(tbit, 0) == 1 else None)
        elif op in {"HMR", "M"} and len(args) >= 2:
            tbit = _parse_bit_id(args[1])
            if tbit is not None:
                state[tbit] = None
        elif op not in _SELF_INVERSE_OPS and op not in {"Z_POW", "R", "REGISTER", "APPEND_TO_REGISTER", "MARK"}:
            # Unknown op touching any b<idx> conservatively invalidates those bits
            for tok in args:
                tbit = _parse_bit_id(tok)
                if tbit is not None:
                    state[tbit] = None

        out.append(_format_kmx_op(op, args, line_cond) if line_cond != cond else raw)

    return out, pruned


def _qubit_roles(op: str, args: Sequence[str]) -> dict[int, str]:
    """Return {qubit_id: 'Z' | 'X' | 'ANY'} role for commutation checks."""
    qids = extract_qubit_indices(args)
    if op in {"Z", "Z_POW", "CZ", "CCZ"}:
        return {q: "Z" for q in qids}
    if op == "X" and qids:
        return {qids[0]: "X"}
    if op in {"CX", "CNOT"} and len(qids) >= 2:
        if qids[0] == qids[1]:
            return {qids[0]: "ANY"}
        return {qids[0]: "Z", qids[1]: "X"}
    if op == "CCX" and len(qids) >= 3:
        roles: dict[int, str] = {}
        t = qids[2]
        for c in qids[:2]:
            roles[c] = "ANY" if c == t else "Z"
        roles[t] = "ANY" if t in qids[:2] else "X"
        return roles
    if op == "CSWAP" and len(qids) >= 3:
        roles = {qids[0]: "Z"}
        for t in qids[1:3]:
            roles[t] = "ANY"
        return roles
    return {q: "ANY" for q in qids}


def fold_consecutive_z_pow(lines: Sequence[str]) -> tuple[list[str], int]:
    """Merge consecutive Z_POW(q, a); Z_POW(q, b) when no non-diagonal op on q intervenes."""
    cur = [l.strip() for l in lines if l.strip()]
    total_removed = 0

    while True:
        removed_this_pass = 0
        parsed = [parse_kmx_line(l) for l in cur]
        deleted = [False] * len(cur)
        i = 0
        while i < len(cur):
            if deleted[i]:
                i += 1
                continue
            op1, args1, cond1 = parsed[i]
            if op1 != "Z_POW" or len(args1) < 2 or not args1[0].startswith("q"):
                i += 1
                continue
            q1 = int(args1[0][1:])
            try:
                ht1 = Fraction(args1[1])
            except (ValueError, ZeroDivisionError):
                i += 1
                continue
            cbit1 = _parse_cond_bit(cond1)

            # Scan forward across ops commuting diagonally with Z_POW(q1)
            j = i + 1
            while j < len(cur):
                if deleted[j]:
                    j += 1
                    continue
                op2, args2, cond2 = parsed[j]
                if op2 in _BARRIER_OPS:
                    break
                if cbit1 is not None and op2 in {"BIT_STORE0", "BIT_STORE1"} and args2 and _parse_bit_id(args2[0]) == cbit1:
                    break
                if op2 == "Z_POW" and len(args2) >= 2 and args2[0] == args1[0] and cond2 == cond1:
                    try:
                        ht2 = Fraction(args2[1])
                    except (ValueError, ZeroDivisionError):
                        break
                    ht_sum = _normalize_half_turns(ht1 + ht2)
                    deleted[j] = True
                    removed_this_pass += 1
                    if ht_sum == 0:
                        deleted[i] = True
                        removed_this_pass += 1
                        break
                    ht1 = ht_sum
                    cur[i] = _format_kmx_op("Z_POW", [args1[0], frac_to_decimal(ht_sum)], cond1)
                    parsed[i] = ("Z_POW", [args1[0], frac_to_decimal(ht_sum)], cond1)
                    j += 1
                    continue

                roles2 = _qubit_roles(op2, args2)
                if q1 in roles2 and roles2[q1] != "Z":
                    break
                j += 1
            i += 1

        if removed_this_pass == 0:
            break
        cur = [line for line, is_del in zip(cur, deleted) if not is_del]
        total_removed += removed_this_pass

    return cur, total_removed


def _canonical_self_inverse_key(op: str, args: Sequence[str], cond: str) -> tuple[Any, ...] | None:
    if op not in _SELF_INVERSE_OPS:
        return None
    norm_op = "CX" if op == "CNOT" else op
    if norm_op in {"CZ", "SWAP", "CCZ"}:
        return (norm_op, tuple(sorted(args)), cond)
    if norm_op == "CCX" and len(args) >= 3:
        return (norm_op, tuple(sorted(args[:2])), args[2], cond)
    if norm_op == "CSWAP" and len(args) >= 3:
        return (norm_op, args[0], tuple(sorted(args[1:3])), cond)
    return (norm_op, tuple(args), cond)


def _gates_commute(
    op1: str,
    args1: Sequence[str],
    cond1: str,
    op2: str,
    args2: Sequence[str],
    cond2: str,
) -> bool:
    if op1 in _BARRIER_OPS or op2 in _BARRIER_OPS:
        return False
    cbit1 = _parse_cond_bit(cond1)
    cbit2 = _parse_cond_bit(cond2)
    if op1 in {"BIT_STORE0", "BIT_STORE1"}:
        t1 = _parse_bit_id(args1[0]) if args1 else None
        if op2 in {"BIT_STORE0", "BIT_STORE1"}:
            t2 = _parse_bit_id(args2[0]) if args2 else None
            if t1 is not None and (t1 == t2 or t1 == cbit2):
                return False
            if t2 is not None and t2 == cbit1:
                return False
            return True
        return t1 is None or t1 != cbit2
    if op2 in {"BIT_STORE0", "BIT_STORE1"}:
        t2 = _parse_bit_id(args2[0]) if args2 else None
        return t2 is None or t2 != cbit1

    roles1 = _qubit_roles(op1, args1)
    roles2 = _qubit_roles(op2, args2)
    shared = set(roles1) & set(roles2)
    if not shared:
        return True
    return all(roles1[q] == roles2[q] and roles1[q] in {"Z", "X"} for q in shared)


def _cancel_self_inverse_windowed(lines: Sequence[str], *, window: int = 32) -> tuple[list[str], int]:
    """Cancel identical self-inverse gates separated by <= window commuting operations."""
    cur, total_cancelled = cancel_adjacent_self_inverse_lines(lines)
    while True:
        parsed = [parse_kmx_line(l) for l in cur]
        n = len(cur)
        deleted = [False] * n
        cancelled_pass = 0
        for i in range(n):
            if deleted[i]:
                continue
            op1, args1, cond1 = parsed[i]
            key1 = _canonical_self_inverse_key(op1, args1, cond1)
            if key1 is None:
                continue
            seen = 0
            for j in range(i + 1, n):
                if deleted[j]:
                    continue
                op2, args2, cond2 = parsed[j]
                key2 = _canonical_self_inverse_key(op2, args2, cond2)
                if key2 == key1:
                    deleted[i] = True
                    deleted[j] = True
                    cancelled_pass += 2
                    break
                seen += 1
                if seen >= window:
                    break
                if not _gates_commute(op1, args1, cond1, op2, args2, cond2):
                    break
        if cancelled_pass == 0:
            break
        cur = [line for line, is_del in zip(cur, deleted) if not is_del]
        total_cancelled += cancelled_pass
    return cur, total_cancelled


def compact_ancilla_qubits_reset_aware(
    lines: Sequence[str],
    *,
    protected_qubits: Sequence[int] | None = None,
) -> tuple[list[str], int, int]:
    """Interval-graph ancilla compaction splitting virtual lifetimes at unconditioned depth-0 resets (HMR/R)."""
    parsed: list[tuple[str, str, list[str], str]] = []
    all_qubits: set[int] = set()
    protected: set[int] = set(protected_qubits) if protected_qubits is not None else set()
    has_append = False

    for raw in lines:
        stripped = raw.strip()
        if not stripped or stripped.startswith("#"):
            continue
        op, args, cond = parse_kmx_line(stripped)
        parsed.append((stripped, op, args, cond))
        qids = extract_qubit_indices(args)
        all_qubits.update(qids)
        if op == "APPEND_TO_REGISTER":
            has_append = True
            protected.update(qids)

    if not all_qubits:
        return list(lines), 0, 0
    if not has_append and protected_qubits is None:
        protected.update(range(DEFAULT_WIDTH))

    orig_num_qubits = max(all_qubits) + 1
    ancillas = sorted(q for q in all_qubits if q not in protected)
    if not ancillas:
        return [s for s, _, _, _ in parsed], orig_num_qubits, orig_num_qubits

    # Assign virtual ancilla IDs (q, generation) advancing after unconditioned depth-0 HMR/R on q
    gen: dict[int, int] = {q: 0 for q in ancillas}
    used_in_gen: dict[tuple[int, int], bool] = {}
    line_virtual_map: list[dict[int, tuple[int, int]]] = []
    cond_stack: list[int] = []
    first_use: dict[tuple[int, int], int] = {}
    last_use: dict[tuple[int, int], int] = {}
    block_touches: dict[int, set[tuple[int, int]]] = {}

    for idx, (_, op, args, cond) in enumerate(parsed):
        vmap: dict[int, tuple[int, int]] = {}
        line_virtual_map.append(vmap)
        if op == "PUSH_CONDITION":
            cond_stack.append(idx)
            block_touches[idx] = set()
            continue
        if op == "POP_CONDITION":
            if cond_stack:
                b_start = cond_stack.pop()
                touched = block_touches.pop(b_start, set())
                for vq in touched:
                    first_use[vq] = min(first_use.get(vq, b_start), b_start)
                    last_use[vq] = max(last_use.get(vq, idx), idx)
                    if cond_stack:
                        block_touches[cond_stack[-1]].add(vq)
            continue
        if op in {"REGISTER", "APPEND_TO_REGISTER"}:
            continue

        qids = extract_qubit_indices(args)
        for q in qids:
            if q in protected:
                continue
            vq = (q, gen[q])
            vmap[q] = vq
            used_in_gen[vq] = True
            first_use[vq] = min(first_use.get(vq, idx), idx)
            last_use[vq] = max(last_use.get(vq, idx), idx)
            if cond_stack:
                block_touches[cond_stack[-1]].add(vq)

        # After an unconditioned depth-0 reset (HMR or R), q is back in |0>.
        if not cond_stack and not cond and op in {"HMR", "R"} and args:
            m = _QUBIT_TOKEN_RE.match(args[0])
            if m:
                rq = int(m.group(1))
                if rq not in protected and used_in_gen.get((rq, gen[rq]), False):
                    gen[rq] += 1

    while cond_stack:
        b_start = cond_stack.pop()
        for vq in block_touches.pop(b_start, set()):
            first_use[vq] = min(first_use.get(vq, b_start), b_start)
            last_use[vq] = max(last_use.get(vq, len(parsed) - 1), len(parsed) - 1)

    max_protected = max(protected) if protected else -1
    free_low_ids = [i for i in range(max_protected + 1) if i not in protected]
    next_high_id = max_protected + 1

    intervals = sorted(
        [(first_use[vq], last_use[vq], vq) for vq in first_use],
        key=lambda item: (item[0], item[1], item[2]),
    )
    slots: list[tuple[int, int]] = []
    remap: dict[tuple[int, int], int] = {}

    for start, end, vq in intervals:
        chosen_idx: int | None = None
        for s_idx, (phys_id, s_end) in enumerate(slots):
            if s_end < start:
                chosen_idx = s_idx
                slots[s_idx] = (phys_id, end)
                remap[vq] = phys_id
                break
        if chosen_idx is None:
            phys_id = free_low_ids.pop(0) if free_low_ids else next_high_id
            if not free_low_ids and phys_id == next_high_id:
                next_high_id += 1
            slots.append((phys_id, end))
            remap[vq] = phys_id

    new_max_q = max([max_protected, *(remap.values())] if (protected or remap) else [0])
    new_num_qubits = (new_max_q + 1) if all_qubits else 0
    if new_num_qubits > orig_num_qubits:
        return [s for s, _, _, _ in parsed], orig_num_qubits, orig_num_qubits

    out_lines: list[str] = []
    for idx, (stripped, op, args, cond) in enumerate(parsed):
        vmap = line_virtual_map[idx]
        if not vmap:
            out_lines.append(stripped)
            continue
        new_args: list[str] = []
        for tok in args:
            m = _QUBIT_TOKEN_RE.match(tok)
            if m:
                q_old = int(m.group(1))
                if q_old in vmap:
                    new_args.append(f"q{remap[vmap[q_old]]}")
                    continue
            new_args.append(tok)
        out_lines.append(_format_kmx_op(op, new_args, cond))

    return out_lines, orig_num_qubits, new_num_qubits


def strip_zero_rotations(lines: Sequence[str]) -> tuple[list[str], int]:
    """Remove Z_POW gates whose half-turn angle is an exact multiple of 2 (identity)."""
    out: list[str] = []
    removed = 0
    for raw in lines:
        op, args, _ = parse_kmx_line(raw)
        if op == "Z_POW" and len(args) >= 2:
            try:
                ht = Fraction(args[1])
                if ht % 2 == 0:
                    removed += 1
                    continue
            except (ValueError, ZeroDivisionError):
                pass
        out.append(raw.strip())
    return out, removed


def solve_minimax_lp(
    err: np.ndarray,
    bits: np.ndarray,
    tol: np.ndarray,
    active: Sequence[int],
    *,
    iters: int = 12,
    start_n: int = 4000,
) -> tuple[np.ndarray, float]:
    """Cutting-plane minimax LP: max m s.t. |err + sum_{k in active} d_k b_k| <= tol - m.

    Returns (deltas_in_units_of_2_minus_64_turns, margin_units).
    """
    err_f = np.asarray(err, dtype=np.float64)
    tol_f = np.asarray(tol, dtype=np.float64)
    n_x = err_f.shape[0]
    active_list = list(active)
    k_act = len(active_list)

    if k_act == 0:
        margin = float((tol_f - np.abs(err_f)).min())
        return np.zeros(0, dtype=np.float64), margin

    b_mat = np.asarray(bits[active_list], dtype=np.float64)  # (k_act, n_x)

    # Seed working set with tightest inputs + uniform stride across x
    slack0 = tol_f - np.abs(err_f)
    n_seed = min(n_x, start_n)
    tight_count = min(n_x, max(1, n_seed // 2))
    tight_idx = np.argpartition(slack0, tight_count - 1)[:tight_count]
    stride = max(1, n_x // max(1, n_seed - tight_count))
    unif_idx = np.arange(0, n_x, stride, dtype=np.int64)
    working = np.unique(np.concatenate([tight_idx, unif_idx]))

    # Variables: [d_0, ..., d_{k-1}, m]
    c = np.zeros(k_act + 1, dtype=np.float64)
    c[-1] = -1.0  # maximize m
    # Bound d_k safely to [-2^63, 2^63] and m >= -max(tol)
    bounds = [(-(2.0**62), 2.0**62)] * k_act + [(None, float(tol_f.min()))]

    d_sol = np.zeros(k_act, dtype=np.float64)
    m_sol = float(slack0.min())

    for _ in range(iters):
        b_sub = b_mat[:, working].T  # (W, k_act)
        e_sub = err_f[working]
        t_sub = tol_f[working]
        ones = np.ones((len(working), 1), dtype=np.float64)

        # +b_sub @ d + m <= tol - err
        # -b_sub @ d + m <= tol + err
        a_ub = np.vstack(
            [
                np.hstack([b_sub, ones]),
                np.hstack([-b_sub, ones]),
            ]
        )
        b_ub = np.concatenate([t_sub - e_sub, t_sub + e_sub])

        res = linprog(c, A_ub=a_ub, b_ub=b_ub, bounds=bounds, method="highs")
        if not res.success:
            raise RuntimeError(f"Minimax LP failed: {res.message}")

        d_sol = res.x[:k_act]
        m_sol = float(res.x[-1])

        # Check all x for violations of |err + d @ B| <= tol - m_sol
        adj = err_f + d_sol @ b_mat
        full_margin = tol_f - np.abs(adj)
        worst_idx = int(np.argmin(full_margin))
        actual_min = float(full_margin[worst_idx])

        if actual_min >= m_sol - 1e-6 * max(1.0, abs(m_sol)):
            m_sol = actual_min
            break

        # Add worst violators not already in working set
        viol = np.flatnonzero(full_margin < m_sol - 1e-6 * max(1.0, abs(m_sol)))
        if viol.size == 0:
            m_sol = actual_min
            break
        if viol.size > 2000:
            top_v = viol[np.argpartition(full_margin[viol], 1999)[:2000]]
        else:
            top_v = viol
        new_working = np.unique(np.concatenate([working, top_v]))
        if new_working.size == working.size:
            m_sol = actual_min
            break
        working = new_working

    actual_margin = float((tol_f - np.abs(err_f + d_sol @ b_mat)).min())
    return d_sol, actual_margin


def rewrite_rotation_lines(
    lines: Sequence[str],
    sites: Sequence[tuple[int, int, Fraction]],
    drop_indices: set[int],
    deltas_units: dict[int, int],
) -> list[str]:
    """Apply dropped sites and integer 2^-64-turn deltas to .kmx lines."""
    out: list[str | None] = [l.strip() for l in lines]
    for k, (line_idx, qubit_id, ht) in enumerate(sites):
        if k in drop_indices:
            out[line_idx] = None
            continue
        delta_u = deltas_units.get(k, 0)
        if delta_u != 0:
            # 1 unit of 2^-64 turns = 2^-63 half turns
            new_ht = ht + Fraction(int(delta_u), 1 << 63)
            if z_class(new_ht) != "rotation":
                raise ValueError(f"Re-tuned angle {new_ht} became Clifford/T")
            out[line_idx] = f"Z_POW q{qubit_id} {frac_to_decimal(new_ht)}"
    return [line for line in out if line is not None]


def probe_invsqrt_circuit(
    km: Any,
    verifiers_dir: Path,
    lines: Sequence[str],
    num_qubits: int,
    sites: Sequence[tuple[int, int, Fraction]],
    *,
    batch: int = 4096,
    max_x: int = DEFAULT_MAX_X,
    width: int = DEFAULT_WIDTH,
    seed: int = 1,
) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """Probe exact phase error and rotated-bit values across x in [1, max_x]."""
    vdir_str = str(verifiers_dir.resolve())
    if vdir_str not in __import__("sys").path:
        __import__("sys").path.insert(0, vdir_str)
    from invsqrt.verify_submission_invsqrt import (  # type: ignore
        ProblemSpecInvSqrt,
        half_turns_to_units,
        reference_values,
    )

    spec = ProblemSpecInvSqrt.for_n_p(10)
    target, tol = reference_values(spec, np.arange(1, max_x + 1, dtype=np.uint64))
    err = np.empty(max_x, dtype=np.int64)
    bits = np.empty((len(sites), max_x), dtype=np.uint8)

    if not sites:
        pc = km.Circuit("\n".join(lines) + "\n")
        xreg = list(pc.register_data["x"])
        sim = km.Simulator(batch_size=batch, debug_print=False, counting_operations=False, seed=seed)
        bit_shifts = np.arange(width, dtype=np.uint64)[:, None]
        for start in range(0, max_x, batch):
            stop = min(start + batch, max_x)
            n = stop - start
            xs = np.arange(start + 1, start + 1 + batch, dtype=np.uint64)
            xs[n:] = 1
            sim.clear_for_shot()
            sim.write_across_shots(km.array(xreg), ((xs[None, :] >> bit_shifts) & 1) == 1)
            sim.do(pc)
            th = np.array([half_turns_to_units(sim.read_shot_phase(i)) for i in range(n)], dtype=np.uint64)
            err[start:stop] = (th - target[start:stop]).view(np.int64)
        return err, bits, tol.astype(np.float64), target

    chunk_size = 128
    bit_shifts = np.arange(width, dtype=np.uint64)[:, None]
    for c_start in range(0, len(sites), chunk_size):
        c_end = min(c_start + chunk_size, len(sites))
        chunk_sites = sites[c_start:c_end]
        site_lines = {line_idx: k for k, (line_idx, _, _) in enumerate(chunk_sites)}
        probe_lines: list[str] = []
        for i, line in enumerate(lines):
            probe_lines.append(line)
            if i in site_lines:
                k = site_lines[i]
                probe_lines.append(f"CX q{chunk_sites[k][1]} q{num_qubits + k}")

        pc = km.Circuit("\n".join(probe_lines) + "\n")
        xreg = list(pc.register_data["x"])
        probes = km.array([km.q(num_qubits + k) for k in range(len(chunk_sites))])
        sim = km.Simulator(batch_size=batch, debug_print=False, counting_operations=False, seed=seed)
        for start in range(0, max_x, batch):
            stop = min(start + batch, max_x)
            n = stop - start
            xs = np.arange(start + 1, start + 1 + batch, dtype=np.uint64)
            xs[n:] = 1
            sim.clear_for_shot()
            sim.write_across_shots(km.array(xreg), ((xs[None, :] >> bit_shifts) & 1) == 1)
            sim.do(pc)
            if c_start == 0:
                th = np.array([half_turns_to_units(sim.read_shot_phase(i)) for i in range(n)], dtype=np.uint64)
                err[start:stop] = (th - target[start:stop]).view(np.int64)
            bits[c_start:c_end, start:stop] = sim.read_across_shots(probes)[:, :n]

    return err, bits, tol.astype(np.float64), target


def optimize_kmx_lines(
    lines: Sequence[str],
    *,
    reset_aware: bool = True,
    window: int = 32,
) -> tuple[list[str], dict[str, Any]]:
    """Pure-Python structural optimization passes on invsqrt .kmx lines."""
    clean_lines = [l.strip() for l in lines if l.strip()]
    init_qubits: set[int] = set()
    for raw in clean_lines:
        _, args, _ = parse_kmx_line(raw)
        init_qubits.update(extract_qubit_indices(args))
    orig_q_before = (max(init_qubits) + 1) if init_qubits else 0

    cur, dead_pruned = prune_dead_classical_branches(clean_lines)
    cur, zero_removed = strip_zero_rotations(cur)
    z_folded = 0
    gates_cancelled = 0

    for _ in range(4):
        cur, df = fold_consecutive_z_pow(cur)
        cur, dz = strip_zero_rotations(cur)
        cur, dc = _cancel_self_inverse_windowed(cur, window=window)
        z_folded += df
        zero_removed += dz
        gates_cancelled += dc
        if df == 0 and dz == 0 and dc == 0:
            break

    if reset_aware:
        compacted, q_comp_before, q_after = compact_ancilla_qubits_reset_aware(cur)
    else:
        compacted, q_comp_before, q_after = compact_ancilla_qubits(cur)

    return compacted, {
        "dead_branches_pruned": dead_pruned,
        "zero_rotations_removed": zero_removed,
        "z_pow_folded": z_folded,
        "gates_cancelled": gates_cancelled,
        "qubits_before": max(orig_q_before, q_comp_before),
        "qubits_after": q_after,
    }


def optimize_rotations_from_probe(
    lines: Sequence[str],
    err: np.ndarray,
    bits: np.ndarray,
    tol: np.ndarray,
    *,
    max_drop: int = 12,
    search_max_drop: int = 8,
    lp_budget: int = 240,
    beam: int = 6,
) -> tuple[list[str] | None, dict[str, Any]]:
    """Minimax LP rotation tuning plus drop-set search on pre-probed arrays.

    Two selection strategies are evaluated and the cheaper one is kept:

    1. the historical *prefix* order over smallest-angle rotations (``max_drop``
       prefixes), and
    2. :func:`search_drop_sets`, a best-first search over arbitrary drop subsets
       scored with the verifier's own ``n_kept * (0.56 log2(1/eps) + 5.3)``.

    Strategy 2 explores a strict superset of strategy 1's candidates, so the
    reported rotation T-count is never worse than before.
    """
    sites, has_cond = find_rotation_sites(lines)
    if has_cond:
        return None, {"status": "skipped", "reason": "conditioned Z_POW rotations present"}
    if not sites:
        return None, {"status": "skipped", "reason": "no generic Z_POW rotations"}

    k_rot = len(sites)
    m0 = float((tol - np.abs(err.astype(np.float64))).min())
    if m0 <= 0.0:
        return None, {"status": "skipped", "reason": f"baseline fails tolerance (min_margin={m0})"}

    base_t = rotation_t_cost(k_rot, m0)
    e_cur = err.astype(np.float64)
    active = list(range(k_rot))
    d_cur, m_cur = solve_minimax_lp(e_cur, bits, tol, active)
    best: dict[str, Any] = {
        "rot_t": rotation_t_cost(k_rot, m_cur),
        "drop": [],
        "active": list(active),
        "d": d_cur,
        "margin": m_cur,
    }

    # Try greedily dropping smallest-angle rotations
    order = sorted(range(k_rot), key=lambda idx: abs(sites[idx][2]))
    dropped: list[int] = []
    for k_drop in order[:max_drop]:
        th_units = float(sites[k_drop][2]) / 2.0 * (2.0**64)
        e_try = e_cur - th_units * bits[k_drop]
        act_try = [a for a in active if a != k_drop]
        try:
            d_try, m_try = solve_minimax_lp(e_try, bits, tol, act_try)
        except RuntimeError:
            break
        if m_try <= 0.0:
            break
        t_try = rotation_t_cost(len(act_try), m_try)
        e_cur, active = e_try, act_try
        dropped.append(k_drop)
        if t_try < best["rot_t"]:
            best = {
                "rot_t": t_try,
                "drop": list(dropped),
                "active": list(act_try),
                "d": d_try,
                "margin": m_try,
            }

    # Strategy 2: superset drop-set search (strictly more candidates than the
    # prefixes above).  Only adopted when it is strictly cheaper.
    selection = "prefix" if best["drop"] else "none"
    search_metrics: dict[str, Any] = {"status": "skipped"}
    try:
        sol = search_drop_sets(
            err,
            bits,
            tol,
            alphas=[ht for _, _, ht in sites],
            max_drop=search_max_drop,
            lp_budget=lp_budget,
            beam=beam,
        )
    except Exception as exc:  # never fail a build because of the search
        sol = None
        search_metrics = {"status": "error", "error": str(exc)}
    if sol is not None:
        search_metrics = {
            "status": "ok",
            "drops": len(sol["drop"]),
            "rot_t": sol["rot_t"],
            "margin": sol["margin"],
            "lp_calls": sol.get("lp_calls"),
        }
        if sol["rot_t"] < best["rot_t"] - 1e-9:
            best = {
                "rot_t": sol["rot_t"],
                "drop": list(sol["drop"]),
                "active": list(sol["active"]),
                "d": np.asarray(sol["deltas"], dtype=np.float64),
                "margin": sol["margin"],
            }
            selection = "beam_search"

    if best["rot_t"] >= base_t - 1e-6:
        return None, {
            "status": "no_improvement",
            "n_rot_before": k_rot,
            "margin_before": m0,
            "rotation_t_before": base_t,
            "rotation_t_best": best["rot_t"],
            "search": search_metrics,
        }

    deltas = {k: int(round(val)) for k, val in zip(best["active"], best["d"])}
    new_lines = rewrite_rotation_lines(lines, sites, set(best["drop"]), deltas)
    return new_lines, {
        "status": "ok",
        "selection": selection,
        "search": search_metrics,
        "n_rot_before": k_rot,
        "n_rot_after": len(best["active"]),
        "margin_before": m0,
        "margin_after": best["margin"],
        "rotation_t_before": base_t,
        "rotation_t_after": best["rot_t"],
        "toffoli_equiv_saving": (base_t - best["rot_t"]) / 4.0,
    }



# --------------------------------------------------------------------------- #
# Exact rotation-drop selection
# --------------------------------------------------------------------------- #
# The existing routine only evaluates *prefixes* of the smallest-angle-first
# order, so a rotation that is cheap to drop can be blocked by a smaller one that
# is not.  ``search_drop_sets`` evaluates every single drop, then extends the
# best ones best-first, scoring each candidate with the verifier's own formula
# ``n_kept * (0.56 log2(1/eps) + 5.3)``, ``eps = 2**63 * margin / n_kept``.  Its
# search space is a strict superset of the prefix order, so its result is never
# worse.


def search_drop_sets(
    err: np.ndarray,
    bits: np.ndarray,
    tol: np.ndarray,
    alphas: Sequence[Fraction],
    *,
    max_drop: int = 8,
    lp_budget: int = 300,
    beam: int = 6,
) -> dict[str, Any] | None:
    """Best feasible drop set found within ``lp_budget`` minimax LP solves.

    Returns ``{drop, active, deltas, margin, rot_t, lp_calls}`` or ``None`` when
    every single-rotation drop already violates the phase tolerance.
    """
    err_f = np.asarray(err, dtype=np.float64)
    tol_f = np.asarray(tol, dtype=np.float64)
    b_mat = np.asarray(bits, dtype=np.float64)
    k_rot, n_x = b_mat.shape
    if k_rot == 0 or n_x == 0:
        return None
    m0 = float((tol_f - np.abs(err_f)).min())
    if m0 <= 0.0:
        return None

    theta_units = np.array(
        [abs(float(a)) / 2.0 * (2.0**64) for a in alphas], dtype=np.float64
    )
    if theta_units.shape != (k_rot,):
        raise ValueError(f"alphas must have {k_rot} entries, got {len(alphas)}")

    base_t = rotation_t_cost(k_rot, m0)
    lp_calls = 0
    cache: dict[tuple[int, ...], tuple[float, np.ndarray]] = {}

    def evaluate(drop: tuple[int, ...]) -> tuple[float, np.ndarray] | None:
        nonlocal lp_calls
        if drop in cache:
            return cache[drop]
        if lp_calls >= lp_budget:
            return None
        keep = [k for k in range(k_rot) if k not in set(drop)]
        if not keep:
            return None
        # ``err`` is measured with every rotation's phase already applied, so
        # removing rotation k subtracts its signed contribution theta_k * b_k.
        e_try = err_f.copy()
        for k in drop:
            e_try -= theta_units[k] * b_mat[k]
        lp_calls += 1
        try:
            deltas, margin = solve_minimax_lp(e_try, bits, tol_f, keep)
        except RuntimeError:
            return None
        if margin <= 0.0:
            cache[drop] = (-1.0, np.zeros(0))
            return None
        cache[drop] = (margin, deltas)
        return cache[drop]

    best: dict[str, Any] | None = None

    # 1. every single drop
    singles: list[tuple[float, tuple[int, ...], float, np.ndarray]] = []
    for k in sorted(range(k_rot), key=lambda i: float(np.abs(theta_units[i] * b_mat[i]).max())):
        got = evaluate((k,))
        if got is None:
            continue
        margin, deltas = got
        rot_t = rotation_t_cost(k_rot - 1, margin)
        singles.append((rot_t, (k,), margin, deltas))
        if rot_t < base_t and (best is None or rot_t < best["rot_t"]):
            best = {
                "drop": [k],
                "active": [i for i in range(k_rot) if i != k],
                "deltas": deltas,
                "margin": margin,
                "rot_t": rot_t,
            }
    if not singles:
        return None
    singles.sort(key=lambda item: item[0])

    # 2. best-first extension of the most promising subsets
    frontier: list[tuple[float, tuple[int, ...]]] = [(t, d) for t, d, _, _ in singles[:beam]]
    depth = 1
    while frontier and depth < max_drop and lp_calls < lp_budget:
        nxt: list[tuple[float, tuple[int, ...]]] = []
        for _, drop in frontier:
            for k in range(k_rot):
                if k in drop:
                    continue
                cand = tuple(sorted(drop + (k,)))
                got = evaluate(cand)
                if got is None:
                    continue
                margin, deltas = got
                rot_t = rotation_t_cost(k_rot - len(cand), margin)
                nxt.append((rot_t, cand))
                if rot_t < (best["rot_t"] if best else base_t):
                    best = {
                        "drop": list(cand),
                        "active": [i for i in range(k_rot) if i not in set(cand)],
                        "deltas": deltas,
                        "margin": margin,
                        "rot_t": rot_t,
                    }
        nxt.sort(key=lambda item: item[0])
        frontier = nxt[:beam]
        depth += 1

    if best is None:
        return None
    best["lp_calls"] = lp_calls
    return best


def _chebyshev_invsqrt_coeffs(k_idx: int, degree: int) -> tuple[np.ndarray, float]:
    """Fit minimax-near-optimal Chebyshev polynomials for M^(-1/2) on M in [1, 4)."""
    n_intervals = 1 << k_idx
    h = 4.0 / float(n_intervals)
    m = degree + 1
    nodes = 0.5 * h * (1.0 - np.cos((2 * np.arange(m) + 1) * np.pi / (2 * m)))
    coeffs = np.zeros((n_intervals, m), dtype=np.float64)
    start_ix = 1 << (k_idx - 2)
    for ix in range(start_ix, n_intervals):
        pts = ix * h + nodes
        y_pts = pts ** (-0.5)
        coeffs[ix] = np.polyfit(nodes, y_pts, degree)[::-1]
    return coeffs, h


def chebyshev_fixed_point_model(
    xs: np.ndarray | None = None,
    *,
    max_x: int = DEFAULT_MAX_X,
    width: int = DEFAULT_WIDTH,
    k_idx: int = 6,
    degree: int = 3,
    keep_bits: int = 33,
    coef_bits: int = 28,
    delta_bits: int = 16,
    out_bits: int = 28,
    streaming: bool = True,
    check_tol: bool = True,
) -> dict[str, Any]:
    """Pure-NumPy fixed-point verification model across x in [1, max_x] (no kickmix required)."""
    if xs is None:
        xs_u64 = np.arange(1, max_x + 1, dtype=np.uint64)
    else:
        xs_u64 = np.asarray(xs, dtype=np.uint64)
    if xs_u64.size == 0:
        raise ValueError("xs must be non-empty")

    _, exp = np.frexp(xs_u64.astype(np.float64))
    msb = exp - 1
    s_arr = ((width - 1 - msb) >> 1).astype(np.uint64)
    x_norm = xs_u64 << (np.uint64(2) * s_arr)
    idx_shift = width - k_idx
    idx = (x_norm >> np.uint64(idx_shift)).astype(np.int32)
    d_mask = (1 << idx_shift) - 1
    d_int = (x_norm & np.uint64(d_mask)).astype(np.uint32)

    coeffs, h = _chebyshev_invsqrt_coeffs(k_idx, degree)
    m_vals = x_norm.astype(np.float64) / float(1 << (width - 2))
    true_m_invsqrt = m_vals ** (-0.5)
    true_invsqrt = 1.0 / np.sqrt(xs_u64.astype(np.float64))

    if streaming and k_idx == 6 and degree == 3:
        d_hi_i = d_int >> np.uint32(10)
        d_lo_i = d_int & np.uint32(0x3FF)
        d_lo_top8_i = d_lo_i >> np.uint32(2)
        d_lo_top5_i = d_lo_i >> np.uint32(5)

        w0 = keep_bits
        w1 = keep_bits - 4
        w2 = keep_bits - 8
        w3 = keep_bits - 12
        a1_q = np.floor((-coeffs[:, 1]) * (2.0**w1) + 0.5).astype(np.int64)
        a2_q = np.floor(coeffs[:, 2] * (2.0**w2) + 0.5).astype(np.int64)
        a3_q = np.floor((-coeffs[:, 3]) * (2.0**w3) + 0.5).astype(np.int64)

        # Compensate a0_q per interval for dropped truncation bits
        d_sample = np.arange(0, 1 << 16, 16, dtype=np.uint32)
        dh_s = d_sample >> np.uint32(10)
        dl_s = d_sample & np.uint32(0x3FF)
        dl8_s = dl_s >> np.uint32(2)
        dl5_s = dl_s >> np.uint32(5)
        poly_tail_s = np.zeros((64, len(d_sample)), dtype=np.float64)

        for b_d in range(16):
            w_d = 20 - b_d
            max_wa = keep_bits - w_d
            if max_wa > 0:
                drop_lo = max(0, w1 - max_wa)
                a1_t = (a1_q[:, None] >> drop_lo) << drop_lo
                poly_tail_s -= ((d_sample[None, :] >> b_d) & 1) * (2.0**(-w_d)) * (a1_t / (2.0**w1))

        dh2_s = dh_s.astype(np.int64) ** 2
        for b in range(12):
            w_d = 20 - b
            max_wa = keep_bits - w_d
            if max_wa > 0:
                drop_lo = max(0, w2 - max_wa)
                a2_t = (a2_q[:, None] >> drop_lo) << drop_lo
                poly_tail_s += ((dh2_s[None, :] >> b) & 1) * (2.0**(-w_d)) * (a2_t / (2.0**w2))

        for b_hi in range(6):
            for b_lo in range(10):
                w_dd = 29 - b_hi - b_lo
                max_wa = keep_bits - w_dd
                if max_wa > 0:
                    drop_lo = max(0, w2 - max_wa)
                    a2_t = (a2_q[:, None] >> drop_lo) << drop_lo
                    bit_p = ((dh_s >> b_hi) & 1) & ((dl_s >> b_lo) & 1)
                    poly_tail_s += bit_p[None, :] * (2.0**(-w_dd)) * (a2_t / (2.0**w2))

        dl5_2_s = dl5_s.astype(np.int64) ** 2
        for b in range(10):
            w_dd = 30 - b
            max_wa = keep_bits - w_dd
            if max_wa > 0:
                drop_lo = max(0, w2 - max_wa)
                a2_t = (a2_q[:, None] >> drop_lo) << drop_lo
                poly_tail_s += ((dl5_2_s[None, :] >> b) & 1) * (2.0**(-w_dd)) * (a2_t / (2.0**w2))

        dh3_s = dh_s.astype(np.int64) ** 3
        for b in range(18):
            w_d = 30 - b
            max_wa = keep_bits - w_d
            if max_wa > 0:
                drop_lo = max(0, w3 - max_wa)
                a3_t = (a3_q[:, None] >> drop_lo) << drop_lo
                poly_tail_s -= ((dh3_s[None, :] >> b) & 1) * (2.0**(-w_d)) * (a3_t / (2.0**w3))

        three_dh2_s = 3 * (dh_s.astype(np.int64) ** 2)
        for b1 in range(14):
            for b2 in range(8):
                w_dd = 38 - b1 - b2
                max_wa = keep_bits - w_dd
                if max_wa > 0:
                    drop_lo = max(0, w3 - max_wa)
                    a3_t = (a3_q[:, None] >> drop_lo) << drop_lo
                    bit_p = ((three_dh2_s >> b1) & 1) & ((dl8_s >> b2) & 1)
                    poly_tail_s -= bit_p[None, :] * (2.0**(-w_dd)) * (a3_t / (2.0**w3))

        d_f_s = d_sample.astype(np.float64) / (2.0**20)
        a0_q = np.zeros(64, dtype=np.int64)
        for ix in range(16, 64):
            true_s = (ix * h + d_f_s) ** (-0.5)
            needed = true_s - poly_tail_s[ix]
            a0_opt = 0.5 * (float(needed.min()) + float(needed.max()))
            a0_q[ix] = int(np.floor(a0_opt * (2.0**w0) + 0.5))

        # Exact evaluation across all xs_u64 matching circuit execution
        val_m = np.empty(xs_u64.size, dtype=np.float64)
        for s_val in range(11):
            mask = s_arr == s_val
            if not np.any(mask):
                continue
            ix_m = idx[mask]
            d_m = d_int[mask]
            dh_m = d_hi_i[mask]
            dl_m = d_lo_i[mask]
            dl8_m = d_lo_top8_i[mask]
            dl5_m = d_lo_top5_i[mask]
            v = a0_q[ix_m].astype(np.float64) / (2.0**w0)
            for b_d in range(2 * s_val, 16):
                w_d = 20 - b_d
                max_wa = keep_bits - w_d
                if max_wa > 0:
                    drop_lo = max(0, w1 - max_wa)
                    a1_t = (a1_q[ix_m] >> drop_lo) << drop_lo
                    v -= ((d_m >> np.uint32(b_d)) & 1) * (2.0**(-w_d)) * (a1_t / (2.0**w1))
            if s_val <= 7:
                dh2_m = dh_m.astype(np.int64) ** 2
                for b in range(12):
                    w_d = 20 - b
                    max_wa = keep_bits - w_d
                    if max_wa > 0:
                        drop_lo = max(0, w2 - max_wa)
                        a2_t = (a2_q[ix_m] >> drop_lo) << drop_lo
                        v += ((dh2_m >> b) & 1) * (2.0**(-w_d)) * (a2_t / (2.0**w2))
            if s_val <= 4:
                for b_hi in range(6):
                    for b_lo in range(2 * s_val, 10):
                        w_dd = 29 - b_hi - b_lo
                        max_wa = keep_bits - w_dd
                        if max_wa > 0:
                            drop_lo = max(0, w2 - max_wa)
                            a2_t = (a2_q[ix_m] >> drop_lo) << drop_lo
                            bit_p = ((dh_m >> np.uint32(b_hi)) & 1) & ((dl_m >> np.uint32(b_lo)) & 1)
                            v += bit_p * (2.0**(-w_dd)) * (a2_t / (2.0**w2))
                dl5_2_m = dl5_m.astype(np.int64) ** 2
                for b in range(10):
                    w_dd = 30 - b
                    max_wa = keep_bits - w_dd
                    if max_wa > 0:
                        drop_lo = max(0, w2 - max_wa)
                        a2_t = (a2_q[ix_m] >> drop_lo) << drop_lo
                        v += ((dl5_2_m >> b) & 1) * (2.0**(-w_dd)) * (a2_t / (2.0**w2))
            if s_val <= 7:
                dh3_m = dh_m.astype(np.int64) ** 3
                for b in range(18):
                    w_d = 30 - b
                    max_wa = keep_bits - w_d
                    if max_wa > 0:
                        drop_lo = max(0, w3 - max_wa)
                        a3_t = (a3_q[ix_m] >> drop_lo) << drop_lo
                        v -= ((dh3_m >> b) & 1) * (2.0**(-w_d)) * (a3_t / (2.0**w3))
            if s_val <= 4:
                three_dh2_m = 3 * (dh_m.astype(np.int64) ** 2)
                for b1 in range(14):
                    for b2 in range(max(0, 2 * s_val - 2), 8):
                        w_dd = 38 - b1 - b2
                        max_wa = keep_bits - w_dd
                        if max_wa > 0:
                            drop_lo = max(0, w3 - max_wa)
                            a3_t = (a3_q[ix_m] >> drop_lo) << drop_lo
                            bit_p = ((three_dh2_m >> b1) & 1) & ((dl8_m >> np.uint32(b2)) & 1)
                            v -= bit_p * (2.0**(-w_dd)) * (a3_t / (2.0**w3))
            val_m[mask] = v

        approx = val_m * np.ldexp(1.0, s_arr.astype(np.int32) - 10)
        max_rel_err = float(np.max(np.abs(approx - true_invsqrt) / true_invsqrt))
        max_poly_err = float(np.max(np.abs(val_m - true_m_invsqrt) / true_m_invsqrt))
        if check_tol and max_rel_err >= 2.0**-24:
            raise AssertionError(
                f"chebyshev_fixed_point_model failed tolerance: max_rel_err={max_rel_err:.6e} >= 2^-24"
            )
        return {
            "streaming": True,
            "k_idx": k_idx,
            "degree": degree,
            "keep_bits": keep_bits,
            "max_rel_err": max_rel_err,
            "max_poly_err": max_poly_err,
            "tol_ratio": max_rel_err / (2.0**-24),
            "a0_q": a0_q,
            "a1_q": a1_q,
            "a2_q": a2_q,
            "a3_q": a3_q,
        }

    # Fixed-point Horner evaluation model (supports k_idx=6,deg=3 or k_idx=8,deg=2)
    d_drop = max(0, idx_shift - delta_bits)
    d_q = (d_int >> np.uint32(d_drop)).astype(np.int64)
    c_scale = float(1 << coef_bits)
    c_q = np.floor(coeffs * c_scale + 0.5).astype(np.int64)
    acc = c_q[idx, degree].copy()
    d_shift = (width - 2) - d_drop
    for deg_i in range(degree - 1, -1, -1):
        # acc is scaled by 2^coef_bits; d_q is scaled by 2^d_shift
        acc = c_q[idx, deg_i] + ((acc * d_q) >> d_shift)
    out_shift = max(0, coef_bits - out_bits)
    if out_shift > 0:
        acc = (acc >> out_shift) << out_shift
    val_m = acc.astype(np.float64) / c_scale
    approx = val_m * np.ldexp(1.0, s_arr.astype(np.int32) - 10)
    max_rel_err = float(np.max(np.abs(approx - true_invsqrt) / true_invsqrt))
    if check_tol and max_rel_err >= 2.0**-24:
        raise AssertionError(
            f"chebyshev_fixed_point_model (Horner) failed tolerance: max_rel_err={max_rel_err:.6e} >= 2^-24"
        )
    return {
        "streaming": False,
        "k_idx": k_idx,
        "degree": degree,
        "coef_bits": coef_bits,
        "delta_bits": delta_bits,
        "out_bits": out_bits,
        "max_rel_err": max_rel_err,
        "tol_ratio": max_rel_err / (2.0**-24),
        "c_q": c_q,
    }


def build_compact_invsqrt_circuit(
    km: Any,
    *,
    keep_bits: int = 33,
    optimize_kmx: bool = True,
    verifiers_dir: Path | None = None,
    enable_lp: bool = False,
    max_drop: int = 12,
) -> tuple[Any, dict[str, Any]]:
    """Build a fresh compact Q<=40 invsqrt circuit via verified kickmix.CircuitBuilder APIs."""
    model = chebyshev_fixed_point_model(keep_bits=keep_bits, streaming=True, check_tol=True)
    a0_q = model["a0_q"]
    a1_q = model["a1_q"]
    a2_q = model["a2_q"]
    a3_q = model["a3_q"]
    w0, w1, w2, w3 = keep_bits, keep_bits - 4, keep_bits - 8, keep_bits - 12

    b = km.CircuitBuilder()
    x = b.create_quantum_register(DEFAULT_WIDTH, name="x")

    def _mcx_zero(controls: Any, tgt_q: Any) -> None:
        b.x(controls)
        b.multi_controlled_x(controls, tgt_q)
        b.x(controls)

    # 1. 4-bit even-shift normalization s[0..3] (84 fwd / 83 rev Toffolis)
    s3 = b.alloc_qubits(1)
    _mcx_zero(x[6:22], s3[0])
    for i in range(6):
        b.cswap(s3[0], x[i], x[16 + i])

    s2 = b.alloc_qubits(1)
    _mcx_zero(x[14:22], s2[0])
    for i in range(13, -1, -1):
        b.cswap(s2[0], x[i], x[8 + i])

    s1 = b.alloc_qubits(1)
    _mcx_zero(x[18:22], s1[0])
    for i in range(17, -1, -1):
        b.cswap(s1[0], x[i], x[4 + i])

    s0 = b.alloc_qubits(1)
    _mcx_zero(x[20:22], s0[0])
    for i in range(19, -1, -1):
        b.cswap(s0[0], x[i], x[2 + i])

    def _alloc_s_oh() -> tuple[Any, Any, Any, list[Any]]:
        q0_reg = b.alloc_qubits(1)
        b.x(s3[0])
        b.x(s2[0])
        b.init_and(s3[0], s2[0], q0_reg[0])
        b.x(s3[0])
        b.x(s2[0])
        q_oh_list = [q0_reg[0], s2[0], s3[0]]

        r_oh_reg = b.alloc_qubits(4)
        b.x(s1[0])
        b.x(s0[0])
        b.init_and(s1[0], s0[0], r_oh_reg[0])
        b.x(s1[0])
        b.x(s0[0])
        b.x(r_oh_reg[1])
        b.cx(s1[0], r_oh_reg[1])
        b.cx(r_oh_reg[0], r_oh_reg[1])
        b.x(r_oh_reg[2])
        b.cx(s0[0], r_oh_reg[2])
        b.cx(r_oh_reg[0], r_oh_reg[2])
        b.x(r_oh_reg[3])
        b.cx(r_oh_reg[0], r_oh_reg[3])
        b.cx(r_oh_reg[1], r_oh_reg[3])
        b.cx(r_oh_reg[2], r_oh_reg[3])

        p_sum_reg = b.alloc_qubits(2)
        return q0_reg, r_oh_reg, p_sum_reg, q_oh_list

    def _free_s_oh(q0_reg: Any, r_oh_reg: Any, p_sum_reg: Any) -> None:
        b.free(p_sum_reg)
        b.cx(r_oh_reg[2], r_oh_reg[3])
        b.cx(r_oh_reg[1], r_oh_reg[3])
        b.cx(r_oh_reg[0], r_oh_reg[3])
        b.x(r_oh_reg[3])
        b.cx(r_oh_reg[0], r_oh_reg[2])
        b.cx(s0[0], r_oh_reg[2])
        b.x(r_oh_reg[2])
        b.cx(r_oh_reg[0], r_oh_reg[1])
        b.cx(s1[0], r_oh_reg[1])
        b.x(r_oh_reg[1])
        b.x(s1[0])
        b.x(s0[0])
        b.del_and(s1[0], s0[0], r_oh_reg[0])
        b.x(s1[0])
        b.x(s0[0])
        b.free(r_oh_reg)
        b.x(s3[0])
        b.x(s2[0])
        b.del_and(s3[0], s2[0], q0_reg[0])
        b.x(s3[0])
        b.x(s2[0])
        b.free(q0_reg)

    def _chunk_table(values: Sequence[int], bit_lo: int, n_bits: int) -> list[int]:
        mask = (1 << n_bits) - 1
        return [(int(v) >> bit_lo) & mask for v in values]

    def _emit_phase_for_bit(
        bit_q: Any,
        w_eff: int,
        sign: int,
        s_max: int,
        p_sum_reg: Any,
        r_oh_reg: Any,
        q_oh_list: Sequence[Any],
    ) -> None:
        for s_val in range(s_max + 1):
            k_bit = w_eff + 10 - s_val
            exp_ht = Fraction(sign, 1 << (k_bit - 1)) if k_bit >= 1 else Fraction(sign * (1 << (1 - k_bit)))
            b.init_and(q_oh_list[s_val >> 2], r_oh_reg[s_val & 3], p_sum_reg[0])
            b.init_and(bit_q, p_sum_reg[0], p_sum_reg[1])
            b.z_pow(p_sum_reg[1], exp_ht)
            b.del_and(bit_q, p_sum_reg[0], p_sum_reg[1])
            b.del_and(q_oh_list[s_val >> 2], r_oh_reg[s_val & 3], p_sum_reg[0])

    idx_addr = x[16:22]
    d_hi_addr = x[10:16]
    dl5_addr = x[5:10]

    # 2a. Term 0: +a0_q[idx] (5-bit chunks: peak 26+5+5=36 lookup, 26+5+7=38 stream)
    a0_list = [int(v) for v in a0_q]
    for b_lo in range(0, w0, 5):
        n_b = min(5, w0 - b_lo)
        tbl = _chunk_table(a0_list, b_lo, n_b)
        if not any(tbl):
            continue
        c_chk = b.alloc_qubits(n_b)
        b.init_lookup(table=tbl, address=idx_addr, target=c_chk)
        q0_reg, r_oh_reg, p_sum_reg, q_oh_list = _alloc_s_oh()
        for s_val in range(11):
            b.init_and(q_oh_list[s_val >> 2], r_oh_reg[s_val & 3], p_sum_reg[0])
            for loc in range(n_b):
                b_a = b_lo + loc
                w_eff = w0 - b_a
                k_bit = w_eff + 10 - s_val
                exp_ht = Fraction(1, 1 << (k_bit - 1)) if k_bit >= 1 else Fraction(1 << (1 - k_bit))
                b.init_and(c_chk[loc], p_sum_reg[0], p_sum_reg[1])
                b.z_pow(p_sum_reg[1], exp_ht)
                b.del_and(c_chk[loc], p_sum_reg[0], p_sum_reg[1])
            b.del_and(q_oh_list[s_val >> 2], r_oh_reg[s_val & 3], p_sum_reg[0])
        _free_s_oh(q0_reg, r_oh_reg, p_sum_reg)
        b.del_lookup(table=tbl, address=idx_addr, target=c_chk)
        b.free(c_chk)

    # 2b. Term 1: -a1_q[idx] * d (5-bit chunks + 1 prod qubit: peak 39<=40)
    a1_list = [int(v) for v in a1_q]
    for b_lo in range(0, w1, 5):
        n_b = min(5, w1 - b_lo)
        tbl = _chunk_table(a1_list, b_lo, n_b)
        if not any(tbl):
            continue
        c_chk = b.alloc_qubits(n_b)
        b.init_lookup(table=tbl, address=idx_addr, target=c_chk)
        q0_reg, r_oh_reg, p_sum_reg, q_oh_list = _alloc_s_oh()
        prod_q = b.alloc_qubits(1)
        for loc in range(n_b):
            b_a = b_lo + loc
            w_a = w1 - b_a
            for b_d in range(16):
                w_d = 20 - b_d
                if w_a + w_d > keep_bits:
                    continue
                b.init_and(c_chk[loc], x[b_d], prod_q[0])
                _emit_phase_for_bit(prod_q[0], w_a + w_d, -1, b_d // 2, p_sum_reg, r_oh_reg, q_oh_list)
                b.del_and(c_chk[loc], x[b_d], prod_q[0])
        b.free(prod_q)
        _free_s_oh(q0_reg, r_oh_reg, p_sum_reg)
        b.del_lookup(table=tbl, address=idx_addr, target=c_chk)
        b.free(c_chk)

    # 2c. Term 2a: +a2_q[idx] * d_hi^2 (3-bit + 3-bit chunks + 1 prod: peak 40<=40)
    a2_list = [int(v) for v in a2_q]
    dh2_list = [i * i for i in range(64)]
    for b_lo in range(0, w2, 3):
        n_b = min(3, w2 - b_lo)
        tbl_a2 = _chunk_table(a2_list, b_lo, n_b)
        if not any(tbl_a2):
            continue
        c_chk = b.alloc_qubits(n_b)
        b.init_lookup(table=tbl_a2, address=idx_addr, target=c_chk)
        for bd_lo in range(0, 12, 3):
            nd_b = min(3, 12 - bd_lo)
            tbl_dh2 = _chunk_table(dh2_list, bd_lo, nd_b)
            if not any(tbl_dh2):
                continue
            dh_chk = b.alloc_qubits(nd_b)
            b.init_lookup(table=tbl_dh2, address=d_hi_addr, target=dh_chk)
            q0_reg, r_oh_reg, p_sum_reg, q_oh_list = _alloc_s_oh()
            prod_q = b.alloc_qubits(1)
            for loc in range(n_b):
                w_a = w2 - (b_lo + loc)
                for d_loc in range(nd_b):
                    w_d = 20 - (bd_lo + d_loc)
                    if w_a + w_d > keep_bits:
                        continue
                    b.init_and(c_chk[loc], dh_chk[d_loc], prod_q[0])
                    _emit_phase_for_bit(prod_q[0], w_a + w_d, +1, 7, p_sum_reg, r_oh_reg, q_oh_list)
                    b.del_and(c_chk[loc], dh_chk[d_loc], prod_q[0])
            b.free(prod_q)
            _free_s_oh(q0_reg, r_oh_reg, p_sum_reg)
            b.del_lookup(table=tbl_dh2, address=d_hi_addr, target=dh_chk)
            b.free(dh_chk)
        b.del_lookup(table=tbl_a2, address=idx_addr, target=c_chk)
        b.free(c_chk)

    # 2d. Term 2b: +a2_q[idx] * (2 * d_hi * d_lo) (4-bit a2 + 2 prods: peak 39<=40)
    for b_lo in range(0, w2, 4):
        n_b = min(4, w2 - b_lo)
        tbl_a2 = _chunk_table(a2_list, b_lo, n_b)
        if not any(tbl_a2):
            continue
        c_chk = b.alloc_qubits(n_b)
        b.init_lookup(table=tbl_a2, address=idx_addr, target=c_chk)
        q0_reg, r_oh_reg, p_sum_reg, q_oh_list = _alloc_s_oh()
        prod1 = b.alloc_qubits(1)
        prod2 = b.alloc_qubits(1)
        for b_hi in range(6):
            for b_dlo in range(10):
                w_dd = 29 - b_hi - b_dlo
                max_wa = keep_bits - w_dd
                if max_wa <= 0:
                    continue
                if w2 - (b_lo + n_b - 1) > max_wa:
                    continue
                b.init_and(x[10 + b_hi], x[b_dlo], prod1[0])
                s_max_dd = min(4, b_dlo // 2)
                for loc in range(n_b):
                    w_a = w2 - (b_lo + loc)
                    if w_a > max_wa:
                        continue
                    b.init_and(c_chk[loc], prod1[0], prod2[0])
                    _emit_phase_for_bit(prod2[0], w_a + w_dd, +1, s_max_dd, p_sum_reg, r_oh_reg, q_oh_list)
                    b.del_and(c_chk[loc], prod1[0], prod2[0])
                b.del_and(x[10 + b_hi], x[b_dlo], prod1[0])
        b.free(prod2)
        b.free(prod1)
        _free_s_oh(q0_reg, r_oh_reg, p_sum_reg)
        b.del_lookup(table=tbl_a2, address=idx_addr, target=c_chk)
        b.free(c_chk)

    # 2e. Term 2c: +a2_q[idx] * d_lo_top5^2 (3-bit + 3-bit + 1 prod: peak 40<=40)
    dl5_sq_list = [i * i for i in range(32)]
    for b_lo in range(0, w2, 3):
        n_b = min(3, w2 - b_lo)
        tbl_a2 = _chunk_table(a2_list, b_lo, n_b)
        if not any(tbl_a2):
            continue
        if w2 - (b_lo + n_b - 1) > keep_bits - 21:
            continue
        c_chk = b.alloc_qubits(n_b)
        b.init_lookup(table=tbl_a2, address=idx_addr, target=c_chk)
        for bd_lo in range(0, 10, 3):
            nd_b = min(3, 10 - bd_lo)
            tbl_dl5 = _chunk_table(dl5_sq_list, bd_lo, nd_b)
            if not any(tbl_dl5):
                continue
            dl_chk = b.alloc_qubits(nd_b)
            b.init_lookup(table=tbl_dl5, address=dl5_addr, target=dl_chk)
            q0_reg, r_oh_reg, p_sum_reg, q_oh_list = _alloc_s_oh()
            prod_q = b.alloc_qubits(1)
            for loc in range(n_b):
                w_a = w2 - (b_lo + loc)
                for d_loc in range(nd_b):
                    w_dd = 30 - (bd_lo + d_loc)
                    if w_a + w_dd > keep_bits:
                        continue
                    b.init_and(c_chk[loc], dl_chk[d_loc], prod_q[0])
                    _emit_phase_for_bit(prod_q[0], w_a + w_dd, +1, 4, p_sum_reg, r_oh_reg, q_oh_list)
                    b.del_and(c_chk[loc], dl_chk[d_loc], prod_q[0])
            b.free(prod_q)
            _free_s_oh(q0_reg, r_oh_reg, p_sum_reg)
            b.del_lookup(table=tbl_dl5, address=dl5_addr, target=dl_chk)
            b.free(dl_chk)
        b.del_lookup(table=tbl_a2, address=idx_addr, target=c_chk)
        b.free(c_chk)

    # 2f. Term 3a: -a3_q[idx] * d_hi^3 (3-bit + 3-bit + 1 prod: peak 40<=40)
    a3_list = [int(v) for v in a3_q]
    dh3_list = [i * i * i for i in range(64)]
    for b_lo in range(0, w3, 3):
        n_b = min(3, w3 - b_lo)
        tbl_a3 = _chunk_table(a3_list, b_lo, n_b)
        if not any(tbl_a3):
            continue
        if w3 - (b_lo + n_b - 1) > keep_bits - 13:
            continue
        c_chk = b.alloc_qubits(n_b)
        b.init_lookup(table=tbl_a3, address=idx_addr, target=c_chk)
        for bd_lo in range(0, 18, 3):
            nd_b = min(3, 18 - bd_lo)
            tbl_dh3 = _chunk_table(dh3_list, bd_lo, nd_b)
            if not any(tbl_dh3):
                continue
            dh_chk = b.alloc_qubits(nd_b)
            b.init_lookup(table=tbl_dh3, address=d_hi_addr, target=dh_chk)
            q0_reg, r_oh_reg, p_sum_reg, q_oh_list = _alloc_s_oh()
            prod_q = b.alloc_qubits(1)
            for loc in range(n_b):
                w_a = w3 - (b_lo + loc)
                for d_loc in range(nd_b):
                    w_d = 30 - (bd_lo + d_loc)
                    if w_a + w_d > keep_bits:
                        continue
                    b.init_and(c_chk[loc], dh_chk[d_loc], prod_q[0])
                    _emit_phase_for_bit(prod_q[0], w_a + w_d, -1, 7, p_sum_reg, r_oh_reg, q_oh_list)
                    b.del_and(c_chk[loc], dh_chk[d_loc], prod_q[0])
            b.free(prod_q)
            _free_s_oh(q0_reg, r_oh_reg, p_sum_reg)
            b.del_lookup(table=tbl_dh3, address=d_hi_addr, target=dh_chk)
            b.free(dh_chk)
        b.del_lookup(table=tbl_a3, address=idx_addr, target=c_chk)
        b.free(c_chk)

    # 2g. Term 3b: -a3_q[idx] * (3 * d_hi^2) * d_lo_top8 (3-bit a3 + 2-bit 3*d_hi^2 + 2 prods: peak 40<=40)
    three_dh2_list = [3 * i * i for i in range(64)]
    for b_lo in range(0, w3, 3):
        n_b = min(3, w3 - b_lo)
        tbl_a3 = _chunk_table(a3_list, b_lo, n_b)
        if not any(tbl_a3):
            continue
        if w3 - (b_lo + n_b - 1) > keep_bits - 18:
            continue
        c_chk = b.alloc_qubits(n_b)
        b.init_lookup(table=tbl_a3, address=idx_addr, target=c_chk)
        for bd_lo in range(0, 14, 2):
            nd_b = min(2, 14 - bd_lo)
            tbl_tdh2 = _chunk_table(three_dh2_list, bd_lo, nd_b)
            if not any(tbl_tdh2):
                continue
            dh_chk = b.alloc_qubits(nd_b)
            b.init_lookup(table=tbl_tdh2, address=d_hi_addr, target=dh_chk)
            q0_reg, r_oh_reg, p_sum_reg, q_oh_list = _alloc_s_oh()
            prod1 = b.alloc_qubits(1)
            prod2 = b.alloc_qubits(1)
            for d_loc in range(nd_b):
                b1 = bd_lo + d_loc
                for b2 in range(8):
                    w_dd = 38 - b1 - b2
                    max_wa = keep_bits - w_dd
                    if max_wa <= 0 or (w3 - (b_lo + n_b - 1) > max_wa):
                        continue
                    b.init_and(dh_chk[d_loc], x[2 + b2], prod1[0])
                    s_max_dd = min(4, (2 + b2) // 2)
                    for loc in range(n_b):
                        w_a = w3 - (b_lo + loc)
                        if w_a > max_wa:
                            continue
                        b.init_and(c_chk[loc], prod1[0], prod2[0])
                        _emit_phase_for_bit(prod2[0], w_a + w_dd, -1, s_max_dd, p_sum_reg, r_oh_reg, q_oh_list)
                        b.del_and(c_chk[loc], prod1[0], prod2[0])
                    b.del_and(dh_chk[d_loc], x[2 + b2], prod1[0])
            b.free(prod2)
            b.free(prod1)
            _free_s_oh(q0_reg, r_oh_reg, p_sum_reg)
            b.del_lookup(table=tbl_tdh2, address=d_hi_addr, target=dh_chk)
            b.free(dh_chk)
        b.del_lookup(table=tbl_a3, address=idx_addr, target=c_chk)
        b.free(c_chk)

    # 3. Uncompute normalization in exact reverse (83 rev Toffolis via del_and on s0)
    for i in range(20):
        b.cswap(s0[0], x[i], x[2 + i])
    b.x(x[20:22])
    b.del_and(x[20], x[21], s0[0])
    b.x(x[20:22])
    b.free(s0)

    for i in range(18):
        b.cswap(s1[0], x[i], x[4 + i])
    _mcx_zero(x[18:22], s1[0])
    b.free(s1)

    for i in range(14):
        b.cswap(s2[0], x[i], x[8 + i])
    _mcx_zero(x[14:22], s2[0])
    b.free(s2)

    for i in range(6):
        b.cswap(s3[0], x[i], x[16 + i])
    _mcx_zero(x[6:22], s3[0])
    b.free(s3)

    circ = b.finish_circuit()
    if circ.num_qubits > 40:
        raise RuntimeError(f"build_compact_invsqrt_circuit exceeded Q<=40 cap: {circ.num_qubits}")

    report: dict[str, Any] = {
        "model_max_rel_err": model["max_rel_err"],
        "model_tol_ratio": model["tol_ratio"],
        "qubits_raw": circ.num_qubits,
    }
    if optimize_kmx:
        opt_lines, struct_info = optimize_kmx_lines(circuit_to_kmx_lines(km, circ), reset_aware=True)
        circ = km.Circuit("\n".join(opt_lines) + "\n")
        report["structural"] = struct_info
        report["qubits_opt"] = circ.num_qubits
        if enable_lp and verifiers_dir is not None and verifiers_dir.is_dir():
            sites, has_cond = find_rotation_sites(opt_lines)
            if sites and not has_cond and len(sites) <= 256:
                err1, bits1, tol, _ = probe_invsqrt_circuit(km, verifiers_dir, opt_lines, circ.num_qubits, sites, seed=1)
                err2, bits2, _, _ = probe_invsqrt_circuit(km, verifiers_dir, opt_lines, circ.num_qubits, sites, seed=12345)
                if np.array_equal(err1, err2) and np.array_equal(bits1, bits2):
                    new_lines, rot_rep = optimize_rotations_from_probe(opt_lines, err1, bits1, tol, max_drop=max_drop)
                    report["rotations"] = rot_rep
                    if new_lines is not None:
                        circ = km.Circuit("\n".join(new_lines) + "\n")

    return circ, report


def optimize_invsqrt_existing(
    km: Any,
    orig_circ: Any,
    work_dir: Path,
    *,
    vdir: Path | None = None,
    max_drop: int = 12,
    enable_probe: bool = True,
    probe_fn: Callable[..., tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]] | None = None,
    deadline: float | None = None,
) -> tuple[list[tuple[str, Any, dict[str, Any]]], dict[str, Any]]:
    """Strategy 1A: structural compression + reset-aware compaction + binary CX redraw + LP."""
    orig_lines = circuit_to_kmx_lines(km, orig_circ)

    def _run_lp(circ: Any, lines: list[str]) -> tuple[Any, dict[str, Any]]:
        if not enable_probe or vdir is None or not vdir.is_dir():
            return circ, {"status": "skipped"}
        if deadline is not None and time.monotonic() >= deadline:
            return circ, {"status": "skipped", "reason": "deadline"}
        sites, has_cond = find_rotation_sites(lines)
        if not sites or has_cond or len(sites) > 256:
            return circ, {"status": "skipped", "reason": "no_uncond_sites_or_too_many"}
        prober = probe_fn or probe_invsqrt_circuit
        err1, bits1, tol, _ = prober(km, vdir, lines, circ.num_qubits, sites, seed=1)
        err2, bits2, _, _ = prober(km, vdir, lines, circ.num_qubits, sites, seed=12345)
        if not (np.array_equal(err1, err2) and np.array_equal(bits1, bits2)):
            return circ, {"status": "skipped", "reason": "phase depends on measurement seed"}
        new_lines, rot_report = optimize_rotations_from_probe(lines, err1, bits1, tol, max_drop=max_drop)
        if new_lines is None:
            return circ, rot_report
        post_lines, _ = optimize_kmx_lines(new_lines, reset_aware=True)
        return km.Circuit("\n".join(post_lines) + "\n"), rot_report

    def _lines_key(lines: Sequence[str]) -> str:
        return hashlib.sha256("\n".join(lines).encode("utf-8")).hexdigest()

    def _has_budget(min_remaining_s: float = 0.0) -> bool:
        return deadline is None or (deadline - time.monotonic()) >= min_remaining_s

    cand_reset_lines, struct_reset = optimize_kmx_lines(orig_lines, reset_aware=True)
    cand_reset_circ = km.Circuit("\n".join(cand_reset_lines) + "\n")
    cand_reset_lines_norm = circuit_to_kmx_lines(km, cand_reset_circ)

    candidates: list[tuple[str, Any, dict[str, Any]]] = []
    seen_pre_lp: set[str] = {_lines_key(cand_reset_lines_norm)}

    reset_lp_circ, reset_rot = _run_lp(cand_reset_circ, cand_reset_lines_norm)
    candidates.append((
        "strategy1a_reset",
        reset_lp_circ,
        {"structural": struct_reset, "cx_swaps": 0, "rotations": reset_rot},
    ))

    # Multi-seed binary_kmb_commute_cx redraws -> optimize_kmx_lines -> minimax LP
    cx_swaps_total = 0
    cx_swaps_by_seed: dict[int, int] = {}
    tmp_in = work_dir / ".invsqrt_cx_in.kmb"
    tmp_cx = work_dir / ".invsqrt_cx_out.kmb"
    tmp_in_written = False
    try:
        for cx_seed in (1, 2):
            if not _has_budget(30.0):
                break
            if not tmp_in_written:
                cand_reset_circ.to_file(str(tmp_in), format="kmb")
                tmp_in_written = True
            swaps = binary_kmb_commute_cx(tmp_in, tmp_cx, seed=cx_seed, max_swaps=8)
            cx_swaps_by_seed[cx_seed] = swaps
            cx_swaps_total += swaps
            if swaps <= 0:
                continue
            cx_circ = km.Circuit.from_file(str(tmp_cx), format="kmb")
            cx_lines, cx_struct = optimize_kmx_lines(circuit_to_kmx_lines(km, cx_circ), reset_aware=True)
            cx_circ = km.Circuit("\n".join(cx_lines) + "\n")
            cx_lines_norm = circuit_to_kmx_lines(km, cx_circ)
            cx_key = _lines_key(cx_lines_norm)
            if cx_key in seen_pre_lp:
                continue
            seen_pre_lp.add(cx_key)
            if _has_budget(30.0):
                cx_circ_lp, cx_rot = _run_lp(cx_circ, cx_lines_norm)
            else:
                cx_circ_lp, cx_rot = cx_circ, {"status": "skipped", "reason": "deadline"}
            candidates.append((
                f"strategy1a_reset_cx_s{cx_seed}",
                cx_circ_lp,
                {"structural": cx_struct, "cx_swaps": swaps, "cx_seed": cx_seed, "rotations": cx_rot},
            ))
    finally:
        tmp_in.unlink(missing_ok=True)
        tmp_cx.unlink(missing_ok=True)

    # Fallback non-reset-aware candidate if reset-aware altered qubit assignments
    cand_std_lines, struct_std = optimize_kmx_lines(orig_lines, reset_aware=False)
    if cand_std_lines != cand_reset_lines:
        cand_std_circ = km.Circuit("\n".join(cand_std_lines) + "\n")
        cand_std_lines_norm = circuit_to_kmx_lines(km, cand_std_circ)
        std_key = _lines_key(cand_std_lines_norm)
        if std_key not in seen_pre_lp:
            seen_pre_lp.add(std_key)
            if _has_budget(30.0):
                std_lp_circ, std_rot = _run_lp(cand_std_circ, cand_std_lines_norm)
            else:
                std_lp_circ, std_rot = cand_std_circ, {"status": "skipped", "reason": "deadline"}
            candidates.append((
                "strategy1a_std",
                std_lp_circ,
                {"structural": struct_std, "cx_swaps": 0, "rotations": std_rot},
            ))

    summary = {
        "structural": struct_reset,
        "cx_swaps": cx_swaps_total,
        "cx_swaps_by_seed": cx_swaps_by_seed,
        "rotations": reset_rot,
    }
    return candidates, summary


def optimize_invsqrt(
    input_path: Path | str,
    output_path: Path | str,
    *,
    verifier_runner: Any | None = None,
    kickmix_dir: Path | str | None = None,
    verifiers_dir: Path | str | None = None,
    max_drop: int = 12,
    enable_probe: bool = True,
    probe_fn: Callable[..., tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]] | None = None,
    verify_salts: Sequence[str] = ("",),
    max_seconds: float | None = None,
    baseline_cost: float | None = None,
    full_shot_cache: dict[tuple[str, str, str, bool], dict[str, Any]] | None = None,
) -> OptimizerResult:
    """Optimize an `invsqrt` circuit (.kmb or .kmx) and write the best verified result."""
    in_p = Path(input_path).resolve()
    out_p = Path(output_path).resolve()
    out_p.parent.mkdir(parents=True, exist_ok=True)
    if not in_p.is_file():
        raise FileNotFoundError(f"invsqrt input circuit not found: {in_p}")

    deadline = (time.monotonic() + float(max_seconds)) if max_seconds is not None else None

    # Pure-.kmx path when kickmix is unavailable (e.g. unit tests on Python 3.14.2)
    try:
        km = import_kickmix(kickmix_dir)
    except KickmixUnavailableError:
        if in_p.suffix.lower() == ".kmx" and not enable_probe:
            raw_lines = in_p.read_text(encoding="utf-8").splitlines()
            opt_lines, struct_info = optimize_kmx_lines(raw_lines)
            out_p.write_text("\n".join(opt_lines) + "\n", encoding="utf-8")
            improved = (
                struct_info["gates_cancelled"] > 0
                or struct_info["zero_rotations_removed"] > 0
                or struct_info["dead_branches_pruned"] > 0
                or struct_info["z_pow_folded"] > 0
                or struct_info["qubits_after"] < struct_info["qubits_before"]
            )
            return OptimizerResult(
                task="invsqrt",
                improved=improved,
                input_path=str(in_p),
                output_path=str(out_p),
                metrics=struct_info,
                notes="Applied structural .kmx passes (kickmix unavailable for binary/probe).",
            )
        raise

    salts = tuple(verify_salts) if verify_salts else ("",)

    def _verify_with_cache(cand_path: Path) -> tuple[bool, float | None]:
        if verifier_runner is None:
            return True, None
        c_sha = sha256_file(cand_path)
        worst: float | None = None
        for salt in salts:
            key = ("invsqrt", c_sha, salt, True)
            if full_shot_cache is not None and key in full_shot_cache:
                res = full_shot_cache[key]
            else:
                res = verifier_runner.verify_invsqrt(cand_path, salt=salt)
                if full_shot_cache is not None:
                    full_shot_cache[key] = res
            if res.get("status") != "PASS" or res.get("cost") is None:
                return False, None
            c_val = float(res["cost"])
            worst = c_val if worst is None else max(worst, c_val)
        return True, worst

    cur_baseline_cost: float | None = baseline_cost
    if verifier_runner is not None and cur_baseline_cost is None:
        ok, b_cost = _verify_with_cache(in_p)
        if ok:
            cur_baseline_cost = b_cost

    circ = km.Circuit.from_file(str(in_p), format="auto")
    vdir = Path(verifiers_dir).resolve() if verifiers_dir else (
        verifier_runner.paths.verifiers_dir if verifier_runner is not None else Path("downloads/competition/verifiers").resolve()
    )

    # Strategy 1A: existing circuit compression + CX redraw + minimax LP
    candidates, report_1a = optimize_invsqrt_existing(
        km,
        circ,
        out_p.parent,
        vdir=vdir,
        max_drop=max_drop,
        enable_probe=enable_probe,
        probe_fn=probe_fn,
        deadline=deadline,
    )

    # Strategy 1B: fresh compact Q<=40 circuit if verified runner is available & budget allows
    report_1b: dict[str, Any] | None = None
    if cur_baseline_cost is not None and cur_baseline_cost < 65000.0:
        report_1b = {
            "status": "skipped_baseline_below_threshold",
            "baseline_cost": cur_baseline_cost,
            "threshold": 65000.0,
        }
    elif (
        verifier_runner is not None
        and probe_fn is None
        and (deadline is None or time.monotonic() < deadline - 15.0)
    ):
        try:
            compact_circ, report_1b = build_compact_invsqrt_circuit(
                km,
                keep_bits=33,
                optimize_kmx=True,
                verifiers_dir=vdir,
                enable_lp=enable_probe,
                max_drop=max_drop,
            )
            candidates.append(("strategy1b_compact", compact_circ, report_1b))
        except Exception as exc:
            report_1b = {"status": "failed", "reason": str(exc)}

    cand_tmp = out_p.with_suffix(".cand.kmb")
    best_tmp = out_p.with_suffix(".best.cand.kmb")
    best_cost: float | None = None
    best_name: str | None = None
    best_metrics: dict[str, Any] = dict(report_1a)
    if report_1b is not None:
        best_metrics["strategy1b"] = report_1b

    optimized_cost: float | None = None
    improved = False

    try:
        if verifier_runner is not None:
            seen_shas: set[str] = {sha256_file(in_p)} if cur_baseline_cost is not None else set()
            for name, c_obj, c_info in candidates:
                if deadline is not None and time.monotonic() >= deadline:
                    break

                # Conservative O(1) static cost lower-bound pre-screen
                op_stats_fn = getattr(c_obj, "operation_statistics", None)
                if cur_baseline_cost is not None and callable(op_stats_fn):
                    try:
                        stats = op_stats_fn()
                        non_t_rot = int(stats.num_z_pow(min_clifford_hierarchy_level=4))
                        num_q = int(getattr(c_obj, "num_qubits", 0))
                        num_toff = int(getattr(stats, "num_toffoli_like", 0))
                        rot_lb = num_q * (non_t_rot * 1.325)
                        toff_rot_lb = num_q * (num_toff * 0.5 + non_t_rot * 1.325)
                        if rot_lb > cur_baseline_cost * 1.2 or (
                            name == "strategy1b_compact" and toff_rot_lb > cur_baseline_cost * 1.5
                        ):
                            skip_info = {
                                "status": "skipped_static_bound",
                                "num_qubits": num_q,
                                "non_t_rot": non_t_rot,
                            }
                            best_metrics[f"{name}_static_skip"] = skip_info
                            if name == "strategy1b_compact":
                                best_metrics["strategy1b"] = {**dict(c_info), **skip_info}
                            continue
                    except Exception:
                        pass

                c_obj.to_file(str(cand_tmp), format="kmb")
                c_sha = sha256_file(cand_tmp)
                if c_sha in seen_shas:
                    continue
                seen_shas.add(c_sha)

                ok, c_cost = _verify_with_cache(cand_tmp)
                if not ok or c_cost is None:
                    continue
                if best_cost is None or c_cost < best_cost - 1e-9:
                    shutil.move(str(cand_tmp), str(best_tmp))
                    best_cost = c_cost
                    best_name = name
                    best_metrics = dict(c_info)
                    if report_1b is not None and name != "strategy1b_compact":
                        best_metrics["strategy1b"] = report_1b

            if best_tmp.is_file() and best_cost is not None and (
                cur_baseline_cost is None or best_cost < cur_baseline_cost - 1e-9
            ):
                shutil.move(str(best_tmp), str(out_p))
                optimized_cost = best_cost
                improved = True
            else:
                if in_p.resolve() != out_p.resolve():
                    shutil.copy2(in_p, out_p)
                optimized_cost = cur_baseline_cost
        else:
            # Without verifier_runner, keep Strategy 1A structural/rotation result if changed
            _, best_c_obj, c_info = candidates[0]
            best_c_obj.to_file(str(cand_tmp), format="kmb")
            best_name = candidates[0][0]
            best_metrics = dict(c_info)
            if report_1b is not None:
                best_metrics["strategy1b"] = report_1b
            if sha256_file(cand_tmp) != sha256_file(in_p):
                shutil.move(str(cand_tmp), str(out_p))
                improved = True
            else:
                if in_p.resolve() != out_p.resolve():
                    shutil.copy2(in_p, out_p)
    finally:
        cand_tmp.unlink(missing_ok=True)
        best_tmp.unlink(missing_ok=True)

    return OptimizerResult(
        task="invsqrt",
        improved=improved,
        input_path=str(in_p),
        output_path=str(out_p),
        baseline_cost=cur_baseline_cost,
        optimized_cost=optimized_cost,
        metrics=best_metrics,
        notes=f"invsqrt optimization complete (selected={best_name or 'baseline'})",
    )


__all__ = [
    "build_compact_invsqrt_circuit",
    "chebyshev_fixed_point_model",
    "compact_ancilla_qubits_reset_aware",
    "find_rotation_sites",
    "fold_consecutive_z_pow",
    "frac_to_decimal",
    "optimize_invsqrt",
    "optimize_invsqrt_existing",
    "optimize_kmx_lines",
    "optimize_rotations_from_probe",
    "probe_invsqrt_circuit",
    "prune_dead_classical_branches",
    "rewrite_rotation_lines",
    "rotation_t_cost",
    "solve_minimax_lp",
    "strip_zero_rotations",
    "z_class",
]
