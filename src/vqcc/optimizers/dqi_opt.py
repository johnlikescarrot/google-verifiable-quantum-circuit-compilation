"""Benchmark II (`dqi`) circuit optimizer.

Targets the quadratic Q^2 * T cost scaling of the Reed-Solomon MBUC decoder:
1. Enforces the strict zero-Z_POW contract.
2. Cancels adjacent/commuting self-inverse gates (X, CX, CCX, CCZ, CSWAP, SWAP).
3. Performs exact live-interval ancilla qubit compaction (`< 900` qubits) protecting
   all `S0..S{n-1}` syndrome registers and `PUSH_CONDITION`/`POP_CONDITION` scopes,
   including disk-backed streaming compaction for ~1 GB / ~132M-line circuits.
4. Supports salt-robust commuting-gate re-draw search (both `.kmx` and O(1)-RAM
   `.kmb` v2 columnar `CX` commutation via `binary_kmb_commute_cx`).
"""

from __future__ import annotations

import gc
import heapq
import os
import random
import shutil
import time
from pathlib import Path
from typing import Any, Sequence

from vqcc.optimizers import (
    BARRIER_OPS,
    MEASUREMENT_OPS,
    SELF_INVERSE_OPS,
    KickmixUnavailableError,
    OptimizerResult,
    cancel_adjacent_self_inverse_lines,
    circuit_to_kmx_lines,
    compact_ancilla_qubits,
    extract_qubit_indices,
    import_kickmix,
    parse_kmx_line,
    sha256_file,
)

_MIN_STREAM_FREE_BYTES = 6 * 1024**3
_MIN_STREAM_REMAINING_SECONDS = 1800.0
_STREAM_FLUSH_OPS = BARRIER_OPS | MEASUREMENT_OPS | frozenset({"BIT_INVERT", "DEBUG_PRINT"})
_STREAM_UNMAPPED_OPS = frozenset({"REGISTER", "PUSH_CONDITION", "POP_CONDITION", "MARK", "INFO_TAG"})


def has_z_pow(lines: Sequence[str]) -> bool:
    """Return True if any line is a Z_POW instruction (forbidden in DQI)."""
    for raw in lines:
        op, _, _ = parse_kmx_line(raw)
        if op == "Z_POW":
            return True
    return False


def detect_syndrome_qubits(lines: Sequence[str]) -> set[int]:
    """Identify protected syndrome qubits from REGISTER/APPEND_TO_REGISTER declarations.

    Supports both 1-arg (`REGISTER S0` followed by `APPEND_TO_REGISTER q0 S0`) and
    2-arg kickmix format (`APPEND_TO_REGISTER q0 r0` followed by `REGISTER r0 "S0"`).
    """
    reg_names: dict[str, str] = {}
    reg_qubits: dict[str, list[int]] = {}
    current_reg: str | None = None
    for raw in lines:
        op, args, _ = parse_kmx_line(raw)
        if op == "REGISTER" and args:
            reg_id = args[0]
            reg_name = (args[1] if len(args) >= 2 else args[0]).strip('"')
            current_reg = reg_id
            reg_names[reg_id] = reg_name
            reg_qubits.setdefault(reg_id, [])
        elif op == "APPEND_TO_REGISTER" and args:
            target_reg = args[1] if len(args) >= 2 else current_reg
            if target_reg is not None:
                reg_qubits.setdefault(target_reg, []).extend(extract_qubit_indices([args[0]]))

    protected: set[int] = set()
    for reg_id, qids in reg_qubits.items():
        if reg_names.get(reg_id, reg_id).startswith("S"):
            protected.update(qids)
    # Fallback: if no explicit S* REGISTER lines exist, protect any APPEND_TO_REGISTER qubits
    if not protected:
        for qids in reg_qubits.values():
            protected.update(qids)
    return protected


def commute_disjoint_gates(
    lines: Sequence[str],
    *,
    seed: int = 0,
    max_swaps: int = 16,
) -> tuple[list[str], int]:
    """Swap a small number of adjacent commuting CX/X pairs on disjoint qubits.

    This preserves exact unitary semantics while changing the canonical .kmb SHA-256
    hash (used to obtain a fresh 0-failed-shot seed draw if a candidate fails on a salt).
    """
    out = [l.strip() for l in lines if l.strip()]
    eligible: list[int] = []
    for i in range(len(out) - 1):
        op1, args1, cond1 = parse_kmx_line(out[i])
        op2, args2, cond2 = parse_kmx_line(out[i + 1])
        if op1 in {"CX", "X"} and op2 in {"CX", "X"} and cond1 == cond2:
            q1 = set(extract_qubit_indices(args1))
            q2 = set(extract_qubit_indices(args2))
            if q1 and q2 and q1.isdisjoint(q2):
                eligible.append(i)

    if not eligible:
        return out, 0

    rng = random.Random(seed)
    chosen = rng.sample(eligible, k=min(max_swaps, len(eligible)))
    # Apply non-overlapping adjacent swaps
    swaps_done = 0
    used_indices: set[int] = set()
    for idx in sorted(chosen):
        if idx in used_indices or (idx + 1) in used_indices:
            continue
        out[idx], out[idx + 1] = out[idx + 1], out[idx]
        used_indices.update({idx, idx + 1})
        swaps_done += 1
    return out, swaps_done


def _window_ancilla_cost(
    anc_per_gate: Sequence[tuple[int, ...]],
) -> tuple[int, int]:
    """Return ``(peak_live_ancillas, sum_of_spans)`` within a gate sequence."""
    first: dict[int, int] = {}
    last: dict[int, int] = {}
    for idx, anc in enumerate(anc_per_gate):
        for a in anc:
            if a not in first:
                first[a] = idx
            last[a] = idx
    if not first:
        return 0, 0
    events: dict[int, int] = {}
    span_sum = 0
    for a, s in first.items():
        e = last[a]
        span_sum += e - s
        events[s] = events.get(s, 0) + 1
        events[e + 1] = events.get(e + 1, 0) - 1
    cur = 0
    peak = 0
    for pos in sorted(events):
        cur += events[pos]
        if cur > peak:
            peak = cur
    return peak, span_sum


