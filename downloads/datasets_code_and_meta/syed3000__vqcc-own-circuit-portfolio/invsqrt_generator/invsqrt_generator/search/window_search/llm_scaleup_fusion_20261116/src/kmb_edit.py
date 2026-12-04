# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0.
# Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon,
# Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Own streaming-style .kmb editor (struct-of-arrays, per the published binary format):
replace single operations by lists of new operations without materializing kmx text.
A no-edit round trip reproduces the input byte for byte (checked by the caller)."""
from __future__ import annotations

import struct

import numpy as np

from kmbsoa import MAGIC, HAS_1Q, HAS_2Q, HAS_1B, HAS_COND, operand_index

KINDS = ['qqq0', 'qqq1', 'qqq2', 'qq0', 'qq1', 'q0', 'b0', 'bc']
PTYPE = {'qqq0': 2, 'qqq1': 3, 'qqq2': 4, 'qq0': 5, 'qq1': 6, 'q0': 7, 'b0': 8, 'bc': 9}
CODES = {'HMR': 0x50, 'CZ': 0x20, 'CX': 0x21, 'X': 0x11, 'Z': 0x10, 'SWAP': 0x22, 'CCX': 0x31,
         'CCZ': 0x30, 'BIT_STORE0': 0x40, 'BIT_STORE1': 0x41, 'BIT_INVERT': 0x42}


def new_op(name, qs=(), b=None, cond=None):
    code = CODES[name] | (HAS_COND if cond is not None else 0)
    ent = {}
    if len(qs) == 3:
        ent.update(qqq0=qs[0], qqq1=qs[1], qqq2=qs[2])
    elif len(qs) == 2:
        ent.update(qq0=qs[0], qq1=qs[1])
    elif len(qs) == 1:
        ent.update(q0=qs[0])
    if b is not None:
        ent['b0'] = b
    if cond is not None:
        ent['bc'] = cond
    return code, ent


def read_raw(path):
    with open(path, 'rb') as f:
        hdr = f.read(104)
        assert hdr[:16] == MAGIC
        packets = []
        while True:
            ph = f.read(16)
            if len(ph) < 16:
                break
            ptype, plen = struct.unpack('<2Q', ph)
            packets.append((ptype, f.read(plen)))
    return hdr, packets


def write_edited(src, dst, edits):
    """edits: {op_index: [new_op(...), ...]} (replacement of that op; [] deletes it)."""
    hdr, packets = read_raw(src)
    version, nq, nb, nr = struct.unpack('<4I', hdr[16:32])
    counts = list(struct.unpack('<9Q', hdr[32:104]))
    arrays = {}
    types = None
    for ptype, payload in packets:
        if ptype == 1:
            types = np.frombuffer(payload, dtype=np.uint8)
        elif 2 <= ptype <= 9:
            k = [x for x, v in PTYPE.items() if v == ptype][0]
            arrays[k] = np.frombuffer(payload, dtype='<u4')
    ix = operand_index(types)
    pos = {'qqq0': ix['i3'], 'qqq1': ix['i3'], 'qqq2': ix['i3'], 'qq0': ix['i2'], 'qq1': ix['i2'],
           'q0': ix['i1'], 'b0': ix['ib'], 'bc': ix['ic']}
    has = {'qqq0': ix['is3'], 'qqq1': ix['is3'], 'qqq2': ix['is3'], 'qq0': ix['is2'], 'qq1': ix['is2'],
           'q0': ix['is1'], 'b0': ix['hasb'], 'bc': ix['hasc']}
    order = sorted(edits)
    tpieces, prev = [], 0
    for k in order:
        tpieces.append(types[prev:k])
        tpieces.append(np.array([c for c, _ in edits[k]], dtype=np.uint8))
        prev = k + 1
    tpieces.append(types[prev:])
    new_types = np.concatenate(tpieces)
    new_arrays = {}
    for K in KINDS:
        if K not in arrays:
            arrays[K] = np.zeros(0, dtype='<u4')
        arr = arrays[K]
        pieces, p0 = [], 0
        for k in order:
            p = int(pos[K][k])
            pieces.append(arr[p0:p])
            vals = [e[K] for _, e in edits[k] if K in e]
            pieces.append(np.array(vals, dtype='<u4'))
            p0 = p + (1 if has[K][k] else 0)
        pieces.append(arr[p0:])
        new_arrays[K] = np.concatenate(pieces).astype('<u4')
    t = new_types
    n3 = int(((t & 0x30) == 0x30).sum())
    n2 = int(((t & 0x30) == 0x20).sum())
    n1 = int(((t & 0x30) == 0x10).sum())
    n1b = int(((t & HAS_1B) != 0).sum())
    nc = int(((t & HAS_COND) != 0).sum())
    assert n3 == len(new_arrays['qqq0']) and n2 == len(new_arrays['qq0']) and n1 == len(new_arrays['q0'])
    assert n1b == len(new_arrays['b0']) and nc == len(new_arrays['bc'])
    new_nb = max(nb, int(new_arrays['b0'].max()) + 1 if len(new_arrays['b0']) else 0,
                 int(new_arrays['bc'].max()) + 1 if len(new_arrays['bc']) else 0)
    new_counts = [len(t), n3, n2, n1, n1b, nc] + counts[6:]
    out_hdr = MAGIC + struct.pack('<4I', version, nq, new_nb, nr) + struct.pack('<9Q', *new_counts)
    with open(dst, 'wb') as f:
        f.write(out_hdr)
        for ptype, payload in packets:
            if ptype == 1:
                payload = t.tobytes()
            elif 2 <= ptype <= 9:
                k = [x for x, v in PTYPE.items() if v == ptype][0]
                payload = new_arrays[k].tobytes()
            f.write(struct.pack('<2Q', ptype, len(payload)))
            f.write(payload)
    return {'num_ops': len(t), 'num_bits': new_nb, 'toffoli_like_static': n3}
