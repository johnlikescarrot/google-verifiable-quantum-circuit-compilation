"""Check the disjoint-edge commutation family and a representative schedule."""
import json, sys
from pathlib import Path
import numpy as np

ROOT = Path('/home/user/work')
sys.path.insert(0, str(ROOT/'bundle/verifier_dfthc'))
from dfthcsos.verify import load_inputs, evaluate_words
from dfthcsos.scoreinfra.dfthc_math import reconstruct_u_vectors

src = ROOT/'bundle/public_best/dfthcsos/submission.npz'
with np.load(src) as z:
    base = {k: np.array(z[k]) for k in z.files}
words = base['angle_words'].astype(np.int64)
edges = base['tree_edges'].astype(np.int64)
pairs = [(4+5*q, 5+5*q) for q in range(14)]
edge_checks = []
for a, b in pairs:
    ea, eb = set(map(int, edges[a])), set(map(int, edges[b]))
    edge_checks.append({'positions':[a,b], 'edges':[edges[a].tolist(),edges[b].tolist()],
                        'disjoint':not bool(ea & eb)})
assert all(x['disjoint'] for x in edge_checks)

mask = 0x3fff
col = np.arange(75)
perm_edges = edges.copy()
for q, (a,b) in enumerate(pairs):
    if mask & (1 << q):
        col[a], col[b] = col[b], col[a]
        perm_edges[a], perm_edges[b] = perm_edges[b].copy(), perm_edges[a].copy()
perm_words = words[:, col]
u0 = reconstruct_u_vectors(words / 128.0, edges)
u1 = reconstruct_u_vectors(perm_words / 128.0, perm_edges)
max_abs = float(np.max(np.abs(u0-u1)))
bitwise_equal = bool(np.array_equal(u0, u1))
assert max_abs < 1e-14
base_inputs = load_inputs(base)
m0 = evaluate_words(base_inputs, words, edges, int(base['brot']))
m1 = evaluate_words(base_inputs, perm_words, perm_edges, int(base['brot']))
diffs = {k:float(m1[k])-float(m0[k]) for k in m0 if isinstance(m0[k],(int,float,np.integer,np.floating))}
assert all(abs(v)<1e-9 for v in diffs.values())
dest = ROOT/'out'/'colswap_candidates'
dest.mkdir(exist_ok=True)
np.savez_compressed(dest/'mask_16383.npz', words=perm_words, tree_edges=perm_edges,
                    mask=np.int32(mask), column_permutation=col)
result = {'boundary_pairs':edge_checks,'tested_mask':mask,'max_abs_vector_difference':max_abs,
          'decoded_vectors_bitwise_equal':bitwise_equal,'official_metric_differences':diffs,
          'schedule_file':str(dest/'mask_16383.npz')}
(ROOT/'out'/'colswap_semantic_check.json').write_text(json.dumps(result,indent=2))
print(json.dumps(result,indent=2))
