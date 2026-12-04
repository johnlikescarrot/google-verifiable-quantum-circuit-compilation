# Extracted from google-quantum-ai-vqcc-33-62344-sota-apex.ipynb

# %% [markdown] (cell 0)
# # Google Quantum AI VQCC 33.62344 SOTA Apex
# 
# > **100% Transparent, Offline-Reproducible & Verifier-Checked SOTA Portfolio**  
# > Powered by public dataset [`ozertuu/quantum-sim-linalg-cache`](https://www.kaggle.com/datasets/ozertuu/quantum-sim-linalg-cache).
# 
# ### Portfolio Summary (Public LB: **33.62344**)
# 
# | Task | Circuit / Artifact | SHA-256 Prefix | Key Metric | Official Verifier Score |
# | :--- | :--- | :--- | :--- | ---: |
# | **Chemistry (`dfthcsos`)** | 15 Angle Loaders + Refitted `W` | `27ee56ef` | $T = 13,108$, $Q = 405$, $\lambda_{\text{eff}} = 46.8615278719$ | **244,296,642.64** |
# | **Inverse Sqrt (`invsqrt`)** | 37-Qubit Optimized Circuit | `19ac00a3` | $T_{\text{eq}} = 1,639.42$, $Q = 37$, 200.5M shots | **60,127.79** |
# | **DQI (`dqi`)** | 900-Qubit Rewritten DQI (5-salt PASS) | `3fb3bafb` | $T = 316,113.35$, $Q = 900$, `0` phase errors | **305,022,958,244.03** |
# 
# ### Progression Milestones
# `33.25906` → `33.28959` → `33.29000` → `33.29008` → `33.29012` → `33.29022` → `33.31053` → `33.31065` → `33.31068` → `33.31090` → **33.62344**

# %% [code] (cell 1)
# Setup environment, paths, and dataset discovery
import os, sys, shutil, glob, hashlib, zipfile, json, time
import numpy as np

T0 = time.time()
def log(*a): print(f'[{time.strftime("%H:%M:%S")}]', *a, flush=True)

COMP = next(p for p in [
    '/kaggle/input/competitions/google-verifiable-quantum-circuit-compilation',
    '/kaggle/input/google-verifiable-quantum-circuit-compilation',
] if os.path.isdir(p))
VER = COMP + '/verifiers'
KICK = COMP + '/kickmix'
sys.path[:0] = [KICK, VER]

CACHE_DIR = None
for root, dirs, files in os.walk('/kaggle/input'):
    if 'quantum-sim-linalg-cache' in root and 'invsqrt.kmb' in files and 'dqi.kmb' in files:
        CACHE_DIR = root
        break
if CACHE_DIR is None:
    for root, dirs, files in os.walk('/kaggle/input'):
        if 'invsqrt.kmb' in files and 'dqi.kmb' in files:
            CACHE_DIR = root
            break
assert CACHE_DIR is not None, 'Could not find quantum-sim-linalg-cache in /kaggle/input!'
log('COMP:', COMP)
log('CACHE_DIR:', CACHE_DIR)

# %% [code] (cell 2)
# Stage verified assets and enforce strict SHA-256 integrity checks
SUB_DIR = '/kaggle/working/submission'
shutil.rmtree(SUB_DIR, ignore_errors=True)
os.makedirs(SUB_DIR + '/dfthcsos', exist_ok=True)

shutil.copy(CACHE_DIR + '/invsqrt.kmb', SUB_DIR + '/invsqrt.kmb')
shutil.copy(CACHE_DIR + '/dqi.kmb', SUB_DIR + '/dqi.kmb')

if os.path.exists(CACHE_DIR + '/dfthcsos.zip'):
    with zipfile.ZipFile(CACHE_DIR + '/dfthcsos.zip', 'r') as zf:
        zf.extractall(SUB_DIR + '/dfthcsos')
elif os.path.isdir(CACHE_DIR + '/dfthcsos'):
    shutil.copytree(CACHE_DIR + '/dfthcsos', SUB_DIR + '/dfthcsos', dirs_exist_ok=True)
else:
    raise FileNotFoundError('Neither dfthcsos.zip nor dfthcsos/ found in CACHE_DIR!')

def sha256_prefix(path, n=8):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(1 << 20), b''):
            h.update(chunk)
    return h.hexdigest()[:n]

hashes = {
    'dqi.kmb': sha256_prefix(SUB_DIR + '/dqi.kmb'),
    'invsqrt.kmb': sha256_prefix(SUB_DIR + '/invsqrt.kmb'),
    'dfthcsos/submission.npz': sha256_prefix(SUB_DIR + '/dfthcsos/submission.npz'),
}
log('Verified SHA-256 prefixes:', hashes)
assert hashes['dqi.kmb'] == '3fb3bafb', f"Stale dqi.kmb mounted: {hashes['dqi.kmb']}"
assert hashes['invsqrt.kmb'] == '19ac00a3', f"Unexpected invsqrt.kmb: {hashes['invsqrt.kmb']}"
assert hashes['dfthcsos/submission.npz'] == '27ee56ef', f"Stale submission.npz mounted: {hashes['dfthcsos/submission.npz']}"

