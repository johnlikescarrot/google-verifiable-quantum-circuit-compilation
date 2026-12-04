# Extracted from vqcc-eda-errors-ablation-explainability-etc.ipynb

# %% [markdown] (cell 0)
# # VQCC 33.62340: EDA, hypotheses, error analysis, ablation, drift and explainability
# 
# This notebook takes apart our best submission on the public leaderboard of
# [Verifiable Quantum Circuit Compilation](https://www.kaggle.com/competitions/google-verifiable-quantum-circuit-compilation),
# **33.62340** (submission 59310387, 2026-12-03 17:04), and the chain of public parts that led to it from 33.17067.
# Every cost below comes from the **official verifiers** shipped with the competition, run in this notebook, and the
# notebook writes `submission.zip` only when all three verifiers pass (Section 10). Section 9 checks the public parts
# published after this set and swaps in any that verify cheaper. Each daily version is one iteration of that loop
# (this one: 2026-12-04 #1).
# 
# | task | file | from |
# |---|---|---|
# | inverse square root | `invsqrt.kmb` 19ac00a3 | public notebook lestep/vqcc-hybrid-v36 |
# | DQI | `dqi.kmb` 3fb3bafb | public notebook lestep/vqcc-hybrid-v36 |
# | chemistry | `dfthcsos/submission.npz` 6397f39e | public notebook goodpjw2008/qcc-past-the-one-norm-kink-lb-33-62340 |
# 
# Our previous best, **33.62335**, is kept as the newest predecessor. **None of the circuits is our design**:
# our part is picking, checking and combining them, and the analysis below. Files: dataset
# [vqcc-33-29009-portfolio-and-ablation](https://www.kaggle.com/datasets/ghazarosbarseghyan91/vqcc-33-29009-portfolio-and-ablation).
# 
# **Contents**
# 1. Score anatomy and leaderboard drift
# 2. EDA: the circuits and the chemistry word table
# 3. Hypotheses, stated before the experiments
# 4. Error analysis: inverse square root tolerance, DQI failures across salts, chemistry gates
# 5. Ablation and part drift: each part swapped for its predecessors
# 6. Explainability: what drives cost inside each task
# 7. Findings: each hypothesis against its result
# 8. Knowledge graph: from these results to the next experiment
# 9. Upgrade: the newest public parts, verified against ours
# 10. Submission: write `submission.zip` only if every verifier passes

# %% [code] (cell 1)
import glob, hashlib, io, json, math, sys, time, zipfile, traceback
from pathlib import Path
import numpy as np

T0 = time.time()
WALL = 10.5 * 3600          # stop optional sections well before Kaggle's 12 h limit
COMP = Path('/kaggle/input/competitions/google-verifiable-quantum-circuit-compilation')
if not COMP.exists():
    COMP = Path(next(iter(glob.glob('/kaggle/input/**/google-verifiable-quantum-circuit-compilation', recursive=True))))
sys.path[:0] = [str(COMP / 'kickmix'), str(COMP / 'verifiers')]
import kickmix as km
from invsqrt import verify_submission_invsqrt as vinv
from dqi import verify_submission_dqi as vdqi
from dfthcsos import verify as vdft
from dfthcsos.verify import evaluate_words, load_inputs, passes_accuracy

REF = {'invsqrt': 2076774.233715282, 'dqi': 24439463583672.93, 'dfthcsos': 3355599588.3155375}
SALT = 'notebook-verification'
MAIN = 'portfolio_33_62340'; ROBUST = 'predecessor_33_31072'     # ROBUST: the DQI comparison set
LEADERBOARD = {'portfolio_33_62340': 33.6234, 'portfolio_33_62335': 33.62335, 'portfolio_33_40547': 33.40547, 'portfolio_33_40539': 33.40539, 'portfolio_33_40289': 33.40289, 'portfolio_33_32784': 33.32784, 'predecessor_33_31072': 33.31072, 'salt_robust_33_3105': 33.31053, 'predecessor_33_29009': 33.29009, 'predecessor_33_28871': 33.28871, 'predecessor_33_17067': 33.17067}
PINS = {'portfolio_33_62340': {'invsqrt.kmb': '19ac00a3', 'dqi.kmb': '3fb3bafb', 'dfthcsos/submission.npz': '6397f39e'}, 'portfolio_33_62335': {'invsqrt.kmb': '19ac00a3', 'dqi.kmb': '3fb3bafb', 'dfthcsos/submission.npz': 'c3a2d3a4'}, 'portfolio_33_40547': {'invsqrt.kmb': 'b05cce12', 'dqi.kmb': '3bfc0146', 'dfthcsos/submission.npz': '8a40735e'}, 'portfolio_33_40539': {'invsqrt.kmb': '4c903fac', 'dqi.kmb': '3bfc0146', 'dfthcsos/submission.npz': '721a4c28'}, 'portfolio_33_40289': {'invsqrt.kmb': 'c04bf1d0', 'dqi.kmb': '3bfc0146', 'dfthcsos/submission.npz': '4f814bfe'}, 'portfolio_33_32784': {'invsqrt.kmb': 'c52e0b94', 'dqi.kmb': '3bfc0146', 'dfthcsos/submission.npz': 'cb4ff0b9'}, 'predecessor_33_31072': {'invsqrt.kmb': '6709af70', 'dqi.kmb': 'b183c793', 'dfthcsos/submission.npz': '6a16f180'}, 'salt_robust_33_3105': {'invsqrt.kmb': '6709af70', 'dqi.kmb': 'b183c793', 'dfthcsos/submission.npz': '905b24bf'}, 'predecessor_33_29009': {'invsqrt.kmb': 'b08370f2', 'dqi.kmb': '6f78ecdd', 'dfthcsos/submission.npz': 'f2b6cc37'}, 'predecessor_33_28871': {'invsqrt.kmb': '75e43352', 'dqi.kmb': '6f78ecdd', 'dfthcsos/submission.npz': '0395a644'}, 'predecessor_33_17067': {'invsqrt.kmb': 'bb676b95', 'dqi.kmb': '6f78ecdd', 'dfthcsos/submission.npz': 'e337917c'}}
WORK = Path('/kaggle/working/parts')
SETS = {}
for name, pins in PINS.items():
    # Kaggle unpacks uploaded zips into folders of the same name; accept either form.
    zips = glob.glob(f'/kaggle/input/**/{name}.zip', recursive=True)
    dirs = [p for p in glob.glob(f'/kaggle/input/**/{name}', recursive=True) if Path(p, 'dqi.kmb').is_file()]
    assert zips or dirs, f'{name} not mounted (attach dataset vqcc-33-29009-portfolio-and-ablation)'
    if dirs:
        d = Path(dirs[0])
    else:
        d = WORK / name
        with zipfile.ZipFile(zips[0]) as z:
            for n in z.namelist():
                if n.endswith(('.kmb', '.npz')):
                    (d / n).parent.mkdir(parents=True, exist_ok=True)
                    (d / n).write_bytes(z.read(n))
    for part, pre in pins.items():
        got = hashlib.sha256((d / part).read_bytes()).hexdigest()
        assert got.startswith(pre), f'{name}: {part} is {got[:8]}, expected {pre}'
    SETS[name] = d
    print(name, {p: v for p, v in pins.items()})
F = SETS[MAIN]

import matplotlib
import matplotlib.pyplot as plt
# reference categorical palette (light): fixed order, never cycled
C1, C2, C3, C4 = '#2a78d6', '#eb6834', '#1baf7a', '#eda100'
INK, INK2, GRID = '#0b0b0b', '#52514e', '#e4e3de'
plt.rcParams.update({'figure.dpi': 110, 'axes.edgecolor': GRID, 'axes.labelcolor': INK2, 'xtick.color': INK2,
                     'ytick.color': INK2, 'axes.grid': True, 'grid.color': GRID, 'grid.linewidth': 0.8,
                     'axes.spines.top': False, 'axes.spines.right': False, 'axes.titlesize': 11,
                     'axes.titlecolor': INK, 'axes.titleweight': 'bold', 'font.size': 9, 'legend.frameon': False,
                     'lines.linewidth': 2, 'axes.axisbelow': True})
def show(fig):
    fig.tight_layout(); plt.show(); plt.close(fig)

def gm(c):
    return math.prod(REF[k] / c[k] for k in REF) ** (1 / 3)

def section(fn):
    if time.time() - T0 > WALL:
        print(f'[{fn.__name__} skipped: wall-clock limit]'); return
    t = time.time()
    try:
        fn()
    except Exception:
        traceback.print_exc()
    print(f'[{fn.__name__} {time.time() - t:.0f} s]', flush=True)

VER = {}          # (set name, task) -> official verifier result
def verify(name, task):
    key = (name, task)
    if key in VER:
        return VER[key]
    d = SETS[name]
    if task in ('invsqrt', 'dqi'):      # same file in several sets: run the verifier once per file
        h = hashlib.sha256((d / f'{task}.kmb').read_bytes()).hexdigest()
        for (n2, t2), r2 in list(VER.items()):
            if t2 == task and hashlib.sha256((SETS[n2] / f'{task}.kmb').read_bytes()).hexdigest() == h:
                VER[key] = r2; return r2
    t = time.time()
    if task == 'invsqrt':
        r = vinv.verify(km.Circuit.from_file(str(d / 'invsqrt.kmb'), format='kmb'), vinv.ProblemSpecInvSqrt.for_n_p(10), salt=SALT)
    elif task == 'dqi':
        r = vdqi.verify(km.Circuit.from_file(str(d / 'dqi.kmb'), format='kmb'), vdqi.ProblemSpecDQI.benchmark_instance(), salt=SALT)
    else:
        r = vdft.verify(str(d / 'dfthcsos'), salt=SALT)
    VER[key] = r
    print(f'  verified {name}/{task}: {r["status"]} cost {float(r["score"]):,.4f} [{time.time() - t:.0f} s]', flush=True)
    return r

# %% [markdown] (cell 2)
# ## 1. Score anatomy
# 
# The leaderboard score is the geometric mean, over the three tasks, of `reference cost / submitted cost`. So each task adds
# `ln(ratio) / 3` to `ln(score)`, and a relative cut of `x` in any one factor of any one task moves the score by about `x / 3`.
# 
# | task | cost formula |
# |---|---|
# | inverse square root | `Q × (Toffolis + (T + rotation T) / 4)` per shot |
# | DQI | `R(ε⁺) × Q² × Toffolis`, `R = 1.191` at 0 failures, +0.46% per failure |
# | chemistry | `λ_eff × Toffolis × Q` |
# 
# The first cell runs all three official verifiers on the 33.62340 files. The verifier's salt here is `notebook-verification`;
# the leaderboard uses a secret salt, which only matters for DQI (Section 4.2).

# %% [code] (cell 3)
def anatomy():
    global COST
    COST = {t: float(verify(MAIN, t)['score']) for t in REF}
    g = gm(COST)
    print(f'\ngeometric mean on this salt {g:.5f} (official verify of the leaderboard mix: {LEADERBOARD[MAIN]})')
    print('\ntask      | cost             | reference / cost | share of ln(score)')
    tot = math.log(g) * 3
    for t in REF:
        r = REF[t] / COST[t]
        print(f'{t:9} | {COST[t]:>16,.4f} | {r:>16.5f} | {math.log(r) / tot:>8.2%}')
    inv, dq, ch = (VER[(MAIN, t)] for t in ('invsqrt', 'dqi', 'dfthcsos'))
    print('\nfactors:')
    print(f'  invsqrt   Q {inv["num_qubits"]}, Toffolis/shot {float(inv["toffoli_count"]):.4f}')
    print(f'  dqi       Q {dq["num_qubits"]}, Toffolis/shot {float(dq["toffoli_count"]):.2f}, failures {dq["value_errors"]}+{dq["phase_errors"]}, R {float(dq["repetition_factor"]):.5f}')
    print(f'  chemistry Q {ch["num_qubits"]}, Toffolis {float(ch["toffoli_count"]):.0f}, lambda_eff {float(ch["lambda_eff"]):.9f}')
    print('\nwhat one unit is worth (geometric mean points):')
    moves = {
        '1% lower cost in any one task': {'invsqrt': COST['invsqrt'] * 0.99},
        'one fewer invsqrt qubit, same gates': {'invsqrt': COST['invsqrt'] * (inv['num_qubits'] - 1) / inv['num_qubits']},
        'one fewer DQI qubit, same gates': {'dqi': COST['dqi'] * ((dq['num_qubits'] - 1) / dq['num_qubits']) ** 2},
        'one fewer chemistry qubit, same gates': {'dfthcsos': COST['dfthcsos'] * (ch['num_qubits'] - 1) / ch['num_qubits']},
        'one fewer chemistry Toffoli': {'dfthcsos': COST['dfthcsos'] * (float(ch['toffoli_count']) - 1) / float(ch['toffoli_count'])},
        'one failed DQI shot': {'dqi': COST['dqi'] * 1.1967314991687557 / 1.1912611484284918},
    }
    for k, ch_ in moves.items():
        print(f'  {k:40} {gm({**COST, **ch_}) - g:+.5f}')

section(anatomy)

# %% [markdown] (cell 4)
# ### 1.1 Leaderboard drift
# 
# Our scored submissions in order, with the running best. The jumps are part swaps: a better public file in one task
# replaces ours. The axis is broken into two panels because the 31.7 → 33.1 jump (a new chemistry family) would flatten
# everything else.

# %% [code] (cell 5)
HIST = [('2026-11-15 18:32', 27.28997), ('2026-11-15 19:04', 28.06013), ('2026-11-15 20:11', 28.07108), ('2026-11-16 08:22', 28.08059),
 ('2026-11-16 09:07', 28.09483), ('2026-11-16 09:31', 28.09486), ('2026-11-17 12:38', 28.12101), ('2026-11-17 12:50', 28.15096),
 ('2026-11-17 14:16', 28.1807), ('2026-11-18 06:13', 28.18965), ('2026-11-19 07:59', 28.23441), ('2026-11-19 08:47', 28.23498),
 ('2026-11-20 07:16', 28.23837), ('2026-11-20 07:48', 28.24396), ('2026-11-20 20:49', 31.69052), ('2026-11-21 10:23', 33.1002),
 ('2026-11-21 15:54', 33.13514), ('2026-11-22 09:48', 33.14394), ('2026-11-22 14:06', 33.17023), ('2026-11-22 15:39', 33.17029),
 ('2026-11-23 05:17', 33.17067), ('2026-11-25 12:16', 33.24213), ('2026-11-25 17:44', 33.25057), ('2026-11-25 18:56', 33.25226),
 ('2026-11-26 12:23', 33.25734), ('2026-11-27 09:03', 33.28702), ('2026-11-27 11:52', 33.28871), ('2026-11-28 07:31', 33.29009),
 ('2026-11-28 19:14', 33.31053), ('2026-11-29 12:45', 33.3107), ('2026-11-29 13:16', 33.31072), ('2026-11-29 16:06', 33.31094),
 ('2026-11-30 08:02', 33.32784)] + [('2026-11-30 20:30', 33.32786), ('2026-12-01 12:51', 33.40289), ('2026-12-02 06:56', 33.40539), ('2026-12-02 22:43', 33.40547), ('2026-12-03 09:18', 33.62335), ('2026-12-03 17:04', 33.6234)]
OTHER = [('2026-11-28 19:14', 33.3105), ('2026-11-17 13:42', 28.15096), ('2026-11-17 14:34', 28.1807), ('2026-11-18 06:28', 28.18965), ('2026-11-18 06:30', 28.1895), ('2026-11-18 06:32', 28.18965), ('2026-11-18 06:34', 28.18965), ('2026-11-19 08:10', 28.23441), ('2026-11-19 08:47', 28.23444), ('2026-11-19 08:57', 28.23441), ('2026-11-20 11:37', 28.24396), ('2026-11-20 21:09', 31.68161), ('2026-11-22 16:02', 33.17029), ('2026-11-22 16:11', 33.17029), ('2026-11-23 05:18', 33.17067), ('2026-11-23 18:58', 33.17067), ('2026-11-23 19:11', 33.17059), ('2026-11-24 11:20', 33.17067), ('2026-11-25 17:03', 33.2118), ('2026-11-25 17:49', 33.24213), ('2026-11-26 12:39', 33.25734)]     # every other scored submission (date, score) that did not raise the running best

def leaderboard_drift():
    import datetime as dt
    p = lambda d: dt.datetime.strptime(d, '%Y-%m-%d %H:%M')
    bx, by = [p(d) for d, _ in HIST], [s for _, s in HIST]
    ox, oy = [p(d) for d, _ in OTHER], [s for _, s in OTHER]
    fig, axes = plt.subplots(1, 2, figsize=(11, 3.6), gridspec_kw={'width_ratios': [1, 1.4]})
    import matplotlib.dates as mdates
    for ax, lo, hi, x0, x1 in ((axes[0], 27.2, 28.3, '2026-11-15 12:00', '2026-11-20 18:00'),
                               (axes[1], 33.08, 33.34, '2026-11-21 00:00', '2026-11-30 12:00')):
        ax.scatter(ox, oy, s=18, color=GRID, edgecolor=INK2, linewidth=0.6, label='other submissions', zorder=2)
        ax.step(bx, by, where='post', color=C1, label='running best', zorder=3)
        ax.scatter(bx, by, s=22, color=C1, edgecolor='white', linewidth=1.5, zorder=4)
        ax.set_ylim(lo, hi); ax.set_xlim(p(x0), p(x1)); ax.tick_params(axis='x', rotation=30)
        ax.xaxis.set_major_locator(mdates.DayLocator()); ax.xaxis.set_major_formatter(mdates.DateFormatter('%b %d'))
    axes[0].set_title('Nov 15-20: invsqrt and DQI rewrites'); axes[1].set_title('Nov 21-30: public part swaps')
    axes[0].set_ylabel('public leaderboard score')
    axes[1].annotate(f'{by[-1]:.5f}', (bx[-1], by[-1]), xytext=(-8, 6), textcoords='offset points', ha='right', color=INK)
    axes[1].legend(loc='lower right')
    show(fig)
    print('best per day:')
    days = {}
    for d, s in HIST:
        days[d[:10]] = s
    prev = None
    for d, s in days.items():
        print(f'  {d}  {s:.5f}' + (f'  ({s - prev:+.5f})' if prev else '')); prev = s

