"""Optimizer registry and shared circuit/math utilities for VQCC benchmarks."""

from __future__ import annotations

import hashlib
import io
import os
import random
import re
import shutil
import struct
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable

import numpy as np

# Strict private-salt acceptance margins (SPEC.md §2.2 & §5.1)
MARGIN_ERROR_1_MAX = 0.0199999
MARGIN_ERROR_2_MAX = 0.0199999
MARGIN_E_GAP_MIN = 3.91489800001
MARGIN_LAMBDA_MIN = 49.00001
DFTHCSOS_QUBIT_CAP = 128

_KMB_V2_MAGIC = bytes.fromhex("d750c7d5c329d326e3cc9f6834f2b8bf")

_QUBIT_TOKEN_RE = re.compile(r"^q(\d+)$")
_BIT_TOKEN_RE = re.compile(r"^b(\d+)$")

# Single-instruction involutions: applying twice consecutively on identical operands & condition is identity.
SELF_INVERSE_OPS = frozenset({"X", "Y", "Z", "H", "CX", "CNOT", "CZ", "SWAP", "CCX", "CCZ", "CSWAP"})
SYMMETRIC_TWO_QUBIT_OPS = frozenset({"CZ", "SWAP"})
BARRIER_OPS = frozenset({"PUSH_CONDITION", "POP_CONDITION", "REGISTER", "APPEND_TO_REGISTER", "MARK"})
MEASUREMENT_OPS = frozenset({
    "HMR",
    "M",
    "R",
    "BIT_STORE",
    "BIT_STORE0",
    "BIT_STORE1",
    "BIT_INVERT",
    "BIT_AND",
    "BIT_OR",
    "BIT_XOR",
    "BIT_NOT",
})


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
    cancelling across classical-bit-mutating instructions (BIT_INVERT, BIT_STORE0/1,
    M, HMR, R, etc.).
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
        cbits = frozenset(
            [tok for tok in args if _BIT_TOKEN_RE.match(tok)]
            + (
                [cond[3:].strip(), *(tok for tok in cond[3:].split() if _BIT_TOKEN_RE.match(tok))]
                if cond.startswith("if ")
                else []
            )
        )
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


