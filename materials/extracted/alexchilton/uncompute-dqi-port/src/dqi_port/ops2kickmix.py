"""Translate an `uncompute` op stream (github.com/andigu/uncompute, Apache-2.0; arXiv:2610.22367) into a kickmix circuit.

The op-stream format is specified in external/uncompute/uncompute/ops.py; this expander follows that spec:
segments REGS / DATA / FLAT / LOOP / END, op records with affine operands, data gates (an op exists only where its
table bit is 1). Each expanded op is emitted on a kickmix.CircuitBuilder:

    X, Z, CX, CZ, SWAP, CCX, CCZ, NEG, R (reset), HMR (-> km.b outcome), OXOR (cx between outcome bits),
    BIT_INVERT / BIT_STORE0 / BIT_STORE1 (classical bits), with outcome (oc) and bit (cc) conditions as push_condition.

Qubit registers named s[i] become kickmix quantum registers S{i}; Bit registers named m[j] (if any) become the
classical registers E{j} that the competition's dqi verifier fills with the masks M_j. Every other qubit id is one
qubit of a pool allocated up front.
    .venv/bin/python -u src/dqi_port/ops2kickmix.py IN.ops[.xz] OUT.kmb [--stats-only]
"""
import lzma, struct, sys, time

KINDS = ['X', 'Z', 'NEG', 'CX', 'CZ', 'SWAP', 'CCX', 'CCZ', 'R', 'HMR', 'OXOR', 'BIT_INVERT', 'BIT_STORE0', 'BIT_STORE1']
# required operand slots per kind, in stream order (qa, qb, qt, ot, oc, ct); optional oc / cc come from the flags
REQ = {'NEG': (), 'X': ('qt',), 'Z': ('qt',), 'CX': ('qb', 'qt'), 'CZ': ('qb', 'qt'), 'SWAP': ('qb', 'qt'), 'R': ('qt',),
       'HMR': ('qt', 'ot'), 'CCX': ('qa', 'qb', 'qt'), 'CCZ': ('qa', 'qb', 'qt'), 'OXOR': ('ot', 'oc'),
       'BIT_INVERT': ('ct',), 'BIT_STORE0': ('ct',), 'BIT_STORE1': ('ct',)}


class Reader:
    def __init__(self, data): self.d, self.p = data, 0
    def take(self, fmt):
        v = struct.unpack_from('<' + fmt, self.d, self.p); self.p += struct.calcsize('<' + fmt); return v
    def u8(self): return self.take('B')[0]
    def u16(self): return self.take('H')[0]
    def u32(self): return self.take('I')[0]
    def u64(self): return self.take('Q')[0]
    def i64s(self, n): return self.take(f'{n}q') if n else ()


def read_op(r, depth):
    kind = KINDS[r.u8()]; flags = r.u8()
    gate = None
    if flags & 2:
        tid = r.u32(); off = r.u64(); gate = (tid, off, r.i64s(depth))
    slots = {}
    for s in REQ[kind]:
        slots[s] = (r.u32(), r.i64s(depth))
    if flags & 1: slots['oc'] = (r.u32(), r.i64s(depth))
    if flags & 4: slots['cc'] = (r.u32(), r.i64s(depth))
    return ('op', kind, gate, slots)


def read_loop(r, depth):
    count = r.u64(); n = r.u16(); items = []
    for _ in range(n):
        t = r.u8()
        items.append(read_op(r, depth + 1) if t == 0 else read_loop(r, depth + 1))
    return ('loop', count, items)


