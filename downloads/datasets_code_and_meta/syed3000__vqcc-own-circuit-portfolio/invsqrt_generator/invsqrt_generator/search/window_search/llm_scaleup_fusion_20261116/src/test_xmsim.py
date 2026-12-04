# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0.
# Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon,
# Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Cross-check XMSim against BitSim (itself checked against km.Simulator): BitSim draws the
measurement outcomes; XMSim's polynomials are evaluated at the same outcomes per shot and must
give the same qubit values at checkpoints and the same final sign."""
import sys

import numpy as np

sys.path.insert(0, __file__.rsplit('/', 1)[0])
from kmscan import parse_kmx  # noqa: E402
from bitsim import BitSim  # noqa: E402
from xmsim import XMSim  # noqa: E402


def evaluate(poly, mvals, w):
    out = np.zeros(w, dtype=np.uint64)
    for mono, coef in poly.items():
        term = coef.copy()
        k = 0
        m = mono
        while m:
            if m & 1:
                term &= mvals[k]
            m >>= 1
            k += 1
        out ^= term
    return out


def main(path, nq, width, max_x, nshots=4096, seed=3):
    ops = parse_kmx(path)
    nb = 1 + max([b for op in ops for b in op.bs] + [op.cond for op in ops if op.cond is not None])
    xs = np.random.default_rng(seed).integers(1, max_x + 1, size=nshots, dtype=np.uint64)
    bs = BitSim(nshots, nq, nb, seed=seed)
    xm = XMSim(nshots, nq, nb, max_terms=4096)
    xm.track_phase = True
    bs.write_int_register(list(range(width)), xs)
    xm.write_int_register(list(range(width)), xs)
    mvals = []
    rng = np.random.default_rng(seed + 7)

    def hook(op):
        m = rng.integers(0, 1 << 63, size=bs.w, dtype=np.uint64) ^ (
            rng.integers(0, 2, size=bs.w, dtype=np.uint64) << np.uint64(63))
        mvals.append(m)
        return m
    bs.meas_hook = hook
    bad = 0
    checks = 0
    for i, op in enumerate(ops):
        bs.step(op)
        xm.step(op)
        if i % 997 == 0 or i == len(ops) - 1:
            for q in range(nq):
                checks += 1
                if np.any((evaluate(xm.q[q], mvals, bs.w) ^ bs.q[q]) & bs.valid):
                    bad += 1
    sign_ok = not np.any((evaluate(xm.sign, mvals, bs.w) ^ bs.sign) & bs.valid)
    print(f'XMSim vs BitSim: {checks} qubit checkpoints, mismatches {bad}; final sign equal: {sign_ok}')
    return bad == 0 and sign_ok


if __name__ == '__main__':
    sys.exit(0 if main(sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4])) else 1)