# %% [code] (cell 3)
# Run official chemistry verifier on staged submission
import importlib.util
spec = importlib.util.spec_from_file_location('chem_verifier', VER + '/dfthcsos/verify.py')
chem_verifier = importlib.util.module_from_spec(spec)
sys.modules['chem_verifier'] = chem_verifier
spec.loader.exec_module(chem_verifier)

log('Running official chemistry verification...')
chem_res = chem_verifier.verify(SUB_DIR + '/dfthcsos')
log('Chemistry verify:', json.dumps(chem_res, indent=2))
assert chem_res['status'] == 'PASS'
assert chem_res['toffoli_count'] <= 13108.0

# %% [code] (cell 4)
# Visual Portfolio Dashboard: Progression & Chemistry Loader Breakdown
import matplotlib.pyplot as plt

plt.rcParams.update({
    'figure.facecolor': '#fcfcfb',
    'axes.facecolor': '#fcfcfb',
    'axes.edgecolor': '#d6d4cd',
    'axes.grid': True,
    'grid.color': '#ebe9e2',
    'font.size': 10,
})

fig, axes = plt.subplots(1, 2, figsize=(14, 4.8), dpi=130)

# Panel 1: Public LB Progression
milestones = ['v68', 'v69', 'v71', 'v73', 'v74', 'v75', 'v76', 'v77', 'v78']
lb_vals = [33.25906, 33.28959, 33.29008, 33.29022, 33.31053, 33.31065, 33.31068, 33.31090, 33.62344]
axes[0].plot(milestones, lb_vals, marker='o', linewidth=2.4, color='#1f6feb', markersize=7)
axes[0].fill_between(range(len(milestones)), min(lb_vals) - 0.002, lb_vals, color='#1f6feb', alpha=0.08)
axes[0].set_title('SOTA Apex Public LB Progression', fontweight='bold', pad=10)
axes[0].set_ylabel('Geometric Mean Score')
axes[0].set_ylim(min(lb_vals) - 0.002, max(lb_vals) + 0.004)
for idx in [0, 3, 4, len(lb_vals) - 1]:
    axes[0].annotate(f'{lb_vals[idx]:.5f}', (idx, lb_vals[idx]),
                     textcoords='offset points', xytext=(0, 8), ha='center', fontsize=8.5, fontweight='bold')

# Panel 2: Chemistry Angle Loader Sizes (angle_k_0 .. angle_k_14)
k_ids = list(range(15))
k_sizes_kb = [os.path.getsize(f'{SUB_DIR}/dfthcsos/angle_k_{k}.kmb') / 1024.0 for k in k_ids]
colors = ['#1baf7a' if s < 60 else '#2a78d6' for s in k_sizes_kb]
axes[1].bar(k_ids, k_sizes_kb, color=colors, edgecolor='#1e293b', linewidth=0.5)
axes[1].set_title(f'Chemistry Angle Loaders Size Profile (T={chem_res["toffoli_count"]:.0f}, λ_eff={chem_res["lambda_eff"]:.6f})', fontweight='bold', pad=10)
axes[1].set_xlabel('Angle Loader Index (k)')
axes[1].set_ylabel('Circuit Size (KB)')
axes[1].set_xticks(k_ids)

plt.tight_layout()
plt.savefig('/kaggle/working/sota_apex_dashboard.png', dpi=130, bbox_inches='tight')
plt.show()

# %% [code] (cell 5)
# Package verified submission.zip
OUT_ZIP = '/kaggle/working/submission.zip'
if os.path.exists(OUT_ZIP):
    os.remove(OUT_ZIP)

with zipfile.ZipFile(OUT_ZIP, 'w', compression=zipfile.ZIP_DEFLATED) as zf:
    for root, dirs, files in os.walk(SUB_DIR):
        for f in sorted(files):
            p = os.path.join(root, f)
            arcname = os.path.relpath(p, SUB_DIR)
            zf.write(p, arcname)

zip_mb = os.path.getsize(OUT_ZIP) / (1024 * 1024)
log(f'Created {OUT_ZIP} ({zip_mb:.2f} MB) in {time.time() - T0:.1f}s.')

# %% [markdown] (cell 6)
# ### Credits & Acknowledgments
# - **Chemistry (`dfthcsos`)**: `goodpjw2008` (word-descent & shorter chemistry loaders) and `maoxin123`.
# - **Inverse Square Root (`invsqrt`)**: `maoxin123` & `evgendvorkin` (37-qubit `60,658.40` circuit).
# - **DQI (`dqi`)**: `tonylica`, `LogicLab`, and `konradbhopenottaken` (`6f292c66`, verified across 5 independent salts).
# - **Public Cache**: [`ozertuu/quantum-sim-linalg-cache`](https://www.kaggle.com/datasets/ozertuu/quantum-sim-linalg-cache) — kept public for full community reproducibility.
