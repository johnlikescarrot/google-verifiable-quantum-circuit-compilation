# Extracted from vqcc-lb-33-62344-slack-step-kink-audit.ipynb

# %% [markdown] (cell 0)
# # VQCC | LB 33.62344 | Slack Step + Kink Audit
# 
# **What this notebook is.** It ships the best public portfolio of 4 December 2026 (public LB **33.62344**; the 17 circuit files byte for byte), re-checks it with the three unmodified official verifiers, applies our slack step to its weights (shipped only if the official verifier confirms a lower cost), and keeps our measured audits of where cheap headroom is *not*.
# 
# **What is not ours.** None of the 18 circuit files is ours. They are the public work of the authors listed in [Credits](#credits): Aaron Flouro's Apache-2.0 bundle (the chemistry table and 15 loaders, and the invsqrt `19ac00a3` built on Elias T.-H. Shieh's and maoxin123's design), goodpjw2008's refit of those weights, and Konrad's DQI selector on Tony Li's decoder. The archive is taken unchanged from goodpjw2008's notebook *QCC | Shorter Chemistry Loaders | LB 33.62285* (version 50). Thank you all.
# 
# **What is ours.** The weight improvement and the five audits below, their code and their numbers:
# 
# | # | Experiment (ours) | Result |
# |---|---|---|
# | ★ | **Spend the safety slack** of a weight table, with every candidate checked by the official metric code | On ozertuu's `a15f8e88` (gates 1·10⁻⁶ short of their limits): λ_eff −1.84 ppm, public **33.62317** (our version 7, best public at the time); goodpjw2008 built on it the same day. The table shipped now (`27ee56ef`) sits about 4·10⁻¹¹ from every gate: no slack left |
# | 1 | Exact-gradient augmented-Lagrangian refit, exact gauge search (1b) and projected descent on the kink surface (1c) | On the shipped table: no feasible step from the augmented Lagrangian, no free Λ₂ from the gauge, and on goodpjw2008's kink surface (one eigenvalue of h₁' held at zero) one step of 5·10⁻¹² and then nothing: the table is a stationary point there up to rounding |
# | 2 | Rank budget `C`: one copy fewer cuts the chemistry cost by about 0.6 % (≈ +0.066 LB) without touching a circuit | On the 2 December tables C 46→45 was infeasible (best error_2 0.02035). Aaron Flouro's new table **already uses C = 45**; one more step (C = 44) is infeasible again: best error_2 ≈ 0.02055 > 0.020 |
# | 3 | Bit-packed simulation of the invsqrt over **all 3,133,452 inputs**: dead, implied, linear-replaceable and rare-input Toffolis | **0** removable Toffolis; all 67 rare-input deletions / CX swaps fail |
# | 4 | Phase-margin audit of the invsqrt (the margin sets the rotation cost) | 28 inputs tie (within 1 ppm) at the minimum margin: the 33 angles are already minimax-balanced |
# | 5 | Dynamic qubit liveness of the 900-qubit DQI (a qubit is worth ≈ +0.025 LB there, since cost ∝ Q²) | Peak stays **900** for 4.3 M of 132 M operations: no free qubit |
# 
# The score of this version therefore **equals** the best public score: on the shipped table our slack step, gauge sweep, kink-surface descent and zero-activation check all find nothing. Everything below runs on a Kaggle CPU in about an hour.

# %% [markdown] (cell 1)
# ## 0. What moved at the top (analysis of the leading public notebooks, 2–3 December)
# 
# **4 December, morning: 33.62344.** goodpjw2008's version 4 starts from prvsiyan's refit of their version-3 table and adds an **OWL-QN step on the exact one-norm** (orthant-wise L-BFGS), which can set weights exactly to zero: λ_eff **46.861527872**, chemistry cost **244,296,642.64**, public **33.62344** (ozertuu, Mizero Lucky Gall and Areeb Ali ship the same table `27ee56ef`; the 17 circuit files are unchanged). Our checks on it: no slack (every gate about 4·10⁻¹¹ from its limit); kink surface converged (Audit 1c). We also tested its **zero pattern** offline. Without the zero-eigenvalue constraint, 4,619 of the 11,024 zero weights look as if they should become nonzero. With the eigenvalue of h₁' held at zero, as on the surface the table lives on, only 2 do, and a descent that may activate them finds no improving step. The OWL-QN table is optimal including its zeros.
# 
# **4 December, night: 33.62341 and 33.62343.** goodpjw2008's version 3 alternates exact Givens gauge sweeps (every gate and every eigenvalue of h₁' unchanged) with the eigenvalue-held continuation: λ_eff 46.861665172 → 46.861619171, public 33.62341 (Mizero Lucky Gall, kozykappa and Areeb Ali ship the same score). ozertuu's newest table `e7e71e75` goes further: λ_eff **46.861532731**, chemistry cost **244,296,667.97**, public **33.62343**, with the same 17 circuit files; it is the table we ship. Our checks on it: a little slack is left (error_1 4·10⁻⁹, error_2 8·10⁻¹⁰ and E_gap 5·10⁻¹⁰ from their limits), worth about 0.0006 ppm; the pairwise gauge sweep finds nothing; and the kink surface is converged (Audit 1c).
# 
# **3 December, evening: 33.62340.** goodpjw2008's new notebook *Past the One-Norm Kink* refits the bundle's weights through the kinks of the one-norm inside λ_eff. Version 1 starts from manwithacat's refit with the slack spent as in our version 7 and reaches 33.62335. Version 2 holds the eigenvalue of h₁' that reached zero as an equality constraint: λ_eff **46.861665172**, chemistry cost **244,297,358.41**, public **33.62340** (ozertuu ships the same table, `6397f39e`). The circuits are unchanged. Our checks on that table: no slack left, and its kink surface is exhausted (Audit 1c: a single step worth 5·10⁻¹², then none).
# 
# **3 December, afternoon: our 33.62317.** Our version 7 spent the safety slack of ozertuu's table (below) and held the best public score until goodpjw2008's version 1.
# 
# **3 December, later: ozertuu 33.62315.** ozertuu refit the bundle's weights again (`a15f8e88`, same words, W changed by 0.12 %): λ_eff 46.863982856 → **46.862715071** (−27 ppm), chemistry cost 244,302,831.70, with the same 17 circuit files. The table keeps a safety slack (error gates at 0.020 − 1·10⁻⁶, E_gap at floor + 1·10⁻⁵); our contribution below spends it.
# 
# **3 December: the board jumped by +0.22.** Aaron Flouro released his team's 33.62172 submission as an Apache-2.0 bundle (`aaronflouro/vqcc-33-62172-bundle`). It brings a new chemistry table with its own loaders, **3,225 Toffolis per pass instead of 3,304** (T 12,872 instead of 13,108, Q 405), at λ_eff 46.865644. The chemistry cost falls from 249,034,435.52 to 244,318,102.78 (−1.9 %). It also brings an invsqrt `19ac00a3` (60,127.79, 1,433.25 Toffolis per shot: Elias T.-H. Shieh's edits re-implemented plus their own edit). goodpjw2008 (v49–v50) put Konrad's DQI `3fb3bafb` on it and refit the weights with channel-gauge rotations, SQP and Newton-CG: λ_eff **46.863982856**, chemistry cost **244,309,440.86**, public **33.62285** (ozertuu ships the same score). Kozykappa and Mizero Lucky Gall published the bundle with minor variants (33.6225).
# 
# Our checks on goodpjw2008's v50 table: the augmented-Lagrangian refit (Audit 1) finds no feasible step, and the exact Givens gauge sweep (Audit 1b) finds no free Λ₂. The +0.22 came from shorter loaders, i.e. from new circuits, exactly where our audits said the remaining headroom was; the last +0.0003 (ozertuu) and our +0.00002 come from the weights.
# 
# Earlier steps (2 December), for the record:
# 
# | Notebook | Public LB | What changed against the 33.40543 set |
# |---|---:|---|
# | goodpjw2008, *Shorter Chemistry Loaders* v47 | 33.40544 | **Chemistry only.** A descent over *live* angle words of batches 3 and 4; loaders 3, 4 and 5 re-solved with the same Toffoli counts (T stays 13,108, Q 405); weights refit. λ_eff 46.910581858 → **46.910535422** (−0.99 ppm), chemistry cost 249,036,082.33 → 249,035,835.82 |
# | ozertuu, *SOTA Apex* v78 | 33.40550 | **Chemistry weights only** (`0f045997`, on the version-46 words): λ_eff 46.910581858 → **46.910317358** (−5.6 ppm). We compared it with the version-46 table: the PSD rank matrices M_ρ = Σ_c w_ρc w_ρcᵀ move by only 0.05–0.2 %, but W moves by 5 % (470 zeros become nonzero, 899 nonzeros become zero). It is a **different local optimum**, reached by a large gauge-plus-refit move that a local optimiser started at the old table cannot make (Audit 1 and 1b below) |
# | goodpjw2008, *Shorter Chemistry Loaders* v48 | **33.40551** | ozertuu's table refit onto the version-47 words: λ_eff **46.910271650**, chemistry cost 249,034,435.52. invsqrt `b05cce12` = Elias T.-H. Shieh's `4c903fac` with one pair of commuting CX gates swapped (same circuit, same cost up to the shot draw, 60,145.76): a new draw of the board's shots, worth +0.00001 on the public board and nothing on the private one |
# | kozykappa, *Apex + 48 Dead Toffolis Audit* | 33.4055 | ozertuu's files unchanged; an all-input audit finds 48 Toffolis of the invsqrt that never run (they are already free, since only executed Toffolis are counted), in line with our Audit 3 |
# | DQI `3fb3bafb` | — | Unchanged since 1 December |
# 
# Reading: the public frontier now moves by about 1 ppm of one task per step, i.e. +0.00001 on the board. Our Audit 1 below is re-run on the **new** weights, and the new Audit 1b asks whether ozertuu's kind of move can be repeated cheaply. Locally the slack left is ≤ 0.02 ppm of λ_eff, and the gauge search finds nothing, so a further visible gain needs either a global re-optimisation of the table or new words and loaders. The private teams at the top of the board (35.08) are about 5 % cheaper overall, which no recent public step approaches.

# %% [markdown] (cell 2)
# ## 1. The portfolio, checked by SHA-256
# 
# The archive is found among the notebook inputs by the SHA-256 of every member, never by file name.

