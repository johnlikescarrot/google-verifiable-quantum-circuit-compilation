"""Bitset (over the address domain) analysis of an ANGLE_k loader: rank of products vs free span."""
import sys, collections
import kickmix as km
path = sys.argv[1]; L = int(sys.argv[2]) if len(sys.argv) > 2 else 1220
c = km.Circuit.from_file(path, format='kmb')
regs = c.register_data
sel = [q.id for q in regs['selection']]
wordq = set(q.id for n in regs if n.startswith('word_') for q in regs[n])
ALL = (1 << L) - 1
st = collections.defaultdict(int)
for i, q in enumerate(sel):
    v = 0
    for a in range(L):
        if (a >> i) & 1: v |= 1 << a
    st[q] = v
free_snap = []   # functions present in non-word qubits at product times
out_products = []; infra = []
lines = [l for l in str(c).splitlines() if l and not l.startswith(('APPEND', 'REGISTER'))]
for l in lines:
    p = l.split(); op = p[0]
    qs = [int(x[1:]) for x in p[1:] if x.startswith('q')]
    if op == 'CX': st[qs[1]] ^= st[qs[0]]
    elif op == 'CCX':
        a, b, t = qs
        prod = st[a] & st[b]
        if t in wordq: out_products.append(prod)
        else: infra.append(prod)
        st[t] ^= prod
    elif op == 'X': st[qs[0]] ^= ALL
    elif op in ('R', 'HMR'):
        st[qs[0]] = 0
# GF(2) rank via xor basis
def rank_of(vecs):
    basis = {}
    r = 0
    for v in vecs:
        while v:
            h = v.bit_length() - 1
            if h in basis: v ^= basis[h]
            else: basis[h] = v; r += 1; break
    return r, basis
# free space: all functions of y (y = a>>4) + affine z + all z-monomials (generous)
free = [ALL]
Y = (L + 15) // 16
for y in range(Y):
    v = 0
    for z in range(16):
        a = (y << 4) | z
        if a < L: v |= 1 << a
    free.append(v)
for mask in range(1, 16):
    v = 0
    for a in range(L):
        if (a & mask) == mask: v |= 1 << a
    free.append(v)
rf, _ = rank_of(free)
rp, _ = rank_of(free + out_products)
print(f'{path}: out_products={len(out_products)} infra={len(infra)} free_rank={rf} free+prod rank={rp} -> independent products {rp-rf}, redundant {len(out_products)-(rp-rf)}')
# outputs in span?
outs = [st[q] for q in sorted(wordq)]
ro, _ = rank_of(free + out_products + outs)
print('outputs in span:', ro == rp)