section(leaderboard_drift)

# %% [markdown] (cell 6)
# ## 2. EDA
# 
# ### 2.1 The circuits
# 
# Static operation counts from kickmix. For DQI and the inverse square root many operations are conditioned on measurement
# outcomes, so the scored per-shot Toffoli count is lower than the static count.

# %% [code] (cell 7)
def eda_circuits():
    rows = [('invsqrt.kmb', F / 'invsqrt.kmb'), ('dqi.kmb', F / 'dqi.kmb')] + \
           [(f'angle_k_{k}.kmb', F / 'dfthcsos' / f'angle_k_{k}.kmb') for k in range(15)]
    print('file           | qubits | static ops  | static Toffoli-like | CX          | measurements')
    for name, p in rows:
        c = km.Circuit.from_file(str(p), format='kmb')
        st = c.operation_statistics(); d = dict(st)
        print(f'{name:14} | {c.num_qubits:>6} | {len(c):>11,} | {int(st.num_toffoli_like):>19,} | {d.get("CX", 0):>11,} | {d.get("HMR", 0) + d.get("M", 0):>12,}')
        del c

section(eda_circuits)

# %% [markdown] (cell 8)
# ### 2.2 The chemistry word table
# 
# The chemistry state preparation applies 75 Givens rotations per row, for 1,219 rows. Each rotation angle is a `brot`-bit word
# loaded by one of 15 `ANGLE_k` circuits (5 words each). Below: the table's shape, how dense each bit position is, and how
# many rows are **dead** for each loader, meaning the amplitude reaching that rotation is below 1e-9, so the loaded value
# cannot matter there.

# %% [code] (cell 9)
def eda_words():
    global WORDS, EDGES, AMP
    z = np.load(F / 'dfthcsos' / 'submission.npz')
    WORDS, EDGES = np.array(z['angle_words']).astype(np.int64), np.array(z['tree_edges'])
    brot = max(1, int(WORDS.max()).bit_length())
    n, cols = WORDS.shape
    print(f'angle_words {WORDS.shape}, brot {brot}, tree_edges {EDGES.shape}, npz keys {z.files}')
    print('density of 1s by bit position (bit 0 = lowest):', np.round([((WORDS >> b) & 1).mean() for b in range(brot)], 3).tolist())
    vals, cnt = np.unique(WORDS, return_counts=True)
    print(f'distinct word values {len(vals)}; most common {dict(zip(vals[np.argsort(-cnt)[:5]].tolist(), np.sort(cnt)[::-1][:5].tolist()))}')
    AMP = np.zeros((n, cols)); vec = np.zeros((n, cols + 1)); vec[:, 0] = 1.0
    for r, (p, c) in enumerate(EDGES):
        AMP[:, r] = np.abs(vec[:, p])
        th = np.pi * WORDS[:, r] / 2 ** (brot - 1)
        pv, cv = vec[:, p].copy(), vec[:, c].copy()
        vec[:, p] = np.cos(th) * pv - np.sin(th) * cv
        vec[:, c] = np.sin(th) * pv + np.cos(th) * cv
    dead = AMP < 1e-9
    print('\nloader k | words | rows dead for all 5 words | rows dead for any word | dead word entries')
    for k in range(15):
        d = dead[:, 5 * k:5 * k + 5]
        print(f'{k:>8} | {5 * k}-{5 * k + 4:<3} | {int(d.all(1).sum()):>25} | {int(d.any(1).sum()):>22} | {int(d.sum()):>17}')
    print(f'total dead entries {int(dead.sum()):,} of {dead.size:,} ({dead.mean():.2%}): bits a loader may set freely')

section(eda_words)

# %% [markdown] (cell 10)
# ## 3. Hypotheses
# 
# Written before the experiments below; Section 7 checks each one against its result.
# 
# | # | hypothesis | test |
# |---|---|---|
# | H1 | invsqrt is limited by a few tight inputs, so relaxing them would cut the rotation T cost | 4.1: tolerance sweep over all 3,133,452 inputs |
# | H2 | DQI's leaderboard result depends on the salt, and the two DQI files differ in robustness | 4.2: replay of six salts for 3bfc0146 and b183c793 |
# | H3 | chemistry has slack left on at least one accuracy gate | 4.3: gate slack; 6.1: one-bit column rounding |
# | H4 | the gain since 33.17067 comes mainly from chemistry loaders, not from weights | 5: ablation |
# | H5 | the swaps since 33.29009 are independent: each part's gain adds up | 5: one-at-a-time vs all-at-once |
# | H6 | loader Toffolis follow the number of 1 bits loaded more than the number of free (dead) entries | 6.2 |
# | H7 | invsqrt cost depends on the size of `x`; DQI cost depends on the error weight | 6.3, 6.4 |

# %% [markdown] (cell 11)
# ## 4. Error analysis
# 
# ### 4.1 Inverse square root: where the phase tolerance goes
# 
# The verifier runs every `x` in `1..3,133,452` and needs `|phase − β/√x| ≤ tol(x) = 2⁻²⁴ β/√x` on every shot. Rotations
# finer than T are priced from the **smallest margin left over any x**, so a handful of tight inputs can set the T cost of
# all rotations. Each `x` is run once here and the signed `error / tol(x)` is kept.