# %% [code] (cell 3)
import hashlib, io, json, math, os, shutil, subprocess, sys, time, zipfile
from pathlib import Path
import numpy as np
import matplotlib.pyplot as plt

T0 = time.time()
def stamp(msg):
    print(f'[{(time.time() - T0) / 60:5.1f} min] {msg}', flush=True)

INPUT = os.environ.get('VQCC_INPUT', '/kaggle/input')
WORK = Path(os.environ.get('VQCC_WORK', '/kaggle/working')); WORK.mkdir(exist_ok=True)
TMP = Path(os.environ.get('VQCC_TMP', '/tmp/vqcc')); TMP.mkdir(exist_ok=True)
VERIFY = next(Path(r) / 'verify.py' for r, _, f in os.walk(INPUT, followlinks=True)
              if Path(r).parts[-2:] == ('verifiers', 'dfthcsos') and 'verify.py' in f)
COMP = VERIFY.parents[2]
VERIFIERS = COMP / 'verifiers'
sys.path[:0] = [str(COMP / 'kickmix'), str(VERIFIERS)]
import kickmix as km

PINS = {
    'invsqrt.kmb': '19ac00a3612d1d20489b842bd9b4796d2a7f8e174d67fe924612db7b58aca7e1',
    'dqi.kmb': '3fb3bafb43fe78f55c2d3f8b8ca996dd20738f177992cef3fca227b481ffcc0f',
    'dfthcsos/angle_k_0.kmb': 'f5edd89038c4a6a7871c1fe86ff33242e147ad1b2a840758e503f27c6c7de7ea',
    'dfthcsos/angle_k_1.kmb': '0022d6b17fa7d8d0189194926e2d602ae2a14f4ce13fe41086969822d878b0b5',
    'dfthcsos/angle_k_2.kmb': 'e6b62ad9444b7f0a16e2e76d1f79961ed1b8a78ab8c4ff5fc85902bffa5e3107',
    'dfthcsos/angle_k_3.kmb': '6621eac21cddfff6b4e86e788a9e8feef1c59b2760df5e3a7b14a4f5aa3f10c1',
    'dfthcsos/angle_k_4.kmb': '15a2330bf1c0cc04a708c3f01c909ff63eb5841fed7e73b83d59163052b155a2',
    'dfthcsos/angle_k_5.kmb': '7807ab5702bc1f41444e355cebcd41abf7a28ac7f5ae3d1213775f5b2ccb2373',
    'dfthcsos/angle_k_6.kmb': '29bf1b51036385e7d99ed81113912c29630f2aff7c8afeefec4fdf1a93f5ed9a',
    'dfthcsos/angle_k_7.kmb': 'b7724a543b5c462f8287d6fa9e1ec2e77ddd0806ef341aaeb15bb1b556e3a4cf',
    'dfthcsos/angle_k_8.kmb': '7d534d5933291ba6d32cc2972b9f50f45d8b6b590f6ee0498781b9879812a03b',
    'dfthcsos/angle_k_9.kmb': '9d40a82c915fffaefa8ea27ec80958451f560897d5f9a389d5da268add4ce176',
    'dfthcsos/angle_k_10.kmb': '4ad6d88632e14af9146c3e895b52f54646a4b89c02567b4a5e1e26dd4ca0e4a2',
    'dfthcsos/angle_k_11.kmb': '3ace884bffd5159058789b58301950bccda4235952a6b88499995d44c7272c7f',
    'dfthcsos/angle_k_12.kmb': '21c479b4f8dbd4cd1fac4c8bc67b1b600207e06eefe6947eef06b76bd1b7445e',
    'dfthcsos/angle_k_13.kmb': '88502ccdbb2195003a6440a5f906e8293270a0875954212d7469362086060e15',
    'dfthcsos/angle_k_14.kmb': '0c795ad2435783b5279f2bbc912b6a6b58358a8067d9738f11fed8b6ad8866c4',
    'dfthcsos/submission.npz': '27ee56ef73830f650df811f3a1883270337d6b8cb9c0c2c0617dbb3b7bf2fb40',
}

def member_hashes(path):
    out = {}
    with zipfile.ZipFile(path) as z:
        for name in z.namelist():
            h = hashlib.sha256()
            with z.open(name) as f:
                for chunk in iter(lambda: f.read(1 << 24), b''):
                    h.update(chunk)
            out[name] = h.hexdigest()
    return out

SOURCE = None
for root, _, files in os.walk(INPUT, followlinks=True):
    if 'submission.zip' in files:
        p = Path(root) / 'submission.zip'
        if member_hashes(p) == PINS:
            SOURCE = p; break
assert SOURCE is not None, 'pinned archive not found among the inputs'
stamp(f'archive {SOURCE} : all 18 members match their pinned SHA-256')
FILES = TMP / 'files'
with zipfile.ZipFile(SOURCE) as z:
    z.extractall(FILES)
for name, h in PINS.items():
    print(f'  {h[:8]}  {name}')

# %% [markdown] (cell 4)
# ## 2. The official verifiers, unmodified
# 
# Chemistry (deterministic), invsqrt (every one of the 3,133,452 inputs, 64 shots each) and DQI (102,400 shots at its default salt). The leaderboard score is the geometric mean of reference cost / cost.

# %% [code] (cell 5)
REF_COST = {'invsqrt': 2076774.233715282, 'dqi': 24439463583672.93, 'dfthcsos': 3355599588.3155365}
ENV = dict(os.environ, PYTHONPATH=os.pathsep.join([str(COMP / 'kickmix'), str(VERIFIERS)]))

def run_verifier(args, timeout=5400):
    r = subprocess.run([sys.executable] + args, cwd=VERIFIERS, env=ENV, capture_output=True, text=True, timeout=timeout)
    out = r.stdout
    return json.loads(out[out.index('{'):])

VER = {}
VER['dfthcsos'] = run_verifier(['dfthcsos/verify.py', str(FILES / 'dfthcsos')])
stamp(f"dfthcsos {VER['dfthcsos']['status']} cost {VER['dfthcsos']['score']:,.2f} lambda_eff {VER['dfthcsos']['lambda_eff']:.9f}")
VER['invsqrt'] = run_verifier(['invsqrt/verify_submission_invsqrt.py', str(FILES / 'invsqrt.kmb')])
stamp(f"invsqrt {VER['invsqrt']['status']} cost {VER['invsqrt']['score']:,.4f} Toffolis/shot {VER['invsqrt']['toffoli_count']:.4f}")
VER['dqi'] = run_verifier(['dqi/verify_submission_dqi.py', str(FILES / 'dqi.kmb')])
stamp(f"dqi {VER['dqi']['status']} cost {VER['dqi']['score']:,.2f} failed shots {VER['dqi']['value_errors'] + VER['dqi']['phase_errors']}")
assert all(v['status'] == 'PASS' for v in VER.values())
ratios = {t: REF_COST[t] / VER[t]['score'] for t in REF_COST}
GM = math.prod(ratios.values()) ** (1 / 3)
for t, r in ratios.items():
    print(f'  {t:9s} cost {VER[t]["score"]:>22,.2f}   reference/cost {r:9.5f}')
print(f'  geometric mean at the verifiers\' default salt: {GM:.6f}')
print('  (the board draws the DQI shots with its own salt; these exact bytes scored 33.62285 on the public board)')

# %% [markdown] (cell 6)
# ## 3. Audit 1 (ours): are the chemistry weights done?
# 
# With the 91,425 angle words fixed, the chemistry cost moves only through λ_eff = √(E_gap (2Λ − E_gap)). All three accuracy gates are active in the public table (error_1, error_2 at 0.02 − 4·10⁻¹¹, E_gap at its floor + 2·10⁻¹¹), so any gain must slide along the constraint surface.
# 
# We wrote the problem in closed form so that it costs milliseconds per evaluation:
# 
# * error_2² = ‖T‖² − 2 Σ_ℓ x_ℓᵀ T x_ℓ + Σ_ℓm (x_ℓᵀ x_m)² with x_ℓ = Σ_b w_bℓ vec(u_b u_bᵀ): only 1,143 × 1,143 Gram matrices are needed (no 76⁴ tensor in the loop), and it is evaluated as *base + exact difference* to avoid cancellation;
# * error_1, Λ₁ and E_gap through one 76 × 76 eigendecomposition, with first-order eigen-perturbation gradients;
# * Λ₂ (an L1 norm) through split variables w = p − n, p, n ≥ 0, so L-BFGS-B sees a smooth problem.
# 
# An augmented Lagrangian then minimises λ_eff² under the three constraints. The gradients are checked against central finite differences first.

# %% [code] (cell 7)
from scipy.optimize import linear_sum_assignment, minimize
from dfthcsos.verify import load_inputs, evaluate_words, E_GAP_FLOOR, heuristic_costs
from dfthcsos.scoreinfra.dfthc_math import reconstruct_u_vectors