def binary_kmb_commute_cx(
    kmb_in: Path | str,
    kmb_out: Path | str,
    *,
    seed: int = 1,
    max_swaps: int = 8,
) -> int:
    """Swap up to `max_swaps` adjacent disjoint 0x21 (CX) ops in a .kmb v2 file.

    Parses the exact 104-byte .kmb v2 header (<4I + <9Q), register packets
    (packet_type=0, supporting num_registers == 0), ops packet (packet_type=1),
    and columnar sections (including section_id=5,6 uint32[counts[2]] and
    section_id=11 8 + 8*counts[7] + counts[8] bytes), swapping adjacent disjoint
    0x21 ops at push_depth == 0 in section_id=5 and section_id=6 while preserving
    all other bytes identically.
    """
    in_p = Path(kmb_in).resolve()
    out_p = Path(kmb_out).resolve()
    out_p.parent.mkdir(parents=True, exist_ok=True)

    with in_p.open("rb") as f:
        hdr = f.read(0x68)
        if len(hdr) != 0x68:
            raise ValueError(f"Invalid .kmb file (header too short: {len(hdr)} bytes): {in_p}")
        if hdr[:16] != _KMB_V2_MAGIC:
            raise ValueError(f"Invalid .kmb v2 magic header in {in_p}")
        version, _num_qubits, _num_bits, num_registers = struct.unpack_from("<4I", hdr, 0x10)
        if version != 2:
            raise ValueError(f"Unsupported .kmb version {version} in {in_p} (expected 2)")
        counts = struct.unpack_from("<9Q", hdr, 0x20)
        num_ops = int(counts[0])
        count_op20 = int(counts[2])
        sec11_expected = 8 + 8 * int(counts[7]) + int(counts[8])

        for _ in range(num_registers):
            reg_hdr = f.read(16)
            if len(reg_hdr) != 16:
                raise ValueError(f"Truncated register packet header in {in_p}")
            pkt_type, rec_len = struct.unpack("<2Q", reg_hdr)
            if pkt_type != 0:
                raise ValueError(f"Expected register packet_type=0, got {pkt_type} in {in_p}")
            f.seek(rec_len, os.SEEK_CUR)

        ops_hdr = f.read(16)
        if len(ops_hdr) != 16:
            raise ValueError(f"Truncated ops packet header in {in_p}")
        pkt_type, pkt_num_ops = struct.unpack("<2Q", ops_hdr)
        if pkt_type != 1 or int(pkt_num_ops) != num_ops:
            raise ValueError(
                f"Unexpected ops packet header (type={pkt_type}, n={pkt_num_ops}, expected n={num_ops}) in {in_p}"
            )
        ops_offset = f.tell()
        f.seek(num_ops, os.SEEK_CUR)

        sections: dict[int, tuple[int, int]] = {}
        while True:
            sec_hdr = f.read(16)
            if not sec_hdr:
                break
            if len(sec_hdr) != 16:
                raise ValueError(f"Truncated section header in {in_p}")
            sec_id, byte_len = struct.unpack("<2Q", sec_hdr)
            payload_offset = f.tell()
            if sec_id == 11 and byte_len != sec11_expected:
                raise ValueError(
                    f"section_id=11 length {byte_len} != expected {sec11_expected} in {in_p}"
                )
            sections[int(sec_id)] = (payload_offset, int(byte_len))
            f.seek(byte_len, os.SEEK_CUR)

    tmp_out = out_p.with_suffix(out_p.suffix + f".commute_{os.getpid()}.tmp")
    try:
        shutil.copyfile(in_p, tmp_out)
        os.chmod(tmp_out, 0o644)
        if max_swaps <= 0 or num_ops < 2 or count_op20 < 2 or 5 not in sections or 6 not in sections:
            os.replace(tmp_out, out_p)
            return 0

        sec5_off, sec5_len = sections[5]
        sec6_off, sec6_len = sections[6]
        if sec5_len != 4 * count_op20 or sec6_len != 4 * count_op20:
            raise ValueError(
                f"section_id=5/6 length mismatch ({sec5_len}, {sec6_len}) vs 4*counts[2]={4 * count_op20}"
            )

        rng = random.Random(seed)
        reservoir_cap = max(4096, int(max_swaps) * 64)
        reservoir: list[int] = []
        seen_total = 0

        chunk_bytes = 4 * 1024 * 1024
        running_k2 = 0
        push_depth = 0
        prev_op = -1
        prev_k2 = -1
        prev_depth = 0

        with tmp_out.open("r+b") as f:
            f.seek(ops_offset)
            remaining = num_ops
            while remaining > 0:
                to_read = min(chunk_bytes, remaining)
                raw = f.read(to_read)
                if not raw:
                    break
                remaining -= len(raw)
                arr = np.frombuffer(raw, dtype=np.uint8)
                is_op20 = (arr & 0x70) == 0x20
                k2_local = running_k2 + np.cumsum(is_op20, dtype=np.int64) - is_op20.astype(np.int64)
                delta = (arr == 0x81).astype(np.int32) - (arr == 0x01).astype(np.int32)
                depth_before = push_depth + np.cumsum(delta, dtype=np.int32) - delta

                chunk_cands: list[int] = []
                if (
                    prev_op == 0x21
                    and int(arr[0]) == 0x21
                    and prev_depth == 0
                    and int(depth_before[0]) == 0
                ):
                    chunk_cands.append(prev_k2)

                if len(arr) >= 2:
                    mask = (
                        (arr[:-1] == 0x21)
                        & (arr[1:] == 0x21)
                        & (depth_before[:-1] == 0)
                        & (depth_before[1:] == 0)
                    )
                    if np.any(mask):
                        matched = k2_local[:-1][mask]
                        if len(matched) > reservoir_cap * 4:
                            # Subsample large homogeneous chunks before reservoir insertion
                            step = max(1, len(matched) // (reservoir_cap * 2))
                            offset_rng = rng.randrange(step)
                            matched = matched[offset_rng::step]
                        chunk_cands.extend(matched.tolist())

                for k2_val in chunk_cands:
                    seen_total += 1
                    if len(reservoir) < reservoir_cap:
                        reservoir.append(k2_val)
                    else:
                        j = rng.randrange(seen_total)
                        if j < reservoir_cap:
                            reservoir[j] = k2_val

                running_k2 += int(is_op20.sum())
                push_depth += int(delta.sum())
                prev_op = int(arr[-1])
                prev_k2 = int(k2_local[-1])
                prev_depth = int(depth_before[-1])

            if not reservoir:
                os.replace(tmp_out, out_p)
                return 0

            rng.shuffle(reservoir)
            used_k2: set[int] = set()
            swaps_done = 0
            for k2_val in reservoir:
                if swaps_done >= max_swaps:
                    break
                if k2_val < 0 or (k2_val + 1) >= count_op20:
                    continue
                if k2_val in used_k2 or (k2_val + 1) in used_k2:
                    continue

                f.seek(sec5_off + 4 * k2_val)
                b5 = f.read(8)
                f.seek(sec6_off + 4 * k2_val)
                b6 = f.read(8)
                c1, c2 = struct.unpack("<2I", b5)
                t1, t2 = struct.unpack("<2I", b6)
                if c1 == c2 or c1 == t2 or t1 == c2 or t1 == t2:
                    continue

                f.seek(sec5_off + 4 * k2_val)
                f.write(struct.pack("<2I", c2, c1))
                f.seek(sec6_off + 4 * k2_val)
                f.write(struct.pack("<2I", t2, t1))
                used_k2.add(k2_val)
                used_k2.add(k2_val + 1)
                swaps_done += 1

        os.replace(tmp_out, out_p)
        return swaps_done
    finally:
        tmp_out.unlink(missing_ok=True)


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
    "binary_kmb_commute_cx",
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
