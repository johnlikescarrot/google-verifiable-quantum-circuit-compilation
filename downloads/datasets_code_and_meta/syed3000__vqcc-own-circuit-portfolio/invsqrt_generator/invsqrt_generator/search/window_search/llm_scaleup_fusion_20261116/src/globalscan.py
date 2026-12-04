# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0.
# Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon,
# Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Global sound symbolic pass over a whole circuit (ANF with hash-consed cut variables).

Every qubit/bit value is an ANF polynomial over: input-register variables, measurement
variables (one per executed HMR) and cut variables (a cut variable stands for one exact
polynomial that grew past the size limit; identical polynomials share one cut variable).
Treating cut variables as free over-approximates the reachable set, so every identity found
(equal values, constant values) holds on all reachable states: the analysis is sound.
"""
from __future__ import annotations

import sys
from fractions import Fraction

sys.path.insert(0, __file__.rsplit('/', 1)[0])
from kmscan import SymState, ZERO, ONE, pmul, META  # noqa: E402


def global_pass(ops, num_qubits, input_qubits, num_bits, cut_terms=24, snapshot=True):
    init_q = {q: ZERO for q in range(num_qubits)}
    init_b = {b: ZERO for b in range(num_bits)}
    table = {}
    st = SymState(nvars_start=1, lazy=False, init_q=init_q, init_b=init_b, cut=(cut_terms, table))
    for q in input_qubits:
        st.q[q] = st.fresh('x_q%d' % q)
    snaps = [] if snapshot else None
    conds = []
    depth = []
    for i, op in enumerate(ops):
        if snapshot:
            snaps.append(tuple(st.q[q] for q in range(num_qubits)))
        depth.append(len(st.stack))
        if op.name in META or op.name in ('PUSH_CONDITION', 'POP_CONDITION'):
            conds.append(None)
        else:
            conds.append(st.cond_poly(op))
        # keep the sign polynomial out of the global pass (it is never used here)
        sign_before = st.sign
        st.step(op)
        st.sign = ZERO
        st.zpow = {}
    final = tuple(st.q[q] for q in range(num_qubits))
    return st, snaps, conds, depth, final