class Chem:
    def __init__(self, npz, brot=7):
        self.inp = inp = load_inputs(npz)
        z = np.load(npz); self.z = {k: z[k] for k in z.files}
        self.words, self.edges, self.brot = self.z['angle_words'], self.z['tree_edges'], brot
        ref = inp.ref; N = inp.num_orbitals; self.N = N
        self.R, self.B, self.C = inp.w.shape
        self.eta = int(ref['electrons'])
        vec = reconstruct_u_vectors(self.words / 2 ** (brot - 1), self.edges)
        vec /= np.linalg.norm(vec, axis=1, keepdims=True)
        self.V1, self.U2 = vec[:N], vec[N:]
        tei = ref['tei']
        h1_thc = ref['oei'] - 0.5 * np.einsum('prrq->pq', tei)
        self.H0 = h1_thc - 0.5 * self.eta * inp.S + inp.beta_1 * np.eye(N)
        self.const_gap = inp.energy_upper - (ref['ecore'] - self.eta * inp.beta_1)
        P = np.einsum('ap,aq->apq', self.U2, self.U2).reshape(-1, N * N)
        A = P @ (tei.reshape(N * N, N * N) @ P.T)
        s = np.einsum('ap,pq,aq->a', self.U2, inp.S, self.U2)
        A += 0.5 * (s[:, None] + s[None, :])
        B = self.B
        self.A = [A[r * B:(r + 1) * B, r * B:(r + 1) * B].copy() for r in range(self.R)]
        self.K = (self.U2 @ self.U2.T) ** 2
        self.base = evaluate_words(inp, self.words, self.edges, brot)
        self.w0, self.WB0 = inp.w.copy(), np.asarray(self.z['H2_I'], float).copy()
        self.e2sq0 = self.base['error_2'] ** 2
        self.G0, self.Aq0 = self.gram(self.w0), self.aquad(self.w0)
        self.T2 = self.e2sq0 + 2 * self.Aq0.sum() - np.sum(self.G0 ** 2)   # ||T||^2

    def omega(self, w):
        R, B, C = w.shape
        Om = np.zeros((R * B, R * C))
        for r in range(R):
            Om[r * B:(r + 1) * B, r * C:(r + 1) * C] = w[r]
        return Om

    def gram(self, w):
        Om = self.omega(w); return Om.T @ self.K @ Om

    def aquad(self, w):
        return np.array([np.einsum('bc,bd,dc->c', w[r], self.A[r], w[r]) for r in range(w.shape[0])])

    def e2sq_grad(self, w):
        """error_2^2 for any rank budget C (w of shape (R', B, C')) and its gradient."""
        R, B, C = w.shape
        Om = self.omega(w); G = Om.T @ self.K @ Om
        val = self.T2 - 2 * self.aquad(w).sum() + np.sum(G ** 2)
        KOG = self.K[:R * B, :R * B] @ Om @ G
        g = np.empty_like(w)
        for r in range(R):
            g[r] = -4 * self.A[r] @ w[r] + 4 * KOG[r * B:(r + 1) * B, r * C:(r + 1) * C]
        return val, g

    def evaluate(self, w, WB, aw=None, aWB=None, grad=True):
        R, B, C, U2 = self.R, self.B, self.C, self.U2
        W = WB - w.sum(1)
        alpha = np.einsum('rbc,rc->rb', w, W).reshape(-1)
        h1p = self.H0 - (U2.T * alpha) @ U2
        lam, V = np.linalg.eigh(h1p)
        Lam1, tr = np.abs(lam).sum(), lam.sum()
        aw = np.abs(w) if aw is None else aw
        aWB = np.abs(WB) if aWB is None else aWB
        absw = aw.sum(1) + aWB
        Lam = Lam1 + 0.25 * np.sum(absw ** 2)
        Egap = self.const_gap + (Lam1 - tr) + 0.5 * np.sum(W ** 2)
        f = Egap * (2 * Lam - Egap)
        qi, ii = linear_sum_assignment(-np.abs(self.V1 @ V))
        mlam = np.empty_like(lam); mlam[qi] = lam[ii]
        D = np.einsum('j,jp,jq->pq', mlam, self.V1, self.V1) - h1p
        dw = w - self.w0
        G = self.gram(w)
        dAq = np.array([np.einsum('bc,bd,dc->c', dw[r], self.A[r], dw[r] + 2 * self.w0[r]) for r in range(R)])
        e2sq = self.e2sq0 - 2 * dAq.sum() + np.sum((G - self.G0) * (G + self.G0))
        out = dict(f=f, Lam=Lam, Egap=Egap, e1sq=np.sum(D ** 2), e2sq=e2sq, lam_eff=math.sqrt(f) if f > 0 else float('nan'))
        if not grad:
            return out
        gL1 = -np.einsum('ap,pq,aq->a', U2, (V * np.sign(lam)) @ V.T, U2)
        coef = np.einsum('jp,pq,jq->j', self.V1, D, self.V1)
        Vm = np.empty_like(V); Vm[:, qi] = V[:, ii]
        ge1 = -2 * np.einsum('ap,pq,aq->a', U2, (Vm * coef) @ Vm.T - D, U2)
        def chain(ga, gW_direct):
            ga = ga.reshape(R, B)
            gW = np.einsum('rb,rbc->rc', ga, w) + gW_direct
            return ga[:, :, None] * W[:, None, :] - gW[:, None, :], gW
        zW = np.zeros_like(WB)
        gLam_w, gLam_WB = chain(gL1, zW)
        gEg_w, gEg_WB = chain(gL1 + 1.0, W)
        a, bb = 2 * Lam - 2 * Egap, 2 * Egap
        out['gf'] = (a * gEg_w + bb * gLam_w, a * gEg_WB + bb * gLam_WB)
        out['gf_abs'] = (bb * 0.5 * absw[:, None, :] * np.ones_like(w), bb * 0.5 * absw)
        out['ge1'] = chain(ge1, zW)
        Om = self.omega(w); KOG = self.K @ Om @ G
        ge2 = np.empty_like(w)
        for r in range(R):
            ge2[r] = -4 * self.A[r] @ w[r] + 4 * KOG[r * B:(r + 1) * B, r * C:(r + 1) * C]
        out['ge2'] = (ge2, zW)
        out['gEg'] = (gEg_w, gEg_WB)
        return out


stamp('building the closed-form chemistry model')
CH = Chem(str(FILES / 'dfthcsos' / 'submission.npz'))
base = CH.evaluate(CH.w0, CH.WB0, grad=True)
print('official verifier :', {k: CH.base[k] for k in ('error_1', 'error_2', 'E_gap', 'lambda_eff')})
print('closed form       :', dict(error_1=math.sqrt(base['e1sq']), error_2=math.sqrt(base['e2sq']), E_gap=base['Egap'], lambda_eff=base['lam_eff']))

# central finite-difference check of the gradients
rng = np.random.default_rng(1)
dw = rng.standard_normal(CH.w0.shape) * 1e-9 * (CH.w0 != 0)
dWB = rng.standard_normal(CH.WB0.shape) * 1e-9 * (np.abs(CH.WB0) > 1e-6)
op = CH.evaluate(CH.w0 + dw, CH.WB0 + dWB, grad=False); om = CH.evaluate(CH.w0 - dw, CH.WB0 - dWB, grad=False)
for key, g in [('f', base['gf']), ('e1sq', base['ge1']), ('e2sq', base['ge2']), ('Egap', base['gEg'])]:
    gw, gWB = g
    if key == 'f':
        gw = gw + base['gf_abs'][0] * np.sign(CH.w0); gWB = gWB + base['gf_abs'][1] * np.sign(CH.WB0)
    print(f'  d{key:5s} finite difference {(op[key] - om[key]) / 2:+.6e}   analytic {np.sum(gw * dw) + np.sum(gWB * dWB):+.6e}')

# %% [code] (cell 8)
def al_refit(ch, margin=2e-11, mu=10.0, outer=6, inner=300):
    w, WB = ch.w0.copy(), ch.WB0.copy()
    nw, nWB = w.size, WB.size
    tau2, floor = (0.02 - margin) ** 2, E_GAP_FLOOR + margin
    f0 = ch.evaluate(w, WB, grad=False)['f']
    sf, sc, sg = 1 / (f0 * 1e-6), 1 / (4e-4 * 1e-6), 1 / (E_GAP_FLOOR * 1e-6)
    y = np.zeros(3); hist = []
    def unpack(x):
        return (x[:nw].reshape(w.shape), x[nw:2 * nw].reshape(w.shape),
                x[2 * nw:2 * nw + nWB].reshape(WB.shape), x[2 * nw + nWB:].reshape(WB.shape))
    st = {}
    def phi(x):
        p, n, q, m = unpack(x)
        o = ch.evaluate(p - n, q - m, aw=p + n, aWB=q + m)
        cs = np.array([sc * (o['e1sq'] - tau2), sc * (o['e2sq'] - tau2), sg * (floor - o['Egap'])])
        val = sf * (o['f'] - f0)
        gw, gWB = sf * o['gf'][0], sf * o['gf'][1]
        aw_, aWB_ = sf * o['gf_abs'][0], sf * o['gf_abs'][1]
        for i, (g, s) in enumerate([(o['ge1'], sc), (o['ge2'], sc), (o['gEg'], -sg)]):
            t = cs[i] + y[i] / mu
            if t > 0:
                val += 0.5 * mu * t * t
                gw = gw + mu * t * s * g[0]; gWB = gWB + mu * t * s * g[1]
            val -= 0.5 * y[i] ** 2 / mu
        st['o'], st['cs'] = o, cs
        return val, np.concatenate([(gw + aw_).ravel(), (aw_ - gw).ravel(), (gWB + aWB_).ravel(), (aWB_ - gWB).ravel()])
    x = np.concatenate([np.maximum(w, 0).ravel(), np.maximum(-w, 0).ravel(), np.maximum(WB, 0).ravel(), np.maximum(-WB, 0).ravel()])
    for it in range(outer):
        res = minimize(phi, x, jac=True, method='L-BFGS-B', bounds=[(0, None)] * x.size,
                       options=dict(maxiter=inner, maxcor=30, ftol=1e-15, gtol=1e-12))
        x = res.x; phi(x)
        o, cs = st['o'], st['cs']
        y = np.maximum(0, y + mu * cs)
        hist.append((it, o['lam_eff'], sf * (o['f'] - f0), *cs, res.nit))
        print(f'  outer {it}: lambda_eff {o["lam_eff"]:.10f}  f change {sf * (o["f"] - f0):+.4f} ppm  '
              f'constraint residuals (ppm) {np.round(cs, 4)}  multipliers {np.round(y, 3)}  L-BFGS-B iters {res.nit}')
    p, n, q, m = unpack(x)
    return p - n, q - m, hist, y

stamp('augmented-Lagrangian refit from the public weights')
w1, WB1, HIST, MULT = al_refit(CH)
best = None   # (lambda_eff, t, w, WB, metrics): the lowest lambda_eff that passes the official gates with a 1e-11 margin
for t in [1.0, 0.9, 0.8, 0.7, 0.6, 0.5, 0.4, 0.3, 0.2, 0.1]:
    w_t, WB_t = CH.w0 + t * (w1 - CH.w0), CH.WB0 + t * (WB1 - CH.WB0)
    z = dict(CH.z); z['W'] = w_t; z['H2_I'] = WB_t
    m = evaluate_words(load_inputs(z), CH.words, CH.edges, 7)
    ok = (m['error_1'] <= 0.02 - 1e-11 and m['error_2'] <= 0.02 - 1e-11 and m['E_gap'] > E_GAP_FLOOR + 1e-11
          and m['Lambda'] > 49.0 and m['gap_in_domain'])
    print(f'  step {t:4.2f} toward the refit: official gates pass={ok}  lambda_eff {m["lambda_eff"]:.12f}  (public {CH.base["lambda_eff"]:.12f})')
    if ok and m['lambda_eff'] < CH.base['lambda_eff'] and (best is None or m['lambda_eff'] < best[0]):
        best = (m['lambda_eff'], t, w_t, WB_t, m)
