from __future__ import annotations

import importlib.util
import json
import os
import sys
from collections import deque
from pathlib import Path

import numpy as np

ROOT = Path('/home/user/work')
TOOLS = ROOT / 'out/df_mc/tools'
sys.path[:0] = [str(TOOLS), str(ROOT / 'out/candidates/public_clean_cap8s_v3/code/tools')]
from emit_cap8s import (delta_bits, load_words, product_table, check_products,
                        cleanup)

K = int(sys.argv[1]) if len(sys.argv) > 1 else 2
prefix = 'public_decomp' if K < 11 else 'public_lower'
BASE = ROOT / 'bundle/df_compiler/dfcx_decomp' / f'{prefix}{K}.npz'
OUT = ROOT / f'out/zcoord_affine_k{K}/emit_candidate'
OUT.mkdir(parents=True, exist_ok=True)
DEC = np.load(BASE)
Ay, az, By, bz, c = (DEC[x].astype(np.uint8) for x in ('Ay', 'az', 'By', 'bz', 'c'))
search = json.loads((ROOT / f'out/zcoord_affine_k{K}/summary.json').read_text())
best = search['best']['maps'][0]
cols, offset = list(map(int, best['columns'])), int(best['offset'])
M = np.zeros((4, 4), np.uint8)
for j, col in enumerate(cols):
    for i in range(4):
        M[i, j] = (col >> i) & 1

def inv_gf2(a):
    n = a.shape[0]
    aug = np.concatenate([a.copy(), np.eye(n, dtype=np.uint8)], axis=1)
    for j in range(n):
        piv = next(i for i in range(j, n) if aug[i, j])
        aug[[j, piv]] = aug[[piv, j]]
        for i in range(n):
            if i != j and aug[i, j]: aug[i] ^= aug[j]
    return aug[:, n:]

def cnot_path(target):
    start = (1, 2, 4, 8)
    target = tuple(sum(int(target[i, j]) << j for j in range(4)) for i in range(4))
    # State is the tuple of output rows. Each directed CNOT applies one row XOR.
    # BFS over GL(4,2) gives a short exact CNOT network.
    q = deque([start]); parent = {start: None}
    while q:
        s = q.popleft()
        if s == target: break
        for control in range(4):
            for targ in range(4):
                if targ == control: continue
                v = list(s); v[targ] ^= v[control]; v = tuple(v)
                if v not in parent:
                    parent[v] = (s, (control, targ)); q.append(v)
    if target not in parent: raise RuntimeError('CNOT synthesis failed')
    path = []
    s = target
    while parent[s] is not None:
        p, gate = parent[s]; path.append(gate); s = p
    return list(reversed(path))

N = inv_gf2(M)
off_vec = np.array([(offset >> i) & 1 for i in range(4)], np.uint8)
b = ((N.astype(np.int64) @ off_vec.astype(np.int64)) & 1).astype(np.uint8)
ops = cnot_path(N)
assert np.array_equal((N.astype(np.int64) @ M.astype(np.int64)) & 1, np.eye(4, dtype=np.uint8))

idx = np.array([np.bitwise_xor.reduce([int(cols[j]) for j in range(4) if (z >> j) & 1] or [0]) ^ offset
                for z in range(16)], np.int64)
words_path = ROOT / 'out/candidates/public_clean_cap8s_v3/submission.npz'
words = load_words(words_path)
d0 = delta_bits(words, K)
P0 = product_table(Ay, az, By, bz)
Pc0 = ((P0.T.astype(np.int64) @ c.astype(np.int64)) & 1).astype(np.uint8)
R0 = d0 ^ Pc0[:len(d0)]
F = np.array([R0[16*y] for y in range(77)], np.uint8)
G = (R0[:16] ^ R0[0]).astype(np.uint8)
full = Pc0 ^ np.stack([F[y] ^ G[z] for y in range(77) for z in range(16)])
assert np.array_equal(full[:len(d0)], d0)
d2_full = full.reshape(77, 16, 40)[:, idx, :].reshape(77 * 16, 40)
d2 = d2_full[:len(d0)]
az2, bz2 = az[:, idx], bz[:, idx]
assert check_products(d2, Ay, az2, By, bz2, c)
np.savez(OUT / 'decomp.npz', Ay=Ay, az=az2, By=By, bz=bz2, c=c)

# The compiler's clean phase plan, forced to the exact four-phase 13-compute optimum.
price = json.loads((ROOT / f'out/zcoord_affine_k{K}/exact_price.json').read_text())
plan = {'phases': price['phase_costs']['4']['phases']}
(OUT / 'plan.json').write_text(json.dumps(plan, indent=2) + '\n')

# Make an isolated compiler copy with an affine address conjugation around the loader.
src = (TOOLS / 'emit_cap8s.py').read_text()
src = src.replace("sys.path.insert(0, '/home/user/work/out/df_mc/tools')",
                  "sys.path.insert(0, '/home/user/work/out/df_mc/tools')\nADDR_CNOTS = " + repr(ops) + "\nADDR_XBITS = " + repr([i for i, v in enumerate(b) if v]) + "\n")
marker = "    n_ccx = 0\n    # y-basis"
replacement = "    # Conjugate the low address coordinates by z' = N z XOR b.\n    for control, target in ADDR_CNOTS:\n        bld.cx(sel[control], sel[target])\n    for bit in ADDR_XBITS:\n        bld.x(sel[bit])\n    n_ccx = 0\n    # y-basis"
assert marker in src
src = src.replace(marker, replacement, 1)
marker2 = "    circ = bld.finish_circuit()\n    stats = {'t': t"
replacement2 = "    # Undo z' = N z XOR b, preserving the external address register.\n    for bit in ADDR_XBITS:\n        bld.x(sel[bit])\n    for control, target in reversed(ADDR_CNOTS):\n        bld.cx(sel[control], sel[target])\n    circ = bld.finish_circuit()\n    stats = {'t': t"
assert marker2 in src
src = src.replace(marker2, replacement2, 1)
modpath = OUT / 'emit_cap8s_zcoord.py'
modpath.write_text(src)
spec = importlib.util.spec_from_file_location('emit_cap8s_zcoord', modpath)
mod = importlib.util.module_from_spec(spec); sys.modules[spec.name] = mod; spec.loader.exec_module(mod)

# The conjugated compiler sees delta in z' coordinates; final validation is against original delta.
delta_internal = d2
Ay2, az2c, By2, bz2c, c2, freeconst, rep = cleanup(Ay, az2, By, bz2, c)
assert check_products(delta_internal, Ay2, az2c, By2, bz2c, c2)
os.environ['PLAN_IN'] = str(OUT / 'plan.json')
circ, stats = mod.build_circuit(delta_internal, Ay2, az2c, By2, bz2c, c2, freeconst)
check = mod.verify_emitted(circ, d0)
out_kmb = OUT / f'angle_k_{K}.kmb'
circ.to_file(out_kmb, format='kmb')
stats.update({'k': K, 'cleanup': rep, 'address_linear_map_N_rows': [int(x) for x in np.sum(N * (1 << np.arange(4)[None, :]), axis=1)],
              'address_offset_internal': [int(x) for x in b], 'cnot_ops': ops,
              'internal_delta_selfcheck': 'PASS', 'external_delta_full_grid_check': 'PASS',
              'verify': check, 'out': str(out_kmb)})
(OUT / 'build_stats.json').write_text(json.dumps(stats, indent=2) + '\n')
print(json.dumps(stats, indent=2))
