"""Middle stage (round17 conversion + agent14 11-Toffoli scan) using projected masks.

Positions j < 70 have zero projected masks (their phase moved onto the syndrome by the
projection fragment) and are skipped; positions j >= 70 use the residual bits of gen_proj.py.
Run from initial_experiments/6/agent14 with env14.sh.
Usage: python gen_middle_proj.py <conv_prefix> <proj_prefix> <bit_base> <out.scan.kmx>
"""
import sys, json
from types import SimpleNamespace
import kickmix as km
from raw_cf_synthesize_destructive import layout
from schur_amplitude_scan import phase_template
from schur_extract import body, mapped, BRE, imul_text
from extension_inverse import setup
from tower_inverse import map_ops
from quadratic_schur_model import F, node_maps

conv, proj, base, out = sys.argv[1], sys.argv[2], int(sys.argv[3]), sys.argv[4]
N, M = 70, 4095
n = N // 2
REG_BITS = 12 * M
res = json.load(open(f'{proj}.json'))['residual']
maskbits = [None if j < 70 else [base + (x - REG_BITS) for x in res[j]] for j in range(M)]
skipped = sum(1 for x in maskbits if x is None)


def write_scan(f, private_base, banks, private_qubits):
    m, _, fw, bk, tr = setup(); nn, bb = banks; gf = km.GF2Field(12); _, _, P, _ = node_maps(n)
    linearfield = SimpleNamespace(gmul=gf.mul); templ = phase_template(); scratch = private_qubits[:templ.num_qubits - 24]
    assert len(scratch) == templ.num_qubits - 24 and not (set(scratch) & {q for w in nn + bb for q in w})
    qmap = {**dict(enumerate(bb[0] + nn[0])), **{24 + i: q for i, q in enumerate(scratch)}}; kernel = mapped(body(templ), qmap)

    def cmap(word, ops):
        for op, a, b in ops: f.write(f'{op.upper()} q{word[a]} q{word[b]}\n')
    for word in nn + bb: cmap(word, map_ops(bk))
    a = 1; alpha = int(gf.primitive_element)
    for j in range(M):
        mb = maskbits[j]
        if mb is not None:
            top = int(gf.pow(a, n)); p = F.evaluate(P, a); factor = gf.pow(gf.mul(a, p), 4094)
            cols = [gf.mul(factor, 1 << i) for i in range(12)]
            trans = tuple(sum(((cols[i] >> b) & 1) << i for i in range(12)) for b in range(12)); ops = map_ops(trans)

            def evals(back=False):
                lines = []
                for word in bb[1:]: lines.extend(f'CX q{x} q{y}\n' for x, y in zip(word, bb[0]))
                lines.extend(f'X q{bb[0][bit]}\n' for bit in range(12) if top >> bit & 1)
                for word in nn[1:]: lines.extend(f'CX q{x} q{y}\n' for x, y in zip(word, nn[0]))
                f.write(''.join(reversed(lines) if back else lines))

            def cm(back=False):
                for op, x, y in (reversed(ops) if back else ops):
                    for x, y in ([(x, y)] if op == 'cx' else [(x, y), (y, x), (x, y)]): f.write(f'BIT_INVERT b{mb[y]} if b{mb[x]}\n')
            evals(); cm(); f.write(BRE.sub(lambda x: f'b{mb[int(x[1])] if int(x[1]) < 12 else private_base + int(x[1]) - 12}', kernel)); cm(True); evals(True)
        if j + 1 < M:
            for bank in [nn, bb]:
                for d, word in enumerate(bank[1:], 1): f.write(imul_text(word, gf.pow(alpha, d), linearfield))
            a = int(gf.mul(a, alpha))
    if M > 1:
        for bank in [nn, bb]:
            for d, word in enumerate(bank[1:], 1): f.write(imul_text(word, gf.pow(alpha, d * (M - 1) % 4095), linearfield, True))
    for word in nn + bb: cmap(word, reversed(map_ops(bk)))
    return dict(kernel_Q=templ.num_qubits, kernel_T=templ.operation_statistics().num_toffoli_like, points=M - skipped)


L = layout(N)
private = 12 * M + 24 * n * (n - 1) // 2 + 24 * n
live = {q for w in L['N'][:n] + L['B'][:n] for q in w}
scratch = [q for q in range(12 * N + 240) if q not in live]
nn, bb = L['N'][:n], L['B'][:n]
rows = []


def emit(f, c):
    ports = {**{f'A{i}': w for i, w in enumerate(nn)}, **{f'B{i}': w for i, w in enumerate(bb)}}
    qm = {q.id: v for name, word in ports.items() for q, v in zip(c.register_data[name], word)}
    missing = [q for q in range(c.num_qubits) if q not in qm]
    available = [q for q in scratch if q not in qm.values()]
    assert len(missing) <= len(available)
    qm.update(dict(zip(missing, available)))
    f.write(BRE.sub(lambda x: f'b{private + int(x[1])}', mapped(body(c), qm)))
    rows.append(dict(Q=c.num_qubits, T=c.operation_statistics().num_toffoli_like, max_qubit=max(qm.values())))


fwd = km.Circuit.from_file(f'{conv}_fwd.kmx', format='kmx'); inv = km.Circuit.from_file(f'{conv}_inv.kmx', format='kmx')
with open(out, 'w') as f:
    f.write(f"X q{L['B'][n][0]}\n")
    emit(f, fwd)
    scan = write_scan(f, private + 12 * (n - 1), (nn, bb), scratch)
    emit(f, inv)
    f.write(f"X q{L['B'][n][0]}\n")
    for w in maskbits:
        if w is not None:
            f.write(''.join(f'BIT_STORE0 b{x}\n' for x in w))
print(json.dumps(dict(components=rows, **scan, middle_T=sum(r['T'] for r in rows) + scan['points'] * scan['kernel_T'])))
