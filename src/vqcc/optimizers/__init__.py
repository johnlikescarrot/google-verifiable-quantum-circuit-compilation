"""Optimizer registry and shared circuit/math utilities for VQCC benchmarks."""

from __future__ import annotations

import hashlib
import io
import os
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable

# Strict private-salt acceptance margins (SPEC.md §2.4 & §5.2)
MARGIN_ERROR_1_MAX = 0.019995
MARGIN_ERROR_2_MAX = 0.019995
MARGIN_E_GAP_MIN = 3.914900
MARGIN_LAMBDA_MIN = 49.0001
DFTHCSOS_QUBIT_CAP = 128

_QUBIT_TOKEN_RE = re.compile(r"^q(\d+)$")
_BIT_TOKEN_RE = re.compile(r"^b(\d+)$")

# Single-instruction involutions: applying twice consecutively on identical operands & condition is identity.
SELF_INVERSE_OPS = frozenset({"X", "Y", "Z", "H", "CX", "CNOT", "CZ", "SWAP", "CCX", "CCZ", "CSWAP"})
SYMMETRIC_TWO_QUBIT_OPS = frozenset({"CZ", "SWAP"})
BARRIER_OPS = frozenset({"PUSH_CONDITION", "POP_CONDITION", "REGISTER", "APPEND_TO_REGISTER", "MARK"})
MEASUREMENT_OPS = frozenset({"HMR", "M", "R", "BIT_STORE", "BIT_STORE0", "BIT_STORE1"})


class KickmixUnavailableError(RuntimeError):
    """Raised when the competition `kickmix` binary module cannot be imported."""


@dataclass
class OptimizerResult:
    """Outcome of running a task-specific circuit/factorization optimizer."""

    task: str
    improved: bool
    input_path: str
    output_path: str
    baseline_cost: float | None = None
    optimized_cost: float | None = None
    metrics: dict[str, Any] = field(default_factory=dict)
    notes: str = ""


def sha256_file(path: Path | str) -> str:
    h = hashlib.sha256()
    with Path(path).open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def import_kickmix(kickmix_dir: Path | str | None = None) -> Any:
    """Import `kickmix` (x86-64 Python 3.13 extension) or raise KickmixUnavailableError."""
    if kickmix_dir is not None:
        kdir = str(Path(kickmix_dir).resolve())
        if kdir not in sys.path:
            sys.path.insert(0, kdir)
    else:
        for candidate in (
            Path("downloads/competition/kickmix"),
            Path("competition/kickmix"),
            Path("kickmix"),
        ):
            if candidate.is_dir():
                c_str = str(candidate.resolve())
                if c_str not in sys.path:
                    sys.path.insert(0, c_str)
                break
    try:
        import kickmix as km  # type: ignore
    except Exception as exc:
        raise KickmixUnavailableError(
            f"Cannot import kickmix on Python {sys.version_info.major}.{sys.version_info.minor}: {exc}"
        ) from exc
    return km


def circuit_to_kmx_lines(km: Any, circuit: Any) -> list[str]:
    """Serialize a kickmix.Circuit to stripped non-empty .kmx lines."""
    buf = io.BytesIO()
    circuit.to_file(buf, format="kmx")
    return [line for line in buf.getvalue().decode("utf-8").splitlines() if line.strip()]


def parse_kmx_line(line: str) -> tuple[str, list[str], str]:
    """Parse a .kmx instruction line into (opcode, positional_args, condition_suffix)."""
    stripped = line.strip()
    if not stripped or stripped.startswith("#"):
        return ("", [], "")
    tokens = stripped.split()
    op = tokens[0]
    if "if" in tokens[1:]:
        idx = tokens.index("if", 1)
        return op, tokens[1:idx], " ".join(tokens[idx:])
    return op, tokens[1:], ""


def extract_qubit_indices(tokens: list[str]) -> list[int]:
    """Return integer qubit IDs from tokens like ['q0', 'q12']."""
    ids: list[int] = []
    for tok in tokens:
        m = _QUBIT_TOKEN_RE.match(tok)
        if m:
            ids.append(int(m.group(1)))
    return ids


def _canonical_self_inverse_key(op: str, args: list[str], cond: str) -> tuple[str, tuple[str, ...], str]:
    """Canonicalize aliases (CX/CNOT) and symmetric operand orders (SWAP, CZ, CCZ)."""
    c_op = "CX" if op == "CNOT" else op
    c_args = tuple(args)
    if c_op in SYMMETRIC_TWO_QUBIT_OPS and len(args) == 2:
        c_args = tuple(sorted(args))
    elif c_op == "CCZ" and len(args) == 3:
        c_args = tuple(sorted(args))
    elif c_op in {"CCX", "CSWAP"} and len(args) == 3:
        # CCX controls (args[0], args[1]) commute; CSWAP targets (args[1], args[2]) commute
        if c_op == "CCX":
            c_args = (*sorted(args[:2]), args[2])
        else:
            c_args = (args[0], *sorted(args[1:]))
    return c_op, c_args, cond