def parse(data):
    r = Reader(data); assert data[:8] == b'OPSTRM01', data[:8]; r.p = 8
    regs, tables, body, expected = [], {}, [], None
    while True:
        seg = r.u8()
        if seg == 0x01:
            for _ in range(r.u32()):
                kind = r.u8(); n = r.u32(); regs.append((kind, list(r.take(f'{n}I'))))
        elif seg == 0x02:
            tid = r.u32(); nbits = r.u64(); raw = r.d[r.p:r.p + (nbits + 7) // 8]; r.p += (nbits + 7) // 8
            tables[tid] = raw
        elif seg == 0x03:
            body += [read_op(r, 0) for _ in range(r.u32())]
        elif seg == 0x04:
            body.append(read_loop(r, 0))
        elif seg == 0xFF:
            expected = r.u64(); break
        else:
            raise ValueError(f'segment {seg:#x} at {r.p}')
    return regs, tables, body, expected


def expand(body, tables, idx=()):
    """Yield (kind, {slot: id}) for every existing op of the flat expansion."""
    for it in body:
        if it[0] == 'loop':
            _, count, items = it
            for i in range(count):
                yield from expand(items, tables, idx + (i,))
        else:
            _, kind, gate, slots = it
            if gate is not None:
                tid, off, st = gate
                k = off + sum(a * b for a, b in zip(st, idx))
                if not (tables[tid][k >> 3] >> (k & 7)) & 1:
                    continue
            yield kind, {s: base + sum(a * b for a, b in zip(st, idx)) for s, (base, st) in slots.items()}


def main():
    src, out = sys.argv[1], sys.argv[2]; stats_only = '--stats-only' in sys.argv
    raw = open(src, 'rb').read()
    if src.endswith('.xz'): raw = lzma.decompress(raw)
    regs, tables, body, expected = parse(raw)
    print(f'parsed: {len(regs)} registers, {len(tables)} tables, expected {expected} ops', flush=True)
    import kickmix as km
    b = km.CircuitBuilder()
    qmap, bmap, omap = {}, {}, {}
    qregs = [w for k, w in regs if k == 0]; bregs = [w for k, w in regs if k == 1]
    for i, wires in enumerate(qregs):
        reg = b.create_quantum_register(len(wires), name=f'S{i}')
        for j, w in enumerate(wires): qmap[w] = reg[j]
    for j, wires in enumerate(bregs):
        reg = b.create_classical_register(len(wires), name=f'E{j}')
        for k, w in enumerate(wires): bmap[w] = reg[k]
    t0 = time.time()
    # first pass: the largest qubit id, so the pool is allocated once
    maxq = -1; n = 0; tof = 0
    for kind, s in expand(body, tables):
        n += 1
        for sl in ('qa', 'qb', 'qt'):
            if sl in s and s[sl] > maxq: maxq = s[sl]
        if kind in ('CCX', 'CCZ'): tof += 1
    print(f'expanded {n} ops (stream says {expected}), {tof} CCX/CCZ, qubit ids up to {maxq} -> {maxq + 1} qubits ({time.time() - t0:.0f}s)', flush=True)
    if stats_only: return
    pool_ids = [q for q in range(maxq + 1) if q not in qmap]
    pool = b.alloc_qubits(len(pool_ids))
    for k, q in enumerate(pool_ids): qmap[q] = pool[k]
    def outcome(o):
        if o not in omap: omap[o] = b.alloc_bits(1)[0]
        return omap[o]
    def bit(c):                                            # Bit-register wire, or a derived classical bit
        if c not in bmap: bmap[c] = b.alloc_bits(1)[0]
        return bmap[c]
    t0 = time.time(); done = 0
    for kind, s in expand(body, tables):
        conds = []
        if 'oc' in s and kind != 'OXOR': conds.append(outcome(s['oc']))
        if 'cc' in s: conds.append(bit(s['cc']))
        for c in conds: b.push_condition(c)
        Q = lambda sl: qmap[s[sl]]
        if kind == 'X': b.x(Q('qt'))
        elif kind == 'Z': b.z(Q('qt'))
        elif kind == 'NEG': b.neg()
        elif kind == 'CX': b.cx(Q('qb'), Q('qt'))
        elif kind == 'CZ': b.cz(Q('qb'), Q('qt'))
        elif kind == 'SWAP': b.swap(Q('qb'), Q('qt'))
        elif kind == 'CCX': b.ccx(Q('qa'), Q('qb'), Q('qt'))
        elif kind == 'CCZ': b.ccz(Q('qa'), Q('qb'), Q('qt'))
        elif kind == 'R': b.reset(Q('qt'))
        elif kind == 'HMR': b.hmr(Q('qt'), outcome(s['ot']))
        elif kind == 'OXOR': b.cx(outcome(s['oc']), outcome(s['ot']))
        elif kind == 'BIT_INVERT': b.x(bit(s['ct']))
        elif kind in ('BIT_STORE0', 'BIT_STORE1'): b.bit_store(bit(s['ct']), kind == 'BIT_STORE1')
        for _ in conds: b.pop_condition()
        done += 1
        if done % 10_000_000 == 0: print(f'  {done} ops emitted ({time.time() - t0:.0f}s)', flush=True)
    b.free(pool)
    c = b.finish_circuit()
    st = c.operation_statistics()
    print(f'kickmix circuit: qubits {c.num_qubits}, toffoli-like {st.num_toffoli_like}, instructions {st.num_instructions} '
          f'({time.time() - t0:.0f}s)', flush=True)
    c.to_file(out, format='kmb')
    print('wrote', out, flush=True)


if __name__ == '__main__':
    main()