# %% [code] (cell 12)
def invsqrt_tolerance():
    global INV
    c = km.Circuit.from_file(str(F / 'invsqrt.kmb'), format='kmb')
    spec = vinv.ProblemSpecInvSqrt.for_n_p(10, shots_per_x=1)
    x_reg, scratch = vinv.validate_registers(c, spec)
    xs_all = np.arange(1, spec.max_x + 1, dtype=np.uint64)
    target, tol = vinv.reference_values(spec, xs_all)
    B, CH = 1024, 64 * 1024
    n = -(-spec.max_x // B) * B
    tasks = [(s, min(s + CH, n), 1000 + i) for i, s in enumerate(range(0, n, CH))]

    def run(task):
        start, stop, seed = task
        sim = km.Simulator(batch_size=B, debug_print=False, counting_operations=True, seed=seed)
        xs_out, sr = [], []
        for s in range(start, stop, B):
            xs = (np.arange(s, s + B, dtype=np.uint64) % np.uint64(spec.max_x)) + np.uint64(1)
            sim.clear_for_shot()
            sim.write_across_shots(x_reg, vinv.to_bits(xs, spec.width))
            sim.do(c)
            theta = np.array([vinv.half_turns_to_units(sim.read_shot_phase(i)) for i in range(B)], dtype=np.uint64)
            err = (theta - target[xs - np.uint64(1)]).view(np.int64).astype(np.float64)
            xs_out.append(xs); sr.append(err / tol[xs - np.uint64(1)].astype(np.float64))
        st = sim.operation_statistics()
        return (np.concatenate(xs_out), np.concatenate(sr), int(st.num_toffoli_like), (stop - start),
                int(st.num_t_like), int(st.num_z_pow(min_clifford_hierarchy_level=4)))

    out = vinv._run_parallel(run, tasks, None)
    signed = np.zeros(spec.max_x, dtype=np.float64)
    for o in out:
        signed[o[0] - 1] = o[1]
    shots = sum(o[3] for o in out)
    toff, t_base, n_rot = (sum(o[i] for o in out) / shots for i in (2, 4, 5))
    ratio = np.abs(signed)
    w = int(np.argmax(ratio))
    print(f'Toffolis per shot {toff:.3f}, T {t_base:.2f}, rotations finer than T {n_rot:.2f}, qubits {c.num_qubits}')
    print(f'worst |error|/tol {ratio[w]:.6f} at x={w + 1}; mean signed ratio {signed.mean():+.4f}')
    for th in (0.5, 0.9, 0.99, 0.999):
        print(f'  inputs with |error|/tol > {th}: {int((ratio > th).sum()):>9,} ({(ratio > th).mean():.4%})')
    bl = np.floor(np.log2(np.arange(1, spec.max_x + 1))).astype(int) + 1
    print('\nbit length | inputs     | mean signed | p99 |ratio| | max |ratio|')
    for L in range(1, bl.max() + 1):
        m = bl == L
        print(f'{L:>10} | {m.sum():>10,} | {signed[m].mean():>+11.4f} | {np.quantile(ratio[m], 0.99):>12.4f} | {ratio[m].max():>11.4f}')
    margin = tol.astype(np.float64) * (1.0 - ratio)
    order = np.argsort(margin)
    def cost_at(m):
        eps = math.pi * m / 2 ** 64 / n_rot
        teq = toff + (t_base + n_rot * vinv.rotation_t_count(eps)) / vinv.T_PER_TOFFOLI
        return c.num_qubits * teq
    c0 = cost_at(margin[order[0]])
    print('\ninputs with the least margin (they set eps for every rotation):')
    for i in order[:8]:
        print(f'  x={i + 1:>8}  |error|/tol {ratio[i]:.6f}  margin {margin[i]:.4e}')
    print(f'cost as run {c0:,.3f}. If the n tightest inputs had the next margin:')
    for k in (1, 10, 100, 1000):
        cn = cost_at(margin[order[k]])
        print(f'  n={k:>5}: invsqrt cost {cn:,.3f} ({100 * (cn / c0 - 1):+.4f}%)')
    INV = dict(c=c, spec=spec, x_reg=x_reg, toff=toff, worst=float(ratio[w]), worst_x=w + 1, n90=int((ratio > 0.9).sum()),
               tight=int(np.isclose(margin[order[:100]], margin[order[0]], rtol=1e-6).sum()),
               relax100=100 * (1 - cost_at(margin[order[100]]) / c0))
    fig, axes = plt.subplots(1, 2, figsize=(11, 3.4))
    axes[0].hist(ratio, bins=100, color=C1, edgecolor='white', linewidth=0.5)
    axes[0].set_yscale('log'); axes[0].set_xlabel('|error| / tol(x)'); axes[0].set_ylabel('inputs (log)')
    axes[0].set_title('How much of its tolerance each input uses')
    Ls = np.arange(1, bl.max() + 1)
    axes[1].plot(Ls, [np.quantile(ratio[bl == L], 0.99) for L in Ls], color=C1, marker='o', ms=4, label='p99')
    axes[1].plot(Ls, [ratio[bl == L].max() for L in Ls], color=C2, marker='o', ms=4, label='max')
    axes[1].plot(Ls, [signed[bl == L].mean() for L in Ls], color=C3, marker='o', ms=4, label='mean signed')
    axes[1].axhline(1, color=INK2, lw=1, ls='--'); axes[1].set_xlabel('bit length of x'); axes[1].set_ylabel('error / tol')
    axes[1].set_title('Error drift across input sizes'); axes[1].legend(ncol=3, loc='lower right')
    show(fig)

section(invsqrt_tolerance)

# %% [markdown] (cell 13)
# ### 4.2 DQI: which shots fail, and what the salt does
# 
# DQI is the only task with a stochastic penalty. Test cases and measurement outcomes are seeded from the circuit's SHA-256
# plus a salt, and the leaderboard salt is secret. Replaying the verifier's batches under several salts shows the error
# weight `k` of every failed shot and how far the score can move. Both DQI files scored with 0 failures on their
# leaderboard draws (3bfc0146 in 59147425, b183c793 in 59105008), so the replay below decides between them. 3bfc0146 is
# 6f292c66 with two commuting gates swapped: the circuit is the same, but changing even one byte changes the draw.

# %% [code] (cell 14)
SALTS = ['notebook-verification', '', 'xai-1', 'xai-2', 'xai-3', 'xai-4']

def dqi_replay(name, salts):
    c = km.Circuit.from_file(str(SETS[name] / 'dqi.kmb'), format='kmb')
    spec = vdqi.ProblemSpecDQI.benchmark_instance()
    syn_q, mbuc_b, anc = vdqi.validate_registers(c, spec)
    syn, mb = km.array(syn_q), km.array(mbuc_b)
    wp = vdqi.optimal_dqi_weights(spec.m, spec.max_errors, spec.degree, spec.r) ** 2
    tables = vdqi.FieldTables(km.GF2Field(spec.degree))
    chash = vdqi._circuit_sha256(c)
    B = vdqi.DEFAULT_BATCH_SIZE

    def run(task):
        start, rng_seed, sim_seed, shots = task
        if shots is None:
            weights = np.random.default_rng(rng_seed).choice(len(wp), size=B, p=wp)
            syndromes, mbuc, phases = vdqi.sample_shots(spec, tables, np.random.default_rng(rng_seed), B, wp)
        else:
            weights, syndromes, mbuc, phases = shots
        sim = km.Simulator(batch_size=B, debug_print=False, counting_operations=True, seed=sim_seed)
        sim.use_same_registers_as(c)
        inp = vdqi.to_bits(syndromes, spec.degree)
        sim.write_across_shots(syn, inp)
        sim.write_across_shots(mb, vdqi.to_bits(mbuc, spec.degree))
        sim.do(c)
        flipped = sim.read_phase_flipped_across_shots()
        diff = sim.read_across_shots(syn) ^ inp
        junk = sim.read_across_shots(anc) if len(anc) else np.zeros((0, B), bool)
        val = diff.any(axis=0) | junk.any(axis=0)
        ph = (flipped ^ phases) & ~val
        fails = [(int(weights[i]), 'value' if val[i] else 'phase') for i in np.flatnonzero(val | ph)]
        return int(val.sum()), int(ph.sum()), int(sim.operation_statistics().num_toffoli_like), fails

    rows = []
    for salt in salts:
        t = time.time()
        base = vdqi._initial_seed(chash, salt)
        starts = range(0, spec.num_shots, B)
        seeds = np.random.SeedSequence(base, pool_size=8).generate_state(8 * len(starts), dtype=np.uint64).reshape(-1, 2, 4)
        tasks = [(s, int.from_bytes(seeds[i, 0], 'little'), int.from_bytes(seeds[i, 1], 'little'), None) for i, s in enumerate(starts)]
        res = vdqi._run_parallel(run, tasks, None)
        ve, pe = sum(r[0] for r in res), sum(r[1] for r in res)
        T = sum(r[2] for r in res) / spec.num_shots
        eps = vdqi.clopper_pearson_upper_bound(ve + pe, spec.num_shots, log2_delta=vdqi.DEFAULT_LOG2_DELTA)
        cost = vdqi.repetition_overhead(eps) * c.num_qubits ** 2 * T
        fails = [f for r in res for f in r[3]]
        rows.append((salt or '(empty)', ve, pe, T, cost, gm({**COST, 'dqi': cost}), fails))
        print(f'{name} salt {salt or "(empty)"!r:24} value {ve} phase {pe} T {T:.2f} -> GM {rows[-1][5]:.5f}  '
              f'failed k: {sorted(f[0] for f in fails)}  [{time.time() - t:.0f} s]', flush=True)
    return rows, dict(c=c, spec=spec, wp=wp, tables=tables, run=run)

def dqi_salts():
    global DQ, DQROWS
    DQROWS = {}
    for name in (MAIN, ROBUST):
        rows, ctx = dqi_replay(name, SALTS)
        DQROWS[name] = rows
        if name == MAIN:
            DQ = ctx
        g = np.array([r[5] for r in rows]); f = [r[1] + r[2] for r in rows]
        print(f'  {name}: failures per salt {f}; GM min {g.min():.5f} median {np.median(g):.5f} max {g.max():.5f}\n')
    fig, ax = plt.subplots(figsize=(9, 3.2))
    xs = np.arange(len(SALTS))
    for off, (name, col, lab) in zip((-0.12, 0.12), ((MAIN, C1, 'DQI 3bfc0146 (current)'), (ROBUST, C2, 'DQI b183c793 (33.31072)'))):
        rows = DQROWS[name]
        ax.scatter(xs + off, [r[5] for r in rows], s=60, color=col, edgecolor='white', linewidth=2, label=lab, zorder=3)
        for x, r in zip(xs + off, rows):
            ax.annotate(f'{r[1] + r[2]}', (x, r[5]), xytext=(0, 7), textcoords='offset points', ha='center', color=INK2, fontsize=8)
    ax.set_xticks(xs, [r[0] for r in DQROWS[MAIN]]); ax.set_xlabel('verifier salt (numbers: failed shots)')
    lo_, hi_ = ax.get_ylim(); ax.set_ylim(lo_, hi_ + 0.15 * (hi_ - lo_))
    ax.set_ylabel('geometric mean'); ax.set_title('Salt drift: the same files, six draws of the DQI test', pad=12)
    ax.legend(loc='lower left'); show(fig)

section(dqi_salts)

# %% [markdown] (cell 15)
# ### 4.3 Chemistry: how close the weights sit to the accuracy gates
# 
# Chemistry has no stochastic part. The verifier checks three gates (`error_1 ≤ 0.02`, `error_2 ≤ 0.02`, `E_gap > 3.914898`)
# and scores `λ_eff`. Refits push `λ_eff` down until the gates bind, so the slack left on each gate shows which constraint
# is holding the score up.

# %% [code] (cell 16)
def chem_gates():
    r = verify(MAIN, 'dfthcsos')
    z = np.load(F / 'dfthcsos' / 'submission.npz')
    m = evaluate_words(load_inputs({k: np.asarray(z[k]) for k in z.files}), WORDS, EDGES, max(1, int(WORDS.max()).bit_length()))
    print('verifier status', r['status'], '| lambda_eff', float(r['lambda_eff']))
    for k, lim, kind in (('error_1', 0.02, 'max'), ('error_2', 0.02, 'max'), ('E_gap', 3.914898, 'min')):
        v = float(m[k]); slack = (lim - v) if kind == 'max' else (v - lim)
        print(f'  {k:8} {v:.12f}  limit {lim}  slack {slack:+.3e}  {"BINDING" if abs(slack) < 1e-8 else "loose"}')
    print('  Lambda  ', float(m['Lambda']), '(must stay above 49)')
    global SLACK
    SLACK = {'error_1': 0.02 - float(m['error_1']), 'error_2': 0.02 - float(m['error_2']), 'E_gap': float(m['E_gap']) - 3.914898}

section(chem_gates)

# %% [markdown] (cell 17)
# ## 5. Ablation and part drift: swap one part back at a time
# 
# Each row replaces exactly one part of the 33.62340 set with a predecessor, re-runs the official verifier for that task
# (same salt), and recomputes the geometric mean:
# 
# - **inverse square root**: c52e0b94 (36 qubits) → 6709af70 (33.31072 set, 37 qubits) → b08370f2 (33.29009) → 75e43352 (33.28871) → bb676b95 (33.17067)
# - **chemistry**: cb4ff0b9 → 6a16f180 (33.31072 set) → 905b24bf (33.31053) → f2b6cc37 (33.29009) → 0395a644 (33.28871) → e337917c (33.17067, 3,357-Toffoli loaders per pass)
# - **DQI**: 3bfc0146 → b183c793 (the 33.31072 set's DQI)
# 
# The DQI row uses this notebook's salt; on the leaderboard each file draws its own salt.

# %% [code] (cell 18)
PRED = ['predecessor_33_29009', 'predecessor_33_28871', 'predecessor_33_17067']
NEWEST = {'invsqrt': ['predecessor_33_31072'], 'dfthcsos': ['predecessor_33_31072', 'salt_robust_33_3105']}   # steps since 33.29009

def ablation():
    global ABL
    base = gm(COST)
    swaps = [(t, n) for t in ('invsqrt', 'dfthcsos') for n in NEWEST[t] + PRED] + [('dqi', ROBUST)]
    print(f'full 33.62340 set on this salt: {base:.5f}\n')
    ABL = []
    for task, name in swaps:
        r = verify(name, task)
        c = {**COST, task: float(r['score'])}
        if task == 'dfthcsos':
            extra = f'lambda {float(r["lambda_eff"]):.9f}, Toffolis {float(r["toffoli_count"]):.0f}'
        elif task == 'invsqrt':
            extra = f'Toffolis/shot {float(r["toffoli_count"]):.4f}, Q {r["num_qubits"]}'
        else:
            extra = f'Toffolis/shot {float(r["toffoli_count"]):.2f}, failures {r["value_errors"]}+{r["phase_errors"]}'
        ABL.append((task, name, gm(c), extra))
    print('swap back                              | geometric mean | change vs 33.62340 set  | detail')
    for task, name, g, extra in ABL:
        print(f'{task:9} from {name:24} | {g:>14.5f} | {g - base:>+22.5f} | {extra}')

    # H5: one-at-a-time vs all-at-once for the newest step
    old = {t: float(verify('predecessor_33_29009', t)['score']) for t in REF}
    sep = sum(g - base for t, n, g, _ in ABL if n == 'predecessor_33_29009') + sum(g - base for t, n, g, _ in ABL if t == 'dqi')
    print(f'\nall three parts back to the 33.29009 set: {gm(old):.5f} (leaderboard 33.29009); '
          f'sum of single swaps {base + sep:.5f}, interaction {gm(old) - (base + sep):+.6f}')

    # share of the gain since 33.17067
    old = {t: float(verify('predecessor_33_17067', t)['score']) for t in ('invsqrt', 'dfthcsos')}
    old['dqi'] = float(verify('predecessor_33_17067', 'dqi')['score'])
    g0 = gm(old); tot = math.log(base / g0)
    print(f'all three parts back to the 33.17067 set: {g0:.5f} (leaderboard 33.17067)')
    print('share of the gain 33.17067 -> 33.62340 by part (log scale):')
    for t in ('invsqrt', 'dfthcsos', 'dqi'):
        print(f'  {t:9} {math.log(old[t] / COST[t]) / 3 / tot:>7.2%}')
    r_old, r_new = VER[('predecessor_33_17067', 'dfthcsos')], VER[(MAIN, 'dfthcsos')]
    lam_part = math.log(float(r_old['lambda_eff']) / float(r_new['lambda_eff']))
    tof_part = math.log(float(r_old['toffoli_count']) / float(r_new['toffoli_count']))
    print(f'  chemistry split: loaders (Toffolis) {tof_part / (lam_part + tof_part):.2%}, weights (lambda_eff) {lam_part / (lam_part + tof_part):.2%}')

    fig, ax = plt.subplots(figsize=(9, 3.4))
    short = {'predecessor_33_31072': '33.31072 set', 'salt_robust_33_3105': '33.31053 set', 'predecessor_33_29009': '33.29009 set', 'predecessor_33_28871': '33.28871 set',
             'predecessor_33_17067': '33.17067 set'}
    lab = [f'{t} from {short[n]}' for t, n, _, _ in ABL]
    d = [g - base for _, _, g, _ in ABL]
    col = [{'invsqrt': C1, 'dfthcsos': C2, 'dqi': C3}[t] for t, _, _, _ in ABL]
    ax.barh(range(len(d)), d, color=col, height=0.6, edgecolor='white', linewidth=2)
    ax.set_yticks(range(len(d)), lab); ax.invert_yaxis(); ax.axvline(0, color=INK2, lw=1)
    for i, v in enumerate(d):
        ax.annotate(f'{v:+.4f}', (v, i), xytext=(-4, 0), textcoords='offset points', ha='right', va='center', color=INK, fontsize=8)
    ax.set_xlabel('change in geometric mean when this one part is swapped back')
    ax.set_title('Ablation: what each part is worth today'); show(fig)

section(ablation)

# %% [markdown] (cell 19)
# ### 5.1 Part drift across the sets
# 
# The same verified costs, read the other way: how each task's `reference / cost` moved from the 33.17067 set to today's,
# indexed to the 33.17067 set (one axis, percent change). DQI is 6f78ecdd in the first three sets, b183c793 in the 33.31072 set and 3bfc0146 now.

# %% [code] (cell 20)
def part_drift():
    sets = ['portfolio_33_32784', 'portfolio_33_40289', 'portfolio_33_40539', 'portfolio_33_40547', 'portfolio_33_62335'] + [MAIN]
    names = [f'{LEADERBOARD[s_]:.5f}' for s_ in sets]
    cost = {t: [float(verify(s, t)['score']) for s in sets] for t in ('invsqrt', 'dfthcsos')}
    cost['dqi'] = [float(verify(s, 'dqi')['score']) for s in sets]
    fig, ax = plt.subplots(figsize=(8, 3.4))
    for t, col in (('invsqrt', C1), ('dfthcsos', C2), ('dqi', C3)):
        y = [100 * (cost[t][0] / c - 1) for c in cost[t]]
        ax.plot(names, y, color=col, marker='o', ms=6, label=t)
        ax.annotate(f'{y[-1]:+.2f}%', (len(names) - 1, y[-1]), xytext=(8, 0), textcoords='offset points', va='center', color=INK, fontsize=8)
    ax.set_ylabel('reference/cost vs 33.17067 set (%)'); ax.set_xlabel('portfolio (leaderboard score)')
    ax.set_title('Part drift: which task moved at each step'); ax.legend(loc='upper left'); show(fig)
    print('set       | invsqrt cost  | chemistry cost   | chemistry lambda_eff | chemistry Toffolis')
    for s, n in zip(sets, names):
        r = VER[(s, 'dfthcsos')]
        print(f'{n:9} | {float(VER[(s, "invsqrt")]["score"]):>13,.3f} | {float(r["score"]):>16,.1f} | {float(r["lambda_eff"]):>20.9f} | {float(r["toffoli_count"]):>8.0f}')

section(part_drift)

# %% [markdown] (cell 21)
# ## 6. Explainability
# 
# ### 6.1 Chemistry: which angle columns carry the error budget
# 
# For each of the 75 Givens columns, the lowest bit is rounded away and the table re-scored with the official
# `evaluate_words`. The change in `error_1`, `error_2` and `λ_eff` shows how much of the budget rests on that column's last
# bit. With the gates binding (4.3), any column whose rounding still passes would be a place to store one bit less.

# %% [code] (cell 22)
def chem_columns():
    z = np.load(F / 'dfthcsos' / 'submission.npz')
    inputs = load_inputs({k: np.asarray(z[k]) for k in z.files})
    brot = max(1, int(WORDS.max()).bit_length())
    base = evaluate_words(inputs, WORDS, EDGES, brot)
    keys = ('error_1', 'error_2', 'lambda_eff')
    out = []
    for col in range(WORDS.shape[1]):
        tr = WORDS.copy()
        tr[:, col] = (((tr[:, col] + 1) >> 1) << 1) % (1 << brot)
        m = evaluate_words(inputs, tr, EDGES, brot)
        out.append((col, *(float(m[k]) - float(base[k]) for k in keys), passes_accuracy(m)))
    out.sort(key=lambda r: -r[2])
    print('column | loader | d error_1  | d error_2  | d lambda_eff | passes')
    for r in out[:12] + out[-4:]:
        print(f'{r[0]:>6} | {r[0] // 5:>6} | {r[1]:+.3e} | {r[2]:+.3e} | {r[3]:+.3e} | {r[4]}')
    e2 = np.array([r[2] for r in out])
    global NPASS
    NPASS = (sum(r[4] for r in out), len(out))
    byc = sorted(out)
    fig, ax = plt.subplots(figsize=(11, 3.0))
    ax.bar([r[0] for r in byc], [r[2] for r in byc], color=C1, width=0.8, edgecolor='white', linewidth=1)
    ax.axhline(0.02 - float(base['error_2']), color=C2, lw=1.5, ls='--', label='slack left on error_2')
    ax.set_yscale('log'); ax.set_xlabel('angle column (loader = column // 5)'); ax.set_ylabel('error_2 increase (log)')
    ax.set_title('Sensitivity: error_2 increase from dropping one bit of a column'); ax.legend(loc='upper right'); show(fig)
    print(f'{sum(r[4] for r in out)} of {len(out)} columns pass with one bit less. '
          f'Top 10 columns hold {np.sort(e2)[::-1][:10].sum() / e2.sum():.1%} of the summed error_2 increase.')

section(chem_columns)

# %% [markdown] (cell 23)
# ### 6.2 Chemistry: what a loader's Toffoli count follows
# 
# Each `ANGLE_k` circuit XORs the change from the previous batch into the word registers (`delta_k = batch_k ⊕ batch_{k−1}`).
# Its Toffoli count is set against the number of 1 bits it loads and the number of dead (free) entries it may set freely.

# %% [code] (cell 24)
def chem_loaders():
    brot = max(1, int(WORDS.max()).bit_length())
    K, J = 15, 5
    bits = ((WORDS.reshape(-1, K, J)[..., None] >> np.arange(brot)) & 1).reshape(-1, K, J * brot)
    d = bits.copy(); d[:, 1:] ^= bits[:, :-1]
    ones = d.sum(axis=(0, 2))
    dead = (AMP < 1e-9).reshape(-1, K, J).sum(axis=(0, 2))
    tof = []
    print('  k | Toffolis | qubits | 1 bits loaded | dead entries')
    for k in range(K):
        ck = km.Circuit.from_file(str(F / 'dfthcsos' / f'angle_k_{k}.kmb'), format='kmb')
        t = int(ck.operation_statistics().num_toffoli_like); tof.append(t)
        print(f'{k:>3} | {t:>8} | {ck.num_qubits:>6} | {int(ones[k]):>13} | {int(dead[k]):>12}')
    print(f'sum {sum(tof)} Toffolis per pass (2 passes)')
    print(f'correlation of Toffolis with 1 bits {np.corrcoef(tof, ones)[0, 1]:+.3f}, with dead entries {np.corrcoef(tof, dead)[0, 1]:+.3f}')
    global CORR
    CORR = (float(np.corrcoef(tof, ones)[0, 1]), float(np.corrcoef(tof, dead)[0, 1]))
    fig, axes = plt.subplots(1, 2, figsize=(10, 3.2), sharey=True)
    for ax, x, lab in ((axes[0], ones, '1 bits loaded'), (axes[1], dead, 'dead (free) entries')):
        ax.scatter(x, tof, s=50, color=C1, edgecolor='white', linewidth=2, zorder=3)
        for k in range(K):
            ax.annotate(str(k), (x[k], tof[k]), xytext=(5, 3), textcoords='offset points', color=INK2, fontsize=8)
        ax.set_xlabel(lab); ax.set_title(f'r = {np.corrcoef(tof, x)[0, 1]:+.2f}')
    axes[0].set_ylabel('loader Toffolis'); show(fig)

section(chem_loaders)

# %% [markdown] (cell 25)
# ### 6.3 DQI: Toffolis per error weight
# 
# The test distribution puts most shots at high error weight. If the decoder's cost depends on `k`, the scored `T` is
# `Σ_k P(k) T_k`, and a cut at common weights is worth far more than one at rare weights. One batch of 256 shots runs at
# each `k`.

# %% [code] (cell 26)
def dqi_by_weight():
    c, spec, wp, tables, run = DQ['c'], DQ['spec'], DQ['wp'], DQ['tables'], DQ['run']
    B = vdqi.DEFAULT_BATCH_SIZE
    tasks = []
    for k in range(len(wp)):
        onehot = np.zeros(len(wp)); onehot[k] = 1.0
        syn, mb, ph = vdqi.sample_shots(spec, tables, np.random.default_rng(10_000 + k), B, onehot)
        tasks.append((k, 0, 20_000 + k, (np.full(B, k), syn, mb, ph)))
    res = vdqi._run_parallel(run, tasks, None)
    Tk = np.array([r[2] / B for r in res]); fk = np.array([r[0] + r[1] for r in res])
    print(' k | P(k)      | Toffolis/shot | share of scored T | failures in 256')
    for k in range(len(wp)):
        if wp[k] > 1e-6 or fk[k]:
            print(f'{k:>2} | {wp[k]:.3e} | {Tk[k]:>13.1f} | {wp[k] * Tk[k] / (wp @ Tk):>16.3%} | {fk[k]}')
    print(f'sum_k P(k) T_k = {wp @ Tk:.1f}; P(k >= 30) = {wp[30:].sum():.3f}')
    global DQK
    DQK = dict(Tk=Tk, fk=fk, wp=wp)
    fig, axes = plt.subplots(1, 2, figsize=(11, 3.2))
    ks = np.arange(len(wp))
    axes[0].bar(ks, wp, color=C1, width=0.8, edgecolor='white', linewidth=1); axes[0].set_yscale('log'); axes[0].set_ylim(1e-12, 1)
    axes[0].set_xlabel('error weight k'); axes[0].set_ylabel('P(k) (log)'); axes[0].set_title('Test distribution of error weights')
    axes[1].plot(ks, fk / B, color=C2, marker='o', ms=4); axes[1].set_xlabel('error weight k')
    axes[1].set_ylabel('failure rate in 256 shots'); axes[1].set_title('Decoder failures by weight'); show(fig)

section(dqi_by_weight)

# %% [markdown] (cell 27)
# ### 6.4 Inverse square root: Toffolis against the size of `x`
# 
# Conditioned Toffolis count only on shots that fire them, so the mean cost can depend on the input. Each row runs 1,024
# random `x` of one bit length; since every `x` is weighted equally, the longest bit lengths dominate the scored mean.

# %% [code] (cell 28)
def invsqrt_by_size():
    c, spec, x_reg = INV['c'], INV['spec'], INV['x_reg']
    global INVSIZE
    rng = np.random.default_rng(7); total = 0.0; INVSIZE = []
    print('bit length | Toffolis/shot | weight')
    for L in range(1, int(spec.max_x).bit_length() + 1):
        lo, hi = 1 << (L - 1), min((1 << L) - 1, spec.max_x)
        xs = rng.integers(lo, hi, size=1024, endpoint=True).astype(np.uint64)
        sim = km.Simulator(batch_size=1024, debug_print=False, counting_operations=True, seed=L)
        sim.write_across_shots(x_reg, vinv.to_bits(xs, spec.width)); sim.do(c)
        t = sim.operation_statistics().num_toffoli_like / 1024; w = (hi - lo + 1) / spec.max_x
        total += w * t; INVSIZE.append(t)
        print(f'{L:>10} | {t:>13.2f} | {w:>7.3%}')
    print(f'weighted mean {total:.2f} against the full sweep {INV["toff"]:.2f}')

section(invsqrt_by_size)
print(f'total runtime {time.time() - T0:.0f} s')

# %% [markdown] (cell 29)
# ## 7. Findings
# 
# The cell below writes this section from the results above, so it always matches the run.

# %% [code] (cell 30)
from IPython.display import Markdown, display
def findings():
    g = gm(COST); L = []
    A = lambda s: L.append(s)
    A(f'**Score.** The official verifiers give **{g:.5f}** on this notebook\'s salt for the files that scored '
      f'{LEADERBOARD[MAIN]} on the leaderboard. Shares of ln(score): ' + ', '.join(
      f'{t} {math.log(REF[t] / COST[t]) / (3 * math.log(g)):.1%}' for t in REF) + '.')
    A('')
    A('| # | hypothesis | result | verdict |')
    A('|---|---|---|---|')
    A(f"| H1 | a few tight invsqrt inputs drive the rotation cost | worst input uses {INV['worst']:.4%} of its tolerance (x = {INV['worst_x']}); "
      f"{INV['tight']} of the 100 tightest inputs share the minimum margin; relaxing the 100 tightest would save only {INV['relax100']:.2f}% | "
      f"{'rejected: the angles sit at a minimax optimum, no single input is the bottleneck' if INV['tight'] > 1 else 'supported'} |")
    f = {n: [r[1] + r[2] for r in rows] for n, rows in DQROWS.items()}
    med = {n: float(np.median([r[5] for r in rows])) for n, rows in DQROWS.items()}
    A(f"| H2 | DQI depends on the salt; the two files differ | failures per salt: 3bfc0146 {f[MAIN]}, b183c793 {f[ROBUST]}; median GM {med[MAIN]:.5f} vs {med[ROBUST]:.5f} | "
      f"{'supported: 3bfc0146 is at least as robust' if med[MAIN] >= med[ROBUST] else 'supported: b183c793 is the more robust file'} |")
    A(f"| H3 | chemistry has slack on a gate | slack error_1 {SLACK['error_1']:.1e}, error_2 {SLACK['error_2']:.1e}, E_gap {SLACK['E_gap']:.1e}; "
      f"{NPASS[0]} of {NPASS[1]} columns pass with one bit less | {'rejected: all three gates bind' if max(SLACK.values()) < 1e-8 else 'supported'} |")
    r_old, r_new = VER[('predecessor_33_17067', 'dfthcsos')], VER[(MAIN, 'dfthcsos')]
    lp = math.log(float(r_old['lambda_eff']) / float(r_new['lambda_eff'])); tp = math.log(float(r_old['toffoli_count']) / float(r_new['toffoli_count']))
    A(f"| H4 | the chemistry gain since 33.17067 is loaders, not weights | loaders {tp / (lp + tp):.1%}, weights {lp / (lp + tp):.1%} | "
      f"{'supported' if tp > lp else 'rejected'} |")
    old = {t: float(verify('predecessor_33_29009', t)['score']) for t in REF}
    base = g; single = sum(gg - base for t, n, gg, _ in ABL if n == 'predecessor_33_29009') + sum(gg - base for t, n, gg, _ in ABL if t == 'dqi')
    inter = gm(old) - (base + single)
    A(f"| H5 | the newest swaps are independent | all three parts back to 33.29009: {gm(old):.5f}; sum of single swaps {base + single:.5f}; interaction {inter:+.1e} | "
      f"{'supported: the score is a product over tasks, so swaps in different tasks cannot interact' if abs(inter) < 1e-4 else 'rejected'} |")
    A(f"| H6 | loader Toffolis follow 1 bits more than dead entries | r(Toffolis, 1 bits) {CORR[0]:+.2f}, r(Toffolis, dead) {CORR[1]:+.2f} | "
      f"{'rejected: free entries matter more' if abs(CORR[1]) > abs(CORR[0]) else 'supported'} |")
    Tk, wp = DQK['Tk'], DQK['wp']; live = wp > 1e-6
    A(f"| H7 | cost depends on x size / error weight | invsqrt Toffolis/shot {min(INVSIZE):.1f}–{max(INVSIZE):.1f} over all bit lengths; "
      f"DQI {Tk[live].min():.0f}–{Tk[live].max():.0f} over weights with P(k) > 1e-6 | rejected: both are flat (spread {100 * (max(INVSIZE) / min(INVSIZE) - 1):.2f}% and {100 * (Tk[live].max() / Tk[live].min() - 1):.2f}%) |")
    A('')
    A('**Ablation.** Change in the geometric mean when one part is swapped back: ' + '; '.join(
      f'{t} from {n.replace("predecessor_", "").replace("_", ".")} {gg - base:+.5f}' for t, n, gg, _ in ABL) + '.')
    display(Markdown('\n'.join(L)))

section(findings)

# %% [markdown] (cell 31)
# ### Experiments run outside this notebook (same day, exact checks)
# 
# - **Rotation refit of invsqrt 6709af70.** A bit-parallel simulator over all 3,133,452 inputs (1402.379 Toffolis per shot
#   against the verifier's 1402.375) fed a cutting-plane LP that refits all 33 sub-T angles. The minimum margin moves by
#   a factor of 1.000 (0.0002 cost units), and dropping any one rotation is infeasible. The angles are already minimax.
# - **Resynthesis bound for chemistry loader 14** (the last loader, 285 dead entries). Treating every dead entry and every
#   unused address as free, and allowing any XOR rewiring, none of its 205 Toffoli products can be removed. A saving would
#   need a new product basis.
# - **Dead-word, rounding and weight-only refits** on the same chemistry table were closed earlier: the weights sit at a
#   KKT point with all three gates active.
# 
# **What this means.** Inside the current circuits there is no free cost left: invsqrt angles are minimax, chemistry gates
# and columns are tight, and loader products are irredundant. Further gains need new constructions or better public parts. The 36-qubit invsqrt in this set is
# one: it removes a qubit (worth about +0.30 at equal gates) but needs 2.6% more Toffoli-equivalents per shot, so the net is about +0.017.
# 10% fewer loader Toffolis would be worth about +0.58.

# %% [markdown] (cell 32)
# ## 8. Domain knowledge graph: from these results to the next experiment
# 
# Sections 4 to 6 answer questions about the current files. To decide what to try next, those answers have to be joined with
# everything already tried. The graph below does that. It is built by `src/knowledge_graph.py` from the project's 161
# experiment records and the floor's own cost factors. It has seven node kinds:
# 
# | kind | examples | edges |
# |---|---|---|
# | task | invsqrt, dqi, dfthcsos | |
# | cost term | qubits, Toffolis, lambda_eff, failed shots | cost-of → task |
# | component | chemistry loaders, DQI decoder, invsqrt Newton | drives → cost, part-of → task |
# | constraint | invsqrt tolerance, chemistry gates, DQI salt | |
# | technique | loader synthesis, weight refit, qubit reuse, public merge … | targets → component, limited-by → constraint, requires → technique |
# | experiment | each recorded attempt, outcome success / closed / open | tests → technique, closes → technique (exact bounds) |
# | evidence | this notebook's H1–H7 verdicts | closes / supports → technique |
# 
# **Ranking.** The ranking uses three quantities:
# 
# - *lever*: the GM gain if a technique's whole headroom were won, from d ln GM = ⅓ d ln cost.
# - *p*: a Beta(1, 1) posterior on the technique's own record, with three adjustments:
#   - ×0.1 when an exact bound closed the technique on the current files;
#   - capped at the p of any technique it *requires*;
#   - for public merges, the hit rate over the last six days.
# - *EV* = lever × p.
# 
# The cell then folds in this run's evidence:
# 
# - A rejected hypothesis closes a technique (p × 0.1).
# - A supported one that exposes slack raises p by half.

# %% [code] (cell 33)
KG = json.loads(r'''{"nodes":[{"id":"invsqrt","kind":"task","desc":"Q * (Toffoli + T/4), every x <= 3,133,452 within tolerance"},{"id":"dqi","kind":"task","desc":"Q * Toffoli per shot, R = 1.191 only at 0 failed shots on the salt"},{"id":"dfthcsos","kind":"task","desc":"lambda_eff * T * Q, gated by error_1, error_2 <= 0.02 and E_gap > 3.914898"},{"id":"invsqrt.qubits","kind":"cost","value":36},{"id":"invsqrt.toffoli_eq","kind":"cost","value":1671.0904478332195},{"id":"dqi.qubits","kind":"cost","value":900},{"id":"dqi.toffolis","kind":"cost","value":316115.43},{"id":"dqi.failures","kind":"cost","value":0},{"id":"dfthcsos.lambda_eff","kind":"cost","value":46.91065903646806},{"id":"dfthcsos.toffolis","kind":"cost","value":13108},{"id":"dfthcsos.qubits","kind":"cost","value":405},{"id":"invsqrt.newton","kind":"component","desc":"37q Newton-Raphson arithmetic"},{"id":"invsqrt.rotations","kind":"component","desc":"33 sub-T phase rotations"},{"id":"dqi.decoder","kind":"component","desc":"Hankel middle-product key-equation solver, GF(2^12) at 42 Toffolis/mult"},{"id":"dqi.syndrome","kind":"component","desc":"840 syndrome qubits + 60 helpers"},{"id":"chem.loaders","kind":"component","desc":"15 angle loaders x 2 passes = 6608 T"},{"id":"chem.stateprep","kind":"component","desc":"state prep + Givens = 6500 T"},{"id":"chem.weights","kind":"component","desc":"DFTHC-SOS factor weights (npz)"},{"id":"chem.shape","kind":"component","desc":"rank / rows / brot of the factorization"},{"id":"portfolio","kind":"component","desc":"which public file is used per task"},{"id":"invsqrt.tolerance","kind":"constraint","desc":"worst |error|/tol 0.999 at x=426: no slack to trade"},{"id":"chem.gates","kind":"constraint","desc":"error_1, error_2 <= 0.02 and E_gap > 3.914898 bind at the floor (notebook 4.3)"},{"id":"dqi.salt","kind":"constraint","desc":"one failed shot ~ -0.05 GM; floor DQI fails ~6e-6 per shot (paired-shot study)"},{"id":"loader.exactness","kind":"constraint","desc":"approximate words cost >> the Toffolis they save (lsb pricing)"},{"id":"public_merge","kind":"technique","headroom":0.003,"headroom_source":"public per-task bests moved ~0.1-0.3%/day (daily-frontier-pickup); the GM gain is roughly a third of that","lever_gm":0.0755,"p":0.3333333333333333,"ev_gm":0.025166666666666664},{"id":"chem_weight_refit","kind":"technique","headroom":0.002,"headroom_source":"weights sit on the binding gates; best historical refit about 0.2% lambda","lever_gm":0.022438045532369735,"p":0.006666666666666667,"ev_gm":0.00014958697021579825},{"id":"chem_loader_synthesis","kind":"technique","headroom":0.1,"headroom_source":"counting bound ~164 vs 205-245 Toffolis per loader (loader-relaxed-lsb)","lever_gm":1.1808595873897854,"p":0.005263157894736842,"ev_gm":0.006215050459946239},{"id":"chem_loader_approx","kind":"technique","headroom":0.0,"headroom_source":"closed: priced at 2,857 Toffoli-eq per 80 flips","lever_gm":-0.0,"p":0.006666666666666667,"ev_gm":-0.0},{"id":"chem_shape","kind":"technique","headroom":0.05,"headroom_source":"model-only ratios (dfthcsos-shape-retrain)","lever_gm":0.5748849848367893,"p":0.005263157894736842,"ev_gm":0.003025710446509417},{"id":"invsqrt_rotation","kind":"technique","headroom":0.0001,"headroom_source":"rotfit 6709af70: 0.0002 cost units","lever_gm":0.0011208360427360901,"p":0.016666666666666666,"ev_gm":1.8680600712268168e-05},{"id":"invsqrt_width","kind":"technique","headroom":0.02702702702702703,"headroom_source":"one qubit of 37","lever_gm":0.30708222290554843,"p":0.2,"ev_gm":0.06141644458110969},{"id":"invsqrt_arith","kind":"technique","headroom":0.02,"headroom_source":"public invsqrt Toffolis fell ~1-2% per new version","lever_gm":0.22642790307329463,"p":0.3333333333333333,"ev_gm":0.07547596769109821},{"id":"dqi_toffoli_rewrite","kind":"technique","headroom":0.01,"headroom_source":"rewrites save ~1-24 Toffolis/shot each of 316k","lever_gm":0.11264215417887355,"p":0.03076923076923077,"ev_gm":0.0034659124362730323},{"id":"dqi_width","kind":"technique","headroom":0.0011111111111111111,"headroom_source":"one qubit of 900","lever_gm":0.012460034635183793,"p":0.2,"ev_gm":0.0024920069270367587},{"id":"dqi_failure_fix","kind":"technique","headroom":0.0025,"headroom_source":"paired-shot study: intrinsic failures cost ~0.028 GM expected on the unseen draw","lever_gm":0.028,"p":0.2,"ev_gm":0.005600000000000001},{"id":"analysis","kind":"technique","headroom":0,"headroom_source":"diagnostics, no direct score lever"},{"id":"daily-frontier-2026-11-28","kind":"experiment","outcome":"success","date":"2026-11-28"},{"id":"column-search-notebook-relabel-2026-11-28","kind":"experiment","outcome":"closed","date":"2026-11-28"},{"id":"daily-frontier-2026-11-25b","kind":"experiment","outcome":"success","date":"2026-11-25"},{"id":"daily-frontier-2026-11-25","kind":"experiment","outcome":"success","date":"2026-11-25"},{"id":"loader-splice-matrix-2026-11-25","kind":"experiment","outcome":"open","date":"2026-11-25"},{"id":"loader-relaxed-lsb-2026-11-24","kind":"experiment","outcome":"closed","date":"2026-11-24"},{"id":"dqi-900q-liveness-2026-11-24","kind":"experiment","outcome":"closed","date":"2026-11-24"},{"id":"merge-2026-11-24-manwithacat-v-latest","kind":"experiment","outcome":"closed","date":"2026-11-24"},{"id":"invsqrt-rotfit-2026-11-23","kind":"experiment","outcome":"closed","date":"2026-11-23"},{"id":"loader-approx-delete-2026-11-23","kind":"experiment","outcome":"closed","date":"2026-11-23"},{"id":"bsn-invsqrt-syed-fork-2026-11-23","kind":"experiment","outcome":"closed","date":"2026-11-23"},{"id":"invsqrt-37q-width-2026-11-24","kind":"experiment","outcome":"closed","date":"2026-11-24"},{"id":"paper-2502.15882-dfthc-sos","kind":"experiment","outcome":"success","date":"2026-11-23"},{"id":"si-2026-11-23-3317067","kind":"experiment","outcome":"closed","date":"2026-11-23"},{"id":"dqi-6f78ecdd-zero-test","kind":"experiment","outcome":"success","date":""},{"id":"combo-2026-11-22-17033-manwithacat-areebbb","kind":"experiment","outcome":"closed","date":"2026-11-22"},{"id":"si-2026-11-21-33135-cluster-ne-adv","kind":"experiment","outcome":"closed","date":"2026-11-21"},{"id":"si-2026-11-21-33135","kind":"experiment","outcome":"closed","date":"2026-11-21"},{"id":"rebase-2026-11-22-3317028","kind":"experiment","outcome":"success","date":"2026-11-22"},{"id":"si-2026-11-22-3317028","kind":"experiment","outcome":"closed","date":"2026-11-22"},{"id":"si-2026-11-22-3314398","kind":"experiment","outcome":"closed","date":"2026-11-22"},{"id":"rebase-2026-11-22-3314398","kind":"experiment","outcome":"success","date":"2026-11-22"},{"id":"si-2026-11-21-33135-leaf-response","kind":"experiment","outcome":"closed","date":"2026-11-21"},{"id":"si-2026-11-21-33135-multistep","kind":"experiment","outcome":"open","date":"2026-11-21"},{"id":"si-2026-11-21-3310-multistep","kind":"experiment","outcome":"closed","date":"2026-11-21"},{"id":"si-2026-11-21-3310-specialists","kind":"experiment","outcome":"closed","date":"2026-11-21"},{"id":"si-2026-11-21-3310-approx","kind":"experiment","outcome":"closed","date":"2026-11-21"},{"id":"si-2026-11-21-3310-clusters","kind":"experiment","outcome":"closed","date":"2026-11-21"},{"id":"si-2026-11-21-3310","kind":"experiment","outcome":"closed","date":"2026-11-21"},{"id":"si-2026-11-21-3169-spectral","kind":"experiment","outcome":"closed","date":"2026-11-21"},{"id":"si-2026-11-21-3168-xai","kind":"experiment","outcome":"open","date":"2026-11-21"},{"id":"si-2026-11-21-3169-adv","kind":"experiment","outcome":"open","date":"2026-11-21"},{"id":"si-2026-11-21-3169-nas","kind":"experiment","outcome":"closed","date":"2026-11-21"},{"id":"si-2026-11-21-3169","kind":"experiment","outcome":"closed","date":"2026-11-21"},{"id":"si-2026-11-21-3168","kind":"experiment","outcome":"success","date":"2026-11-21"},{"id":"si-2026-11-20-generate","kind":"experiment","outcome":"closed","date":"2026-11-20"},{"id":"si-2026-11-20-local","kind":"experiment","outcome":"closed","date":"2026-11-20"},{"id":"si-2026-11-20-ensemble","kind":"experiment","outcome":"closed","date":"2026-11-20"},{"id":"xai-domain-2026-11-20","kind":"experiment","outcome":"closed","date":"2026-11-20"},{"id":"si-2026-11-20-clusters","kind":"experiment","outcome":"closed","date":"2026-11-20"},{"id":"si-2026-11-20-external","kind":"experiment","outcome":"closed","date":"2026-11-20"},{"id":"si-2026-11-20-mc","kind":"experiment","outcome":"closed","date":"2026-11-20"},{"id":"si-2026-11-20-hedge","kind":"experiment","outcome":"closed","date":"2026-11-20"},{"id":"si-2026-11-20-pi-gauge","kind":"experiment","outcome":"closed","date":"2026-11-20"},{"id":"si-2026-11-20-pub-scan","kind":"experiment","outcome":"closed","date":"2026-11-20"},{"id":"si-2026-11-20-recode-floor","kind":"experiment","outcome":"closed","date":"2026-11-20"},{"id":"si-2026-11-20-gap3-c43","kind":"experiment","outcome":"closed","date":"2026-11-20"},{"id":"si-2026-11-20-five","kind":"experiment","outcome":"closed","date":"2026-11-20"},{"id":"si-2026-11-20-maoxin-weights","kind":"experiment","outcome":"closed","date":"2026-11-20"},{"id":"si-2026-11-20-pub-4-invsqrt-cbffcec0","kind":"experiment","outcome":"closed","date":"2026-11-20"},{"id":"self-improve-v2-chem","kind":"experiment","outcome":"closed","date":"2026-11-20"},{"id":"si-2026-11-20-pub-1-dqi-f6b555a6","kind":"experiment","outcome":"success","date":"2026-11-20"},{"id":"si-2026-11-20-pub-2-dqi-db0a845f","kind":"experiment","outcome":"success","date":"2026-11-20"},{"id":"si-2026-11-20-pub-3-invsqrt-d0a9a694","kind":"experiment","outcome":"success","date":"2026-11-20"},{"id":"si-2026-11-20-chem-lines","kind":"experiment","outcome":"closed","date":"2026-11-20"},{"id":"qubit-reuse-remap","kind":"experiment","outcome":"closed","date":""},{"id":"fork-koushikrudra-v60-three-salt","kind":"experiment","outcome":"open","date":""},{"id":"si-2026-11-19b-1-invsqrt-acc7b9c8","kind":"experiment","outcome":"success","date":"2026-11-19"},{"id":"si-2026-11-19b-2-dqi-f56b04c7","kind":"experiment","outcome":"success","date":"2026-11-19"},{"id":"si-2026-11-19c-1-zero-test-links","kind":"experiment","outcome":"closed","date":"2026-11-19"},{"id":"si-2026-11-19c-2-other-swaps","kind":"experiment","outcome":"closed","date":"2026-11-19"},{"id":"si-2026-11-19c-3-889-qubits","kind":"experiment","outcome":"closed","date":"2026-11-19"},{"id":"sota-dqi-literature","kind":"experiment","outcome":"closed","date":""},{"id":"v61-selection-gate","kind":"experiment","outcome":"success","date":""},{"id":"si-2026-11-19-1-invsqrt-ecf908fe","kind":"experiment","outcome":"success","date":"2026-11-19"},{"id":"si-2026-11-19-2-dqi-15a4b740","kind":"experiment","outcome":"success","date":"2026-11-19"},{"id":"si-2026-11-19-3-chem-6ef06081","kind":"experiment","outcome":"success","date":"2026-11-19"},{"id":"si-2026-11-19-4-dqi-e39b1396","kind":"experiment","outcome":"success","date":"2026-11-19"},{"id":"si-2026-11-19-5-invsqrt-f7841eb4","kind":"experiment","outcome":"closed","date":"2026-11-19"},{"id":"mix-2026-11-19","kind":"experiment","outcome":"success","date":"2026-11-19"},{"id":"mix-2026-11-18","kind":"experiment","outcome":"success","date":"2026-11-18"},{"id":"approx-fuzz-tolerance","kind":"experiment","outcome":"closed","date":""},{"id":"public-frontier-portfolio","kind":"experiment","outcome":"success","date":""},{"id":"dfthcsos-brot7-cliff","kind":"experiment","outcome":"open","date":""},{"id":"dfthcsos-weights-only-refit","kind":"experiment","outcome":"closed","date":""},{"id":"dfthcsos-shape-retrain","kind":"experiment","outcome":"closed","date":""},{"id":"angle-loader-compiler-phase1","kind":"experiment","outcome":"closed","date":""},{"id":"public-frontier-2026-11-09b","kind":"experiment","outcome":"success","date":"2026-11-09"},{"id":"combo-maoxinv3-marculera-chem","kind":"experiment","outcome":"success","date":""},{"id":"daily-frontier-pickup","kind":"experiment","outcome":"open","date":"2026-11-12"},{"id":"public-27-11042","kind":"experiment","outcome":"success","date":""},{"id":"dqi-retained-133-toffolis","kind":"experiment","outcome":"closed","date":""},{"id":"post-2711-component-scan","kind":"experiment","outcome":"success","date":""},{"id":"chem-residual-specialist","kind":"experiment","outcome":"closed","date":""},{"id":"post-2727-component-scan","kind":"experiment","outcome":"open","date":"2026-11-14"},{"id":"si-1-areeb-weights","kind":"experiment","outcome":"closed","date":""},{"id":"si-2-kirderf-weights","kind":"experiment","outcome":"closed","date":""},{"id":"si-3-leotang-family","kind":"experiment","outcome":"success","date":""},{"id":"si-4-mizero-weights","kind":"experiment","outcome":"closed","date":""},{"id":"si-5-pramit-weights","kind":"experiment","outcome":"closed","date":""},{"id":"recode-givens-tree","kind":"experiment","outcome":"closed","date":""},{"id":"defer-invsqrt-dqi","kind":"experiment","outcome":"closed","date":""},{"id":"public-28-06013","kind":"experiment","outcome":"success","date":""},{"id":"post-2806-component-scan","kind":"experiment","outcome":"open","date":""},{"id":"ea-28-binding-gates","kind":"experiment","outcome":"closed","date":""},{"id":"evolve-28-boundary","kind":"experiment","outcome":"closed","date":""},{"id":"andmerge-invsqrt","kind":"experiment","outcome":"success","date":""},{"id":"post-2807-dqi-swap","kind":"experiment","outcome":"open","date":""},{"id":"invsqrt-f2cdab0b","kind":"experiment","outcome":"success","date":""},{"id":"dqi-ccc2ab84","kind":"experiment","outcome":"success","date":""},{"id":"chem-bdae290f","kind":"experiment","outcome":"success","date":""},{"id":"gepa-chem-bdae290f","kind":"experiment","outcome":"closed","date":""},{"id":"alt-tensor-qrom-and-live-ccx","kind":"experiment","outcome":"closed","date":""},{"id":"alt-xor-and-segment","kind":"experiment","outcome":"closed","date":""},{"id":"invsqrt-0af21cb8","kind":"experiment","outcome":"success","date":"2026-11-17"},{"id":"best-per-task-2026-11-17","kind":"experiment","outcome":"success","date":"2026-11-17"},{"id":"fork-qcc-28-17-invsqrt-563d0583","kind":"experiment","outcome":"success","date":""},{"id":"xai-chem-shap-lime","kind":"experiment","outcome":"closed","date":""},{"id":"chem-ensemble-rank-c","kind":"experiment","outcome":"closed","date":""},{"id":"boris-iter1-chem-4d63be3d","kind":"experiment","outcome":"success","date":""},{"id":"boris-iter2-chem-f05297b4","kind":"experiment","outcome":"closed","date":""},{"id":"boris-iter3-chem-881d9dae","kind":"experiment","outcome":"closed","date":""},{"id":"boris-iter4-chem-0bd9c68f","kind":"experiment","outcome":"closed","date":""},{"id":"boris-iter5-chem-parent","kind":"experiment","outcome":"closed","date":""},{"id":"iter1-invsqrt-864f81cd","kind":"experiment","outcome":"success","date":""},{"id":"iter2-dqi-5f901c55","kind":"experiment","outcome":"success","date":""},{"id":"iter3-chem-4d63be3d","kind":"experiment","outcome":"success","date":""},{"id":"chem-cluster-specialists","kind":"experiment","outcome":"closed","date":""},{"id":"dqi-block-census-gf2-mul","kind":"experiment","outcome":"closed","date":""},{"id":"dqi-toffoli-audit","kind":"experiment","outcome":"closed","date":""},{"id":"combo-w-2026-11-18","kind":"experiment","outcome":"closed","date":"2026-11-18"},{"id":"chem-shape-r3-b129","kind":"experiment","outcome":"closed","date":"2026-11-18"},{"id":"daily-mix-2026-11-11","kind":"experiment","outcome":"success","date":"2026-11-11"},{"id":"combine-28-18965-phase-refit","kind":"experiment","outcome":"closed","date":""},{"id":"chem-ml-ensemble","kind":"experiment","outcome":"closed","date":"2026-11-22"},{"id":"radical-table-swap-2026-11-22","kind":"experiment","outcome":"closed","date":"2026-11-22"},{"id":"dqi-syndrome-4b572141","kind":"experiment","outcome":"closed","date":""},{"id":"dqi-zerotest-2026-11-23","kind":"experiment","outcome":"success","date":"2026-11-23"},{"id":"frontier-harvest-2026-11-23","kind":"experiment","outcome":"closed","date":"2026-11-23"},{"id":"external-methods-datasets-2026-11-23","kind":"experiment","outcome":"open","date":"2026-11-23"},{"id":"lit-review-methods-2026-11-23","kind":"experiment","outcome":"open","date":"2026-11-23"},{"id":"combine3-2026-11-23","kind":"experiment","outcome":"closed","date":"2026-11-23"},{"id":"dqi-extend-14-16-2026-11-23","kind":"experiment","outcome":"closed","date":"2026-11-23"},{"id":"local-validate-harvest-2026-11-23","kind":"experiment","outcome":"closed","date":"2026-11-23"},{"id":"nextsteps-2026-11-24","kind":"experiment","outcome":"closed","date":"2026-11-24"},{"id":"loader-edit-ranker-2026-11-25","kind":"experiment","outcome":"closed","date":"2026-11-25"},{"id":"loader-span-rewrite-2026-11-26","kind":"experiment","outcome":"closed","date":"2026-11-26"},{"id":"path-model-2026-11-26","kind":"experiment","outcome":"closed","date":"2026-11-26"},{"id":"next-chem-13112-2026-11-26","kind":"experiment","outcome":"success","date":"2026-11-26"},{"id":"daily-frontier-2026-11-27","kind":"experiment","outcome":"success","date":"2026-11-27"},{"id":"selfimprove-25734-2026-11-27","kind":"experiment","outcome":"closed","date":"2026-11-27"},{"id":"goodpjw-28874-13108-clean-dqi-2026-11-27","kind":"experiment","outcome":"success","date":"2026-11-27"},{"id":"goodpjw-28874-product-rank-2026-11-27","kind":"experiment","outcome":"closed","date":"2026-11-27"},{"id":"nas-v29-2026-11-27","kind":"experiment","outcome":"closed","date":"2026-11-27"},{"id":"harness-loader13-drop-2026-11-27","kind":"experiment","outcome":"closed","date":"2026-11-27"},{"id":"si-2026-11-27-floor-28702","kind":"experiment","outcome":"closed","date":"2026-11-27"},{"id":"invsqrt-width-b08370f2-2026-11-28","kind":"experiment","outcome":"closed","date":"2026-11-28"},{"id":"extended-notebook-2026-11-28","kind":"experiment","outcome":"tooling","date":"2026-11-28"},{"id":"loader14-resynth-bound-2026-11-28","kind":"experiment","outcome":"closed","date":"2026-11-28"},{"id":"invsqrt-rotfit-6709af70-2026-11-28","kind":"experiment","outcome":"closed","date":"2026-11-28"},{"id":"daily-frontier-2026-11-28c","kind":"experiment","outcome":"success","date":"2026-11-28"},{"id":"dqi-paired-shot-study-2026-11-29","kind":"experiment","outcome":"closed","date":"2026-11-29"},{"id":"dqi-divstep-paper-estimate-2026-11-29","kind":"experiment","outcome":"closed","date":"2026-11-29"},{"id":"extended-notebook-v6-2026-11-29","kind":"experiment","outcome":"tooling","date":"2026-11-29"},{"id":"knowledge-graph-2026-11-29","kind":"experiment","outcome":"success","date":"2026-11-29"},{"id":"daily-frontier-2026-11-29","kind":"experiment","outcome":"success","date":"2026-11-29"},{"id":"dqi-research-directions-2026-11-29","kind":"experiment","outcome":"closed","date":"2026-11-29"},{"id":"invsqrt-ccx-exhaustive-audit-2026-11-29","kind":"experiment","outcome":"closed","date":"2026-11-29"},{"id":"floor-33-31072-2026-11-29","kind":"experiment","outcome":"success","date":"2026-11-29"},{"id":"dqi-algo-bench-2026-11-30","kind":"experiment","outcome":"closed","date":"2026-11-30"},{"id":"dqi-convert-recursion-2026-11-30","kind":"experiment","outcome":"closed","date":"2026-11-30"},{"id":"notebook-submit-33-32784-2026-11-30","kind":"experiment","outcome":"closed","date":"2026-11-30"},{"id":"dqi-paired-shot-study-2-2026-12-01","kind":"experiment","outcome":"closed","date":"2026-12-01"},{"id":"notebook-v17-33-40289-2026-12-01","kind":"experiment","outcome":"success","date":"2026-12-01"},{"id":"dqi-unextract-asymmetry-2026-12-01","kind":"experiment","outcome":"closed","date":"2026-12-01"},{"id":"frontier-mix-33-40287-2026-12-01","kind":"experiment","outcome":"closed","date":"2026-12-01"},{"id":"invsqrt-35q-feasibility-2026-12-01","kind":"experiment","outcome":"closed","date":"2026-12-01"},{"id":"notebook-loop-2026-12-02-it1","kind":"experiment","outcome":"success","date":"2026-12-02"},{"id":"invsqrt-rotfit-4c903fac-2026-12-02","kind":"experiment","outcome":"closed","date":"2026-12-02"},{"id":"invsqrt-rl-generator-2026-12-02","kind":"experiment","outcome":"closed","date":"2026-12-02"},{"id":"notebook-loop-2026-12-03-it1","kind":"experiment","outcome":"success","date":"2026-12-03"},{"id":"notebook-loop-2026-12-03-it2","kind":"experiment","outcome":"closed","date":"2026-12-03"}],"edges":[["invsqrt.qubits","invsqrt","cost-of"],["invsqrt.toffoli_eq","invsqrt","cost-of"],["dqi.qubits","dqi","cost-of"],["dqi.toffolis","dqi","cost-of"],["dqi.failures","dqi","cost-of"],["dfthcsos.lambda_eff","dfthcsos","cost-of"],["dfthcsos.toffolis","dfthcsos","cost-of"],["dfthcsos.qubits","dfthcsos","cost-of"],["invsqrt.newton","invsqrt","part-of"],["invsqrt.newton","invsqrt.toffoli_eq","drives"],["invsqrt.newton","invsqrt.qubits","drives"],["invsqrt.rotations","invsqrt","part-of"],["invsqrt.rotations","invsqrt.toffoli_eq","drives"],["dqi.decoder","dqi","part-of"],["dqi.decoder","dqi.toffolis","drives"],["dqi.decoder","dqi.qubits","drives"],["dqi.decoder","dqi.failures","drives"],["dqi.syndrome","dqi","part-of"],["dqi.syndrome","dqi.qubits","drives"],["chem.loaders","dfthcsos","part-of"],["chem.loaders","dfthcsos.toffolis","drives"],["chem.stateprep","dfthcsos","part-of"],["chem.stateprep","dfthcsos.toffolis","drives"],["chem.stateprep","dfthcsos.qubits","drives"],["chem.weights","dfthcsos","part-of"],["chem.weights","dfthcsos.lambda_eff","drives"],["chem.shape","dfthcsos","part-of"],["chem.shape","dfthcsos.toffolis","drives"],["chem.shape","dfthcsos.qubits","drives"],["public_merge","portfolio","targets"],["chem_weight_refit","chem.weights","targets"],["chem_weight_refit","chem.gates","limited-by"],["chem_loader_synthesis","chem.loaders","targets"],["chem_loader_synthesis","loader.exactness","limited-by"],["chem_loader_approx","chem.loaders","targets"],["chem_loader_approx","loader.exactness","limited-by"],["chem_shape","chem.shape","targets"],["chem_shape","chem.gates","limited-by"],["invsqrt_rotation","invsqrt.rotations","targets"],["invsqrt_rotation","invsqrt.tolerance","limited-by"],["invsqrt_width","invsqrt.newton","targets"],["invsqrt_width","invsqrt.tolerance","limited-by"],["invsqrt_arith","invsqrt.newton","targets"],["invsqrt_arith","invsqrt.tolerance","limited-by"],["dqi_toffoli_rewrite","dqi.decoder","targets"],["dqi_toffoli_rewrite","dqi.salt","limited-by"],["dqi_width","dqi.syndrome","targets"],["dqi_failure_fix","dqi.decoder","targets"],["dqi_failure_fix","dqi.salt","limited-by"],["daily-frontier-2026-11-28","public_merge","tests"],["column-search-notebook-relabel-2026-11-28","analysis","tests"],["daily-frontier-2026-11-25b","public_merge","tests"],["daily-frontier-2026-11-25","public_merge","tests"],["loader-splice-matrix-2026-11-25","public_merge","tests"],["loader-relaxed-lsb-2026-11-24","chem_loader_approx","tests"],["loader-relaxed-lsb-2026-11-24","chem_loader_approx","closes"],["dqi-900q-liveness-2026-11-24","dqi_width","tests"],["merge-2026-11-24-manwithacat-v-latest","public_merge","tests"],["invsqrt-rotfit-2026-11-23","invsqrt_rotation","tests"],["invsqrt-rotfit-2026-11-23","invsqrt_rotation","closes"],["loader-approx-delete-2026-11-23","chem_loader_approx","tests"],["bsn-invsqrt-syed-fork-2026-11-23","public_merge","tests"],["invsqrt-37q-width-2026-11-24","invsqrt_width","tests"],["paper-2502.15882-dfthc-sos","analysis","tests"],["si-2026-11-23-3317067","chem_weight_refit","tests"],["si-2026-11-23-3317067","chem_weight_refit","closes"],["dqi-6f78ecdd-zero-test","public_merge","tests"],["combo-2026-11-22-17033-manwithacat-areebbb","public_merge","tests"],["si-2026-11-21-33135-cluster-ne-adv","chem_weight_refit","tests"],["si-2026-11-21-33135","public_merge","tests"],["rebase-2026-11-22-3317028","public_merge","tests"],["si-2026-11-22-3317028","chem_weight_refit","tests"],["si-2026-11-22-3314398","chem_weight_refit","tests"],["rebase-2026-11-22-3314398","public_merge","tests"],["si-2026-11-21-33135-leaf-response","chem_weight_refit","tests"],["si-2026-11-21-33135-multistep","public_merge","tests"],["si-2026-11-21-3310-multistep","chem_weight_refit","tests"],["si-2026-11-21-3310-specialists","chem_weight_refit","tests"],["si-2026-11-21-3310-approx","chem_loader_approx","tests"],["si-2026-11-21-3310-clusters","chem_weight_refit","tests"],["si-2026-11-21-3310","chem_weight_refit","tests"],["si-2026-11-21-3169-spectral","chem_weight_refit","tests"],["si-2026-11-21-3168-xai","analysis","tests"],["si-2026-11-21-3169-adv","chem_weight_refit","tests"],["si-2026-11-21-3169-nas","chem_loader_synthesis","tests"],["si-2026-11-21-3169","chem_weight_refit","tests"],["si-2026-11-21-3168","chem_weight_refit","tests"],["si-2026-11-20-generate","chem_loader_synthesis","tests"],["si-2026-11-20-local","chem_weight_refit","tests"],["si-2026-11-20-ensemble","chem_weight_refit","tests"],["xai-domain-2026-11-20","analysis","tests"],["si-2026-11-20-clusters","chem_weight_refit","tests"],["si-2026-11-20-external","chem_loader_synthesis","tests"],["si-2026-11-20-mc","chem_weight_refit","tests"],["si-2026-11-20-hedge","public_merge","tests"],["si-2026-11-20-pi-gauge","chem_loader_synthesis","tests"],["si-2026-11-20-pub-scan","analysis","tests"],["si-2026-11-20-recode-floor","chem_loader_synthesis","tests"],["si-2026-11-20-gap3-c43","public_merge","tests"],["si-2026-11-20-five","chem_weight_refit","tests"],["si-2026-11-20-maoxin-weights","chem_loader_synthesis","tests"],["si-2026-11-20-pub-4-invsqrt-cbffcec0","invsqrt_arith","tests"],["self-improve-v2-chem","chem_weight_refit","tests"],["si-2026-11-20-pub-1-dqi-f6b555a6","public_merge","tests"],["si-2026-11-20-pub-2-dqi-db0a845f","dqi_toffoli_rewrite","tests"],["si-2026-11-20-pub-3-invsqrt-d0a9a694","invsqrt_arith","tests"],["si-2026-11-20-chem-lines","chem_weight_refit","tests"],["qubit-reuse-remap","dqi_width","tests"],["fork-koushikrudra-v60-three-salt","public_merge","tests"],["si-2026-11-19b-1-invsqrt-acc7b9c8","public_merge","tests"],["si-2026-11-19b-2-dqi-f56b04c7","dqi_toffoli_rewrite","tests"],["si-2026-11-19c-1-zero-test-links","dqi_toffoli_rewrite","tests"],["si-2026-11-19c-2-other-swaps","dqi_toffoli_rewrite","tests"],["si-2026-11-19c-3-889-qubits","public_merge","tests"],["sota-dqi-literature","dqi_toffoli_rewrite","tests"],["v61-selection-gate","public_merge","tests"],["si-2026-11-19-1-invsqrt-ecf908fe","public_merge","tests"],["si-2026-11-19-2-dqi-15a4b740","public_merge","tests"],["si-2026-11-19-3-chem-6ef06081","public_merge","tests"],["si-2026-11-19-4-dqi-e39b1396","public_merge","tests"],["si-2026-11-19-5-invsqrt-f7841eb4","invsqrt_rotation","tests"],["mix-2026-11-19","public_merge","tests"],["mix-2026-11-18","public_merge","tests"],["approx-fuzz-tolerance","chem_loader_approx","tests"],["public-frontier-portfolio","public_merge","tests"],["dfthcsos-brot7-cliff","chem_shape","tests"],["dfthcsos-weights-only-refit","chem_weight_refit","tests"],["dfthcsos-shape-retrain","analysis","tests"],["angle-loader-compiler-phase1","chem_loader_synthesis","tests"],["public-frontier-2026-11-09b","public_merge","tests"],["combo-maoxinv3-marculera-chem","public_merge","tests"],["daily-frontier-pickup","public_merge","tests"],["public-27-11042","public_merge","tests"],["dqi-retained-133-toffolis","public_merge","tests"],["post-2711-component-scan","public_merge","tests"],["chem-residual-specialist","chem_weight_refit","tests"],["post-2727-component-scan","public_merge","tests"],["si-1-areeb-weights","public_merge","tests"],["si-2-kirderf-weights","public_merge","tests"],["si-3-leotang-family","public_merge","tests"],["si-4-mizero-weights","public_merge","tests"],["si-5-pramit-weights","public_merge","tests"],["recode-givens-tree","chem_loader_synthesis","tests"],["defer-invsqrt-dqi","dqi_width","tests"],["public-28-06013","public_merge","tests"],["post-2806-component-scan","public_merge","tests"],["ea-28-binding-gates","chem_loader_synthesis","tests"],["evolve-28-boundary","chem_loader_synthesis","tests"],["andmerge-invsqrt","public_merge","tests"],["post-2807-dqi-swap","public_merge","tests"],["invsqrt-f2cdab0b","public_merge","tests"],["dqi-ccc2ab84","dqi_toffoli_rewrite","tests"],["chem-bdae290f","public_merge","tests"],["gepa-chem-bdae290f","chem_weight_refit","tests"],["alt-tensor-qrom-and-live-ccx","chem_loader_synthesis","tests"],["alt-xor-and-segment","chem_loader_synthesis","tests"],["invsqrt-0af21cb8","public_merge","tests"],["best-per-task-2026-11-17","public_merge","tests"],["fork-qcc-28-17-invsqrt-563d0583","public_merge","tests"],["xai-chem-shap-lime","analysis","tests"],["chem-ensemble-rank-c","chem_shape","tests"],["boris-iter1-chem-4d63be3d","public_merge","tests"],["boris-iter2-chem-f05297b4","public_merge","tests"],["boris-iter3-chem-881d9dae","chem_weight_refit","tests"],["boris-iter4-chem-0bd9c68f","chem_weight_refit","tests"],["boris-iter5-chem-parent","chem_weight_refit","tests"],["iter1-invsqrt-864f81cd","public_merge","tests"],["iter2-dqi-5f901c55","public_merge","tests"],["iter3-chem-4d63be3d","public_merge","tests"],["chem-cluster-specialists","chem_weight_refit","tests"],["dqi-block-census-gf2-mul","dqi_toffoli_rewrite","tests"],["dqi-toffoli-audit","dqi_toffoli_rewrite","tests"],["combo-w-2026-11-18","public_merge","tests"],["chem-shape-r3-b129","analysis","tests"],["daily-mix-2026-11-11","public_merge","tests"],["combine-28-18965-phase-refit","invsqrt_rotation","tests"],["chem-ml-ensemble","chem_weight_refit","tests"],["radical-table-swap-2026-11-22","public_merge","tests"],["dqi-syndrome-4b572141","dqi_failure_fix","tests"],["dqi-zerotest-2026-11-23","public_merge","tests"],["frontier-harvest-2026-11-23","public_merge","tests"],["frontier-harvest-2026-11-23","public_merge","closes"],["external-methods-datasets-2026-11-23","analysis","tests"],["lit-review-methods-2026-11-23","analysis","tests"],["combine3-2026-11-23","public_merge","tests"],["dqi-extend-14-16-2026-11-23","public_merge","tests"],["local-validate-harvest-2026-11-23","public_merge","tests"],["nextsteps-2026-11-24","public_merge","tests"],["loader-edit-ranker-2026-11-25","analysis","tests"],["loader-span-rewrite-2026-11-26","chem_loader_synthesis","tests"],["path-model-2026-11-26","analysis","tests"],["next-chem-13112-2026-11-26","public_merge","tests"],["daily-frontier-2026-11-27","public_merge","tests"],["selfimprove-25734-2026-11-27","chem_weight_refit","tests"],["goodpjw-28874-13108-clean-dqi-2026-11-27","public_merge","tests"],["goodpjw-28874-product-rank-2026-11-27","public_merge","tests"],["nas-v29-2026-11-27","chem_loader_synthesis","tests"],["harness-loader13-drop-2026-11-27","chem_loader_approx","tests"],["si-2026-11-27-floor-28702","chem_loader_synthesis","tests"],["invsqrt-width-b08370f2-2026-11-28","invsqrt_width","tests"],["extended-notebook-2026-11-28","analysis","tests"],["loader14-resynth-bound-2026-11-28","chem_loader_synthesis","tests"],["loader14-resynth-bound-2026-11-28","chem_loader_synthesis","closes"],["invsqrt-rotfit-6709af70-2026-11-28","public_merge","tests"],["invsqrt-rotfit-6709af70-2026-11-28","public_merge","closes"],["daily-frontier-2026-11-28c","public_merge","tests"],["dqi-paired-shot-study-2026-11-29","dqi_failure_fix","tests"],["dqi-divstep-paper-estimate-2026-11-29","analysis","tests"],["dqi-divstep-paper-estimate-2026-11-29","analysis","closes"],["extended-notebook-v6-2026-11-29","analysis","tests"],["knowledge-graph-2026-11-29","analysis","tests"],["daily-frontier-2026-11-29","public_merge","tests"],["dqi-research-directions-2026-11-29","dqi_toffoli_rewrite","tests"],["invsqrt-ccx-exhaustive-audit-2026-11-29","invsqrt_arith","tests"],["floor-33-31072-2026-11-29","analysis","tests"],["dqi-algo-bench-2026-11-30","dqi_toffoli_rewrite","tests"],["dqi-algo-bench-2026-11-30","dqi_toffoli_rewrite","closes"],["dqi-convert-recursion-2026-11-30","chem_loader_synthesis","tests"],["notebook-submit-33-32784-2026-11-30","analysis","tests"],["dqi-paired-shot-study-2-2026-12-01","dqi_failure_fix","tests"],["notebook-v17-33-40289-2026-12-01","analysis","tests"],["dqi-unextract-asymmetry-2026-12-01","dqi_toffoli_rewrite","tests"],["frontier-mix-33-40287-2026-12-01","public_merge","tests"],["invsqrt-35q-feasibility-2026-12-01","invsqrt_width","tests"],["notebook-loop-2026-12-02-it1","analysis","tests"],["invsqrt-rotfit-4c903fac-2026-12-02","invsqrt_rotation","tests"],["invsqrt-rotfit-4c903fac-2026-12-02","invsqrt_rotation","closes"],["invsqrt-rl-generator-2026-12-02","invsqrt_arith","tests"],["notebook-loop-2026-12-02-it1","analysis","tests"],["notebook-loop-2026-12-03-it1","analysis","tests"],["notebook-loop-2026-12-03-it1","analysis","tests"],["notebook-loop-2026-12-03-it2","analysis","tests"],["chem_shape","chem_loader_synthesis","requires"],["chem_loader_approx","chem_weight_refit","requires"]],"leads":[{"technique":"invsqrt_arith","component":"invsqrt.newton","constraint":"invsqrt.tolerance","requires":[],"lever_gm":0.2264,"p":0.333,"ev_gm":0.0755,"success":1,"closed":3,"open":0,"last_success":"2026-11-20","exact_closures":[],"headroom_source":"public invsqrt Toffolis fell ~1-2% per new version"},{"technique":"invsqrt_width","component":"invsqrt.newton","constraint":"invsqrt.tolerance","requires":[],"lever_gm":0.3071,"p":0.2,"ev_gm":0.0614,"success":0,"closed":3,"open":0,"last_success":"","exact_closures":[],"headroom_source":"one qubit of 37"},{"technique":"public_merge","component":"portfolio","constraint":null,"requires":[],"lever_gm":0.0755,"p":0.333,"ev_gm":0.0252,"success":39,"closed":23,"open":7,"last_success":"2026-11-29","exact_closures":["frontier-harvest-2026-11-23","invsqrt-rotfit-6709af70-2026-11-28"],"headroom_source":"observed: 33.17067 -> 33.6234 in 6 days of public merges"},{"technique":"chem_loader_synthesis","component":"chem.loaders","constraint":"loader.exactness","requires":[],"lever_gm":1.1809,"p":0.005,"ev_gm":0.0062,"success":0,"closed":17,"open":0,"last_success":"","exact_closures":["loader14-resynth-bound-2026-11-28"],"headroom_source":"counting bound ~164 vs 205-245 Toffolis per loader (loader-relaxed-lsb)"},{"technique":"dqi_failure_fix","component":"dqi.decoder","constraint":"dqi.salt","requires":[],"lever_gm":0.028,"p":0.2,"ev_gm":0.0056,"success":0,"closed":3,"open":0,"last_success":"","exact_closures":[],"headroom_source":"paired-shot study: intrinsic failures cost ~0.028 GM expected on the unseen draw"},{"technique":"dqi_toffoli_rewrite","component":"dqi.decoder","constraint":"dqi.salt","requires":[],"lever_gm":0.1126,"p":0.031,"ev_gm":0.0035,"success":3,"closed":8,"open":0,"last_success":"2026-11-20","exact_closures":["dqi-algo-bench-2026-11-30"],"headroom_source":"rewrites save ~1-24 Toffolis/shot each of 316k"},{"technique":"chem_shape","component":"chem.shape","constraint":"chem.gates","requires":["chem_loader_synthesis"],"lever_gm":0.5749,"p":0.005,"ev_gm":0.003,"success":0,"closed":1,"open":1,"last_success":"","exact_closures":[],"headroom_source":"model-only ratios (dfthcsos-shape-retrain)"},{"technique":"dqi_width","component":"dqi.syndrome","constraint":null,"requires":[],"lever_gm":0.0125,"p":0.2,"ev_gm":0.0025,"success":0,"closed":3,"open":0,"last_success":"","exact_closures":[],"headroom_source":"one qubit of 900"},{"technique":"chem_weight_refit","component":"chem.weights","constraint":"chem.gates","requires":[],"lever_gm":0.0224,"p":0.007,"ev_gm":0.0001,"success":1,"closed":27,"open":1,"last_success":"2026-11-21","exact_closures":["si-2026-11-23-3317067"],"headroom_source":"weights sit on the binding gates; best historical refit about 0.2% lambda"},{"technique":"chem_loader_approx","component":"chem.loaders","constraint":"loader.exactness","requires":["chem_weight_refit"],"lever_gm":-0.0,"p":0.007,"ev_gm":-0.0,"success":0,"closed":5,"open":0,"last_success":"","exact_closures":["loader-relaxed-lsb-2026-11-24"],"headroom_source":"closed: priced at 2,857 Toffoli-eq per 80 flips"},{"technique":"invsqrt_rotation","component":"invsqrt.rotations","constraint":"invsqrt.tolerance","requires":[],"lever_gm":0.0011,"p":0.017,"ev_gm":0.0,"success":0,"closed":4,"open":0,"last_success":"","exact_closures":["invsqrt-rotfit-2026-11-23","invsqrt-rotfit-4c903fac-2026-12-02"],"headroom_source":"rotfit 6709af70: 0.0002 cost units"}]}''')
def knowledge_graph():
    import networkx as nx
    nodes = {n['id']: n for n in KG['nodes']}
    G = nx.DiGraph()
    for n in KG['nodes']: G.add_node(n['id'], **n)
    for a, b, r in KG['edges']: G.add_edge(a, b, rel=r)
    leads = {r['technique']: dict(r) for r in KG['leads']}
    # ---- evidence from this run (sections 4-6); a skipped section leaves its technique unchanged
    ev = []
    def add(h, tech, rel, why):
        if tech in leads:
            ev.append((h, tech, rel, why)); G.add_node(h, kind='evidence'); G.add_edge(h, tech, rel=rel)
            leads[tech]['p'] = leads[tech]['p'] * 0.1 if rel == 'closes' else min(0.9, leads[tech]['p'] * 1.5)
    g = globals()
    if 'INV' in g:
        add('H1', 'invsqrt_rotation', 'closes' if INV['tight'] > 1 else 'supports', f"{INV['tight']} inputs share the minimum margin")
        add('H1', 'invsqrt_width', 'closes' if INV['worst'] > 0.99 else 'supports', f"worst input uses {INV['worst']:.2%} of its tolerance")
    if 'SLACK' in g:
        bind = max(SLACK.values()) < 1e-8
        add('H3', 'chem_weight_refit', 'closes' if bind else 'supports', 'all three gates bind' if bind else 'a gate has slack')
        add('H3', 'chem_loader_approx', 'closes' if bind else 'supports', 'no gate slack to absorb wrong words')
    if 'NPASS' in g:
        add('H3b', 'chem_shape', 'closes' if NPASS[0] == 0 else 'supports', f'{NPASS[0]} of {NPASS[1]} columns survive one bit less')
    if 'CORR' in g and abs(CORR[1]) > abs(CORR[0]):
        add('H6', 'chem_loader_synthesis', 'supports', f'Toffolis track free entries (r {CORR[1]:+.2f}): free entries are the synthesis headroom')
    if 'DQROWS' in g:
        fails = [r[1] + r[2] for r in DQROWS[MAIN]]
        add('H2', 'dqi_failure_fix', 'supports' if max(fails) > 0 else 'closes', f'failed shots per salt {fails}')
    for r in leads.values(): r['lever_gm'] = max(0.0, r['lever_gm']); r['ev_gm'] = r['lever_gm'] * r['p']
    rank = sorted(leads.values(), key=lambda r: -r['ev_gm'])

    # ---- figure 1: the graph, layered technique -> component -> cost -> task
    col = {'technique': 0, 'evidence': -1.5, 'constraint': 0.5, 'component': 1.4, 'cost': 2.4, 'task': 3.3}
    show_ids = [i for i, d in G.nodes(data=True) if d.get('kind') in col and i != 'analysis']
    H = G.subgraph(show_ids)
    pos = {}
    for k, x in col.items():
        ids = [i for i in show_ids if G.nodes[i]['kind'] == k]
        if k == 'technique': ids.sort(key=lambda i: -leads.get(i, {'ev_gm': 0})['ev_gm'])
        if k == 'evidence': ids = sorted(set(ids))
        for j, i in enumerate(ids):
            pos[i] = (x, -(j - (len(ids) - 1) / 2) * (10.0 / max(len(ids), 6)) + (-4.2 if k == 'constraint' else 0))
    pos.update({i: (0.45, -4.6 - 1.0 * j) for j, i in enumerate([i for i in show_ids if G.nodes[i]['kind'] == 'constraint'])})
    colour = {'task': C1, 'cost': C1, 'component': C2, 'technique': C3, 'constraint': C4, 'evidence': INK2}
    nexp = {i: sum(1 for a, b, r in KG['edges'] if b == i and r == 'tests') for i in nodes}
    fig, ax = plt.subplots(figsize=(13, 8.5))
    for (a, b, d) in H.edges(data=True):
        style = {'closes': ('--', C2, 1.0), 'supports': ('-', C3, 1.0), 'requires': (':', INK, 1.2)}.get(d['rel'], ('-', GRID, 0.9))
        ax.annotate('', pos[b], pos[a], arrowprops=dict(arrowstyle='-|>', color=style[1], lw=style[2], ls=style[0], shrinkA=7, shrinkB=7, alpha=0.9), zorder=1)
    for i in show_ids:
        k = G.nodes[i]['kind']
        size = 60 + 14 * nexp.get(i, 0) if k == 'technique' else 110
        alpha = 0.35 + 0.65 * min(1, leads[i]['ev_gm'] / max(r['ev_gm'] for r in rank)) if k == 'technique' else 1
        ax.scatter(*pos[i], s=size, color=colour[k], alpha=alpha, edgecolor='white', linewidth=2, zorder=3)
        lab = i.replace('dfthcsos.', 'chem.') if k != 'technique' else f"{i}  (EV {leads[i]['ev_gm']:.3f})"
        ha = 'right' if k in ('technique', 'evidence') else 'left'
        ax.annotate(lab, pos[i], xytext=(-9 if ha == 'right' else 9, 0), textcoords='offset points', ha=ha, va='center', fontsize=8, color=INK,
                    bbox=dict(boxstyle='round,pad=0.15', fc='white', ec='none', alpha=0.9), zorder=4)
    for k, x in [('evidence (this run)', -1.5), ('technique', 0), ('component', 1.4), ('cost term', 2.4), ('task', 3.3)]:
        ax.text(x, 5.9, k, ha='center', fontsize=9, color=INK2, fontweight='bold')
    ax.text(0.45, -3.9, 'constraints', ha='left', fontsize=9, color=INK2, fontweight='bold')
    ax.set_xlim(-2.6, 4.0); ax.set_ylim(-8.2, 6.3); ax.axis('off')
    ax.set_title('Knowledge graph: techniques (size = experiments, shade = EV) → what they change; dashed = closed by evidence, dotted = requires', loc='left')
    show(fig)

    # ---- figure 2: record and EV per technique (two charts, one scale each)
    T = [r['technique'] for r in rank]
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(12, 4.4), sharey=True)
    y = np.arange(len(T)); left = np.zeros(len(T))
    for key, c, lab in [('success', C1, 'success'), ('closed', C2, 'closed'), ('open', C4, 'open')]:
        v = np.array([leads[t][key] for t in T], float)
        a1.barh(y, v, left=left, color=c, height=0.62, label=lab, edgecolor='white', linewidth=2); left += v
    a1.set_yticks(y, T); a1.invert_yaxis(); a1.set_xlabel('experiments'); a1.legend(loc='lower right', ncol=3)
    a1.set_title('What has been tried', loc='left')
    a2.barh(y, [leads[t]['ev_gm'] for t in T], color=C3, height=0.62)
    for j, t in enumerate(T):
        a2.annotate(f"{leads[t]['ev_gm']:.4f}  (lever {leads[t]['lever_gm']:.3f} × p {leads[t]['p']:.3f})", (leads[t]['ev_gm'], j),
                    xytext=(4, 0), textcoords='offset points', va='center', fontsize=8, color=INK2)
    a2.set_xlim(0, max(leads[t]['ev_gm'] for t in T) * 2.1); a2.set_xlabel('expected GM gain')
    a2.set_title('Expected gain after this run\'s evidence', loc='left')
    show(fig)

    L = ['**Evidence from this run**', '', '| hypothesis | technique | effect | why |', '|---|---|---|---|']
    L += [f'| {h} | {t} | {r} | {w} |' for h, t, r, w in ev]
    L += ['', '**Ranked leads**', '', '| # | technique | targets | lever GM | p | EV GM | record (success / closed / open) |', '|---|---|---|---:|---:|---:|---|']
    L += [f"| {j + 1} | {r['technique']} | {r['component']} | {r['lever_gm']:.4f} | {r['p']:.3f} | {r['ev_gm']:.4f} | {r['success']} / {r['closed']} / {r['open']} |"
          for j, r in enumerate(rank)]
    display(Markdown('\n'.join(L)))
    global KG_RANK; KG_RANK = rank