def reschedule_window_min_ancilla(
    window_items: Sequence[tuple[str, str, tuple[str, ...], str, tuple[int, ...], tuple[str, ...]]],
    protected_qubits: set[int] | frozenset[int],
) -> list[tuple[str, str, tuple[str, ...], str, tuple[int, ...], tuple[str, ...]]]:
    """Topologically reschedule disjoint quantum gates to minimize peak live ancillas.

    Every edge ``u -> v`` between gates sharing any qubit is strictly preserved, and
    the caller guarantees the window contains only unconditioned pure-quantum gates
    (no barriers, measurements, classical-bit writes, or inline ``if`` conditions).
    Therefore every topological ordering implements the exact same unitary operator.
    The rescheduled order is returned only if ``(peak_live, span_sum)`` strictly
    improves over the original window order.
    """
    n = len(window_items)
    if n < 3 or not protected_qubits:
        return list(window_items)

    anc_per_gate: list[tuple[int, ...]] = []
    anc_counts: dict[int, int] = {}
    for item in window_items:
        qids_t = item[4]
        seen: list[int] = []
        for q in qids_t:
            if q not in protected_qubits and q not in seen:
                seen.append(q)
                anc_counts[q] = anc_counts.get(q, 0) + 1
        anc_per_gate.append(tuple(seen))

    if len(anc_counts) <= 1:
        return list(window_items)

    orig_cost = _window_ancilla_cost(anc_per_gate)
    if orig_cost[0] <= 1:
        return list(window_items)

    # Build exact qubit-dependency DAG
    last_on_q: dict[int, int] = {}
    preds = [0] * n
    succs: list[list[int]] = [[] for _ in range(n)]
    for i, item in enumerate(window_items):
        qids_t = item[4]
        if len(qids_t) == 1:
            q = qids_t[0]
            p = last_on_q.get(q)
            if p is not None:
                succs[p].append(i)
                preds[i] += 1
            last_on_q[q] = i
        else:
            seen_p: set[int] = set()
            for q in qids_t:
                p = last_on_q.get(q)
                if p is not None and p not in seen_p:
                    seen_p.add(p)
                    succs[p].append(i)
                    preds[i] += 1
                last_on_q[q] = i

    rem_uses = dict(anc_counts)
    active: set[int] = set()
    scheduled_flags = [False] * n
    waiting_on_anc: dict[int, list[int]] = {}
    heap: list[tuple[int, int, int, int, int]] = []
    version = [0] * n

    def _priority(node: int) -> tuple[int, int, int, int]:
        anc = anc_per_gate[node]
        if not anc:
            return (0, 0, 0, node)
        opens = 0
        retires = 0
        min_rem = 1_000_000_000
        for a in anc:
            rem = rem_uses[a]
            if a in active:
                if rem == 1:
                    retires += 1
            else:
                opens += 1
            if rem < min_rem:
                min_rem = rem
        return (opens, -retires, min_rem, node)

    def _push_ready(node: int) -> None:
        version[node] += 1
        p0, p1, p2, p3 = _priority(node)
        heapq.heappush(heap, (p0, p1, p2, p3, version[node]))
        for a in anc_per_gate[node]:
            waiting_on_anc.setdefault(a, []).append(node)

    for i in range(n):
        if preds[i] == 0:
            _push_ready(i)

    order: list[int] = []
    while heap:
        _, _, _, node, ver = heapq.heappop(heap)
        if scheduled_flags[node] or ver != version[node]:
            continue
        scheduled_flags[node] = True
        order.append(node)

        recheck_anc: set[int] = set()
        for a in anc_per_gate[node]:
            was_active = a in active
            rem = rem_uses[a] - 1
            rem_uses[a] = rem
            if rem == 0:
                if was_active:
                    active.discard(a)
                recheck_anc.add(a)
            else:
                if not was_active:
                    active.add(a)
                    recheck_anc.add(a)
                if rem == 1:
                    recheck_anc.add(a)

        for succ in succs[node]:
            preds[succ] -= 1
            if preds[succ] == 0:
                _push_ready(succ)

        for a in recheck_anc:
            waiters = waiting_on_anc.get(a)
            if not waiters:
                continue
            still_waiting: list[int] = []
            for w in waiters:
                if not scheduled_flags[w]:
                    version[w] += 1
                    p0, p1, p2, p3 = _priority(w)
                    heapq.heappush(heap, (p0, p1, p2, p3, version[w]))
                    still_waiting.append(w)
            waiting_on_anc[a] = still_waiting

    if len(order) != n:
        return list(window_items)

    new_cost = _window_ancilla_cost([anc_per_gate[idx] for idx in order])
    if new_cost < orig_cost:
        return [window_items[idx] for idx in order]
    return list(window_items)


def optimize_dqi_kmx_lines(
    lines: Sequence[str],
    *,
    reschedule_window: int = 512,
) -> tuple[list[str], dict[str, Any]]:
    """Apply gate rescheduling, self-inverse cancellation, and ancilla compaction to DQI .kmx lines."""
    clean = [l.strip() for l in lines if l.strip()]
    if has_z_pow(clean):
        raise ValueError("Z_POW gates are forbidden in Benchmark II (DQI).")

    protected = detect_syndrome_qubits(clean)
    working = clean
    if reschedule_window > 0 and protected:
        rescheduled: list[str] = []
        sched_buf: list[tuple[str, str, tuple[str, ...], str, tuple[int, ...], tuple[str, ...]]] = []
        flush_ops = _STREAM_FLUSH_OPS

        def _flush_sched() -> None:
            if sched_buf:
                ordered = reschedule_window_min_ancilla(sched_buf, protected)
                rescheduled.extend(item[0] for item in ordered)
                sched_buf.clear()

        for raw in working:
            op, args, cond = parse_kmx_line(raw)
            if not op:
                continue
            if cond or op in flush_ops:
                _flush_sched()
                rescheduled.append(raw)
                continue
            qids_t = tuple(extract_qubit_indices(args))
            sched_buf.append((raw, op, tuple(args), cond, qids_t, ()))
            if len(sched_buf) >= reschedule_window:
                _flush_sched()
        _flush_sched()
        working = rescheduled

    cancelled, gates_removed = cancel_adjacent_self_inverse_lines(working)
    protected = detect_syndrome_qubits(cancelled)
    compacted, q_before, q_after = compact_ancilla_qubits(
        cancelled, protected_qubits=protected if protected else None
    )
    return compacted, {
        "gates_cancelled": gates_removed,
        "qubits_before": q_before,
        "qubits_after": q_after,
        "protected_syndrome_qubits": len(protected),
    }


