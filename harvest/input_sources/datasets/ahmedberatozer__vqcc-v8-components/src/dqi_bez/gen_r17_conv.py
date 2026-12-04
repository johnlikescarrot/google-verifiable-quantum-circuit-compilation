"""Generate a drop-in replacement for agent14's amplitude conversion from round17's central-Bezout transform.

Registers A0..A{s-1}, B0..B{s-1} in agent14's (tower) basis, exactly like
derivative_inverse_deferred_compact.build(n): forward overwrites A by C = A/B' mod B
(natural coefficient order), B restored; inverse undoes it.  Inside: basis map to the
official field, mrmeows round17 hankel_half.transform with central_border (all round17
patches), word permutation by SWAPs, basis map back.
Usage: python gen_r17_conv.py <s> <out_prefix>
"""
import sys, json
from collections import Counter
HERE = '/mnt/c/Users/omen/Desktop/quantumAI/paradigm/dqi/bez'
sys.path.insert(0, HERE)
import r17_env
M = r17_env.setup()
runtime, H, C = M['runtime'], M['hankel_half'], M['C']
from common import km
M['km'] = km

s = int(sys.argv[1]) if len(sys.argv) > 1 else 35
prefix = sys.argv[2] if len(sys.argv) > 2 else f'/tmp/r17conv_{s}'
OPS = json.load(open(f'{HERE}/basis.json'))['ops_bk']


def basis(b, words, back=False):
    seq = list(reversed(OPS)) if back else OPS
    for w in words:
        for op, x, y in seq:
            getattr(b, op)(w[x], w[y])


def build(reverse):
    b = runtime.make_builder()
    A = [b.create_quantum_register(12, name=f'A{i}') for i in range(s)]
    B = [b.create_quantum_register(12, name=f'B{i}') for i in range(s)]
    key = lambda w: tuple(q.id for q in w)
    index = {key(w): i for i, w in enumerate(A)}
    numerator = list(reversed(A))
    tail = list(reversed(B))
    res = H.output_words(numerator)
    perm = [index[key(w)] for w in res]          # C_i lives in A[perm[i]] after transform
    # swaps moving content from A[perm[i]] to A[i]
    where = list(perm)                            # where[i]: register currently holding C_i
    holder = {r: i for i, r in enumerate(where)}  # register -> coefficient it holds
    swaps = []
    for i in range(s):
        r = where[i]
        if r != i:
            k = holder[i]                         # coefficient currently in A[i]
            swaps.append((i, r))
            where[i], where[k] = i, r
            holder[i], holder[r] = i, k
    assert where == list(range(s))
    basis(b, A + B)
    cnt = Counter()
    if reverse:
        for i, r in reversed(swaps):
            b.swap(A[i], A[r])
        H.transform(b, numerator, tail, reverse=True, counts=cnt, border=C.central_border)
    else:
        H.transform(b, numerator, tail, counts=cnt, border=C.central_border)
        for i, r in swaps:
            b.swap(A[i], A[r])
    basis(b, A + B, back=True)
    c = b.finish_circuit()
    # reset every classical bit, like agent14's components (bits are reused by later stages)
    c = M['km'].Circuit(str(c) + '\n' + ''.join(f'BIT_STORE0 b{i}\n' for i in range(c.num_bits)))
    return c, perm, swaps, dict(cnt)


report = {}
for reverse in (False, True):
    c, perm, swaps, cnt = build(reverse)
    tag = 'inv' if reverse else 'fwd'
    path = f'{prefix}_{tag}.kmx'
    c.to_file(path, format='kmx')
    report[tag] = dict(path=path, T=c.operation_statistics().num_toffoli_like, Q=c.num_qubits,
                       bits=c.num_bits, ops=len(c), counts=cnt)
report['perm'] = perm
report['swaps'] = len(swaps)
json.dump(report, open(f'{prefix}.json', 'w'), indent=1)
print(json.dumps({k: v for k, v in report.items() if k != 'perm'}))