section(knowledge_graph)

# %% [markdown] (cell 34)
# ### Reading the graph
# 
# - **Most closed techniques.** Weight refits (27 closed) and loader synthesis (16 closed, plus the exact loader-14
#   bound) have the largest records. H3 adds that all chemistry gates bind. Their EV is now near zero.
# - **Chemistry shape.** A smaller factorization such as (8,136,44) was worth +0.13 to +0.24 GM. It *requires* new
#   loaders at the public compilers' efficiency, so it inherits loader synthesis's low p. The `requires` edge is what
#   removes it from the top of a naive ranking.
# - **Public merges.** These have the steadiest record: 5 hits in the last 6 days, about +0.023 GM per day. They are the
#   production path.
# - **Largest open levers.** invsqrt arithmetic and width, at about 0.22 to 0.30 GM. maoxin123's 36-qubit file in this
#   set is the first public hit on width; most of the qubit's value went into extra Toffolis. The tolerance is fully used
#   (H1), so a saving must come from the arithmetic itself, not the angles. These are new constructions, not tweaks.
# - **DQI failures.** About 23 of the roughly 25 failures seen over 40 × 102,400 shots are shared by all three
#   decoder variants. They cost about 0.028 GM in expectation on the unseen half of the test draw. Fixing them helps
#   the private score even though it cannot move the public one.