print(f'Multipliers (error_1, error_2, E_gap) = {np.round(MULT, 3)}: error_2 and the E_gap floor are the binding constraints.')
if best is None:
    print('Result: no feasible step lowers lambda_eff -- the public weights sit at a KKT point of the fixed-word problem.')
else:
    rel = 1 - best[0] / CH.base['lambda_eff']
    print(f'Result: a feasible step (t = {best[1]}) lowers lambda_eff to {best[0]:.12f}, a relative gain of {rel:.2e}. '
          f'It is real but far below the 1e-6 that moves the board by 0.00001: the weights are at a KKT point up to noise. '
          f'Section 9 ships it only if the official verifier confirms a lower chemistry cost.')

# %% [markdown] (cell 9)
# ### Audit 1b (ours): can ozertuu's kind of move be found by a gauge search?
# 
# Inside one rank, mixing the C copies by an orthogonal matrix (w_ρ → w_ρ Q, W_ρ → W_ρ Q) leaves M_ρ, Σ_c W_ρc w_ρc and Σ W² unchanged. So error_1, error_2, E_gap and Λ₁ stay **exactly** the same and only the L1 term Λ₂ moves. Any Λ₂ drop is free and feasible. We sweep all 1,035 column pairs of every rank with a fine Givens-angle search. Offline we also tried (i) a Riemannian descent over the full orthogonal group with a smoothed L1 (no gain from the shipped point); (ii) random gauge kicks of size 0.02–0.2 followed by the augmented-Lagrangian refit ("basin hopping": λ_eff ends about 1.5 % *worse*, because the L1 term is very rugged); (iii) swapping whole rank blocks between ozertuu's table and goodpjw2008's version-46 table, which shares the words (every swap breaks error_2 by about 10⁻⁶). The shipped table is a local minimum along all of these directions.

# %% [code] (cell 10)
def lam2_cols(w, W):
    return 0.25 * (np.abs(w).sum(0) + np.abs(W + w.sum(0))) ** 2

def givens_sweep(w, W, ngrid=721):
    w = w.copy(); W = W.copy(); C = w.shape[1]
    grid = np.linspace(-np.pi / 4, np.pi / 4, ngrid); gain = 0.0
    for i in range(C):
        for j in range(i + 1, C):
            a, b = w[:, i], w[:, j]
            c, s = np.cos(grid), np.sin(grid)
            A = np.outer(a, c) + np.outer(b, s); Bn = -np.outer(a, s) + np.outer(b, c)
            WA = W[i] * c + W[j] * s; WBn = -W[i] * s + W[j] * c
            f = 0.25 * ((np.abs(A).sum(0) + np.abs(WA + A.sum(0))) ** 2 + (np.abs(Bn).sum(0) + np.abs(WBn + Bn.sum(0))) ** 2)
            cur = lam2_cols(w[:, [i, j]], W[[i, j]]).sum(); k = int(np.argmin(f))
            if f[k] < cur - 1e-12:
                gain += cur - f[k]
                w[:, i], w[:, j] = A[:, k], Bn[:, k]; W[i], W[j] = WA[k], WBn[k]
    return w, W, gain

stamp('Audit 1b: Givens gauge sweep over all column pairs of all ranks')
W_off = CH.WB0 - CH.w0.sum(1)
GAUGE_GAIN = 0.0
for r in range(CH.R):
    _, _, g = givens_sweep(CH.w0[r], W_off[r]); GAUGE_GAIN += g
print(f'  Lambda_2 = {0.25 * np.sum((np.abs(CH.w0).sum(1) + np.abs(CH.WB0)) ** 2):.6f}; gauge gain found: {GAUGE_GAIN:.3e}')
print('  (a Lambda_2 gain of 0.01 would be worth about 18 ppm of lambda_eff, i.e. +0.0002 on the board)')

# %% [markdown] (cell 11)
# ### Our contribution: spend the safety slack of a weight table (shipped only if the official verifier confirms it)
# 
# **History.** On 3 December ozertuu's table `a15f8e88` (public 33.62315) stopped *short* of the accuracy gates: error_1 and error_2 at 0.020 − 1·10⁻⁶, E_gap at its floor + 1·10⁻⁵. This step spent that slack: λ_eff 46.862715071 → 46.862628693 (−1.84 ppm), and our version 7 scored **33.62317**, the best public score at the time. goodpjw2008 then built on it (*Past the One-Norm Kink*, version 1 "with the slack spent as jinusun did") and went further with a smoothed one-norm refit. The table we ship now is their version 2 (λ_eff 46.861665172, public 33.62340).
# 
# **The step.** Every gate is nearly linear over a step this small. At each step we:
# 
# 1. take the exact gradients of error_1², error_2² and −E_gap (A, 3 × 57k) and of λ_eff² (g) from the closed-form model of Audit 1;
# 2. move by d = Aᵀ(AAᵀ)⁻¹ s − α·P g, where s is the slack left down to a target margin (scaled by a fill factor) and P projects onto the null space of A;
# 3. evaluate the candidate with the official metric code (`evaluate_words`) and keep it only if all gates pass with the target margin and λ_eff is lower.
# 
# We run it on the shipped table (and on ozertuu's `a15f8e88` when that file is among the inputs, to reproduce our 33.62317 step). On the shipped table the gates already sit about 4·10⁻¹¹ from their limits, so we expect no gain there. The run prints what it finds.

# %% [code] (cell 12)
import dataclasses
from dfthcsos.verify import native_inputs

def official_metrics(ch, w, WB):
    params = dict(ch.inp.params); params['W'] = np.asarray(w, float); params['H2_I'] = np.asarray(WB, float)
    w_, W_, S_, b_ = native_inputs(params)
    return evaluate_words(dataclasses.replace(ch.inp, params=params, w=w_, W=W_, S=S_, beta_1=b_), ch.words, ch.edges, 7)

def gates_pass(m, margin):
    return (m['error_1'] <= 0.02 - margin and m['error_2'] <= 0.02 - margin and m['E_gap'] > E_GAP_FLOOR + margin
            and m['Lambda'] > 49.0 and m['gap_in_domain'] and np.isfinite(m['lambda_eff']))

def slack_step(ch, w, WB, margin, fill, alphas):
    o = ch.evaluate(w, WB)
    mask = (w != 0)
    flat = lambda gw, gWB: np.concatenate([(gw * mask).ravel(), gWB.ravel()])
    g = flat(o['gf'][0] + o['gf_abs'][0] * np.sign(w), o['gf'][1] + o['gf_abs'][1] * np.sign(WB))
    A = np.stack([flat(*o['ge1']), flat(*o['ge2']), -flat(*o['gEg'])])
    tau2 = (0.02 - margin) ** 2
    s = fill * np.array([tau2 - o['e1sq'], tau2 - o['e2sq'], o['Egap'] - (E_GAP_FLOOR + margin)])
    AAt = A @ A.T
    base = A.T @ np.linalg.solve(AAt, s)
    Pg = g - A.T @ np.linalg.solve(AAt, A @ g)
    kkt = -np.linalg.solve(AAt, A @ g)
    out = None
    for a in alphas:
        d = base - a * Pg
        w2 = w + d[:w.size].reshape(w.shape); WB2 = WB + d[w.size:].reshape(WB.shape)
        m = official_metrics(ch, w2, WB2)
        if gates_pass(m, margin) and (out is None or m['lambda_eff'] < out[2]['lambda_eff']):
            out = (w2, WB2, m)
    return out, kkt

def spend_slack(ch, label, margins=(1e-8, 1e-9, 2e-10)):
    w, WB = ch.w0.copy(), ch.WB0.copy()
    cur = official_metrics(ch, w, WB); start = cur['lambda_eff']; steps = 0
    print(f'  {label}: lambda_eff {start:.12f}  error_1 {cur["error_1"]:.13f}  error_2 {cur["error_2"]:.13f}  E_gap {cur["E_gap"]:.12f}')
    for margin in margins:
        if not gates_pass(cur, margin):
            continue          # the table is already tighter than this margin: nothing to spend here
        for it in range(25):
            got = None
            for fill in (1.0, 0.7, 0.5, 0.25, 0.1, 0.05):
                res, kkt = slack_step(ch, w, WB, margin, fill, (0.0, 1e-11, 1e-10, 1e-9, 3e-9, 1e-8, 3e-8))
                if res is not None and res[2]['lambda_eff'] < cur['lambda_eff'] - 1e-13:
                    got = res; break
            if got is None:
                break
            w, WB, cur = got; steps += 1
        print(f'    target margin {margin:.0e}: lambda_eff {cur["lambda_eff"]:.12f}  error_1 {cur["error_1"]:.13f}  error_2 {cur["error_2"]:.13f}  E_gap {cur["E_gap"]:.12f}')
    stamp(f'{label}: lambda_eff {start:.12f} -> {cur["lambda_eff"]:.12f} ({(1 - cur["lambda_eff"] / start) * 1e6:.3f} ppm lower, {steps} accepted steps)')
    return w, WB, cur

SLACK = None
w_s, WB_s, m_s = spend_slack(CH, 'shipped table')
if m_s['lambda_eff'] < CH.base['lambda_eff']:
    SLACK = (w_s, WB_s, m_s, CH.z)
OZ_SHA = 'a15f8e887e366f83c5af9d6d2a7ec899d36886a1013111887354b9a43e03309a'
OZ_NPZ = next((Path(r) / 'submission.npz' for r, _, f in os.walk(INPUT, followlinks=True)
               if 'submission.npz' in f and hashlib.sha256((Path(r) / 'submission.npz').read_bytes()).hexdigest() == OZ_SHA), None)
if OZ_NPZ is not None:
    CHO = Chem(str(OZ_NPZ))
    assert np.array_equal(CHO.words, CH.words) and np.array_equal(CHO.edges, CH.edges), 'different words'
    w_o, WB_o, m_o = spend_slack(CHO, "ozertuu's a15f8e88 (our 33.62317 step, reproduced)")
    if m_o['lambda_eff'] < min(CH.base['lambda_eff'], SLACK[2]['lambda_eff'] if SLACK else np.inf):
        SLACK = (w_o, WB_o, m_o, CHO.z)
