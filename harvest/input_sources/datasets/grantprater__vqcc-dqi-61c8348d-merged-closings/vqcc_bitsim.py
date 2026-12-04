"""Bit-parallel basis-state simulation of qc/ir.py circuits, with per-gate traces.

kickmix runs a circuit and reports what the verifier needs, but it exposes no gate-by-gate view. Passes that reason
about reachable states (which states a gate meets on any input) need one, so this module runs the instruction stream
itself over N shots at once: each qubit and each classical bit used is a vector of N bits (numpy uint64 words),
phases are ignored (the state of a basis-state shot does not depend on them), X-basis measurements (HMR) draw a
random outcome bit and leave the qubit at 0, resets clear it, and every gate inside PUSH_CONDITION blocks or with an
_IF condition acts only on the shots whose condition bits are set. `run(c, inputs, nshots, hook)` calls
hook(index, name, qubits, mask, q) at every Toffoli-like gate (CCX, CCZ, CSWAP and their _IF forms) before it acts,
with mask the shots on which it executes and q the qubit vectors, so a pass can test implications between its
operands on every simulated shot. Its validity is an A/A against kickmix on the same inputs (analysis/passes/
bitsim_aa.py): every qubit's final value must agree on every shot of a deterministic circuit."""
from __future__ import annotations

import numpy as np

TOFFOLI_LIKE = {"CCX", "CCZ", "CSWAP", "CCX_IF", "CCZ_IF", "CSWAP_IF"}
PHASE_ONLY = {"Z", "CZ", "CCZ", "Z_POW", "NEG", "S", "S_DAG", "T", "T_DAG"}
CHUNK = 200_000          # instructions decoded at a time (11-07: decoding dqi's 14M at once passed 8 GB)


def words(nshots: int) -> int:
    return (nshots + 63) // 64


def pack(bits_by_shot: np.ndarray) -> np.ndarray:
    """(nshots,) bool -> packed uint64 words (bit s of the vector = shot s)."""
    b = np.zeros(words(len(bits_by_shot)) * 64, np.uint8)
    b[:len(bits_by_shot)] = bits_by_shot.astype(np.uint8)
    return np.packbits(b, bitorder='little').view(np.uint64)


def unpack(v: np.ndarray, nshots: int) -> np.ndarray:
    return np.unpackbits(v.view(np.uint8), bitorder='little')[:nshots].astype(bool)


def run(c, inputs: dict, nshots: int, hook=None, seed: int = 1, start: int = 0, stop: int | None = None,
        state=None, bits: dict | None = None):
    """Simulate instructions [start, stop) of c. inputs: {qubit id: (nshots,) bool}; bits: {classical bit id:
    (nshots,) bool} (input registers such as dqi's masks). Returns the state (q: list of qubit vectors, b: dict of
    classical bit vectors). Pass `state` to continue a run."""
    rng = np.random.default_rng(seed)
    nw = words(nshots)
    full = np.full(nw, np.uint64(0xFFFFFFFFFFFFFFFF))
    tail = nshots % 64
    if tail:
        full[-1] = np.uint64((1 << tail) - 1)
    if state is None:
        q = [np.zeros(nw, np.uint64) for _ in range(c.num_qubits)]
        for qi, v in inputs.items():
            q[qi] = pack(np.asarray(v, bool))
        b = {bi: (vv if getattr(vv, 'dtype', None) == np.uint64 else pack(np.asarray(vv, bool)))
             for bi, vv in (bits or {}).items()}          # pre-packed uint64 vectors pass through
        stack = []
    else:
        q, b, stack = state['q'], state['b'], state['stack']
    zero = np.zeros(nw, np.uint64)
    stop = c.num_ops if stop is None else stop

    def bit(i):
        return b.get(i, zero)

    mask = full.copy()
    for m in stack:
        mask &= m
    for i, name, qs, tb, cb in (op for a in range(start, stop, CHUNK)
                                for op in c.decode(a, min(a + CHUNK, stop))):
        if name == "PUSH_CONDITION":
            stack.append(bit(cb))
            mask = mask & bit(cb)
            continue
        if name == "POP_CONDITION":
            stack.pop()
            mask = full.copy()
            for m in stack:
                mask &= m
            continue
        m = mask & bit(cb) if name.endswith("_IF") else mask
        base = name[:-3] if name.endswith("_IF") else name
        if hook is not None and name in TOFFOLI_LIKE:
            hook(i, name, qs, m, q)
        if base == "X":
            q[qs[0]] ^= m
        elif base == "CX":
            q[qs[1]] ^= q[qs[0]] & m
        elif base == "CCX":
            q[qs[2]] ^= q[qs[0]] & q[qs[1]] & m
        elif base == "SWAP":
            a, bb = q[qs[0]], q[qs[1]]
            d = (a ^ bb) & m
            q[qs[0]], q[qs[1]] = a ^ d, bb ^ d
        elif base == "CSWAP":
            a, bb = q[qs[1]], q[qs[2]]
            d = (a ^ bb) & q[qs[0]] & m
            q[qs[1]], q[qs[2]] = a ^ d, bb ^ d
        elif base in ("HMR", "MR"):
            r = rng.integers(0, 1 << 63, nw, dtype=np.int64).view(np.uint64) ^ \
                (rng.integers(0, 2, nw, dtype=np.int64).view(np.uint64) << np.uint64(63))
            b[tb] = (bit(tb) & ~m) | (r & m & full)
            q[qs[0]] &= ~m
        elif base == "R":
            q[qs[0]] &= ~m
        elif base == "M":
            b[tb] = (bit(tb) & ~m) | (q[qs[0]] & m)
        elif base == "BIT_STORE0":
            b[tb] = bit(tb) & ~m
        elif base == "BIT_STORE1":
            b[tb] = bit(tb) | m
        elif base == "BIT_INVERT":
            b[tb] = bit(tb) ^ m
        elif base in PHASE_ONLY or base in ("CZ", "CCZ", "INFO_TAG"):
            pass
        else:
            raise ValueError(f"bitsim: no rule for {name} at instruction {i}")
    return {'q': q, 'b': b, 'stack': stack, 'nshots': nshots}
