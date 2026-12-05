"""Plain double-factorization one-norm of T = tei + (S x I + I x S)/2 (verifier's fixed shift), truncated to Frobenius error <= eps.
Each factor X_k = sqrt(lam_k) V_k; LCU-style norm 1/4 (sum_i |eig_i(X_k)|)^2 (no W offset). Lead bound estimate."""
import sys, numpy as np, torch
sys.path.insert(0, '/workspaces/Quantum1/data/verifiers')
import dfthcsos.verify as DV
inp = DV.load_inputs('/workspaces/dfthc_work/candidates/df_compliant_dfxora_relaxed_isabe29418b6c/submission.npz')
ref = inp.ref; N = ref['orbitals']; S = inp.S
T = np.asarray(ref['tei'], np.float64).copy(); d = np.arange(N)
T[:, :, d, d] += 0.5 * S[:, :, None]; T[d, d, :, :] += 0.5 * S[None, :, :]
M = torch.tensor(T.reshape(N * N, N * N), dtype=torch.float64, device='cuda'); M = 0.5 * (M + M.T)
ev, V = torch.linalg.eigh(M)
ev = ev.cpu().numpy(); V = V.cpu().numpy()
order = np.argsort(-np.abs(ev)); ev = ev[order]; V = V[:, order]
print('neg eigen weight', ev[ev < 0].sum(), 'min', ev.min(), 'max', ev.max())
tail = np.sqrt(np.cumsum((ev ** 2)[::-1])[::-1])  # error if truncating from k on
for eps in (0.02, 0.0185, 0.015):
    k = int(np.argmax(tail <= eps)); 
    lam = 0.0
    for j in range(k):
        X = V[:, j].reshape(N, N); X = 0.5 * (X + X.T)
        e = np.linalg.eigvalsh(X) * np.sqrt(abs(ev[j]))
        lam += 0.25 * np.abs(e).sum() ** 2
    print(f'eps {eps}: rank {k}, DF lambda_h2 (no offsets) {lam:.2f}')