else:
    print("  ozertuu's a15f8e88 is not among the inputs (the dataset has moved on): reproduction of the 33.62317 step skipped")

# %% [markdown] (cell 13)
# ### Audit 1c (ours): is the shipped table converged on goodpjw2008's kink surface?
# 
# goodpjw2008's version 2 holds one eigenvalue of h₁' at exactly zero (where Λ₁ = Σ|eig| has a kink) as a fourth equality constraint. We take projected-gradient steps on that surface: the three accuracy gates and the zero eigenvalue stay fixed to first order, and only the part of the λ_eff² gradient tangent to all four is followed. Every candidate is checked with the official metric code, at the published 3·10⁻¹¹ margin. If no step (beyond rounding-level ones) lowers λ_eff, the table is a stationary point of the smooth problem on that surface, and the next gain needs a new kink (an eigenvalue or a weight reaching zero), not a better local step.

# %% [code] (cell 14)
def kink_surface_check(ch, margin=3e-11, zero_tol=1e-9, iters=5):
    w, WB = ch.w0.copy(), ch.WB0.copy()
    cur = official_metrics(ch, w, WB); start = cur['lambda_eff']
    R, B, C = w.shape
    for it in range(iters):
        o = ch.evaluate(w, WB)
        W = WB - w.sum(1)
        alpha = np.einsum('rbc,rc->rb', w, W).reshape(-1)
        lam, V = np.linalg.eigh(ch.H0 - (ch.U2.T * alpha) @ ch.U2)
        zero = np.where(np.abs(lam) < zero_tol)[0]
        mask = (w != 0)
        flat = lambda gw, gWB: np.concatenate([(gw * mask).ravel(), gWB.ravel()])
        rows = [flat(*o['ge1']), flat(*o['ge2']), -flat(*o['gEg'])]
        for k in zero:
            ga = (-(ch.U2 @ V[:, k]) ** 2).reshape(R, B)
            gW = np.einsum('rb,rbc->rc', ga, w)
            rows.append(flat(ga[:, :, None] * W[:, None, :] - gW[:, None, :], gW))
        A = np.stack(rows)
        g = flat(o['gf'][0] + o['gf_abs'][0] * np.sign(w), o['gf'][1] + o['gf_abs'][1] * np.sign(WB))
        tau2 = (0.02 - margin) ** 2
        s = np.zeros(len(rows)); s[:3] = [tau2 - o['e1sq'], tau2 - o['e2sq'], o['Egap'] - (E_GAP_FLOOR + margin)]; s[3:] = -lam[zero]
        AAt = A @ A.T
        corr = A.T @ np.linalg.solve(AAt, s); Pg = g - A.T @ np.linalg.solve(AAt, A @ g)
        got = None
        for a in (1e-7, 1e-8, 1e-9, 1e-10, 1e-11, 1e-12, 0.0):
            d = corr - a * Pg
            w2 = w + d[:w.size].reshape(w.shape); WB2 = WB + d[w.size:].reshape(WB.shape)
            m = official_metrics(ch, w2, WB2)
            if gates_pass(m, margin) and m['lambda_eff'] < cur['lambda_eff'] - 1e-13:
                got = (w2, WB2, m); break
        print(f'  step {it}: eigenvalues held at zero {len(zero)}, next smallest |eig| {np.sort(np.abs(lam))[len(zero):len(zero) + 2]}, '
              f'improving step {"found" if got else "none"}')
        if got is None:
            break
        w, WB, cur = got
    stamp(f'kink surface: lambda_eff {start:.12f} -> {cur["lambda_eff"]:.12f} ({(1 - cur["lambda_eff"] / start) * 1e6:.4f} ppm lower)')
    return cur['lambda_eff'] / start - 1

KINK_GAIN = kink_surface_check(CH)

# %% [markdown] (cell 15)
# ## 4. Audit 2 (ours): could the chemistry use a smaller rank budget `C` without new circuits?
# 
# The verifier only reads words for addresses below N + R·B, and `C` (the number of copies X^(ρc)) is just the last axis of `W`. So `C` can change **without touching any of the 15 angle circuits**. The cost model is steep in `C`: every copy removed saves about 78 state-preparation Toffolis. The test below starts from the shipped budget, whatever it is.
# 
# error_2 depends on the weights only through the per-rank PSD matrices M_ρ = Σ_c w_ρc w_ρcᵀ (rank ≤ C). So "is C − 1 enough?" is a rank-constrained PSD fit. We start from the eigen-truncation of each M_ρ and minimise error_2 alone (the most favourable case for feasibility).

# %% [code] (cell 16)
C0 = CH.C                                   # rank budget of the shipped table
RES = VER['dfthcsos']['resources']
T_ANG = RES['angles_toffoli']; Q_ANG_PERS = RES['angles_persistent_qubits']; Q_ANG_TMP = RES['angles_temporary_qubits']
T_SHIP = VER['dfthcsos']['toffoli_count']; Q_SHIP = VER['dfthcsos']['num_qubits']
print(f'  shipped table: C = {C0}, T_total {T_SHIP:,.0f} (angle loaders {T_ANG:,.0f}), Q_total {Q_SHIP}')
rows = []
for C in range(C0 - 3, C0 + 2):
    h = heuristic_costs(76, CH.R, CH.B, C, 7)
    T = T_ANG + h['toffoli']; Q = Q_ANG_PERS + h['persistent_qubits'] + max(h['temporary_qubits'], Q_ANG_TMP)
    rows.append((C, T, Q, T * Q / (T_SHIP * Q_SHIP)))
    print(f'  C={C}: T_total {T:,.0f}  Q_total {Q}  T*Q relative to the shipped C={C0}: {T * Q / (T_SHIP * Q_SHIP):.4f}')

def trunc(w, k):
    out = np.zeros((w.shape[0], w.shape[1], k))
    for r in range(w.shape[0]):
        ev, V = np.linalg.eigh(w[r] @ w[r].T); ev, V = ev[::-1], V[:, ::-1]
        out[r] = V[:, :k] * np.sqrt(np.maximum(ev[:k], 0))
    return out

E2MIN = {}
for C, iters in [(C0, 1500), (C0 - 1, 4000), (C0 - 2, 1500)]:
    w = trunc(CH.w0, C); shp = w.shape
    start = math.sqrt(CH.e2sq_grad(w)[0])
    fun = lambda x: (lambda v, g: (v * 1e4, g.ravel() * 1e4))(*CH.e2sq_grad(x.reshape(shp)))
    r = minimize(fun, w.ravel(), jac=True, method='L-BFGS-B', options=dict(maxiter=iters, maxcor=30, ftol=1e-16, gtol=1e-12))
    E2MIN[C] = (start, math.sqrt(r.fun / 1e4), r.nit)
    stamp(f'C={C}: error_2 after eigen-truncation {start:.6f}  ->  minimum found {E2MIN[C][1]:.6f}  ({r.nit} iterations)')
feas = [C for C in E2MIN if E2MIN[C][1] <= 0.02 and C < C0]
print('error_2 must be <= 0.020. ' + (f'A smaller budget looks feasible for error_2 alone: C = {feas}; the full constrained refit would decide.' if feas else f'With these words C={C0} is already the smallest feasible budget.'))

# %% [markdown] (cell 17)
# ## 5. Audit 3 (ours): every Toffoli of the invsqrt, on every input
# 
# The invsqrt verifier tests **all** inputs, so a Toffoli that is provably trivial on all of them can be removed with no risk on the private salt. We built a bit-packed simulator (64 shots per machine word; measurement outcomes random) that runs the 35,480-operation circuit over all 3,133,452 inputs in a few seconds, and inspected each Toffoli-like gate on its active shots:
# 
# * **dead**: the control product is never 1;
# * **implied**: one control implies the other (→ CX);
# * **linear**: the product equals another wire, its negation, or the XOR of two wires (→ CNOTs);
# * **rare**: the gate runs on every shot but acts on a handful of inputs (e.g. only x = 3). For those we tried deleting it (alone, and with its partner) and replacing it by a CX on either control, and checked the affected inputs with the kickmix simulator, phases included.

# %% [code] (cell 18)
INV_TXT = TMP / 'invsqrt.txt'
INV_TXT.write_text(str(km.Circuit.from_file(str(FILES / 'invsqrt.kmb'))))

POP8 = np.array([bin(i).count('1') for i in range(256)], np.uint8)
def popcount(a): return int(POP8[a.view(np.uint8)].sum(dtype=np.int64))

def parse_ops(path):
    ops = []
    for line in open(path):
        p = line.split()
        if not p or p[0] in ('APPEND_TO_REGISTER', 'REGISTER'):
            continue
        cond = None
        if 'if' in p:
            i = p.index('if'); cond = int(p[i + 1][1:]); p = p[:i]
        ops.append((p[0], [int(x[1:]) if x[0] in 'qb' and x[1:].isdigit() else x for x in p[1:]], cond))
    return ops

def packed_inputs(xs, width=22):
    n = len(xs); W = (n + 63) // 64
    def pk(bits):
        full = np.zeros(W * 64, bool); full[:n] = bits
        return np.packbits(full.reshape(-1, 8)[:, ::-1]).view(np.uint64)
    return [pk((xs >> k) & 1) for k in range(width)], pk(np.ones(n, bool)), W

def unpack_mask(a, n):
    return np.unpackbits(a.view(np.uint8)).reshape(-1, 8)[:, ::-1].reshape(-1)[:n].astype(bool)