# %% [markdown] (cell 35)
# ## 9. Upgrade: the newest public parts, checked against ours
# 
# Sections 4 to 8 point the same way. The invsqrt tolerance is fully used and every chemistry gate binds, so the parts
# cannot get cheaper by retuning; the low-weight DQI failures are the decoder's design (all weights `k ≤ 17` lie
# outside its rolling tail, and covering one more weight costs more than it saves); and public merges are still the
# steadiest source of gains. So this section takes the public parts that appeared after the 33.62340 set and runs them
# through the same official verifiers:
# 
# | task | candidate | from | claim |
# |---|---|---|---|
# | chemistry | `dfthcsos/submission.npz` 30db9251 | jinusun/vqcc-lb-33-62343-slack-step-kink-audit | verified below |
# | chemistry | `dfthcsos/submission.npz` 27ee56ef | goodpjw2008/qcc-past-the-one-norm-kink-lb-33-62343 | verified below |
# 
# The DQI file 3fb3bafb (in most of the 33.40 archives) was checked in version 16: 8 failures over the six salts
# against 5 for 3bfc0146, a 0.19% higher mean cost, so it is not a candidate here.
# 
# Each task keeps whichever file has the lowest verified cost. invsqrt and chemistry are deterministic, so one verifier
# run settles them. DQI is not: each file gets its own test draw, and one failure costs about 0.15% of its cost, which
# is far more than the gap between the two files. So the DQI candidate is replayed on the same six salts as Section 4.2,
# and it replaces 3bfc0146 only if its mean cost over the six draws is lower. Section 10 submits the result only if
# all three verifiers pass on the assembled set.