def cancel_adjacent_self_inverse_lines(lines: list[str]) -> tuple[list[str], int]:
    """Cancel adjacent identical self-inverse gates in .kmx lines.

    Also commutes past disjoint instructions on completely disjoint qubit/bit sets
    within the same condition scope to expose adjacent cancellations, while never
    cancelling across classical-bit-mutating instructions (BIT_STORE0/1, M, HMR, R).
    """
    stack: list[tuple[str, str, tuple[str, ...], str, frozenset[int], frozenset[str]]] = []
    # Entry: (raw_line, canon_op, canon_args, cond_suffix, qubit_set, cond_bits)
    removed = 0

    for raw in lines:
        stripped = raw.strip()
        if not stripped or stripped.startswith("#"):
            continue
        op, args, cond = parse_kmx_line(stripped)
        qset = frozenset(extract_qubit_indices(args))
        cbits = frozenset(_BIT_TOKEN_RE.findall(" ".join(args)) + ([cond[3:].strip()] if cond.startswith("if ") else []))
        c_op, c_args, c_cond = _canonical_self_inverse_key(op, args, cond)

        if op in BARRIER_OPS or op in MEASUREMENT_OPS or op not in SELF_INVERSE_OPS:
            stack.append((stripped, c_op, c_args, c_cond, qset, cbits))
            continue

        # Look backwards past strictly disjoint gates (never crossing barriers/measurements/bit mutations)
        matched_idx: int | None = None
        for idx in range(len(stack) - 1, -1, -1):
            _, p_op, p_args, p_cond, p_qset, p_cbits = stack[idx]
            if p_op in BARRIER_OPS or p_op in MEASUREMENT_OPS:
                # If the gate is conditioned on a classical bit mutated by this measurement/store, stop.
                # Even conservatively, never commute across barriers/measurements.
                break
            if p_op == c_op and p_args == c_args and p_cond == c_cond:
                matched_idx = idx
                break
            if p_qset & qset:
                break
            if (p_cbits & cbits) and p_op not in SELF_INVERSE_OPS:
                break

        if matched_idx is not None:
            stack.pop(matched_idx)
            removed += 2
        else:
            stack.append((stripped, c_op, c_args, c_cond, qset, cbits))

    return [item[0] for item in stack], removed