def packed_run(ops, nq, nb, init, vmask, W, seed, hook=None):
    rng = np.random.default_rng(seed)
    q = np.zeros((nq, W), np.uint64); b = np.zeros((nb, W), np.uint64)
    for i, a in enumerate(init): q[i] = a
    stack = [vmask]
    for k, (op, a, c) in enumerate(ops):
        act = stack[-1] if c is None else stack[-1] & b[c]
        if hook is not None: hook(k, op, a, act, q, b)
        if op == 'PUSH_CONDITION': stack.append(stack[-1] & b[c])
        elif op == 'POP_CONDITION': stack.pop()
        elif op == 'X': q[a[0]] ^= act
        elif op == 'CX': q[a[1]] ^= act & q[a[0]]
        elif op == 'CCX': q[a[2]] ^= act & q[a[0]] & q[a[1]]
        elif op == 'SWAP': d = act & (q[a[0]] ^ q[a[1]]); q[a[0]] ^= d; q[a[1]] ^= d
        elif op == 'CSWAP': d = act & q[a[0]] & (q[a[1]] ^ q[a[2]]); q[a[1]] ^= d; q[a[2]] ^= d
        elif op == 'HMR':
            r = rng.integers(0, np.iinfo(np.uint64).max, size=W, dtype=np.uint64, endpoint=True)
            b[a[1]] = (b[a[1]] & ~act) | (r & act); q[a[0]] &= ~act
        elif op == 'R': q[a[0]] &= ~act
        elif op == 'BIT_INVERT': b[a[0]] ^= act
        elif op == 'BIT_STORE0': b[a[0]] &= ~act
        elif op == 'BIT_STORE1': b[a[0]] |= act
    return q, b

INV_OPS = parse_ops(INV_TXT)
XS = np.arange(1, 3133453, dtype=np.int64); NX = len(XS)
INIT, VMASK, WORDS = packed_inputs(XS)
REC = {}
def audit_hook(k, op, a, act, q, b):
    if op not in ('CCX', 'CCZ', 'CSWAP'): return
    n_act = popcount(act)
    if n_act == 0: REC[k] = dict(n_act=0); return
    if op == 'CSWAP':
        f = act & q[a[0]] & (q[a[1]] ^ q[a[2]]); REC[k] = dict(n_act=n_act, fire=popcount(f), implied=False, linear=False, fx=None)
        return
    x, y = q[a[0]], q[a[1]]; f = act & x & y; nf = popcount(f)
    implied = popcount(act & x & ~y) == 0 or popcount(act & y & ~x) == 0
    tgt = a[2] if op == 'CCX' else -1
    linear = False
    if nf:   # cheap screen on 1/16 of the words, then exact check
        s = slice(None, None, 16)
        fs, Qs = f[s], q[:, s] & act[s]
        for j in range(q.shape[0]):
            if j == tgt: continue
            for v in (Qs[j], (~q[j][s]) & act[s]):
                if np.array_equal(v, fs) and (np.array_equal(act & q[j], f) or np.array_equal(act & ~q[j], f)):
                    linear = True
            if linear: break
            X = Qs[j] ^ Qs
            hit = np.where((X == fs).all(axis=1))[0]
            for i in hit:
                if i != tgt and i != j and np.array_equal(act & (q[i] ^ q[j]), f):
                    linear = True; break
            if linear: break
    REC[k] = dict(n_act=n_act, fire=nf, implied=implied, linear=linear,
                  fx=XS[unpack_mask(f, NX)] if 0 < nf <= 300 else None)

stamp('bit-packed audit of all invsqrt Toffolis over all inputs')
qf, _ = packed_run(INV_OPS, 36, 4000, INIT, VMASK, WORDS, seed=0, hook=audit_hook)
assert all((qf[i] == INIT[i]).all() for i in range(22)) and not (qf[22:] & VMASK).any()
tof_per_shot = sum(r['n_act'] for r in REC.values()) / NX
dead = [k for k, r in REC.items() if r['n_act'] and r['fire'] == 0]
implied = [k for k, r in REC.items() if r['n_act'] and r.get('implied')]
linear = [k for k, r in REC.items() if r['n_act'] and r.get('linear')]
rare = sorted([k for k, r in REC.items() if r['n_act'] and r.get('fx') is not None], key=lambda k: REC[k]['fire'])
stamp(f'Toffoli-like gates per shot {tof_per_shot:.4f} (official verifier {VER["invsqrt"]["toffoli_count"]:.4f})')
print(f'  dead: {len(dead)}   implied: {len(implied)}   linear-replaceable: {len(linear)}   rare (acts on <= 300 inputs): {len(rare)}')
for k in rare[:12]:
    op, a, c = INV_OPS[k]
    print(f'    op {k:6d} {op} {a}  runs on every shot, acts only on x in {REC[k]["fx"][:6].tolist()}{" ..." if REC[k]["fire"] > 6 else ""} ({REC[k]["fire"]} inputs)')

# %% [code] (cell 19)
import concurrent.futures as cf, multiprocessing as mp, itertools
from invsqrt.verify_submission_invsqrt import (ProblemSpecInvSqrt, reference_values, half_turns_to_units,
                                               to_bits, from_bits, validate_registers)
SPEC = ProblemSpecInvSqrt.for_n_p(10)
TARGET, TOL = reference_values(SPEC, np.arange(1, SPEC.max_x + 1, dtype=np.uint64))
INV_LINES = INV_TXT.read_text().splitlines()
HEAD = [l for l in INV_LINES if l.startswith(('APPEND_TO_REGISTER', 'REGISTER'))]
BODY = [l for l in INV_LINES if l and not l.startswith(('APPEND_TO_REGISTER', 'REGISTER'))]
_C = None

def _sim_init(path):
    global _C, XREG, SCR
    _C = km.Circuit.from_file(path, format='kmx')
    XREG, SCR = validate_registers(_C, SPEC)

def _sim_chunk(args):
    xs_all, seed = args
    sim = km.Simulator(batch_size=256, debug_print=False, counting_operations=False, seed=seed)
    errs = np.zeros(len(xs_all), np.int64); ok = np.ones(len(xs_all), bool)
    for s in range(0, len(xs_all), 256):
        xs = xs_all[s:s + 256]
        sim.clear_for_shot(); sim.write_across_shots(XREG, to_bits(xs, SPEC.width)); sim.do(_C)
        th = np.array([half_turns_to_units(sim.read_shot_phase(i)) for i in range(256)], dtype=np.uint64)
        e = (th - TARGET[xs - np.uint64(1)]).view(np.int64)
        errs[s:s + 256] = e
        good = (from_bits(sim.read_across_shots(XREG)) == xs) & ~sim.read_across_shots(SCR).any(axis=0)
        ok[s:s + 256] = good & (np.abs(e).view(np.uint64) <= TOL[xs - np.uint64(1)])
    return errs, ok

def simulate(path, xs, reps=1, seed=1, chunks=None):
    xs = np.tile(np.asarray(xs, np.uint64), reps); n0 = len(xs)
    xs = np.resize(xs, n0 + (-n0) % 256)
    nb = len(xs) // 256; chunks = chunks or min(nb, 4 * os.cpu_count())
    parts = [p for p in np.array_split(np.arange(nb), chunks) if len(p)]
    tasks = [(xs[p[0] * 256:(p[-1] + 1) * 256], seed * 1000 + i) for i, p in enumerate(parts)]
    with cf.ProcessPoolExecutor(os.cpu_count(), mp_context=mp.get_context('fork'), initializer=_sim_init, initargs=(path,)) as ex:
        res = list(ex.map(_sim_chunk, tasks))
    return np.concatenate([r[0] for r in res])[:n0], np.concatenate([r[1] for r in res])[:n0]

def try_edit(edits, xs):
    body = []
    for i, l in enumerate(BODY):
        body.extend(edits[i] if i in edits else [l])
    p = str(TMP / 'cand.kmx'); Path(p).write_text('\n'.join(HEAD + body) + '\n')
    _, ok = simulate(p, xs, reps=64)
    return bool(ok.all())

# controls: the unedited circuit passes the harness, a known-bad edit (delete the x=3-only Toffoli) fails
assert try_edit({}, np.arange(1, 300))
_k3 = min(rare, key=lambda k: REC[k]['fire'])
assert not try_edit({_k3: []}, REC[_k3]['fx'])
print('harness controls: identity edit passes, deleting op', _k3, 'fails on x =', REC[_k3]['fx'].tolist())
trials = []
small = [k for k in rare if REC[k]['fire'] <= 300 and INV_OPS[k][0] == 'CCX']
for k in small:
    trials.append(('delete', (k,), REC[k]['fx']))
for a_, b_ in itertools.combinations(small, 2):
    if INV_OPS[a_][1] == INV_OPS[b_][1]:
        trials.append(('delete pair', (a_, b_), np.union1d(REC[a_]['fx'], REC[b_]['fx'])))
CX_AFFECTED = {}
def cx_hook(k, op, a, act, q, b):
    if k in small:
        for ci in (0, 1):
            m = act & q[a[ci]] & ~q[a[1 - ci]]
            if 0 < popcount(m) <= 3000:
                CX_AFFECTED[(k, ci)] = XS[unpack_mask(m, NX)]
packed_run(INV_OPS, 36, 4000, INIT, VMASK, WORDS, seed=3, hook=cx_hook)
for (k, ci), xs in CX_AFFECTED.items():
    trials.append((f'CX from control {ci}', (k, ci), np.union1d(xs, REC[k]['fx'])))
stamp(f'{len(trials)} edit trials on the affected inputs (64 shots each)')
passed = []
for kind, key, xs in trials:
    if kind.startswith('delete'):
        ok = try_edit({k: [] for k in key}, xs)
    else:
        k, ci = key; a = INV_OPS[k][1]
        ok = try_edit({k: [f'CX q{a[ci]} q{a[2]}']}, xs)
    if ok: passed.append((kind, key))
stamp(f'edits that keep every affected input within tolerance: {len(passed)} of {len(trials)}')

# %% [markdown] (cell 20)
# ## 6. Audit 4 (ours): is the invsqrt phase margin balanced?
# 
# The 33 rotations are priced from the smallest margin tol(x) − |error(x)| over all inputs: `eps = π · min_margin / 33`, and each rotation costs 0.56·log₂(1/eps) + 5.3 T. Re-tuning the angles only helps if the minimum is attained by few inputs. We simulate every input once (the phase error does not depend on the measurement outcomes; we checked two seeds) and look at the smallest margins.

# %% [code] (cell 21)
stamp('phase error of every input')
(TMP / 'orig.kmx').write_text('\n'.join(HEAD + BODY) + '\n')
ERR, OK = simulate(str(TMP / 'orig.kmx'), XS.astype(np.uint64))
ERR2, _ = simulate(str(TMP / 'orig.kmx'), XS.astype(np.uint64), seed=2)
assert OK.all()
margin = TOL.astype(float) - np.abs(ERR).astype(float)
order = np.argsort(margin)
print(f'  phase errors identical across two measurement seeds: {np.array_equal(ERR, ERR2)}')
print(f'  min margin {margin[order[0]] / 2**64:.4e} turns (verifier eps {VER["invsqrt"]["rotation_eps"]:.4e} rad -> {math.pi * margin[order[0]] / 2**64 / 33:.4e})')
ties = int(np.sum(margin <= margin[order[0]] * (1 + 1e-6)))
print(f'  inputs within 1 ppm of the minimum margin: {ties}; first ones x = {(order[:10] + 1).tolist()}')
print('  A minimax angle fit has as many active inputs as free angles: the public angles are already balanced.')

