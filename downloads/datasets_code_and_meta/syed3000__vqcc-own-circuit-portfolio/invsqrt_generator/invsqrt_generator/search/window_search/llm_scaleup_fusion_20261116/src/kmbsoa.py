# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0.
# Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon,
# Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Own reader for the binary kickmix format (.kmb, struct-of-arrays), per the published format
document. Returns numpy arrays so very large circuits (DQI, 1e8 ops) can be scanned vectorized."""
from __future__ import annotations

import struct

import numpy as np

MAGIC = bytes.fromhex('d750c7d5c329d326e3cc9f6834f2b8bf')
HAS_1Q, HAS_2Q, HAS_1B, HAS_COND = 0x10, 0x20, 0x40, 0x80
HAS_3Q = HAS_1Q | HAS_2Q
NAMES = {
    0x00: 'NEG', 0x01: 'POP_CONDITION', 0x10: 'Z', 0x11: 'X', 0x12: 'R', 0x13: 'Z_POW',
    0x50: 'HMR', 0x20: 'CZ', 0x21: 'CX', 0x22: 'SWAP', 0x30: 'CCZ', 0x31: 'CCX', 0x32: 'CSWAP',
    0x40: 'BIT_STORE0', 0x41: 'BIT_STORE1', 0x42: 'BIT_INVERT', 0x06: 'INFO_TAG', 0x07: 'DEBUG_PRINT',
    0x47: 'DEBUG_PRINT', 0x17: 'DEBUG_PRINT',
}


def read_kmb(path):
    with open(path, 'rb') as f:
        hdr = f.read(16 + 16 + 8 * 9)
        assert hdr[:16] == MAGIC, 'not a kmb file'
        version, nq, nb, nr = struct.unpack('<4I', hdr[16:32])
        counts = struct.unpack('<9Q', hdr[32:104])
        data = {'version': version, 'num_qubits': nq, 'num_bits': nb, 'num_registers': nr,
                'num_ops': counts[0], 'regs': []}
        arrays = {}
        while True:
            ph = f.read(16)
            if len(ph) < 16:
                break
            ptype, plen = struct.unpack('<2Q', ph)
            payload = f.read(plen)
            if ptype == 0:
                nl, rl = struct.unpack('<2I', payload[:8])
                name = payload[8:8 + nl].decode()
                ids = np.frombuffer(payload[8 + nl:8 + nl + 4 * rl], dtype='<u4')
                data['regs'].append((name, ids))
            elif ptype == 1:
                arrays['type'] = np.frombuffer(payload, dtype=np.uint8)
            elif 2 <= ptype <= 9:
                key = {2: 'qqq0', 3: 'qqq1', 4: 'qqq2', 5: 'qq0', 6: 'qq1', 7: 'q0', 8: 'b0', 9: 'bc'}[ptype]
                arrays[key] = np.frombuffer(payload, dtype='<u4')
            elif ptype == 10:
                arrays['angles'] = np.frombuffer(payload, dtype='<u8').reshape(-1, 2)
            elif ptype == 11:
                arrays['tags'] = payload
    data.update(arrays)
    return data


def operand_index(types):
    """For each op, its index into each SOA array (cumulative counts), vectorized."""
    t = types
    is3 = (t & HAS_3Q) == HAS_3Q
    is2 = ((t & HAS_3Q) == HAS_2Q)
    is1 = ((t & HAS_3Q) == HAS_1Q)
    hasb = (t & HAS_1B) != 0
    hasc = (t & HAS_COND) != 0
    def cum(m):
        c = np.cumsum(m, dtype=np.int32)
        c -= m
        return c
    return {'is3': is3, 'is2': is2, 'is1': is1, 'hasb': hasb, 'hasc': hasc,
            'i3': cum(is3), 'i2': cum(is2), 'i1': cum(is1), 'ib': cum(hasb), 'ic': cum(hasc)}


def op_at(d, ix, k):
    """Rebuild one operation (kmscan.Op) from the SOA arrays."""
    from kmscan import Op
    ty = int(d['type'][k])
    if ty == 0x81:
        b = int(d['bc'][ix['ic'][k]])
        return Op('PUSH_CONDITION', (), (), (), None, b, None, 'PUSH_CONDITION if b%d' % b)
    base = ty & ~HAS_COND
    name = NAMES[base]
    qs = []
    if ix['is3'][k]:
        j = ix['i3'][k]
        qs = [int(d['qqq0'][j]), int(d['qqq1'][j]), int(d['qqq2'][j])]
    elif ix['is2'][k]:
        j = ix['i2'][k]
        qs = [int(d['qq0'][j]), int(d['qq1'][j])]
    elif ix['is1'][k]:
        qs = [int(d['q0'][ix['i1'][k]])]
    bs = [int(d['b0'][ix['ib'][k]])] if ix['hasb'][k] else []
    cond = int(d['bc'][ix['ic'][k]]) if ix['hasc'][k] else None
    parts = [name] + ['q%d' % q for q in qs] + ['b%d' % b for b in bs]
    if cond is not None:
        parts += ['if', 'b%d' % cond]
    return Op(name, qs, bs, (), None, cond, None, ' '.join(parts))