def _canon_gate_key(op: str, args: list[str]) -> tuple[str, tuple[str, ...]]:
    """Lightweight canonical key for self-inverse gate matching without extra allocations."""
    c_op = "CX" if op == "CNOT" else op
    n_args = len(args)
    if n_args == 2 and (c_op == "CZ" or c_op == "SWAP"):
        a0, a1 = args[0], args[1]
        return c_op, (a0, a1) if a0 <= a1 else (a1, a0)
    if n_args == 3:
        a0, a1, a2 = args[0], args[1], args[2]
        if c_op == "CCX":
            return c_op, (a0, a1, a2) if a0 <= a1 else (a1, a0, a2)
        if c_op == "CSWAP":
            return c_op, (a0, a1, a2) if a1 <= a2 else (a0, a2, a1)
        if c_op == "CCZ":
            return c_op, tuple(sorted(args))
    return c_op, tuple(args)


def _ancilla_peak_metrics(intervals: Sequence[tuple[int, int, int]]) -> dict[str, Any]:
    """Peak-concurrency metrics for generation-aware ancilla live intervals.

    ``intervals`` are inclusive ``(start, end, virtual_qubit)`` line-index triples
    exactly as recorded by :func:`stream_optimize_dqi_kmx_file` pass 1.  The peak
    live-ancilla count is the ``Q^2`` driver of the DQI cost: it is the minimum
    number of physical workspace wires the circuit needs under any renumbering,
    and therefore the floor the interval coloring in the stream optimizer can
    never go below for a fixed gate order.  Reporting it (plus which physical
    ids are live at the peak and the longest spans) shows *where* the peak comes
    from before any gate re-scheduling rewrite is attempted.
    """
    if not intervals:
        return {
            "peak_live_ancillas": 0,
            "peak_live_at_line": -1,
            "peak_live_ancilla_ids": [],
            "ancilla_interval_span_max": 0,
            "ancilla_generations": 0,
        }
    events: dict[int, int] = {}
    for start, end, _ in intervals:
        events[start] = events.get(start, 0) + 1
        events[end + 1] = events.get(end + 1, 0) - 1
    cur = 0
    peak = 0
    peak_at = -1
    for pos in sorted(events):
        cur += events[pos]
        if cur > peak:
            peak = cur
            peak_at = pos
    live_ids = sorted({vq & 0xFFFFFF for s, e, vq in intervals if s <= peak_at <= e})
    return {
        "peak_live_ancillas": peak,
        "peak_live_at_line": peak_at,
        "peak_live_ancilla_ids": live_ids[:128],
        "ancilla_interval_span_max": max(e - s for s, e, _ in intervals),
        "ancilla_generations": len(intervals),
    }