# %% [markdown] (cell 22)
# ## 7. Audit 5 (ours): is any DQI qubit free at the peak?
# 
# The DQI cost is R(ε) · Q² · T, so one qubit is worth 2/900 ≈ 0.22 % of the DQI cost, about **+0.025** on the board, ten times more than the best recent DQI gate rewrite. 840 of the 900 qubits are the syndrome registers. A static scan says nothing (it must assume every touched qubit stays dirty until it is reset), so we wrote a small C simulator (64 shots per word, phases ignored) that runs all 132 million operations on 256 test shots drawn by the verifier's own sampler, and records when each qubit becomes nonzero in some shot and when it returns to zero in all shots.

# %% [code] (cell 23)
KMLIVE_C = r'''
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdint.h>
typedef uint64_t u64; static u64 rs;
static inline u64 rnd(void){ rs^=rs<<13; rs^=rs>>7; rs^=rs<<17; return rs; }
int main(int argc,char**argv){
  FILE*f=fopen(argv[1],"r"),*fi=fopen(argv[2],"rb"),*fe=fopen(argv[7],"wb");
  int W=atoi(argv[3]),nq=atoi(argv[4]),nb=atoi(argv[5]); rs=strtoull(argv[6],0,10)|1;
  u64*q=calloc((size_t)nq*W,8),*b=calloc((size_t)nb*W,8);
  if(fread(q,8,(size_t)nq*W,fi)!=(size_t)nq*W||fread(b,8,(size_t)nb*W,fi)!=(size_t)nb*W)return 1;
  char*nz=calloc(nq,1); long live=0;
  for(int i=0;i<nq;i++){u64 a=0;for(int w=0;w<W;w++)a|=q[(size_t)i*W+w];nz[i]=a!=0;live+=nz[i];}
  u64*stack=malloc(8*(size_t)W*4096),*act=malloc(8*W); int sp=0; for(int w=0;w<W;w++)stack[w]=~0ULL;
  char line[512]; u64 k=0; long peak=live; u64 peakop=0;
  while(fgets(line,sizeof line,f)){
    if(!strncmp(line,"APPEND",6)||!strncmp(line,"REGISTER",8))continue;
    char op[32]; int a[3]={0,0,0},na=0,cond=-1,n=0; char*p=line; sscanf(p,"%31s%n",op,&n); p+=n;
    while(1){char t[64]; if(sscanf(p,"%63s%n",t,&n)!=1)break; p+=n;
      if(!strcmp(t,"if")){sscanf(p,"%63s%n",t,&n); cond=atoi(t+1); break;}
      if((t[0]=='q'||t[0]=='b')&&na<3)a[na++]=atoi(t+1);}
    u64*top=stack+(size_t)sp*W;
    for(int w=0;w<W;w++){act[w]=top[w]; if(cond>=0)act[w]&=b[(size_t)cond*W+w];}
    int t1=-1,t2=-1;
#define Q(i) (q+(size_t)(i)*W)
#define B(i) (b+(size_t)(i)*W)
    if(!strcmp(op,"PUSH_CONDITION")){u64*nt=top+W; for(int w=0;w<W;w++)nt[w]=top[w]&B(cond)[w]; sp++;}
    else if(!strcmp(op,"POP_CONDITION"))sp--;
    else if(!strcmp(op,"X")){t1=a[0]; for(int w=0;w<W;w++)Q(t1)[w]^=act[w];}
    else if(!strcmp(op,"CX")){t1=a[1]; for(int w=0;w<W;w++)Q(t1)[w]^=act[w]&Q(a[0])[w];}
    else if(!strcmp(op,"CCX")){t1=a[2]; for(int w=0;w<W;w++)Q(t1)[w]^=act[w]&Q(a[0])[w]&Q(a[1])[w];}
    else if(!strcmp(op,"SWAP")){t1=a[0];t2=a[1]; for(int w=0;w<W;w++){u64 d=act[w]&(Q(t1)[w]^Q(t2)[w]);Q(t1)[w]^=d;Q(t2)[w]^=d;}}
    else if(!strcmp(op,"CSWAP")){t1=a[1];t2=a[2]; for(int w=0;w<W;w++){u64 d=act[w]&Q(a[0])[w]&(Q(t1)[w]^Q(t2)[w]);Q(t1)[w]^=d;Q(t2)[w]^=d;}}
    else if(!strcmp(op,"HMR")){t1=a[0]; for(int w=0;w<W;w++){u64 r=rnd(); B(a[1])[w]=(B(a[1])[w]&~act[w])|(r&act[w]); Q(t1)[w]&=~act[w];}}
    else if(!strcmp(op,"R")){t1=a[0]; for(int w=0;w<W;w++)Q(t1)[w]&=~act[w];}
    else if(!strcmp(op,"BIT_INVERT")){for(int w=0;w<W;w++)B(a[0])[w]^=act[w];}
    else if(!strcmp(op,"BIT_STORE0")){for(int w=0;w<W;w++)B(a[0])[w]&=~act[w];}
    else if(!strcmp(op,"BIT_STORE1")){for(int w=0;w<W;w++)B(a[0])[w]|=act[w];}
    int ts[2]={t1,t2};
    for(int j=0;j<2;j++){int tt=ts[j]; if(tt<0)continue; u64 o=0; for(int w=0;w<W;w++)o|=Q(tt)[w]; char z=o!=0;
      if(z!=nz[tt]){nz[tt]=z; live+=z?1:-1; uint32_t qq=tt,s=z; fwrite(&k,8,1,fe); fwrite(&qq,4,1,fe); fwrite(&s,4,1,fe);
        if(live>peak){peak=live;peakop=k;}}}
    k++;
  }
  printf("{\"ops\": %llu, \"peak\": %ld, \"peak_op\": %llu, \"final_live\": %ld}\n",(unsigned long long)k,peak,(unsigned long long)peakop,live);
  return 0;
}
'''
(TMP / 'kmlive.c').write_text(KMLIVE_C)
subprocess.run(['gcc', '-O3', '-o', str(TMP / 'kmlive'), str(TMP / 'kmlive.c')], check=True)

from dqi.verify_submission_dqi import (ProblemSpecDQI, FieldTables, sample_shots, optimal_dqi_weights,
                                       validate_registers as dqi_registers, to_bits as dqi_bits)
stamp('DQI: text dump and test shots')
DQI = km.Circuit.from_file(str(FILES / 'dqi.kmb'))
with open(TMP / 'dqi.txt', 'w') as fh:
    fh.write(str(DQI))
