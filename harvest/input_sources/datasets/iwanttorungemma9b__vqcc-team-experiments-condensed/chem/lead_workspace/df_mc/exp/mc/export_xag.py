"""Export loader k's logical XAG (y-basis ANDs, 11 z monomials, products, linear outputs) as BENCH.
Also export the plain truth tables (11 inputs, 40 outputs, care set a<1220) as a PLA with don't cares."""
import sys, numpy as np
sys.path.insert(0, '/workspaces/dfthc_work/df_mc/tools')
import emit_clean_target_shared as E
from loader_spec import load_words, delta_bits, L
k = int(sys.argv[1]); out = sys.argv[2]
f = f'/workspaces/dfthc_work/df_mc/decomp/public_lower{k}.npz' if k >= 11 else f'/workspaces/dfthc_work/df_mc/decomp/public_decomp{k}.npz'
words = load_words(); delta = delta_bits(words, k)
Ay, az, By, bz, c = E.load_decomp(f)
Ay, az, By, bz, c, freeconst, rep = E.cleanup(Ay, az, By, bz, c)
t = len(Ay)
lines = []; nid = [0]
def new(expr):
    nid[0] += 1; n = f'n{nid[0]}'; lines.append(f'{n} = {expr}'); return n
inputs = [f'a{i}' for i in range(11)]
# y-basis functions as nets: index 0..6 = y bits (a4..a10), 7+j = y-slot j
ynet = inputs[4:11][:]
for (a, b) in E.YBASIS:
    ynet.append(new(f'AND({ynet[a]}, {ynet[b]})'))
# z monomial nets
znet = {1: 'a0', 2: 'a1', 4: 'a2', 8: 'a3'}
for m in (3, 5, 6, 9, 10, 12, 7, 11, 13, 14, 15):
    lo = m & -m; rest = m ^ lo
    znet[m] = new(f'AND({znet[lo]}, {znet[rest]})')
ONE = new('XOR(a0, a0)'); ONE = new(f'NOT({ONE})')
def xor_list(nets, const):
    nets = list(nets)
    if not nets:
        return ONE if const else new('XOR(a0, a0)')
    acc = nets[0]
    for x in nets[1:]:
        acc = new(f'XOR({acc}, {x})')
    if const:
        acc = new(f'NOT({acc})')
    return acc
def yfun_terms(yfn):
    e = E.yexpand(np.asarray(yfn, np.uint8) ^ np.uint8(yfn[0]))  # const handled separately
    nets = [ynet[jj] if jj < 7 else ynet[jj] for jj in range(77) if jj != 76 and e[jj]]
    return nets, int(yfn[0])
def operand(yfn, zfn):
    yn, yc = yfun_terms(yfn)
    A = E.anf16(zfn)
    zn = [znet[m] for m in range(1, 16) if A[m]]
    return xor_list(yn + zn, yc ^ int(A[0]))
prod = []
for i in range(t):
    prod.append(new(f'AND({operand(Ay[i], az[i])}, {operand(By[i], bz[i])})'))
P = E.product_table(Ay, az, By, bz)[:, :L]
R = (delta ^ ((P.T.astype(np.int64) @ c.astype(np.int64)) & 1)).astype(np.uint8)
outs = []
for j in range(40):
    col = R[:, j]
    Fj = np.array([col[16 * y] for y in range(77)], np.uint8)
    Gj = (col[:16] ^ col[0]).astype(np.uint8)
    yn, yc = yfun_terms(Fj)
    A = E.anf16(Gj)
    zn = [znet[m] for m in range(1, 16) if A[m]]
    pn = [prod[i] for i in range(t) if c[i, j]]
    outs.append(xor_list(pn + yn + zn, yc ^ int(A[0]) ^ int(freeconst[j])))
with open(out, 'w') as fh:
    for x in inputs: fh.write(f'INPUT({x})\n')
    for j in range(40): fh.write(f'OUTPUT(o{j})\n')
    for l in lines: fh.write(l + '\n')
    for j in range(40): fh.write(f'o{j} = BUFF({outs[j]})\n')
# PLA (care set only; addresses >= 1220 are don't-care: omitted rows with type fd -> use '.type fr'? use explicit dc rows)
with open(out.replace('.bench', '.pla'), 'w') as fh:
    fh.write(f'.i 11\n.o 40\n.type fd\n.p 2048\n')
    for a in range(2048):
        ib = ''.join(str((a >> i) & 1) for i in range(11))
        ob = ''.join(str(int(delta[a, j])) for j in range(40)) if a < L else '-' * 40
        fh.write(f'{ib} {ob}\n')
    fh.write('.e\n')
# truth tables (care-set values, dc = 0) for exact check: 2048 x 40 bits
tt = np.zeros((2048, 40), np.uint8); tt[:L] = delta
np.save(out.replace('.bench', '_tt.npy'), tt)
print('ANDs', sum(1 for l in lines if 'AND(' in l), 'products', t)