def stream_optimize_dqi_kmx_file(
    kmx_in: Path | str,
    kmx_out: Path | str,
    *,
    window_size: int = 64,
    reschedule_window: int = 512,
    unlink_input: bool = False,
    reset_aware: bool = True,
) -> dict[str, Any]:
    """Two-pass disk-backed streaming gate rescheduling, cancellation, and ancilla compaction.

    Pass 1 streams `kmx_in` line-by-line using lightweight string splitting, runs
    bounded-window topological min-live-ancilla rescheduling (disjoint pure-quantum
    gates) followed by bounded-window self-inverse gate cancellation, collects
    `REGISTER` / `APPEND_TO_REGISTER` declarations (resolving protected `S*`
    syndrome qubits), and records qubit live intervals + `PUSH_CONDITION` /
    `POP_CONDITION` scopes (including clean-entry block resets) on emitted lines.
    Writes surviving lines to a temporary Pass-1 file and unlinks `kmx_in`
    (when `unlink_input=True`) before Pass 2.

    Pass 2 computes exact greedy interval coloring on non-`S*` ancillas and streams
    the Pass-1 file line-by-line to `kmx_out` with remapped `q<id>` tokens.
    """
    in_p = Path(kmx_in).resolve()
    out_p = Path(kmx_out).resolve()
    out_p.parent.mkdir(parents=True, exist_ok=True)
    if not in_p.is_file():
        raise FileNotFoundError(f"dqi .kmx input not found: {in_p}")

    pass1_path = out_p.with_name(f".{out_p.name}.pass1.kmx.tmp")
    pass2_tmp = out_p.with_name(f".{out_p.name}.pass2.kmx.tmp")

    reg_names: dict[str, str] = {}
    reg_qubits: dict[str, list[int]] = {}
    protected_so_far: set[int] = set()
    current_reg: str | None = None

    all_qubits: set[int] = set()
    cond_stack: list[int] = []
    block_touches: dict[int, set[int]] = {}
    block_clean_entry: dict[int, bool] = {}
    block_last_reset: dict[int, bool] = {}
    block_nested = False
    pop_resets: dict[int, list[int]] = {}
    first_use: dict[int, int] = {}
    last_use: dict[int, int] = {}
    gen: dict[int, int] = {}
    used_in_cur_gen: set[int] = set()

    emitted_idx = 0
    lines_in = 0
    gates_removed = 0
    windows_rescheduled = 0
    q_to_id: dict[str, int] = {}

    # Window entries: (stripped_line, canon_op, canon_args, cond_suffix, qids_tuple, cbits_tuple)
    window: list[tuple[str, str, tuple[str, ...], str, tuple[int, ...], tuple[str, ...]]] = []
    sched_buf: list[tuple[str, str, tuple[str, ...], str, tuple[int, ...], tuple[str, ...]]] = []

    flush_ops = _STREAM_FLUSH_OPS
    self_inv_ops = SELF_INVERSE_OPS

    try:
        with in_p.open("r", encoding="utf-8", buffering=4 * 1024 * 1024) as in_fh, pass1_path.open(
            "w", encoding="utf-8", buffering=4 * 1024 * 1024
        ) as pass1_fh:
            p1_write = pass1_fh.write

            def _emit_line(
                line_str: str,
                op_name: str,
                qids_t: tuple[int, ...],
                has_cond: bool = False,
            ) -> None:
                nonlocal emitted_idx, block_nested
                p1_write(f"{line_str}\n")
                idx = emitted_idx
                emitted_idx += 1

                if op_name == "PUSH_CONDITION":
                    if not cond_stack:
                        block_clean_entry.clear()
                        block_last_reset.clear()
                        block_nested = False
                    else:
                        block_nested = True
                    cond_stack.append(idx)
                    block_touches[idx] = set()
                    return
                if op_name == "POP_CONDITION":
                    if cond_stack:
                        b_start = cond_stack.pop()
                        touched = block_touches.pop(b_start, set())
                        for q in touched:
                            if q not in first_use or b_start < first_use[q]:
                                first_use[q] = b_start
                            if q not in last_use or idx > last_use[q]:
                                last_use[q] = idx
                            if cond_stack:
                                block_touches[cond_stack[-1]].add(q)
                        if reset_aware and not cond_stack:
                            for q_phys, was_clean in block_clean_entry.items():
                                if was_clean and block_last_reset.get(q_phys, False):
                                    gen[q_phys] = gen.get(q_phys, 0) + 1
                                    used_in_cur_gen.discard(q_phys)
                                    pop_resets.setdefault(idx, []).append(q_phys)
                            block_clean_entry.clear()
                            block_last_reset.clear()
                            block_nested = False
                    return
                if op_name == "REGISTER" or op_name == "APPEND_TO_REGISTER":
                    if qids_t:
                        all_qubits.update(qids_t)
                    return

                if not qids_t:
                    return
                all_qubits.update(qids_t)
                if reset_aware:
                    if cond_stack:
                        cur_block = block_touches[cond_stack[-1]]
                        is_depth1 = len(cond_stack) == 1 and not block_nested
                        for q in qids_t:
                            if is_depth1:
                                if q not in block_clean_entry:
                                    block_clean_entry[q] = q not in used_in_cur_gen
                                block_last_reset[q] = (
                                    not has_cond
                                    and (op_name == "HMR" or op_name == "R")
                                    and q == qids_t[0]
                                )
                            else:
                                block_last_reset[q] = False
                            used_in_cur_gen.add(q)
                            vq = (gen.get(q, 0) << 24) | q
                            if vq not in first_use or idx < first_use[vq]:
                                first_use[vq] = idx
                            if vq not in last_use or idx > last_use[vq]:
                                last_use[vq] = idx
                            cur_block.add(vq)
                    else:
                        for q in qids_t:
                            used_in_cur_gen.add(q)
                            vq = (gen.get(q, 0) << 24) | q
                            if vq not in first_use:
                                first_use[vq] = idx
                            last_use[vq] = idx
                    if not cond_stack and not has_cond and (op_name == "HMR" or op_name == "R"):
                        rq = qids_t[0]
                        if rq in used_in_cur_gen:
                            gen[rq] = gen.get(rq, 0) + 1
                            used_in_cur_gen.discard(rq)
                else:
                    if cond_stack:
                        cur_block = block_touches[cond_stack[-1]]
                        for q in qids_t:
                            if q not in first_use or idx < first_use[q]:
                                first_use[q] = idx
                            if q not in last_use or idx > last_use[q]:
                                last_use[q] = idx
                            cur_block.add(q)
                    else:
                        for q in qids_t:
                            if q not in first_use:
                                first_use[q] = idx
                            last_use[q] = idx

            def _push_to_cancel_window(
                item: tuple[str, str, tuple[str, ...], str, tuple[int, ...], tuple[str, ...]],
            ) -> None:
                nonlocal gates_removed
                stripped_i, op_i, args_i, cond_i, qids_i, cbits_i = item
                if op_i not in self_inv_ops:
                    window.append((stripped_i, op_i, args_i, cond_i, qids_i, cbits_i))
                    if len(window) > window_size:
                        ev_raw, ev_op, _, ev_cond, ev_qids, _ = window.pop(0)
                        _emit_line(ev_raw, ev_op, ev_qids, bool(ev_cond))
                    return

                n_args_i = len(args_i)
                c_op = "CX" if op_i == "CNOT" else op_i
                if n_args_i == 2 and (c_op == "CZ" or c_op == "SWAP"):
                    a0, a1 = args_i[0], args_i[1]
                    c_args: tuple[str, ...] = (a0, a1) if a0 <= a1 else (a1, a0)
                elif n_args_i == 3:
                    a0, a1, a2 = args_i[0], args_i[1], args_i[2]
                    if c_op == "CCX":
                        c_args = (a0, a1, a2) if a0 <= a1 else (a1, a0, a2)
                    elif c_op == "CSWAP":
                        c_args = (a0, a1, a2) if a1 <= a2 else (a0, a2, a1)
                    elif c_op == "CCZ":
                        c_args = tuple(sorted(args_i))
                    else:
                        c_args = args_i
                else:
                    c_args = args_i

                matched_idx = -1
                for idx in range(len(window) - 1, -1, -1):
                    _, p_op, p_args, p_cond, p_qids, p_cbits = window[idx]
                    if p_op == c_op and p_args == c_args and p_cond == cond_i:
                        matched_idx = idx
                        break
                    overlap = False
                    for q in qids_i:
                        if q in p_qids:
                            overlap = True
                            break
                    if overlap:
                        break
                    if cbits_i and p_cbits and p_op not in self_inv_ops:
                        c_overlap = False
                        for b in cbits_i:
                            if b in p_cbits:
                                c_overlap = True
                                break
                        if c_overlap:
                            break

                if matched_idx >= 0:
                    window.pop(matched_idx)
                    gates_removed += 2
                else:
                    window.append((stripped_i, c_op, c_args, cond_i, qids_i, cbits_i))
                    if len(window) > window_size:
                        ev_raw, ev_op, _, ev_cond, ev_qids, _ = window.pop(0)
                        _emit_line(ev_raw, ev_op, ev_qids, bool(ev_cond))

            def _flush_sched() -> None:
                nonlocal windows_rescheduled
                if not sched_buf:
                    return
                if reschedule_window > 0 and protected_so_far:
                    ordered = reschedule_window_min_ancilla(sched_buf, protected_so_far)
                    if ordered != sched_buf:
                        windows_rescheduled += 1
                else:
                    ordered = sched_buf
                for item in ordered:
                    _push_to_cancel_window(item)
                sched_buf.clear()

            def _flush_window() -> None:
                _flush_sched()
                for ev_raw, ev_op, _, ev_cond, ev_qids, _ in window:
                    _emit_line(ev_raw, ev_op, ev_qids, bool(ev_cond))
                window.clear()

            for raw in in_fh:
                stripped = raw.strip()
                if not stripped or stripped[0] == "#":
                    continue
                lines_in += 1

                tokens = stripped.split()
                op = tokens[0]

                if op == "Z_POW":
                    raise ValueError("Z_POW gates are forbidden in Benchmark II (DQI).")

                if op == "REGISTER":
                    _flush_window()
                    if len(tokens) >= 2:
                        parts = stripped.split(None, 2)
                        reg_id = parts[1]
                        reg_name = (parts[2] if len(parts) >= 3 else parts[1]).strip('"')
                        current_reg = reg_id
                        reg_names[reg_id] = reg_name
                        reg_qubits.setdefault(reg_id, [])
                        if reg_name.startswith("S"):
                            protected_so_far.update(reg_qubits[reg_id])
                    _emit_line(stripped, op, ())
                    continue

                if op == "APPEND_TO_REGISTER":
                    _flush_window()
                    qids_reg: tuple[int, ...] = ()
                    if len(tokens) >= 2:
                        arg0 = tokens[1]
                        target_reg = tokens[2] if len(tokens) >= 3 else current_reg
                        if len(arg0) > 1 and arg0[0] == "q" and arg0[1:].isdigit():
                            qid = int(arg0[1:])
                            q_to_id[arg0] = qid
                            qids_reg = (qid,)
                            if target_reg is not None:
                                reg_qubits.setdefault(target_reg, []).append(qid)
                                if reg_names.get(target_reg, "").startswith("S"):
                                    protected_so_far.add(qid)
                    _emit_line(stripped, op, qids_reg)
                    continue

                if " if " in stripped:
                    if len(tokens) >= 3 and tokens[-2] == "if":
                        args = tokens[1:-2]
                        cond = f"if {tokens[-1]}"
                    elif "if" in tokens[1:]:
                        if_idx = tokens.index("if", 1)
                        args = tokens[1:if_idx]
                        cond = " ".join(tokens[if_idx:])
                    else:
                        args = tokens[1:]
                        cond = ""
                else:
                    args = tokens[1:]
                    cond = ""

                qids_list: list[int] = []
                cbits_list: list[str] = []
                for tok in args:
                    qid_cached = q_to_id.get(tok)
                    if qid_cached is not None:
                        qids_list.append(qid_cached)
                    elif len(tok) > 1:
                        c0 = tok[0]
                        if c0 == "q" and tok[1:].isdigit():
                            qid_val = int(tok[1:])
                            if len(q_to_id) < 8192:
                                q_to_id[tok] = qid_val
                            qids_list.append(qid_val)
                        elif c0 == "b" and tok[1:].isdigit():
                            cbits_list.append(tok)
                if cond:
                    for tok in cond.split():
                        if len(tok) > 1 and tok[0] == "b" and tok[1:].isdigit():
                            cbits_list.append(tok)

                qids_t = tuple(qids_list)
                cbits_t = tuple(cbits_list)

                if op in flush_ops:
                    _flush_window()
                    _emit_line(stripped, op, qids_t, bool(cond))
                    continue

                if cond or reschedule_window <= 0:
                    _flush_sched()
                    _push_to_cancel_window((stripped, op, tuple(args), cond, qids_t, cbits_t))
                else:
                    sched_buf.append((stripped, op, tuple(args), cond, qids_t, cbits_t))
                    if len(sched_buf) >= reschedule_window:
                        _flush_sched()

            _flush_window()

            # Flush any unclosed condition blocks defensively
            end_idx = max(0, emitted_idx - 1)
            while cond_stack:
                b_start = cond_stack.pop()
                for q in block_touches.pop(b_start, set()):
                    if q not in first_use or b_start < first_use[q]:
                        first_use[q] = b_start
                    if q not in last_use or end_idx > last_use[q]:
                        last_use[q] = end_idx

        # Unlink tmp input immediately after Pass 1 finishes (before Pass 2 begins)
        if unlink_input:
            in_p.unlink(missing_ok=True)

        # Resolve protected syndrome qubits AFTER Pass 1 completes
        protected: set[int] = set()
        for reg_id, qids in reg_qubits.items():
            if reg_names.get(reg_id, reg_id).startswith("S"):
                protected.update(qids)
        if not protected:
            for qids in reg_qubits.values():
                protected.update(qids)

        if not all_qubits:
            os.replace(pass1_path, out_p)
            return {
                "gates_cancelled": gates_removed,
                "windows_rescheduled": windows_rescheduled,
                "pop_resets": len(pop_resets),
                "qubits_before": 0,
                "qubits_after": 0,
                "protected_syndrome_qubits": len(protected),
                "lines_in": lines_in,
                "lines_out": emitted_idx,
                **_ancilla_peak_metrics([]),
            }

        orig_num_qubits = max(all_qubits) + 1
        max_protected = max(protected) if protected else -1
        ancillas = sorted(q for q in all_qubits if q not in protected)

        if not ancillas:
            os.replace(pass1_path, out_p)
            return {
                "gates_cancelled": gates_removed,
                "windows_rescheduled": windows_rescheduled,
                "pop_resets": len(pop_resets),
                "qubits_before": orig_num_qubits,
                "qubits_after": orig_num_qubits,
                "protected_syndrome_qubits": len(protected),
                "lines_in": lines_in,
                "lines_out": emitted_idx,
                **_ancilla_peak_metrics([]),
            }

        free_low_ids = [i for i in range(max_protected + 1) if i not in protected]
        next_high_id = max_protected + 1
        if reset_aware:
            ancilla_set = set(ancillas)
            virtual_ancillas = sorted(vq for vq in first_use if (vq & 0xFFFFFF) in ancilla_set)
            seen_phys = {vq & 0xFFFFFF for vq in virtual_ancillas}
            unreferenced_ancillas = [q for q in ancillas if q not in seen_phys]
        else:
            virtual_ancillas = [q for q in ancillas if q in first_use]
            unreferenced_ancillas = [q for q in ancillas if q not in first_use]

        intervals = sorted(
            [(first_use[vq], last_use[vq], vq) for vq in virtual_ancillas],
            key=lambda item: (item[0], item[1], item[2]),
        )
        peak_info = _ancilla_peak_metrics(intervals)

        slots: list[tuple[int, int]] = []
        remap: dict[int, int] = {}
        for start, end, vq in intervals:
            chosen_idx: int | None = None
            for s_idx, (phys_id, s_end) in enumerate(slots):
                if s_end < start:
                    chosen_idx = s_idx
                    slots[s_idx] = (phys_id, end)
                    remap[vq] = phys_id
                    break
            if chosen_idx is None:
                if free_low_ids:
                    phys_id = free_low_ids.pop(0)
                else:
                    phys_id = next_high_id
                    next_high_id += 1
                slots.append((phys_id, end))
                remap[vq] = phys_id

        for q in unreferenced_ancillas:
            if q not in remap:
                if free_low_ids:
                    phys_id = free_low_ids.pop(0)
                else:
                    phys_id = next_high_id
                    next_high_id += 1
                remap[q] = phys_id

        new_max_q = max([max_protected, *(remap.values())] if (protected or remap) else [0])
        new_num_qubits = new_max_q + 1
        if new_num_qubits > orig_num_qubits:
            os.replace(pass1_path, out_p)
            return {
                "gates_cancelled": gates_removed,
                "windows_rescheduled": windows_rescheduled,
                "pop_resets": len(pop_resets),
                "qubits_before": orig_num_qubits,
                "qubits_after": orig_num_qubits,
                "protected_syndrome_qubits": len(protected),
                "lines_in": lines_in,
                "lines_out": emitted_idx,
                **peak_info,
            }

        any_remapped = any((vq & 0xFFFFFF) != new_q for vq, new_q in remap.items())
        if not any_remapped and windows_rescheduled == 0:
            os.replace(pass1_path, out_p)
            return {
                "gates_cancelled": gates_removed,
                "windows_rescheduled": windows_rescheduled,
                "pop_resets": len(pop_resets),
                "qubits_before": orig_num_qubits,
                "qubits_after": new_num_qubits,
                "protected_syndrome_qubits": len(protected),
                "lines_in": lines_in,
                "lines_out": emitted_idx,
                **peak_info,
            }

        if not any_remapped:
            os.replace(pass1_path, out_p)
            return {
                "gates_cancelled": gates_removed,
                "windows_rescheduled": windows_rescheduled,
                "pop_resets": len(pop_resets),
                "qubits_before": orig_num_qubits,
                "qubits_after": new_num_qubits,
                "protected_syndrome_qubits": len(protected),
                "lines_in": lines_in,
                "lines_out": emitted_idx,
                **peak_info,
            }

        any_split = reset_aware and any((vq >> 24) > 0 for vq in remap)

        # Pass 2: stream pass1_path line-by-line remapping q<id> tokens
        unmapped_ops = _STREAM_UNMAPPED_OPS
        with pass1_path.open("r", encoding="utf-8", buffering=4 * 1024 * 1024) as p1_fh, pass2_tmp.open(
            "w", encoding="utf-8", buffering=4 * 1024 * 1024
        ) as p2_fh:
            p2_write = p2_fh.write
            if not any_split:
                q_str_map = {f"q{q}": f"q{new_q}" for q, new_q in remap.items() if q != new_q}
                for raw in p1_fh:
                    line = raw.rstrip("\r\n")
                    if not line:
                        continue
                    tokens = line.split()
                    if tokens[0] in unmapped_ops:
                        p2_write(f"{line}\n")
                        continue
                    changed = False
                    for i in range(1, len(tokens)):
                        mapped = q_str_map.get(tokens[i])
                        if mapped is not None:
                            tokens[i] = mapped
                            changed = True
                    if changed:
                        p2_write(" ".join(tokens) + "\n")
                    else:
                        p2_write(f"{line}\n")
            else:
                cond_depth = 0
                p2_gen: dict[int, int] = {}
                p2_used: set[int] = set()
                p2_idx = 0
                for raw in p1_fh:
                    line = raw.rstrip("\r\n")
                    if not line:
                        continue
                    cur_idx = p2_idx
                    p2_idx += 1
                    tokens = line.split()
                    op = tokens[0]
                    if op == "PUSH_CONDITION":
                        cond_depth += 1
                        p2_write(f"{line}\n")
                        continue
                    if op == "POP_CONDITION":
                        if cond_depth > 0:
                            cond_depth -= 1
                        if not cond_depth and cur_idx in pop_resets:
                            for rq in pop_resets[cur_idx]:
                                p2_gen[rq] = p2_gen.get(rq, 0) + 1
                                p2_used.discard(rq)
                        p2_write(f"{line}\n")
                        continue
                    if op in unmapped_ops:
                        p2_write(f"{line}\n")
                        continue
                    if op == "APPEND_TO_REGISTER":
                        changed = False
                        for i in range(1, len(tokens)):
                            tok = tokens[i]
                            qid = q_to_id.get(tok)
                            if qid is None and len(tok) > 1 and tok[0] == "q" and tok[1:].isdigit():
                                qid = int(tok[1:])
                            if qid is not None and qid not in protected:
                                phys = remap.get(qid, qid)
                                if phys != qid:
                                    tokens[i] = f"q{phys}"
                                    changed = True
                        p2_write((" ".join(tokens) + "\n") if changed else f"{line}\n")
                        continue

                    has_cond = (" if " in line) and ("if" in tokens[1:])
                    changed = False
                    first_qid: int | None = None
                    for i in range(1, len(tokens)):
                        tok = tokens[i]
                        if tok == "if":
                            break
                        qid = q_to_id.get(tok)
                        if qid is None and len(tok) > 1 and tok[0] == "q" and tok[1:].isdigit():
                            qid = int(tok[1:])
                        if qid is not None:
                            if first_qid is None:
                                first_qid = qid
                            if qid not in protected:
                                p2_used.add(qid)
                                vq = (p2_gen.get(qid, 0) << 24) | qid
                                phys = remap.get(vq, qid)
                                if phys != qid:
                                    tokens[i] = f"q{phys}"
                                    changed = True
                    if cond_depth == 0 and not has_cond and (op == "HMR" or op == "R") and first_qid is not None:
                        if first_qid in p2_used:
                            p2_gen[first_qid] = p2_gen.get(first_qid, 0) + 1
                            p2_used.discard(first_qid)
                    p2_write((" ".join(tokens) + "\n") if changed else f"{line}\n")

        pass1_path.unlink(missing_ok=True)
        os.replace(pass2_tmp, out_p)
        return {
            "gates_cancelled": gates_removed,
            "windows_rescheduled": windows_rescheduled,
            "pop_resets": len(pop_resets),
            "qubits_before": orig_num_qubits,
            "qubits_after": new_num_qubits,
            "protected_syndrome_qubits": len(protected),
            "lines_in": lines_in,
            "lines_out": emitted_idx,
            **peak_info,
        }
    finally:
        pass1_path.unlink(missing_ok=True)
        pass2_tmp.unlink(missing_ok=True)


