# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0.
# Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon,
# Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Exact zero map: for every op position and wire, is the wire exactly 0 for all inputs and all
measurement outcomes (XMSim)? Returns a bool array [n_ops+1, nq]."""
import sys
import numpy as np
sys.path.insert(0, __file__.rsplit('/', 1)[0])
from xmsim import XMSim


def zero_map(ops, nq, nb, width, max_x):
    xs = np.arange(1, max_x + 1, dtype=np.uint64)
    xm = XMSim(len(xs), nq, nb, max_terms=4096)
    xm.write_int_register(list(range(width)), xs)
    Z = np.zeros((len(ops) + 1, nq), dtype=bool)
    for i, op in enumerate(ops):
        Z[i] = [not xm.q[q] for q in range(nq)]
        xm.step(op)
    Z[len(ops)] = [not xm.q[q] for q in range(nq)]
    return Z
