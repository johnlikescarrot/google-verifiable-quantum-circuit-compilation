"""Extract (A,a,B,b) of each output product and the output map c, modulo free space, from a loader circuit."""
import sys, collections, numpy as np
import kickmix as km
path = sys.argv[1]; L = 1220
c = km.Circuit.from_file(path, format='kmb')
regs = c.register_data
sel = [q.id for q in regs['selection']]
words = [[q.id for q in regs[f'word_{j}']] for j in range(5)]
wordq = [q for w in words for q in w]; wordset = set(wordq)
Y = (L + 15) // 16
# represent functions as (Y*16,) uint8 arrays (pad addresses >= L as don't-care=0 consistently)
addr = np.arange(Y * 16)
st = collections.defaultdict(lambda: np.zeros(Y * 16, np.uint8))
for i, q in enumerate(sel): st[q] = ((addr >> i) & 1).astype(np.uint8)
valid = addr < L
prods = []
for l in str(c).splitlines():
    p = l.split()
    if not p or p[0] in ('APPEND_TO_REGISTER', 'REGISTER'): continue
    qs = [int(x[1:]) for x in p[1:] if x.startswith('q')]
    op = p[0]
    if op == 'CX': st[qs[1]] = st[qs[1]] ^ st[qs[0]]
    elif op == 'CCX':
        a, b, t = qs
        pr = st[a] & st[b]
        if t in wordset: prods.append((st[a].copy(), st[b].copy(), pr.copy()))
        st[t] = st[t] ^ pr
    elif op == 'X': st[qs[0]] = st[qs[0]] ^ 1
    elif op in ('R', 'HMR'): st[qs[0]] = np.zeros(Y * 16, np.uint8)
from gf2 import gf2_rank
def anf_z(f):  # f (Y*16,) -> (Y,16) ANF coefficients over z
    T = f.reshape(Y, 16).copy()
    for i in range(4):
        for zz in range(16):
            if zz >> i & 1: T[:, zz] ^= T[:, zz ^ (1 << i)]
    return T
def modfree(T):  # drop alpha=0 col, and remove y-constant part (mod 1_Y): normalize by xoring row 0? use quotient by subtracting row Y-1? keep as is, rank later
    return T[:, 1:]
ranks = collections.Counter()
for (fa, fb, pr) in prods:
    M = modfree(anf_z(pr))
    # rank mod 1-vector: append ones row-space? compute rank of M augmented with 1⊗e_alpha removed: subtract row 0 from all rows
    Mq = (M ^ M[0:1]) [1:]
    r = gf2_rank(Mq)
    ranks[r] += 1
print('product rank (real proxy, mod const) distribution:', sorted(ranks.items()))

# ---- output map: f_j = sum_i C[j,i] P_i + free
from gf2 import gf2_solve
outs = [st[q] for q in wordq]
# free basis on the full 77*16 grid: all y-indicators, all z-monomials (nonconst) with const coefficient
free = []
for y in range(Y):
    v = np.zeros(Y * 16, np.uint8); v[y*16:(y+1)*16] = 1; free.append(v)
for mask in range(1, 16):
    free.append((((addr & 15) & mask) == mask).astype(np.uint8))
Pm = np.array([p[2] for p in prods]).T  # (Y*16, t)
Fm = np.array(free).T
Amat = np.concatenate([Fm, Pm], axis=1)[valid]
Bmat = np.array(outs).T[valid]
X = gf2_solve(Amat, Bmat)
print('solved:', X is not None)
Cm = X[Fm.shape[1]:].T  # (40, t)
cols = collections.Counter(tuple(Cm[:, i]) for i in range(Cm.shape[1]))
print('distinct c vectors:', len(cols), ' group size distribution:', sorted(collections.Counter(cols.values()).items()))
print('c weights:', sorted(collections.Counter(int(Cm[:, i].sum()) for i in range(Cm.shape[1])).items()))
np.savez('../cache/decomp_k3.npz', C=Cm, P=Pm, outs=np.array(outs), valid=valid)