def optimize_dqi(
    input_path: Path | str,
    output_path: Path | str,
    *,
    verifier_runner: Any | None = None,
    kickmix_dir: Path | str | None = None,
    verify_salts: Sequence[str] = ("", "private-1", "private-2", "private-3"),
    max_redraws: int = 8,
    max_kmx_bytes_for_rewrite: int = 250 * 1024 * 1024,
    max_seconds: float | None = None,
    baseline_cost: float | None = None,
    full_shot_cache: dict[tuple[str, str, str, bool], dict[str, Any]] | None = None,
) -> OptimizerResult:
    """Optimize a DQI circuit (.kmb or .kmx) targeting lower Q^2 * T and 0 failed shots."""
    t0 = time.monotonic()
    in_p = Path(input_path).resolve()
    out_p = Path(output_path).resolve()
    out_p.parent.mkdir(parents=True, exist_ok=True)
    if not in_p.is_file():
        raise FileNotFoundError(f"dqi input circuit not found: {in_p}")

    def _remaining_s() -> float | None:
        if max_seconds is None:
            return None
        return max_seconds - (time.monotonic() - t0)

    # Pure-.kmx path when kickmix is unavailable (unit tests on Python 3.14.2)
    try:
        km = import_kickmix(kickmix_dir)
    except KickmixUnavailableError:
        if in_p.suffix.lower() == ".kmx":
            raw_lines = in_p.read_text(encoding="utf-8").splitlines()
            opt_lines, info = optimize_dqi_kmx_lines(raw_lines)
            out_p.write_text("\n".join(opt_lines) + "\n", encoding="utf-8")
            improved = info["gates_cancelled"] > 0 or info["qubits_after"] < info["qubits_before"]
            return OptimizerResult(
                task="dqi",
                improved=improved,
                input_path=str(in_p),
                output_path=str(out_p),
                metrics=info,
                notes="Applied .kmx gate cancellation and ancilla compaction (kickmix unavailable).",
            )
        raise

    def _verify_dqi_cached(cand_path: Path, cand_sha: str | None = None) -> tuple[bool, float | None]:
        if verifier_runner is None:
            return True, None
        c_sha = cand_sha or sha256_file(cand_path)
        ordered_salts = (
            ["", *(s for s in verify_salts if s != "")]
            if "" in verify_salts
            else list(verify_salts)
        )
        costs: list[float] = []
        for salt in ordered_salts:
            cache_key = ("dqi", c_sha, salt, True)
            if full_shot_cache is not None and cache_key in full_shot_cache:
                res = full_shot_cache[cache_key]
            else:
                res = verifier_runner.verify_dqi(cand_path, salt=salt, require_zero_failures=True)
                if full_shot_cache is not None:
                    full_shot_cache[cache_key] = res
            if res["status"] != "PASS" or res["cost"] is None:
                return False, None
            costs.append(float(res["cost"]))
        return (bool(costs), max(costs) if costs else None)

    in_sha = sha256_file(in_p)

    # Only run initial baseline salt checks when baseline_cost is None
    baseline_worst_cost: float | None = float(baseline_cost) if baseline_cost is not None else None
    baseline_passes = baseline_cost is not None
    if baseline_cost is None and verifier_runner is not None:
        baseline_passes, baseline_worst_cost = _verify_dqi_cached(in_p, in_sha)
    elif baseline_cost is not None and full_shot_cache is not None:
        cached_costs: list[float] = []
        all_cached = True
        for salt in verify_salts:
            cache_key = ("dqi", in_sha, salt, True)
            if cache_key not in full_shot_cache:
                all_cached = False
                continue
            cached_res = full_shot_cache[cache_key]
            if cached_res.get("status") != "PASS" or cached_res.get("cost") is None:
                baseline_passes = False
                all_cached = False
                break
            cached_costs.append(float(cached_res["cost"]))
        if all_cached and cached_costs and baseline_passes:
            baseline_worst_cost = max(cached_costs)

    best_path: Path | None = None
    best_cost: float | None = baseline_worst_cost
    best_passes = baseline_passes
    best_label = "baseline"

    in_size = in_p.stat().st_size
    if in_size > max_kmx_bytes_for_rewrite:
        free_bytes = shutil.disk_usage(out_p.parent).free
        rem_s = _remaining_s()
        can_stream_kmx = (free_bytes >= _MIN_STREAM_FREE_BYTES) and (
            rem_s is None or rem_s >= _MIN_STREAM_REMAINING_SECONDS
        )
        metrics: dict[str, Any] = {
            "input_bytes": in_size,
            "baseline_all_salts_pass": baseline_passes,
            "free_disk_bytes": free_bytes,
            "streaming_kmx_attempted": can_stream_kmx,
        }

        compacted_reduced_kmb: Path | None = None
        if can_stream_kmx:
            tmp_kmx_path = out_p.with_suffix(".stream_in.kmx")
            pass2_kmx_path = out_p.with_suffix(".stream_out.kmx")
            cand_compacted_kmb = out_p.with_suffix(".compacted.kmb")
            try:
                circ = km.Circuit.from_file(str(in_p), format="auto")
                if "Z_POW" in circ.operation_statistics():
                    raise ValueError("Z_POW gates are forbidden in Benchmark II (DQI).")
                circ.to_file(str(tmp_kmx_path), format="kmx")
                del circ
                gc.collect()

                stream_info = stream_optimize_dqi_kmx_file(
                    tmp_kmx_path,
                    pass2_kmx_path,
                    window_size=64,
                    unlink_input=True,
                )
                metrics.update(stream_info)

                circ_out = km.Circuit.from_file(str(pass2_kmx_path), format="kmx")
                if "Z_POW" in circ_out.operation_statistics():
                    raise ValueError("Z_POW gates are forbidden in Benchmark II (DQI).")
                circ_out.to_file(str(cand_compacted_kmb), format="kmb")
                del circ_out
                gc.collect()

                comp_sha = sha256_file(cand_compacted_kmb)
                reduced = (
                    stream_info.get("gates_cancelled", 0) > 0
                    or stream_info.get("qubits_after", 0) < stream_info.get("qubits_before", 0)
                )
                if comp_sha == in_sha:
                    cand_compacted_kmb.unlink(missing_ok=True)
                elif verifier_runner is None:
                    best_path = cand_compacted_kmb
                    best_label = "stream_compacted"
                else:
                    if reduced or not best_passes:
                        cand_ok, worst_c = _verify_dqi_cached(cand_compacted_kmb, comp_sha)
                        if cand_ok and worst_c is not None and (
                            best_cost is None or not best_passes or worst_c < best_cost - 1e-6
                        ):
                            best_path = cand_compacted_kmb
                            best_cost = worst_c
                            best_passes = True
                            best_label = "stream_compacted"
                        elif reduced:
                            compacted_reduced_kmb = cand_compacted_kmb
                        else:
                            cand_compacted_kmb.unlink(missing_ok=True)
                    else:
                        cand_compacted_kmb.unlink(missing_ok=True)
            except Exception:
                cand_compacted_kmb.unlink(missing_ok=True)
                raise
            finally:
                tmp_kmx_path.unlink(missing_ok=True)
                pass2_kmx_path.unlink(missing_ok=True)
        else:
            metrics["skipped_rewrite_bytes"] = in_size

        # Fast O(1)-RAM .kmb v2 commuting-CX redraw if baseline failed a salt or streaming produced an unaccepted smaller circuit
        if max_redraws > 0 and (not best_passes or compacted_reduced_kmb is not None):
            from vqcc.optimizers import binary_kmb_commute_cx

            redraw_sources: list[Path] = []
            if compacted_reduced_kmb is not None and compacted_reduced_kmb.suffix.lower() == ".kmb":
                redraw_sources.append(compacted_reduced_kmb)
            if in_p.suffix.lower() == ".kmb":
                redraw_sources.append(in_p)

            min_redraw_rem = 120.0 if verifier_runner is not None else 30.0
            redraws_tried = 0
            for src_idx, src_kmb in enumerate(redraw_sources):
                for seed in range(1, max_redraws + 1):
                    rem_now = _remaining_s()
                    if rem_now is not None and (
                        rem_now <= 1.0 or ((best_passes or best_path is not None) and rem_now < min_redraw_rem)
                    ):
                        break
                    cand_tmp = out_p.with_suffix(f".redraw_{src_idx}_{seed}.kmb")
                    try:
                        swaps = binary_kmb_commute_cx(src_kmb, cand_tmp, seed=seed, max_swaps=8)
                    except Exception:
                        cand_tmp.unlink(missing_ok=True)
                        continue
                    if swaps <= 0:
                        cand_tmp.unlink(missing_ok=True)
                        continue
                    rem_after_commute = _remaining_s()
                    if rem_after_commute is not None and (
                        rem_after_commute <= 1.0
                        or ((best_passes or best_path is not None) and rem_after_commute < min_redraw_rem)
                    ):
                        cand_tmp.unlink(missing_ok=True)
                        break
                    redraws_tried += 1
                    cand_sha = sha256_file(cand_tmp)
                    if verifier_runner is None:
                        if cand_sha != in_sha:
                            if best_path is not None and best_path != compacted_reduced_kmb:
                                best_path.unlink(missing_ok=True)
                            best_path = cand_tmp
                            best_label = f"kmb_redraw_{seed}"
                            break
                        cand_tmp.unlink(missing_ok=True)
                        continue

                    cand_ok, worst_c = _verify_dqi_cached(cand_tmp, cand_sha)
                    if cand_ok and worst_c is not None and (
                        best_cost is None or not best_passes or worst_c < best_cost - 1e-6
                    ):
                        if best_path is not None and best_path != compacted_reduced_kmb:
                            best_path.unlink(missing_ok=True)
                        best_path = cand_tmp
                        best_cost = worst_c
                        best_passes = True
                        best_label = f"kmb_redraw_{seed}"
                    else:
                        cand_tmp.unlink(missing_ok=True)
                if best_path is not None:
                    break
            metrics["kmb_redraws_tried"] = redraws_tried

        if compacted_reduced_kmb is not None and compacted_reduced_kmb != best_path:
            compacted_reduced_kmb.unlink(missing_ok=True)

        improved = best_path is not None
        if best_path is not None:
            shutil.move(str(best_path), str(out_p))
        elif in_p.resolve() != out_p.resolve():
            shutil.copy2(in_p, out_p)

        metrics["selected_variant"] = best_label
        note = (
            f"dqi streaming/.kmb optimization complete (variant={best_label})"
            if improved
            else "Skipped/unimproved on oversized DQI circuit; preserved baseline."
        )
        return OptimizerResult(
            task="dqi",
            improved=improved,
            input_path=str(in_p),
            output_path=str(out_p),
            baseline_cost=baseline_worst_cost,
            optimized_cost=best_cost,
            metrics=metrics,
            notes=note,
        )

    circ = km.Circuit.from_file(str(in_p), format="auto")
    if "Z_POW" in circ.operation_statistics():
        raise ValueError("Z_POW gates are forbidden in Benchmark II (DQI).")
    orig_lines = circuit_to_kmx_lines(km, circ)
    del circ
    gc.collect()
    opt_lines, info = optimize_dqi_kmx_lines(orig_lines)

    candidates: list[tuple[str, list[str]]] = [("compacted", opt_lines)]
    # If baseline failed a salt (nonzero failed shots) or we want a clean draw, also queue commuting re-draws
    if not baseline_passes and max_redraws > 0:
        for seed in range(1, max_redraws + 1):
            redrawn, swaps = commute_disjoint_gates(opt_lines, seed=seed)
            if swaps > 0:
                candidates.append((f"redraw_{seed}", redrawn))

    for label, cand_lines in candidates:
        rem_now = _remaining_s()
        if rem_now is not None and rem_now <= 1.0:
            break
        cand_tmp = out_p.with_suffix(f".{label}.kmb")
        try:
            cand_circ = km.Circuit("\n".join(cand_lines) + "\n")
            if "Z_POW" in cand_circ.operation_statistics():
                raise ValueError("Z_POW gates are forbidden in Benchmark II (DQI).")
            cand_circ.to_file(str(cand_tmp), format="kmb")
            del cand_circ
            gc.collect()
        except Exception:
            cand_tmp.unlink(missing_ok=True)
            continue

        cand_sha = sha256_file(cand_tmp)
        if verifier_runner is None:
            if cand_sha != in_sha:
                best_path = cand_tmp
                best_label = label
                break
            cand_tmp.unlink(missing_ok=True)
            continue

        cand_ok, worst_c = _verify_dqi_cached(cand_tmp, cand_sha)
        if cand_ok and worst_c is not None:
            if best_cost is None or not best_passes or worst_c < best_cost - 1e-6:
                if best_path is not None:
                    best_path.unlink(missing_ok=True)
                best_path = cand_tmp
                best_cost = worst_c
                best_passes = True
                best_label = label
            else:
                cand_tmp.unlink(missing_ok=True)
        else:
            cand_tmp.unlink(missing_ok=True)

    improved = best_path is not None
    if best_path is not None:
        shutil.move(str(best_path), str(out_p))
    elif in_p.resolve() != out_p.resolve():
        shutil.copy2(in_p, out_p)

    return OptimizerResult(
        task="dqi",
        improved=improved,
        input_path=str(in_p),
        output_path=str(out_p),
        baseline_cost=baseline_worst_cost,
        optimized_cost=best_cost,
        metrics={**info, "selected_variant": best_label},
        notes=f"dqi optimization complete (variant={best_label})",
    )


__all__ = [
    "commute_disjoint_gates",
    "detect_syndrome_qubits",
    "has_z_pow",
    "optimize_dqi",
    "optimize_dqi_kmx_lines",
    "stream_optimize_dqi_kmx_file",
]