def compact_ancilla_qubits(
    lines: list[str],
    *,
    protected_qubits: set[int] | None = None,
) -> tuple[list[str], int, int]:
    """Compact non-protected (ancilla) qubit IDs via exact live-interval coloring.

    If `protected_qubits` is None, automatically protects all qubits appearing in
    `APPEND_TO_REGISTER` declarations (which represent public I/O registers).

    Safety rule: An ancilla qubit's live interval runs from its first instruction use
    to its last instruction use across the flattened circuit (and is widened to the
    enclosing `PUSH_CONDITION` / `POP_CONDITION` scope if touched inside a conditional
    block, and never merged if touched by `REGISTER`/`APPEND_TO_REGISTER`).
    """
    protected: set[int] = set(protected_qubits or set())
    all_qubits: set[int] = set()
    parsed: list[tuple[str, str, list[str], str]] = []

    for raw in lines:
        stripped = raw.strip()
        if not stripped or stripped.startswith("#"):
            continue
        op, args, cond = parse_kmx_line(stripped)
        parsed.append((stripped, op, args, cond))
        qids = extract_qubit_indices(args)
        all_qubits.update(qids)
        if op == "APPEND_TO_REGISTER":
            protected.update(qids)

    if not all_qubits:
        return list(lines), 0, 0

    max_protected = max(protected) if protected else -1
    ancillas = sorted(q for q in all_qubits if q not in protected)
    if not ancillas:
        orig_q = max(all_qubits) + 1
        return list(lines), orig_q, orig_q

    # Track scope depth so intervals touched inside PUSH_CONDITION..POP_CONDITION
    # extend across the outer condition block for strict uncomputation safety.
    cond_stack: list[int] = []
    first_use: dict[int, int] = {}
    last_use: dict[int, int] = {}
    # Any qubit used inside a conditional block gets its interval stretched to at least [block_start, block_end].
    block_touches: dict[int, set[int]] = {}

    for idx, (_, op, args, _) in enumerate(parsed):
        if op == "PUSH_CONDITION":
            cond_stack.append(idx)
            block_touches[idx] = set()
            continue
        if op == "POP_CONDITION":
            if cond_stack:
                b_start = cond_stack.pop()
                touched = block_touches.pop(b_start, set())
                for q in touched:
                    first_use[q] = min(first_use.get(q, b_start), b_start)
                    last_use[q] = max(last_use.get(q, idx), idx)
                    if cond_stack:
                        block_touches[cond_stack[-1]].add(q)
            continue

        if op in {"REGISTER", "APPEND_TO_REGISTER"}:
            continue
        for q in extract_qubit_indices(args):
            if q in protected:
                continue
            first_use[q] = min(first_use.get(q, idx), idx)
            last_use[q] = max(last_use.get(q, idx), idx)
            if cond_stack:
                block_touches[cond_stack[-1]].add(q)

    # Flush unclosed condition blocks defensively
    while cond_stack:
        b_start = cond_stack.pop()
        for q in block_touches.pop(b_start, set()):
            first_use[q] = min(first_use.get(q, b_start), b_start)
            last_use[q] = max(last_use.get(q, len(parsed) - 1), len(parsed) - 1)

    # Greedy interval graph coloring reusing any unused IDs below max_protected first,
    # then allocating sequentially above max_protected; never increase num_qubits.
    orig_num_qubits = max(all_qubits) + 1
    free_low_ids = [i for i in range(max_protected + 1) if i not in protected]
    next_high_id = max_protected + 1

    intervals = sorted(
        [(first_use[q], last_use[q], q) for q in ancillas if q in first_use],
        key=lambda item: (item[0], item[1], item[2]),
    )
    # Active slots: list of (physical_qubit_id, end_index)
    slots: list[tuple[int, int]] = []
    remap: dict[int, int] = {}

    for start, end, q in intervals:
        chosen_idx: int | None = None
        for s_idx, (phys_id, s_end) in enumerate(slots):
            if s_end < start:
                chosen_idx = s_idx
                slots[s_idx] = (phys_id, end)
                remap[q] = phys_id
                break
        if chosen_idx is None:
            if free_low_ids:
                phys_id = free_low_ids.pop(0)
            else:
                phys_id = next_high_id
                next_high_id += 1
            slots.append((phys_id, end))
            remap[q] = phys_id

    # Map any unreferenced ancilla (unlikely) to free slots without increasing num_qubits
    for q in ancillas:
        if q not in remap:
            if free_low_ids:
                phys_id = free_low_ids.pop(0)
            else:
                phys_id = next_high_id
                next_high_id += 1
            remap[q] = phys_id

    new_max_q = max([max_protected, *(remap.values())] if (protected or remap) else [0])
    new_num_qubits = (new_max_q + 1) if all_qubits else 0
    if new_num_qubits > orig_num_qubits:
        return [s for s, _, _, _ in parsed], orig_num_qubits, orig_num_qubits

    def _replace_tok(tok: str) -> str:
        m = _QUBIT_TOKEN_RE.match(tok)
        if not m:
            return tok
        qid = int(m.group(1))
        return f"q{remap.get(qid, qid)}"

    new_lines: list[str] = []
    for stripped, op, args, cond in parsed:
        if op in {"REGISTER", "PUSH_CONDITION", "POP_CONDITION", "MARK"}:
            new_lines.append(stripped)
            continue
        mapped_args = [_replace_tok(t) for t in args]
        rebuilt = " ".join([op, *mapped_args])
        if cond:
            rebuilt = f"{rebuilt} {cond}"
        new_lines.append(rebuilt)

    return new_lines, orig_num_qubits, new_num_qubits


from vqcc.optimizers.dfthcsos_opt import optimize_dfthcsos  # noqa: E402
from vqcc.optimizers.dqi_opt import optimize_dqi  # noqa: E402
from vqcc.optimizers.invsqrt_opt import optimize_invsqrt  # noqa: E402

OPTIMIZERS: dict[str, Callable[..., OptimizerResult]] = {
    "invsqrt": optimize_invsqrt,
    "dqi": optimize_dqi,
    "dfthcsos": optimize_dfthcsos,
}

__all__ = [
    "DFTHCSOS_QUBIT_CAP",
    "KickmixUnavailableError",
    "MARGIN_ERROR_1_MAX",
    "MARGIN_ERROR_2_MAX",
    "MARGIN_E_GAP_MIN",
    "MARGIN_LAMBDA_MIN",
    "OPTIMIZERS",
    "OptimizerResult",
    "cancel_adjacent_self_inverse_lines",
    "circuit_to_kmx_lines",
    "compact_ancilla_qubits",
    "import_kickmix",
    "optimize_dfthcsos",
    "optimize_dqi",
    "optimize_invsqrt",
    "parse_kmx_line",
    "sha256_file",
]