spec = ProblemSpecDQI.benchmark_instance()
tables = FieldTables(km.GF2Field(spec.degree))
weights = optimal_dqi_weights(spec.m, spec.max_errors, spec.degree, spec.r) ** 2
S = 256; Wd = S // 64
syn, mbuc, _ = sample_shots(spec, tables, np.random.default_rng(2026), S, weights)
sq, mb, _ = dqi_registers(DQI, spec)
qb = np.zeros((DQI.num_qubits, S), bool); bb = np.zeros((DQI.num_bits, S), bool)
qb[[int(str(x)[1:]) for x in sq]] = dqi_bits(syn, spec.degree)
bb[[int(str(x)[1:]) for x in mb]] = dqi_bits(mbuc, spec.degree)
def pack_rows(bits):
    out = np.zeros((bits.shape[0], bits.shape[1] // 64), np.uint64)
    for j in range(64):
        out |= bits[:, j::64].astype(np.uint64) << np.uint64(j)
    return out
(TMP / 'dqi_init.bin').write_bytes(pack_rows(qb).tobytes() + pack_rows(bb).tobytes())
del qb, bb
stamp('DQI: dynamic liveness over 132 M operations')
r = subprocess.run([str(TMP / 'kmlive'), str(TMP / 'dqi.txt'), str(TMP / 'dqi_init.bin'), str(Wd), str(DQI.num_qubits),
                    str(DQI.num_bits), '7', str(TMP / 'dqi_ev.bin')], capture_output=True, text=True, check=True)
LIVE = json.loads(r.stdout)
ev = np.fromfile(TMP / 'dqi_ev.bin', dtype=np.dtype([('k', '<u8'), ('q', '<u4'), ('s', '<u4')]))
start_live = int(np.sum(dqi_bits(syn, spec.degree).any(axis=1)))
live_t = start_live + np.cumsum(np.where(ev['s'] == 1, 1, -1))
dur = np.diff(np.append(ev['k'], LIVE['ops'])).astype(float)
stamp(f"DQI peak of simultaneously nonzero qubits: {LIVE['peak']} of {DQI.num_qubits}")
for L in range(DQI.num_qubits, DQI.num_qubits - 4, -1):
    print(f'  operations spent with exactly {L} nonzero qubits: {dur[live_t == L].sum():,.0f}')
(TMP / 'dqi.txt').unlink()

# %% [markdown] (cell 24)
# ## 8. What the audits say, in one chart

# %% [code] (cell 25)
fig, ax = plt.subplots(2, 2, figsize=(13, 8.5), layout='constrained')
a = ax[0, 0]
Cs = [r_[0] for r_ in rows]; rel = [100 * (r_[3] - 1) for r_ in rows]
a.bar(Cs, rel, color=['#1baf7a' if c < C0 else '#898781' for c in Cs])
a2 = a.twinx(); a2.plot(list(E2MIN), [v[1] * 1e3 for v in E2MIN.values()], 'o-', color='#eb6834')
a2.axhline(20, color='#eb6834', ls='--', lw=1); a2.set_ylabel('best error_2 found (mHa)', color='#eb6834')
a.set(title='Audit 2: smaller C is cheaper but not accurate enough', xlabel='rank budget C', ylabel=f'chemistry T·Q change vs C={C0} (%)')
a = ax[0, 1]
h = np.array(HIST, dtype=float)
a.plot(h[:, 0], h[:, 2], 'o-', color='#2a78d6', label='λ_eff² change (ppm)')
a.plot(h[:, 0], np.abs(h[:, 3:6]).max(axis=1), 's--', color='#eb6834', label='max constraint residual (ppm)')
a.axhline(0, color='k', lw=0.6); a.legend(); a.set(title='Audit 1: augmented-Lagrangian refit stays at the public point', xlabel='outer iteration')
a = ax[1, 0]
fires = np.array([REC[k]['fire'] for k in REC if REC[k]['n_act'] and INV_OPS[k][0] != 'CSWAP'])
a.hist(np.log10(np.maximum(fires, 1)), bins=40, color='#2a78d6')
a.set(title=f'Audit 3: inputs on which each invsqrt Toffoli acts ({len(passed)} of {len(trials)} rare-gate edits pass)', xlabel='log10(number of inputs where the product is 1)', ylabel='gates')
a = ax[1, 1]
sel = slice(None, None, max(1, len(ev) // 20000))
a.plot(ev['k'][sel] / 1e6, live_t[sel], lw=0.6, color='#2a78d6')
a.axhline(DQI.num_qubits, color='#eb6834', ls='--', lw=1)
a.set(title='Audit 5: nonzero DQI qubits over time (256 shots)', xlabel='operation (millions)', ylabel='qubits', ylim=(835, 905))
fig.savefig(WORK / 'headroom_audit.png', dpi=130)
plt.show()

# %% [markdown] (cell 26)
# ## 9. The submission file
# 
# The 17 circuit files are written byte for byte: a changed circuit byte would change its SHA-256 and with it the board's draw of test shots. The only member we may replace is `dfthcsos/submission.npz` (the weights; the chemistry score is deterministic and does not depend on a draw). We replace it only if the unmodified official chemistry verifier, run on the 15 unchanged loaders plus our weights, confirms a lower cost than the source archive. The candidates are the slack-tightened ozertuu table first, then any Audit 1 step.

# %% [code] (cell 27)
OUT = WORK / 'submission.zip'
NPZ = 'dfthcsos/submission.npz'
MEMBERS = dict(PINS)
SHIPPED_REFIT = False
CANDS = []
if SLACK is not None:
    CANDS.append(('slack-tightened table (ours)', SLACK[0], SLACK[1], SLACK[3]))
if best is not None:
    CANDS.append(('augmented-Lagrangian step on the shipped table (ours)', best[2], best[3], CH.z))
for label, w_c, WB_c, zbase in CANDS:
    cand = TMP / 'refit' / 'dfthcsos'; shutil.rmtree(cand.parent, ignore_errors=True); cand.mkdir(parents=True)
    for f in (FILES / 'dfthcsos').glob('angle_k_*.kmb'):
        shutil.copyfile(f, cand / f.name)
    z = dict(zbase); z['W'] = w_c; z['H2_I'] = WB_c
    np.savez(cand / 'submission.npz', **z)
    v = run_verifier(['dfthcsos/verify.py', str(cand)])
    print(f"  official verifier, {label}: {v['status']} cost {v['score']:,.4f} (source archive {VER['dfthcsos']['score']:,.4f}) lambda_eff {v['lambda_eff']:.12f}")
    if v['status'] == 'PASS' and v['score'] < VER['dfthcsos']['score'] and v['toffoli_count'] == VER['dfthcsos']['toffoli_count'] and v['num_qubits'] == VER['dfthcsos']['num_qubits']:
        SHIPPED_REFIT = True
        VER['dfthcsos_ours'] = v
        SHIPPED_LABEL = label
        break
if SHIPPED_REFIT:
    with zipfile.ZipFile(SOURCE) as src, zipfile.ZipFile(OUT, 'w', zipfile.ZIP_DEFLATED) as dst:
        for name in src.namelist():
            data = (cand / 'submission.npz').read_bytes() if name == NPZ else src.read(name)
            dst.writestr(name, data)
    MEMBERS[NPZ] = hashlib.sha256((cand / 'submission.npz').read_bytes()).hexdigest()
    print(f'  shipping {SHIPPED_LABEL} ({MEMBERS[NPZ][:8]}); the 17 circuit files are unchanged')
else:
    shutil.copyfile(SOURCE, OUT)
    print('  shipping the public archive unchanged')
assert member_hashes(OUT) == MEMBERS
assert all(member_hashes(OUT)[k] == PINS[k] for k in PINS if k != NPZ)
receipt = dict(source=str(SOURCE), members=MEMBERS, shipped_refit=SHIPPED_REFIT, verifiers={k: {kk: v.get(kk) for kk in ('status', 'score', 'num_qubits', 'toffoli_count', 'lambda_eff', 'value_errors', 'phase_errors')} for k, v in VER.items()},
               default_salt_geometric_mean=GM, public_board_score_of_the_source_archive=33.62344,
               audits=dict(chem_refit_feasible_gain=best is not None, e2_min_by_C={str(k): v[1] for k, v in E2MIN.items()},
                           invsqrt_dead=len(dead), invsqrt_implied=len(implied), invsqrt_linear=len(linear),
                           invsqrt_rare_trials=len(trials), invsqrt_rare_trials_passed=len(passed),
                           invsqrt_min_margin_ties=ties, dqi_dynamic_peak=LIVE['peak'], gauge_gain=GAUGE_GAIN, kink_surface_gain=KINK_GAIN))
(WORK / 'receipt.json').write_text(json.dumps(receipt, indent=1, default=float))
stamp(f'wrote {OUT} ({OUT.stat().st_size / 2**20:.1f} MiB), all 18 members re-checked')

# %% [markdown] (cell 28)
# ## Credits
# <a id="credits"></a>
# 
# **This notebook uses circuits derived from Syed Asad Ali's [VQCC own circuit portfolio](https://www.kaggle.com/code/syed3000/vqcc-own-circuit-portfolio) (Apache-2.0)**, whose inverse-square-root and DQI generator lines both circuits come from; its NOTICE asks for this acknowledgement first.
# 
# | Part | Authors (thank you!) | Source |
# |---|---|---|
# | Archive (all 18 files, byte for byte) | **goodpjw2008** | [Google Quantum AI VQCC 33.62344 SOTA Apex](https://www.kaggle.com/code/ozertuu/google-quantum-ai-vqcc-33-62344-sota-apex) by **ozertuu**, scored 33.62344 (the 17 circuit files are those of Aaron Flouro's bundle and Konrad's DQI, as in goodpjw2008's [Past the One-Norm Kink](https://www.kaggle.com/code/goodpjw2008/qcc-past-the-one-norm-kink-lb-33-62341)) |
# | invsqrt `19ac00a3` (36 qubits) | **Aaron Flouro**'s team (their own edit on a re-implementation of **Elias T.-H. Shieh**'s deferred phase repair and second pass, on **maoxin123**'s 36-qubit `c52e0b94`); earlier lineage by **Rithvik Redrouthu**, **evgendvorkin**, **varianceofx**, **kozykappa**, **Team ThemBones** | [Aaron Flouro: Pushing the limits bundle (Apache-2.0)](https://www.kaggle.com/code/aaronflouro/pushing-the-limits-bundle-apache-2-0), [Elias](https://www.kaggle.com/code/b05204047elias/vqcc-33-40-sota-deferred-phase-repair) |
# | DQI `3fb3bafb` (900 qubits) | **Konrad / team The Loose Goose** (six-anchor selector) on **Tony Li (tonylica)**'s decoder; gate rewrites by **goodpjw2008**, **logiclab**, **evgendvorkin**, **ozertuu**; earlier work by **team ThemBones**, **Atakan Aldemir**, **SomeJoint**, **James Day** | [Konrad: best-per-task merge](https://www.kaggle.com/code/konradbhopenottaken/qcc-best-per-task-merge-lb-33-31051) |
# | Chemistry table and 15 loaders (3,225 Toffolis per pass) | **Aaron Flouro**'s team (own table, loader compilers and weight re-solve; their dead-word block synthesis follows **goodpjw2008**'s public description); weights: **goodpjw2008**'s *Past the One-Norm Kink* v4 (`27ee56ef`, the shipped table: an OWL-QN step on the exact one-norm, starting from **prvsiyan**'s refit of their v3), shipped by **ozertuu**; earlier: ozertuu's `e7e71e75`, goodpjw2008's v2–v3 smoothed refits through the kinks with exact gauge sweeps, which build on **manwithacat**'s refit and on our slack step; **ozertuu** (`a15f8e88`, the starting point of our slack step; dataset [`ozertuu/quantum-sim-linalg-cache`](https://www.kaggle.com/datasets/ozertuu/quantum-sim-linalg-cache)), and goodpjw2008's earlier refits (channel-gauge rotations, SQP, Newton-CG). Earlier chemistry lineage: **goodpjw2008**, **maoxin123**, **ozertuu**, **Atakan Aldemir**, **zhuangbility**, **prvsiyan** | [Aaron Flouro bundle](https://www.kaggle.com/datasets/aaronflouro/vqcc-33-62172-bundle), [goodpjw2008 v50](https://www.kaggle.com/code/goodpjw2008/qcc-shorter-chemistry-loaders-lb-33-62285) |
# | Benchmarks, verifiers, kickmix | **Google Quantum AI** | [competition](https://www.kaggle.com/competitions/google-verifiable-quantum-circuit-compilation) |
# | Ideas we learned from | **kozykappa** (dead-Toffoli audit), **prvsiyan** (refit used by goodpjw2008 v4), **asteriospanoras** (frontier and salt analysis), **alex chilton** (private-salt study), **manwithacat** (negative-results ledger), **Areeb Ali** (loader experiments) | their notebooks |
# 
# **Ours:** the slack step (our version 7, 33.62317, the best public score on the afternoon of 3 December; this version ships the 33.62344 table, moved by the slack step only if the official verifier confirms a lower cost), the zero-activation check (offline, Section 0), the kink-surface check, the five audits (closed-form chemistry model with exact gradients and the augmented-Lagrangian KKT check, the rank-budget feasibility study, the bit-packed all-input Toffoli audit and edit trials, the phase-margin tie analysis, the C liveness simulator for the DQI), the figure, and the packaging. Negative results are results: if you plan a weight refit, a smaller `C`, a rare-input Toffoli cut or a DQI qubit squeeze on these files, the numbers above say where not to dig.
# 
# Licence: Apache-2.0, like the circuits it carries. Corrections are welcome in the comments.
