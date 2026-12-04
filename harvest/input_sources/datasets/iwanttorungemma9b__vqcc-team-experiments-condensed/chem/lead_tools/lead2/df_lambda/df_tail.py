import sys, numpy as np, torch
sys.path.insert(0, '/workspaces/Quantum1/data/verifiers')
import dfthcsos.verify as DV
inp = DV.load_inputs('/workspaces/dfthc_work/candidates/df_compliant_dfxora_relaxed_isabe29418b6c/submission.npz')
ref = inp.ref; N = ref['orbitals']; S = inp.S
T = np.asarray(ref['tei'], np.float64).copy(); d = np.arange(N)
T[:, :, d, d] += 0.5 * S[:, :, None]; T[d, d, :, :] += 0.5 * S[None, :, :]
M = torch.tensor(T.reshape(N * N, N * N), dtype=torch.float64, device='cuda'); M = 0.5 * (M + M.T)
ev = torch.linalg.eigvalsh(M).cpu().numpy(); ev = ev[np.argsort(-np.abs(ev))]
tail = np.sqrt(np.cumsum((ev ** 2)[::-1])[::-1])
for k in [200, 220, 240, 250, 260, 264, 270, 280, 288, 290, 294, 300, 304, 308, 320, 336, 352]:
    print(f'factors {k}: min error_2 (Eckart-Young) {tail[k]:.5f}')
np.save('tei_shift_eigs.npy', ev)