# %% [markdown] (cell 36)
# ### 9a. invsqrt self-improvement: re-fit the fine rotations of every invsqrt, exactly
# 
# Section 4.1 showed the inverse square root uses its whole tolerance, so its cost is set by how well the 33 fine
# `Z_POW` rotations use the margin: the verifier prices each one at about `0.56 log2(n / eps) + 5.3` T, with eps
# proportional to the minimum margin over all inputs. Public invsqrt files are often edited (a phase repair, a moved
# measurement) without re-fitting those angles, which leaves margin unused. For the main invsqrt and every invsqrt
# candidate this cell:
# 
# 1. simulates the circuit on **every** input `x <= 3,133,452` (bit-parallel, one shot, the verifier's own phase units);
# 2. re-fits all rotation angles by a cutting-plane minimax LP (maximise the smallest margin over all inputs) and tries
#    dropping each rotation in turn;
# 3. writes the re-fitted circuit back to `.kmb` and adds it as a Section 9 candidate, so the official verifier decides.
# 
# A circuit whose angles are already minimax produces no candidate (the usual outcome for a file that was refitted).

# %% [code] (cell 37)
"""Bit-parallel classical simulator of the invsqrt circuit (kmx) over every x in 1..max_x, one shot each.

Qubits and classical bits are packed bitsets over x (numpy uint64). Phases: pi-phases (Z, CZ, CCZ, NEG, HMR kickback)
are a parity bitset; Z_POW adds exact units of 2^-64 turns where its qubit is 1 (the verifier's units). HMR: outcome r
is random per x, the phase gains r*v, the qubit resets. PUSH_CONDITION/POP_CONDITION keep a stack of masks (AND).

    python src/invsqrt_sim.py invsqrt.kmx [--seed 0] [--save DIR]
Prints the Toffoli mean, the worst |error|/tol, the minimum margin, and (with --save) writes the bit functions b_i(x) of
every rotation finer than T plus the phase without them, for the angle refit.
"""
import math, sys, time
from fractions import Fraction
from pathlib import Path
import numpy as np

