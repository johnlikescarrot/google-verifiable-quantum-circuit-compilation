"""Step 1a: min over w of error_2 at C=43 (and C=44 reference) at the public (fixed) vectors; several inits."""
from core import *

pub = load_pub()
words = pub['angle_words']; te = pub['tree_edges']; brot = int(pub['brot'])
R, B, C0 = pub['W'].shape
U = decode(words, te, brot)
U2 = U[76:]
t = time.time()
model = E2Model(U2)
print('model init', round(time.time() - t, 1), 's', flush=True)
w0 = pub['W']
print('e2 at public w (C=44):', math.sqrt(model.e2sq(w0)), flush=True)
res = {}
for C in [44, 43, 42]:
    best = None
    inits = {'rankC': rankC_init(model, w0, C)}
    if C < C0:
        # drop the copy with smallest column norm (in M metric) per group, alternative init
        wd = np.zeros((R, B, C))
        for r in range(R):
            nrm = np.array([w0[r][:, c] @ model.M[r*B:(r+1)*B, r*B:(r+1)*B] @ w0[r][:, c] for c in range(C0)])
            keep = np.argsort(nrm)[::-1][:C]
            wd[r] = w0[r][:, keep]
        inits['drop'] = wd
    else:
        inits['pub'] = w0[:, :, :C].copy()
    for name, wi in inits.items():
        e2, w = min_e2_w(model, R, B, wi, iters=4, log=print)
        print(f'C={C} init={name} min e2={e2:.9f}', flush=True)
        if best is None or e2 < best[0]:
            best = (e2, w, name)
    res[C] = best[0]
    np.save(os.path.join(SCR, f'w_e2min_C{C}.npy'), best[1])
print(json.dumps(res))
