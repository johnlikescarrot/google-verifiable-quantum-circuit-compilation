"""Two-address banked XOR QROM, selected J=5 and brot=10.
SPDX-License-Identifier: Apache-2.0
Adapted from Sumit Chongder's public build_angles.py (Apache-2.0):
https://www.kaggle.com/code/sumitchongder/notebook2f196e646b?scriptVersionId=361357149
For address 2h+l, target ^= d0[h] ^ (l & (d0[h]^d1[h])).
The difference bank is measured and phase-corrected with del_lookup. Its lifetime
fits within state-preparation workspace, which dominates temporary qubit cost.
Each batch is an XOR oracle on arbitrary output words, including chained deltas.
"""
import sys
from math import ceil
from pathlib import Path
import numpy as np
import kickmix as km

def batch_deltas(words, J):
    nv, na = words.shape
    K = ceil(na / J)
    padded = np.zeros((nv, K * J), dtype=np.int64); padded[:, :na] = words
    batches = padded.reshape(nv, K, J).transpose(1, 0, 2)
    deltas = batches.copy(); deltas[1:] ^= batches[:-1]
    return deltas

def pack(row, brot):
    v = 0
    for j, w in enumerate(row): v |= int(w) << (j * brot)
    return v

def build_qroam2(delta, brot):
    A, J = delta.shape
    nbits = (A - 1).bit_length()
    H = (A + 1) // 2
    hbits = nbits - 1
    W = J * brot
    d0 = [pack(delta[2*h], brot) for h in range(H)]
    d1 = [pack(delta[2*h+1], brot) if 2*h+1 < A else pack(delta[2*h], brot) for h in range(H)]
    dd = [x ^ y for x, y in zip(d0, d1)]
    b = km.CircuitBuilder()
    sel = b.create_quantum_register(nbits, 'selection')
    words = [b.create_quantum_register(brot, f'word_{j}') for j in range(J)]
    tgt = [q for w in words for q in w]
    B = b.alloc_qubits(W)
    hreg = sel[1:nbits]
    anc = b.alloc_qubits(hbits - 1)
    hb = [hreg[i] for i in reversed(range(hbits))]   # MSB first
    def load(h, ctrl):
        ts = [tgt[j] for j in range(W) if (d0[h] >> j) & 1] + [B[j] for j in range(W) if (dd[h] >> j) & 1]
        if ts: b.cx(ctrl, km.array(ts))
    def node(ctrl, level, lo, hi):
        if lo >= H: return
        if hi - lo == 1 or (hi <= H and len(set(d0[lo:hi])) == 1 and len(set(dd[lo:hi])) == 1):
            load(lo, ctrl); return
        mid = (lo + hi) // 2
        if H <= mid:
            node(ctrl, level + 1, lo, mid); return
        bit, a = hb[level], anc[level - 1]
        b.x(bit); b.init_and(ctrl, bit, a); b.x(bit)
        node(a, level + 1, lo, mid)
        b.cx(ctrl, a)
        node(a, level + 1, mid, hi)
        b.del_and(ctrl, bit, a)
    half = 1 << (hbits - 1)
    b.x(hb[0]); node(hb[0], 1, 0, half); b.x(hb[0]); node(hb[0], 1, half, 2 * half)
    b.free(anc)
    for j in range(W): b.ccx(sel[0], B[j], tgt[j])
    table = dd + [0] * ((1 << hbits) - H)
    b.del_lookup(table=table, address=hreg, target=B)
    b.free(B)
    return b.finish_circuit()

