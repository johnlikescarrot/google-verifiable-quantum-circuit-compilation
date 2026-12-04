# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0.
# Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon,
# Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Single-gate reachable-state invariants (families c and e), proved exactly with XMSim over
all valid inputs x and all measurement outcomes (no sampling).

Per Toffoli-like gate (condition c = product of pushed bits and its `if` bit):
  c*A*B == 0           -> inert, delete                      (CCX)
  c*A == c, or c*B == c -> one control constant ON: CCX -> CX (CCX)
  c*(A xor B) == 0     -> CCX -> CX a t                      (CCX)
  c*(T xor A*B) == 0   -> target equals product: uncompute by HMR + CZ fixup (CCX)
  CSWAP: c*K == 0 inert, c*K == c -> SWAP, c*(A xor B) == 0 inert
  CCZ: any control 0 inert, any control ON or two controls equal -> CZ
"""
from __future__ import annotations

import json
import sys
import time

import numpy as np

sys.path.insert(0, __file__.rsplit('/', 1)[0])
from kmscan import parse_kmx  # noqa: E402
from xmsim import XMSim  # noqa: E402


def scan(path, nq, width, max_x, out=None):
    t0 = time.time()
    ops = parse_kmx(path)
    nb = 1 + max([b for op in ops for b in op.bs] + [op.cond for op in ops if op.cond is not None])
    xs = np.arange(1, max_x + 1, dtype=np.uint64)
    sim = XMSim(len(xs), nq, nb, max_terms=4096)
    sim.write_int_register(list(range(width)), xs)
    hits = []
    X, M, Z = sim.xor, sim.mul, sim.is_zero
    for i, op in enumerate(ops):
        if op.name in ('CCX', 'CSWAP', 'CCZ'):
            c = sim.cond(op)
            q = sim.q
            inv = []
            if op.name == 'CCX':
                a, b, t = op.qs
                A, B, T = q[a], q[b], q[t]
                P = M(A, B)
                if Z(M(c, P)):
                    inv.append('inert: c*A*B == 0')
                else:
                    if Z(X(M(c, A), c)):
                        inv.append('control q%d always ON when executed' % a)
                    if Z(X(M(c, B), c)):
                        inv.append('control q%d always ON when executed' % b)
                    if Z(M(c, X(A, B))):
                        inv.append('controls equal')
                    if Z(M(c, X(T, P))):
                        inv.append('target equals product (uncompute by HMR)')
            elif op.name == 'CSWAP':
                k, a, b = op.qs
                K, A, B = q[k], q[a], q[b]
                if Z(M(c, K)) or Z(M(c, X(A, B))) or Z(M(M(c, K), X(A, B))):
                    inv.append('inert')
                elif Z(X(M(c, K), c)):
                    inv.append('control always ON: SWAP')
            else:
                a, b, d = op.qs
                A, B, D = q[a], q[b], q[d]
                if Z(M(c, M(A, M(B, D)))):
                    inv.append('inert')
                else:
                    for nm, v in (('a', A), ('b', B), ('c', D)):
                        if Z(X(M(c, v), c)):
                            inv.append('control %s always ON: CZ' % nm)
                    for nm, v, w in (('a=b', A, B), ('a=c', A, D), ('b=c', B, D)):
                        if Z(M(c, X(v, w))):
                            inv.append('controls %s: CZ' % nm)
            if inv:
                hits.append({'line': i + 1, 'op': op.line, 'invariants': inv})
        sim.step(op)
    end_ok = all(not sim.q[qq] for qq in range(width, nq))
    res = {'circuit': path, 'inputs': int(len(xs)), 'hits': hits,
           'scratch_exactly_zero_at_end': bool(end_ok), 'max_m_monomials': sim.max_seen,
           'seconds': round(time.time() - t0, 1)}
    print(json.dumps(res, indent=1))
    if out:
        json.dump(res, open(out, 'w'), indent=1)
    return res


if __name__ == '__main__':
    scan(sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]),
         out=sys.argv[5] if len(sys.argv) > 5 else None)
