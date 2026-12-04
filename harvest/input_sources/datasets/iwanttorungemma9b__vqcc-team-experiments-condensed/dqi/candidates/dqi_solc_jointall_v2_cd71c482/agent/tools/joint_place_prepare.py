"""Prepare exact rational-place sharing systems for joint arithmetic.

The equations use the trace-dual identity
 L_c(sigma*r_i^2) = k_i*lambda*r_i, L_c(x)=c*x+Tr_24/12(x).
No sampling or decoder input restrictions enter this screen.
"""
import argparse, json, sys
from pathlib import Path
sys.dont_write_bytecode = True
import kickmix as km
sys.modules['circ'] = km
root = Path('bundle/dqi_lean_v3/lean_v3_source/parent/parent/parent/parent/packet/blocks/dqi/carry-q26-892/source/playbook/kit/decoder').resolve()
sys.path[:0] = [str(root), str(root.parent)]
from exp.arithmetic.field import apply, inverse_columns

f12 = km.GF2Field(12)
K = 2048
def emul(a, b):
    p = f12.mul(a & 4095, b & 4095)
    q = f12.mul(a >> 12, b >> 12)
    s = f12.mul((a & 4095) ^ (a >> 12), (b & 4095) ^ (b >> 12))
    return (p ^ f12.mul(K, q)) | ((s ^ p) << 12)
def epow(a, n):
    out = 1
    while n:
        if n & 1: out = emul(out, a)
        a = emul(a, a)
        n >>= 1
    return out
def trace12(a):
    out = a
    for _ in range(11):
        a = f12.square(a)
        out ^= a
    assert out in (0, 1)
    return out
def evbinary(poly, a):
    out = 0
    for i in reversed(range(poly.bit_length())):
        out = f12.mul(out, a) ^ ((poly >> i) & 1)
    return out
def transpose(cols):
    return [sum(((x >> i) & 1) << j for j, x in enumerate(cols)) for i in range(24)]
def prepare(k, theta, prefix):
    small = km.GF2Field(k)
    eta = next(f12.pow(f12.primitive_element, ((1 << 12)-1)//((1 << k)-1)*j)
               for j in range(1, 1 << k)
               if evbinary(small.modulus, f12.pow(f12.primitive_element, ((1 << 12)-1)//((1 << k)-1)*j)) == 0)
    embed = [f12.pow(eta, i) for i in range(k)]
    emb = lambda a: apply(embed, a)
    powers = [epow(theta, i) for i in range(24//k)]
    basis = [emul(a, b) for b in powers for a in embed]
    ib = inverse_columns(basis)
    evaluations = []
    for point in list(range(1 << k)) + [None]:
        ev = []
        for co in ib:
            if point is None: value = co >> (24-k)
            else:
                value = 0
                for j in reversed(range(24//k)):
                    value = small.mul(value, point) ^ ((co >> (k*j)) & ((1 << k)-1))
            ev.append(value)
        evaluations.append(ev)
    gram = [sum(trace12(emul(1 << i, 1 << j) >> 12) << i for i in range(24)) for j in range(24)]
    gi = inverse_columns(gram)
    def strace(a):
        out = a
        for _ in range(k-1):
            a = small.square(a)
            out ^= a
        assert out in (0, 1)
        return out
    reps = [apply(gi, sum(strace(x) << j for j, x in enumerate(ev))) for ev in evaluations]
    # Check all trace-functional maps, including the subfield embedding.
    for r, ev in zip(reps, evaluations):
        for i in range(24):
            v = emul(r, 1 << i)
            t = v
            for _ in range(24//k-1):
                v = epow(v, 1 << k)
                t ^= v
            assert t == emb(ev[i])
    actual = sorted({f12.invert(f12.square(2*d) ^ (2*d)) for d in range(1, 32)})
    routes = {}
    for c0 in actual:
        c = c0
        for j in range(12):
            routes.setdefault(c, []).append([c0, j])
            c = f12.square(c)
    cs = sorted(routes)
    left = [[transpose([emul(emul(emb(s), r), 1 << j) for j in range(24)])
             for s in range(1, 1 << k)] for r in reps]
    right = []
    for c in cs:
        right.append([transpose([emul(c, v) ^ (v >> 12)
                                  for v in [emul(emul(r, r), 1 << j) for j in range(24)]])
                      for r in reps])
    # Multiplication by subfield elements acts on lambda and sigma together.
    gauge = [[emul(emb(s), 1 << j) for j in range(24)] for s in range(1, 1 << k)]
    p = Path(prefix)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.with_suffix('.txt').write_text(f'{k} {len(cs)} {len(reps)}\n' + ' '.join(map(str, cs)) + '\n'
        + ''.join(' '.join(map(str, row))+'\n' for point in left for row in point)
        + ''.join(' '.join(map(str, row))+'\n' for chart in right for row in chart)
        + ''.join(' '.join(map(str, row))+'\n' for row in gauge))
    p.with_suffix('.json').write_text(json.dumps(dict(k=k, theta=theta, embed=embed, evaluations=evaluations,
        representatives=reps, cs=cs, routes=routes), indent=2)+'\n')
    print(f'PREPARED k={k} theta={theta} charts={len(cs)} places={len(reps)}', flush=True)

if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--k', type=int, required=True)
    ap.add_argument('--theta', type=int, required=True)
    ap.add_argument('--prefix', required=True)
    args = ap.parse_args()
    prepare(args.k, args.theta, args.prefix)
