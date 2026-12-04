"""Native numpy/torch tools for the dfthcsos refit with the tree, angle words and loaders fixed.
Uses the official verifier's own metric code (dfthcsos.scoreinfra) for every reported number."""
import sys, types, os, json, time
import numpy as np
COMP = '/Users/cubres/Documents/Neurogolf/research/claude_final_push_20261102/sprint7/quantum/refit/comp'
sys.path[:0] = [COMP + '/verifiers']
from dfthcsos.scoreinfra import dfthc_math as dm
from dfthcsos.scoreinfra import reference as rf
E_GAP_FLOOR = 3.914898
BROT = int(os.environ.get('BROT', '7'))

def native_inputs(params):
    # same as dfthcsos.verify.native_inputs (checked against the official run)
    n = rf.ORBITALS
    S = dm.symmetric_from_lower(params['Hsym_lower'], n)
    beta_1 = float(np.asarray(params['H1_I'])) - 0.5 * float(np.trace(np.asarray(S, dtype=np.float64)))
    return S, beta_1

class Problem:
    def __init__(self, npz_path, cache=None):
        z = np.load(npz_path, allow_pickle=False)
        self.z = {k: z[k] for k in z.files}
        self.words = np.asarray(z['angle_words']).astype(np.int64)
        self.edges = np.asarray(z['tree_edges']).astype(np.int64)
        fs = rf.load_fixed_shifts()
        self.S, self.beta = native_inputs(fs)
        self.S = np.asarray(self.S, dtype=np.float64)
        self.ref = rf.load_reference(rf.check_fcidump())
        self.eta = self.ref['electrons']; self.ecore = float(self.ref['ecore'])
        self.Eup = rf.UPPER_ENERGY
        N = rf.ORBITALS; self.N = N
        u_all = dm.reconstruct_u_vectors(self.words / (1 << (BROT - 1)), self.edges)
        u_all = u_all / np.linalg.norm(u_all, axis=1, keepdims=True)
        R, B, C = self.z['W'].shape; self.R, self.B, self.C = R, B, C
        self.v1 = u_all[:N]
        u = u_all[N:].reshape(R, B, N)
        self.u = u / np.linalg.norm(u, axis=2)[:, :, None]
        if os.environ.get('UCONT'):   # study only: unquantized two-body vectors from the npz factor U
            U = self.z['U'].astype(np.float64); U = U / np.linalg.norm(U, axis=2)[:, :, None]
            sgn = np.sign(np.einsum('rbn,rbn->rb', U, self.u)); print('UCONT: mean |cos| between decoded and factor rows', float(np.abs(np.einsum('rbn,rbn->rb', U, self.u)).mean()), 'min', float(np.abs(np.einsum('rbn,rbn->rb', U, self.u)).min()))
            self.u = U
            self.u_all_cont = np.vstack([self.v1, U.reshape(-1, N)])
        oei = np.asarray(self.ref['oei'], dtype=np.float64); tei = np.asarray(self.ref['tei'], dtype=np.float64)
        self.h1thc = oei - 0.5 * np.einsum('prrq->pq', tei)
        self.A = self.h1thc - 0.5 * self.eta * self.S + self.beta * np.eye(N)
        T = tei.copy(); d = np.arange(N)
        T[:, :, d, d] += 0.5 * self.S[:, :, None]
        T[d, d, :, :] += 0.5 * self.S[None, :, :]
        self.T = T.reshape(N * N, N * N)
        # P rows = vec(sym(u u^T)), (R*B, N^2)
        self.P = np.einsum('rbp,rbq->rbpq', self.u, self.u).reshape(R * B, N * N)
        self.G = self.P @ self.P.T

    def official(self, w, hB):
        """w = file 'W' (lowercase weights), hB = file 'H2_I' (= w_B). Native W = hB - sum_b w."""
        H = hB - np.sum(w, axis=1)
        if os.environ.get('UCONT'):
            return dm.evaluate_dfthc_vectors(self.u_all_cont, w, H, self.S, self.beta, self.ref, energy_upper=self.Eup)
        return dm.evaluate_dfthc_angle_words(self.words, w, H, self.S, self.beta, self.ref,
                                             brot=BROT, tree_edges=self.edges, energy_upper=self.Eup)

    def residual(self, w):
        """D0 = sum_rc X(x)X - T' at w (full N^2 x N^2), and Q0 = P D0 P^T."""
        R, B, C = w.shape
        M = np.einsum('rbc,rbk->rck', w, self.P.reshape(R, B, -1)).reshape(R * C, -1)
        D = M.T @ M - self.T
        Q = self.P @ D @ self.P.T
        return float(np.sum(D * D)), Q