N_P = 10
MAX_X = 3 * (2 ** N_P - 2) ** 2
MASK64 = (1 << 64) - 1
NW = -(-MAX_X // 64)


def units(half_turns: Fraction) -> int:
    n, d = half_turns.as_integer_ratio()
    return (((n << 64) // d + 1) >> 1) & MASK64


def unpack(b):
    return np.unpackbits(b.view(np.uint8), bitorder='little')[:MAX_X].astype(bool)


def reference(beta=Fraction(1), precision_bits=24):
    p, q = beta.numerator, beta.denominator
    num, den, shift = p * p << 130, q * q, precision_bits + 1
    xs = np.arange(1, MAX_X + 1, dtype=np.float64)
    # exact isqrt in Python is ~3 s per million; use float seed then correct
    target = np.empty(MAX_X, dtype=np.uint64); tol = np.empty(MAX_X, dtype=np.uint64)
    for i in range(MAX_X):
        r = math.isqrt(num // (den * (i + 1)))
        target[i] = ((r + 1) >> 1) & MASK64
        tol[i] = min(r >> shift, 1 << 63)
    return target, tol


def simulate(path, seed=0, record=None, track=None, pre=None):
    rng = np.random.default_rng(seed)
    full = np.full(NW, MASK64, dtype=np.uint64)
    tail = MAX_X % 64
    if tail:
        full[-1] = np.uint64((1 << tail) - 1)
    zeros = lambda: np.zeros(NW, dtype=np.uint64)
    Q, B = {}, {}
    q = lambda i: Q.setdefault(i, zeros())
    b = lambda i: B.setdefault(i, zeros())
    regs, pend = {}, {}
    lines = Path(path).read_text().splitlines()
    for ln in lines:
        t = ln.split()
        if t and t[0] == 'APPEND_TO_REGISTER':
            pend.setdefault(t[2], []).append(int(t[1][1:]))
        elif t and t[0] == 'REGISTER':
            regs[t[2].strip('"')] = pend.pop(t[1])
    xq = regs['x']
    xs = np.arange(1, MAX_X + 1, dtype=np.uint64)
    for i, qi in enumerate(xq):
        bits = ((xs >> np.uint64(i)) & np.uint64(1)).astype(bool)
        Q[qi] = np.packbits(np.r_[bits, np.zeros(NW * 64 - MAX_X, bool)], bitorder='little').view(np.uint64).copy()
    x0 = {qi: Q[qi].copy() for qi in xq}
    par = zeros()                     # pi-phase parity
    ph = np.zeros(MAX_X, dtype=np.uint64)
    stack = [full]
    tof = 0
    rots = []
    pc = lambda a: int(np.unpackbits(a.view(np.uint8)).sum())
    for idx, ln in enumerate(lines):
        t = ln.split()
        if not t or t[0] in ('APPEND_TO_REGISTER', 'REGISTER'):
            continue
        op = t[0]
        m = stack[-1]
        if len(t) >= 3 and t[-2] == 'if':
            m = m & b(int(t[-1][1:])); t = t[:-2]
        a = [int(s[1:]) for s in t[1:] if s[0] in 'qb' and s[1:].isdigit()]
        if pre is not None:
            pre(idx, op, a, m, Q, B)
        if op == 'PUSH_CONDITION':
            stack.append(m); continue
        if op == 'POP_CONDITION':
            stack.pop(); continue
        if op == 'X':
            Q[a[0]] = q(a[0]) ^ m
        elif op == 'CX':
            Q[a[1]] = q(a[1]) ^ (q(a[0]) & m)
        elif op == 'CCX':
            f = q(a[0]) & q(a[1]) & m; Q[a[2]] = q(a[2]) ^ f; tof += pc(m)
        elif op == 'SWAP':
            d = (q(a[0]) ^ q(a[1])) & m; Q[a[0]] = Q[a[0]] ^ d; Q[a[1]] = Q[a[1]] ^ d
        elif op == 'CSWAP':
            d = (q(a[1]) ^ q(a[2])) & q(a[0]) & m; Q[a[1]] = Q[a[1]] ^ d; Q[a[2]] = Q[a[2]] ^ d; tof += pc(m)
        elif op == 'Z':
            par ^= q(a[0]) & m
        elif op == 'CZ':
            par ^= q(a[0]) & q(a[1]) & m
        elif op == 'CCZ':
            par ^= q(a[0]) & q(a[1]) & q(a[2]) & m; tof += pc(m)
        elif op == 'NEG':
            par ^= m
        elif op == 'HMR':
            r = rng.integers(0, 1 << 63, size=NW, dtype=np.uint64) ^ (rng.integers(0, 2, size=NW, dtype=np.uint64) << np.uint64(63))
            r &= full
            par ^= r & q(a[0]) & m
            B[a[1]] = (b(a[1]) & ~m) | (r & m)
            Q[a[0]] = q(a[0]) & ~m
        elif op == 'BIT_STORE0':
            B[a[0]] = b(a[0]) & ~m
        elif op == 'BIT_STORE1':
            B[a[0]] = b(a[0]) | m
        elif op == 'BIT_INVERT':
            B[a[0]] = b(a[0]) ^ m
        elif op == 'Z_POW':
            ht = Fraction(t[2]); u = units(ht)
            f = q(a[0]) & m
            fine = ht.denominator > 4
            if fine and record is not None:
                rots.append({'line': idx, 'qubit': a[0], 'half_turns': t[2], 'units': u, 'bits': f.copy()})
            else:
                ph += np.where(unpack(f), np.uint64(u), np.uint64(0))
        else:
            raise ValueError(ln)
        if track is not None:
            track(idx, op, Q)
    for qi in xq:
        assert np.array_equal(Q[qi], x0[qi]), 'x not restored'
    dirty = [qi for qi, v in Q.items() if qi not in x0 and v.any()]
    assert not dirty, f'dirty scratch {dirty[:5]}'
    ph += np.where(unpack(par), np.uint64(1 << 63), np.uint64(0))
    return ph, tof / MAX_X, rots


def report(ph_total, target, tol):
    err = (ph_total - target).view(np.int64)
    used = np.abs(err).view(np.uint64)
    ratio = used.astype(np.float64) / tol.astype(np.float64)
    margin = tol.astype(np.float64) - used.astype(np.float64)
    return err, ratio, margin




# ---- Section 9a: invsqrt self-improvement (exact over every x the verifier tests) ----
# The simulator below is src/invsqrt_sim.py (bit-parallel, all 3,133,452 inputs, one shot each); the refit is the
# cutting-plane minimax LP of src/invsqrt_rotfit.py. A public invsqrt that was edited without re-fitting its fine
# rotation angles leaves margin unused; re-fitting widens the minimum margin, which lowers the rotation T cost.
from fractions import Fraction
from scipy.optimize import linprog
SI_DIR = Path('/tmp/inv_si'); SI_DIR.mkdir(parents=True, exist_ok=True)
SI_LOG = []
_REF = {}

def _reference():
    if 'v' not in _REF:
        _REF['v'] = reference()
    return _REF['v']

def _lp_refit(B, err0, tol, fixed=None, rounds=12, start=4000):
    n = B.shape[0]; fixed = fixed or {}
    free = [i for i in range(n) if i not in fixed]
    base = err0 + sum(d * B[i] for i, d in fixed.items())
    act = set(np.argsort(tol - np.abs(base))[:start].tolist())
    for _ in range(rounds):
        idx = np.array(sorted(act)); Bf = B[free][:, idx].T
        A = np.vstack([np.c_[Bf, np.ones(len(idx))], np.c_[-Bf, np.ones(len(idx))]])
        bvec = np.r_[tol[idx] - base[idx], tol[idx] + base[idx]]
        res = linprog(np.r_[np.zeros(len(free)), -1.0], A_ub=A, b_ub=bvec, bounds=[(None, None)] * (len(free) + 1), method='highs')
        if res.status != 0:
            return None, None
        d = res.x[:-1]; e = base + d @ B[free]; mg = tol - np.abs(e)
        viol = np.flatnonzero(mg < res.x[-1] - 1.0)
        if len(viol) == 0:
            full = dict(fixed); full.update(dict(zip(free, d)))
            return float(mg.min()), np.array([full[i] for i in range(n)])
        act |= set(viol[np.argsort(mg[viol])][:4000].tolist())
    return None, None

def _ht_str(u):
    """exact decimal of u / 2^63 half-turns (u in [0, 2^64))"""
    f = Fraction(int(u) % (1 << 64), 1 << 63)
    whole, rem = divmod(f.numerator, f.denominator)
    digits = []
    while rem and len(digits) < 80:
        rem *= 10; q, rem = divmod(rem, f.denominator); digits.append(str(q))
    return f'{whole}.' + (''.join(digits) or '0')

def invsqrt_self_improve(name, time_cap=1800):
    t0 = time.time()
    src = SETS[name] / 'invsqrt.kmb'
    c = km.Circuit.from_file(str(src), format='kmb'); buf = io.BytesIO(); c.to_file(buf, format='kmx')
    kmx = SI_DIR / f'{name}.kmx'; kmx.write_bytes(buf.getvalue())
    target, tol_u = _reference(); tol = tol_u.astype(np.float64)
    ph, tmean, rots = simulate(str(kmx), 0, record=True)
    if not rots:
        print(f'{name}: no fine rotations'); return None
    B = np.stack([unpack(r['bits']) for r in rots]).astype(np.float64)
    a0 = np.array([r['units'] for r in rots], dtype=np.uint64)
    tot = ph + (B.T.astype(np.uint64) * a0).sum(1, dtype=np.uint64)
    err0 = (tot - target).view(np.int64).astype(np.float64)
    m0 = float((tol - np.abs(err0)).min())
    m1, d = _lp_refit(B, err0, tol)
    print(f'{name}: {len(rots)} fine rotations, Toffolis/shot {tmean:.4f}, min margin {m0:.6e} -> refit {m1 if m1 is None else f"{m1:.6e}"} '
          f'({(m1 / m0 - 1) * 100 if m1 else 0:+.4f}%) [{time.time() - t0:.0f} s]')
    SI_LOG.append(dict(set=name, rotations=len(rots), toffolis=tmean, m0=m0, m1=m1))
    best = None
    if m1 and m1 > m0 * (1 + 1e-5):
        best = (np.rint(d).astype(np.int64), len(rots), None)
    # one rotation fewer saves ~0.56 log2(n/eps) + 5.3 T: try each, within the time cap
    for j in range(len(rots)):
        if time.time() - t0 > time_cap:
            print(f'{name}: drop search stopped at the time cap'); break
        mj, dj = _lp_refit(B, err0, tol, fixed={j: -float(a0.view(np.int64)[j])})
        if mj and mj > 0:
            print(f'{name}: rotation {j} can be dropped (margin {mj:.3e})')
            best = (np.rint(dj).astype(np.int64), len(rots) - 1, j); break
    if best is None:
        print(f'{name}: angles already minimax, no rotation droppable'); return None
    dn, _, drop = best
    new_u = (a0.view(np.int64) + dn).view(np.uint64)
    tot2 = ph + (B.T.astype(np.uint64) * new_u).sum(1, dtype=np.uint64)
    m2 = float((tol - np.abs((tot2 - target).view(np.int64).astype(np.float64))).min())
    if m2 <= 0:
        print(f'{name}: rounded refit fails the tolerance (margin {m2:.3e}); skipped'); return None
    lines = kmx.read_text().splitlines()
    for r, u in zip(rots, new_u):
        t_ = lines[r['line']].split()
        if drop is not None and r is rots[drop]:
            lines[r['line']] = ''; continue
        t_[2] = _ht_str(u); lines[r['line']] = ' '.join(t_)
    out = SI_DIR / f'{name}_si.kmx'; out.write_text('\n'.join(l for l in lines if l) + '\n')
    c2 = km.Circuit.from_file(str(out), format='kmx')
    new = f'invsqrt_si_{name[-8:]}'; d2 = WORK / new; d2.mkdir(parents=True, exist_ok=True)
    c2.to_file(str(d2 / 'invsqrt.kmb'), format='kmb')
    pre = hashlib.sha256((d2 / 'invsqrt.kmb').read_bytes()).hexdigest()[:8]
    SETS[new] = d2; PINS[new] = {'invsqrt.kmb': pre}; CAND['invsqrt'].append(new)
    print(f'{name}: self-improved invsqrt {pre} (margin {m0:.4e} -> {m2:.4e}, rotations {len(rots)} -> {best[1]}) added as candidate {new}')
    SI_LOG[-1].update(candidate=new, sha=pre, m2=m2)
    return new


# %% [code] (cell 38)
UPGRADE_SRC = {'vqcc-lb-33-62343-slack-step-kink-audit': {'dfthcsos/submission.npz': '30db9251'}, 'qcc-past-the-one-norm-kink-lb-33-62343': {'dfthcsos/submission.npz': '27ee56ef'}}   # kernel source slug -> {part: sha256 prefix we take from it}
UPWORK = Path('/tmp/upgrade')          # not /kaggle/working: these files must not become notebook output
SUBMIT = MAIN
CAND = {'invsqrt': [MAIN], 'dqi': [MAIN], 'dfthcsos': [MAIN]}

def load_upgrade_parts():
    import shutil
    for slug, parts in UPGRADE_SRC.items():
        roots = [Path(p) for p in glob.glob(f'/kaggle/input/**/{slug}', recursive=True) if Path(p).is_dir()]
        if not roots:
            # notebooks that rename themselves mount under their new slug: find the zip holding the wanted part by hash
            for zp in glob.glob('/kaggle/input/**/submission.zip', recursive=True):
                try:
                    with zipfile.ZipFile(zp) as z_:
                        hit = all(hashlib.sha256(z_.read(pt)).hexdigest().startswith(pr) for pt, pr in parts.items())
                except Exception:
                    hit = False
                if hit:
                    roots = [Path(zp).parent]; print(f'{slug}: mounted as {Path(zp).parent.name}'); break
        if not roots:
            print(f'{slug}: not mounted, skipped'); continue
        zips = [p for r in roots for p in r.rglob('submission.zip')]
        dirs = [p.parent for r in roots for p in r.rglob('dqi.kmb')]
        for part, pre in parts.items():
            task = 'dfthcsos' if part.startswith('dfthcsos/') else part.split('.')[0]
            name = f'{task}_{pre}'
            d = UPWORK / name
            if task == 'dfthcsos':
                members = lambda names: [n for n in names if n.startswith('dfthcsos/') and n.endswith(('.kmb', '.npz'))]
            else:
                members = lambda names, part=part: [part]
            if zips:
                with zipfile.ZipFile(zips[0]) as z:
                    for n in members(z.namelist()):
                        (d / n).parent.mkdir(parents=True, exist_ok=True)
                        with z.open(n) as src, open(d / n, 'wb') as dst:
                            shutil.copyfileobj(src, dst, 1 << 24)
            elif dirs:
                src_root = dirs[0]
                for n in members([p.relative_to(src_root).as_posix() for p in src_root.rglob('*') if p.is_file()]):
                    (d / n).parent.mkdir(parents=True, exist_ok=True)
                    shutil.copyfile(src_root / n, d / n)
            else:
                print(f'{slug}: no submission.zip or circuit folder, skipped'); continue
            got = hashlib.sha256((d / part).read_bytes()).hexdigest()
            if not got.startswith(pre):
                print(f'{slug}: {part} is {got[:8]}, expected {pre}; skipped'); continue
            if task == 'dfthcsos':
                assert sum(1 for _ in (d / 'dfthcsos').glob('angle_k_*.kmb')) == 15, f'{name}: loaders missing'
            SETS[name] = d; PINS[name] = {part: pre}; CAND[task].append(name)
            print(f'{name:24} from {slug}')

def upgrade():
    global SUBMIT, UPGRADE
    load_upgrade_parts()
    for nm in list(CAND['invsqrt']):          # Section 9a: exact angle refit of every invsqrt in play
        try:
            invsqrt_self_improve(nm)
        except Exception:
            traceback.print_exc()
    pick, rows = {}, []
    for task in ('invsqrt', 'dfthcsos'):
        res = {n: verify(n, task) for n in CAND[task]}
        ok = {n: float(r['score']) for n, r in res.items() if str(r['status']).upper() == 'PASS'}
        pick[task] = min(ok, key=ok.get)
        for n, r in res.items():
            rows.append((task, n, r['status'], float(r['score']), float(r['score']) / ok[MAIN] - 1))
    # DQI: mean cost over the Section 4.2 salts, paired by salt name (each file still gets its own draws)
    dq_cost = {}
    DQI_PAIRED = {'3fb3bafb': '3bfc0146'}   # candidate sha8 -> main sha8: identical failing shots over 40 paired seeds x 102,400 shots
    paired_later = []
    for n in CAND['dqi']:
        if n != MAIN and DQI_PAIRED.get(PINS[n]['dqi.kmb']) == PINS[MAIN]['dqi.kmb']:
            paired_later.append(n); continue
        if n == MAIN and 'DQROWS' in globals() and MAIN in DQROWS:
            r6 = DQROWS[MAIN]
        else:
            r6, _ = dqi_replay(n, SALTS)
        dq_cost[n] = float(np.mean([r[4] for r in r6]))
        fails = [r[1] + r[2] for r in r6]
        rows.append(('dqi', n, f'failures {fails}', dq_cost[n], dq_cost[n] / (dq_cost.get(MAIN) or dq_cost[n]) - 1))
    for n in paired_later:   # same failure profile as the main DQI: the cost ratio is the Toffoli ratio (same 900 qubits)
        rv, rm = verify(n, 'dqi'), verify(MAIN, 'dqi')
        ratio = float(rv['toffoli_count']) / float(rm['toffoli_count']) * int(rv.get('num_qubits', 900)) / int(rm.get('num_qubits', 900))
        dq_cost[n] = dq_cost[MAIN] * ratio
        rows.append(('dqi', n, 'paired study: same failing shots', dq_cost[n], ratio - 1))
    pick['dqi'] = min(dq_cost, key=dq_cost.get)
    print('\ntask      | file                     | status / failures per salt     | cost                  | vs current')
    for task, n, st, c, rel in rows:
        mark = '  <- picked' if pick[task] == n else ''
        print(f'{task:9} | {n:24} | {str(st):30} | {c:21,.4f} | {rel:+.6%}{mark}')
    if all(pick[t] == MAIN for t in REF):
        print('\nno candidate beats the 33.62340 set; it stays the submission'); UPGRADE = None; return
    import shutil
    best = UPWORK / 'best'
    if best.exists():
        shutil.rmtree(best)
    (best / 'dfthcsos').mkdir(parents=True)
    shutil.copyfile(SETS[pick['invsqrt']] / 'invsqrt.kmb', best / 'invsqrt.kmb')
    shutil.copyfile(SETS[pick['dqi']] / 'dqi.kmb', best / 'dqi.kmb')
    for p in (SETS[pick['dfthcsos']] / 'dfthcsos').iterdir():
        if p.suffix in ('.kmb', '.npz'):
            shutil.copyfile(p, best / 'dfthcsos' / p.name)
    PINS['upgrade'] = {
        'invsqrt.kmb': PINS[pick['invsqrt']]['invsqrt.kmb'],
        'dqi.kmb': PINS[pick['dqi']]['dqi.kmb'],
        'dfthcsos/submission.npz': PINS[pick['dfthcsos']]['dfthcsos/submission.npz']}
    SETS['upgrade'] = best
    res = {t: verify('upgrade', t) for t in REF}
    if all(str(r['status']).upper() == 'PASS' for r in res.values()):
        SUBMIT = 'upgrade'
    new = {'invsqrt': float(res['invsqrt']['score']), 'dfthcsos': float(res['dfthcsos']['score']), 'dqi': dq_cost[pick['dqi']]}
    old = {'invsqrt': float(verify(MAIN, 'invsqrt')['score']), 'dfthcsos': float(verify(MAIN, 'dfthcsos')['score']), 'dqi': dq_cost[MAIN]}
    UPGRADE = dict(pick=pick, pins=PINS['upgrade'], old=gm(old), new=gm(new))
    print(f'\nassembled set {PINS["upgrade"]}')
    print(f'geometric mean with DQI at its six-salt mean cost: current {gm(old):.5f} -> upgrade {gm(new):.5f} ({gm(new) - gm(old):+.5f})')
    print('submission will be written from:', SUBMIT)

section(upgrade)

# %% [markdown] (cell 39)
# ## 10. Submission
# 
# The cell below writes `/kaggle/working/submission.zip` from the set Section 9 picked (the 33.62340 set if no
# candidate won or the assembled set failed a verifier) only when:
# 
# - the three official verifiers above returned `PASS` for it;
# - every part still matches its pinned SHA-256 prefix.
# 
# It runs even if an optional section above hit the wall-clock limit, because it verifies again where needed. A DQI shot
# that fails on this notebook's salt is printed, not blocking: the leaderboard draws its own shots with its own salt.

# %% [code] (cell 40)
def write_submission():
    out = Path('/kaggle/working/submission.zip')
    if out.exists():
        out.unlink()
    res = {t: verify(SUBMIT, t) for t in REF}
    for t, r in res.items():
        extra = f", failures {r['value_errors']}+{r['phase_errors']}" if t == 'dqi' else ''
        print(f'{t:9} {r["status"]} cost {float(r["score"]):,.4f}{extra}')
    bad = {t: r['status'] for t, r in res.items() if str(r['status']).upper() != 'PASS'}
    if bad:
        print('NOT writing submission.zip, failed:', bad); return
    d = SETS[SUBMIT]
    files = sorted(p for p in d.rglob('*') if p.is_file() and p.suffix in ('.kmb', '.npz'))
    names = [p.relative_to(d).as_posix() for p in files]
    for part, pre in PINS[SUBMIT].items():
        assert part in names, f'{part} missing'
        got = hashlib.sha256((d / part).read_bytes()).hexdigest()
        assert got.startswith(pre), f'{part} is {got[:8]}, expected {pre}'
    assert 'invsqrt.kmb' in names and 'dqi.kmb' in names and sum(n.startswith('dfthcsos/angle_k_') for n in names) == 15, names
    with zipfile.ZipFile(out, 'w', zipfile.ZIP_DEFLATED) as z:
        for p, n in zip(files, names):
            z.write(p, n)
    with zipfile.ZipFile(out) as z:
        assert sorted(z.namelist()) == names and z.testzip() is None
    print(f'wrote {out} from {SUBMIT} {PINS[SUBMIT]} ({out.stat().st_size:,} bytes, {len(names)} files); geometric mean on this salt {gm({t: float(r["score"]) for t, r in res.items()}):.5f}')

T0 = time.time()          # the submission step is never skipped by the wall-clock guard
section(write_submission)
