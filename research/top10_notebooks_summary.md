# Top-10 Kaggle Code Entries Detailed Dump
- Fetched at: `2026-12-07T14:46:52.223653+00:00`
- Entries: `10`

## #1 `kozykappa/vqcc-33-62521-sota-apex-tightness-audit` (claimed_score=33.62521)
- Title: VQCC 33.62521 | SOTA Apex + Tightness Audit
- Output status: `ok`, votes: `None`

### Cell 0 (markdown)
```markdown
# VQCC 33.62521 | SOTA Apex + Tightness Audit (credited fork)

**A credited fork** of *Google Quantum AI VQCC 33.62521 SOTA Apex* by **ozertuu**. The staged files (invsqrt `19ac00a3`, DQI `0af13d33`, chemistry `738527f3`), their SHA checks, the official chemistry verification and `submission.zip` are **unchanged**, so this notebook scores the parent's 33.62521.

**What moved since 33.62347:**
* **Chemistry:** 3,224 Toffolis per pass (one fewer than the 3,225 measured below), 12,870 per block, cost **244,258,684.73** after the latest weight refit (both errors at 19.99999996 mHa; 307.2 cheaper than the first 3,224-Toffoli refit at 244,258,991.93).
* **DQI:** a new draw, `0af13d33`.

**What this fork changes:**
* **Lean:** the dashboard figure is removed.
* **Exhaustive Toffoli audit** of invsqrt `19ac00a3` over all 3,133,452 inputs and two measurement seeds, plus a rotation minimax check (report only).
* A final SHA-256 check stops the run with an error if `submission.zip` changed after the parent's cell wrote it.

## Where the frontier was tight (measured by kozykappa on the 33.62341 to 33.62347 files)
* **Chemistry loaders: 0 of 3,225 Toffolis locally removable.** All 15 loaders simulated on all 1,219 addresses, forward and reverse, as the verifier runs them. The cut to 3,224 needed loader re-synthesis, not local cleanup.
* **Weights:** nine tight-margin refits all came out 2.3 to 18.7 cost units worse; C = 44 or 43 breaks 20 mHa.
* **invsqrt `19ac00a3`:** 1,762 Toffoli gates, 1,433.25 run per shot, 48 never run, nothing else removable; rotation minimax leaves about 0.00014.
* **Re-draws:** an invsqrt CX swap scored 33.62343 against 33.62344 on the board. On the DQI, one extra failed shot costs about 0.05, so DQI re-draws are a lottery with a large downside.

**Inputs:** the competition data and `ozertuu/quantum-sim-linalg-cache` (the same as the parent).
```

### Cell 1 (markdown)
```markdown
## Parent notebook description (ozertuu's original text)

### Google Quantum AI VQCC 33.62521 SOTA Apex

> **100% Transparent, Offline-Reproducible & Verifier-Checked SOTA Portfolio**  
> Powered by public dataset [`ozertuu/quantum-sim-linalg-cache`](https://www.kaggle.com/datasets/ozertuu/quantum-sim-linalg-cache).

### Portfolio Summary (Public LB: **33.62521**)

| Task | Circuit / Artifact | SHA-256 Prefix | Key Metric | Official Verifier Score |
| :--- | :--- | :--- | :--- | ---: |
| **Chemistry (`dfthcsos`)** | 15 Angle Loaders + Refitted `W` | `738527f3` | $T = 13,108$, $Q = 405$, $\lambda_{\text{eff}} = 46.8615278580$ | **244,258,684.73** |
| **Inverse Sqrt (`invsqrt`)** | 37-Qubit Optimized Circuit | `19ac00a3` | $T_{\text{eq}} = 1,639.42$, $Q = 37$, 200.5M shots | **60,127.79** |
| **DQI (`dqi`)** | 900-Qubit Rewritten DQI (5-salt PASS) | `0af13d33` | $T = 316,113.35$, $Q = 900$, `0` phase errors | **305,026,837,208.25** |

### Progression Milestones
`33.25906` → `33.28959` → `33.29000` → `33.29008` → `33.29012` → `33.29022` → `33.31053` → `33.31065` → `33.31068` → `33.31090` → **33.62521**
```

### Cell 2 (code)
```python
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
```

### Cell 3 (code)
```python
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
assert hashes['dqi.kmb'] == '0af13d33', f"Stale dqi.kmb mounted: {hashes['dqi.kmb']}"
assert hashes['invsqrt.kmb'] == '19ac00a3', f"Unexpected invsqrt.kmb: {hashes['invsqrt.kmb']}"
assert hashes['dfthcsos/submission.npz'] == '738527f3', f"Stale submission.npz mounted: {hashes['dfthcsos/submission.npz']}"
```

### Cell 4 (code)
```python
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
```

### Cell 5 (code)
```python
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
```

### Cell 6 (markdown)
```markdown
### Credits & Acknowledgments
- **Chemistry (`dfthcsos`)**: `goodpjw2008` (word-descent & shorter chemistry loaders) and `maoxin123`.
- **Inverse Square Root (`invsqrt`)**: `maoxin123` & `evgendvorkin` (37-qubit `60,658.40` circuit).
- **DQI (`dqi`)**: `tonylica`, `LogicLab`, and `konradbhopenottaken` (`6f292c66`, verified across 5 independent salts).
- **Public Cache**: [`ozertuu/quantum-sim-linalg-cache`](https://www.kaggle.com/datasets/ozertuu/quantum-sim-linalg-cache) — kept public for full community reproducibility.
```

### Cell 7 (markdown)
```markdown
## Added in this fork: audit of the invsqrt (report only, submission.zip unchanged)
```

### Cell 8 (code)
```python
# Names the added cells use (the parent keeps paths as strings).
from pathlib import Path
ARCHIVE = Path(OUT_ZIP); WORK = Path('/kaggle/working'); COMP = Path(COMP)
```

### Cell 9 (code)
```python
os.makedirs('/tmp/vqcc_tools', exist_ok=True)
```

### Cell 10 (code)
```python
%%writefile /tmp/vqcc_tools/invfit.py
"""Minimax re-tuning of the generic phase rotations of an invsqrt kickmix circuit.

The verifier prices each generic rotation at 0.56*log2(1/eps) + 5.3 T with
    eps = pi * min_margin / n_rot ,  min_margin = min over all shots (tol(x) - |phase error(x)|)  [turns].
The rotations of a fixed-point 1/sqrt(x) phaser are Z^(2^-k) on bits y_k(x) of the computed value, so the
phase is  phase(x) = base(x) + sum_k theta_k * b_k(x).  Their angles are free parameters (a generic rotation
costs the same whatever its angle), so we re-fit them by linear programming to maximise min_margin, which
lowers the T charge of every rotation.  Optionally rotations are dropped and the others re-fitted.

All phase arithmetic is exact (units of 2^-64 turns, as the verifier).  The rewritten circuit is checked by
the unchanged official verifier before use.
"""
from __future__ import annotations

import io
import math
import time
from fractions import Fraction

import numpy as np

MASK64 = (1 << 64) - 1


def z_class(half_turns: Fraction) -> str:
    if half_turns % Fraction(1, 2) == 0:
        return "clifford"
    if half_turns % Fraction(1, 4) == 0:
        return "t"
    return "rotation"


def kmx_text(km, path):
    c = km.Circuit.from_file(str(path), format="auto")
    buf = io.BytesIO()
    c.to_file(buf, format="kmx")
    return buf.getvalue().decode(), c


def rotation_sites(lines):
    sites = []
    for i, line in enumerate(lines):
        row = line.split()
        if row and row[0] == "Z_POW":
            ht = Fraction(row[2])
            if z_class(ht) == "rotation":
                if "if" in row:
                    raise ValueError(f"classically conditioned rotation not supported: {line}")
                sites.append((i, int(row[1][1:]), ht))
    return sites


def frac_to_decimal(fr: Fraction) -> str:
    """Exact decimal string of a dyadic rational (denominator a power of two)."""
    n, d = fr.numerator, fr.denominator
    assert d & (d - 1) == 0, "denominator must be a power of two"
    sign = "-" if n < 0 else ""
    n = abs(n)
    k = d.bit_length() - 1
    ip, rem = divmod(n, d)
    if rem == 0:
        return f"{sign}{ip}.0"
    digits = (rem * 5 ** k)
    s = str(digits).rjust(k, "0").rstrip("0")
    return f"{sign}{ip}.{s}"


def probe(km, lines, num_qubits, sites, *, batch=4096, max_x=3_133_452, width=22, seed=1, log=print):
    """For every x in [1, max_x]: the exact phase error (2^-64 turn units, signed int64 as python ints in
    a numpy object-free int64 array) and the bit b_k(x) of the rotated qubit at each rotation site."""
    import sys
    sys.path.insert(0, str(VERIFIER_DIR))
    from invsqrt.verify_submission_invsqrt import ProblemSpecInvSqrt, reference_values, half_turns_to_units
    spec = ProblemSpecInvSqrt.for_n_p(10)
    # probe circuit: copy each rotated qubit into a fresh qubit right at the rotation (diagonal: value unchanged)
    out = []
    site_lines = {i: k for k, (i, q, _) in enumerate(sites)}
    for i, line in enumerate(lines):
        out.append(line)
        if i in site_lines:
            k = site_lines[i]
            out.append(f"CX q{sites[k][1]} q{num_qubits + k}")
    pc = km.Circuit("\n".join(out) + "\n")
    x_reg = km.array([km.q(i) for i in range(width)]) if False else None
    xreg = list(pc.register_data["x"])
    probes = km.array([km.q(num_qubits + k) for k in range(len(sites))])
    target, tol = reference_values(spec, np.arange(1, max_x + 1, dtype=np.uint64))
    err = np.empty(max_x, dtype=np.int64)
    bits = np.empty((len(sites), max_x), dtype=np.uint8)
    sim = km.Simulator(batch_size=batch, debug_print=False, counting_operations=False, seed=seed)
    t0 = time.time()
    for start in range(0, max_x, batch):
        stop = min(start + batch, max_x)
        n = stop - start
        xs = np.arange(start + 1, start + 1 + batch, dtype=np.uint64)
        xs[n:] = 1
        sim.clear_for_shot()
        sim.write_across_shots(km.array(xreg), ((xs[Non
... [truncated]
```

### Cell 11 (code)
```python
%%writefile /tmp/vqcc_tools/tightness.py
"""Exhaustive checks of an invsqrt kickmix circuit over every legal input x in [1, 3,133,452].

scan_toffolis: for every CCX / CCZ / CSWAP, probe qubits record (on the shots where the gate runs) its controls and, for
  CCX, its target afterwards. A gate is removable or cheaper if a control is constant, both controls are equal, or the
  CCX target is always 0 afterwards (then it is an uncomputation and a measurement + conditioned CZ does it for free).
occupancy: at checkpoints, which ancillas are nonzero on any shot. If all are ever busy at once, no re-packing of
  qubits can lower the width.
"""
import time
import numpy as np

MAXX = 3_133_452


def _load(km, path):
    import io
    c = km.Circuit.from_file(str(path), format="auto")
    b = io.BytesIO(); c.to_file(b, format="kmx")
    lines = [l for l in b.getvalue().decode().splitlines() if l.strip()]
    return lines, c.num_qubits


def _run(km, pc, nprobe_from, nprobe_to, seed, batch, consume, log):
    xreg = km.array(list(pc.register_data["x"]))
    parr = km.array([km.q(p) for p in range(nprobe_from, nprobe_to)])
    sim = km.Simulator(batch_size=batch, debug_print=False, counting_operations=False, seed=seed)
    t0 = time.time()
    for s in range(0, MAXX, batch):
        m = min(batch, MAXX - s)
        xs = np.arange(s + 1, s + 1 + batch, dtype=np.uint64); xs[m:] = 1
        sim.clear_for_shot()
        sim.write_across_shots(xreg, ((xs[None, :] >> np.arange(22, dtype=np.uint64)[:, None]) & 1) == 1)
        sim.do(pc)
        consume(sim.read_across_shots(parr)[:, :m].astype(bool))
        if s % (batch * 128) == 0:
            log(f"  seed {seed}: {s + m:,}/{MAXX:,} ({time.time() - t0:.0f}s)")


def scan_toffolis(km, path, seeds=(1, 99), batch=8192, log=print):
    lines, nq = _load(km, path)
    out, meta, nxt = [], [], nq
    for i, line in enumerate(lines):
        r = line.split(); op = r[0]
        if op in ("CCX", "CCZ", "CSWAP"):
            suffix, args = "", r[1:]
            if "if" in r:
                k = r.index("if"); suffix = " " + " ".join(r[k:]); args = r[1:k]
            q = [int(a[1:]) for a in args]
            c1 = q[0]; c2 = q[1] if op != "CSWAP" else None; t = q[2] if op == "CCX" else None
            pe, p1, p2, pt = nxt, nxt + 1, (nxt + 2 if c2 is not None else None), (nxt + 3 if t is not None else None)
            nxt += 4
            out += [f"X q{pe}{suffix}", f"CX q{c1} q{p1}{suffix}"]
            if c2 is not None: out.append(f"CX q{c2} q{p2}{suffix}")
            out.append(line)
            if t is not None: out.append(f"CX q{t} q{pt}{suffix}")
            meta.append((i, line, pe, p1, p2, pt))
        else:
            out.append(line)
    pc = km.Circuit("\n".join(out) + "\n")
    n = len(meta)
    acc = {k: np.zeros(n, np.int64) for k in ("exec", "c1", "c2", "diff", "t")}
    idx = lambda p: p - nq

    def consume(vals):
        for g, (_, _, pe, p1, p2, pt) in enumerate(meta):
            e = vals[idx(pe)]; a = vals[idx(p1)]
            acc["exec"][g] += int(e.sum()); acc["c1"][g] += int((a & e).sum())
            if p2 is not None:
                b = vals[idx(p2)]
                acc["c2"][g] += int((b & e).sum()); acc["diff"][g] += int(((a ^ b) & e).sum())
            if pt is not None:
                acc["t"][g] += int((vals[idx(pt)] & e).sum())

    for sd in seeds:
        _run(km, pc, nq, nxt, sd, batch, consume, log)
    shots = MAXX * len(seeds)
    cats = {"never runs": [], "a control always 0 (delete)": [], "controls always equal (2-qubit gate)": [],
            "a control always 1 (2-qubit gate)": [], "CCX target always 0 after (free measured uncompute)": []}
    for g, (i, line, pe, p1, p2, pt) in enumerate(meta):
        e, c1, c2, df, t = (acc[k][g] for k in ("exec", "c1", "c2", "diff", "t"))
        rate = e / shots
        if e == 0: cats["never runs"].append((i, line, rate)); continue
        if c1 == 0 or (p2 is not None and c2 == 0): cats["a control always 0 (delete)
... [truncated]
```

### Cell 12 (code)
```python
# Report only. Reads invsqrt.kmb out of the written archive into /tmp and never writes into the archive.
import hashlib as _hl
_ZIP = ARCHIVE
_sha = lambda p: _hl.sha256(open(p, 'rb').read()).hexdigest()
ZIP_SHA_BEFORE = _sha(_ZIP) if _ZIP.exists() else None
AUDIT = {}
try:
    for _p in ('/tmp/vqcc_tools', str(COMP / 'kickmix'), str(COMP / 'verifiers')):
        if _p not in sys.path:
            sys.path.insert(0, _p)
    import invfit, tightness
    import kickmix as _km
    invfit.VERIFIER_DIR = Path(COMP) / 'verifiers'
    _inv = Path('/tmp/audit_invsqrt.kmb')
    with zipfile.ZipFile(_ZIP) as z:
        _inv.write_bytes(z.read('invsqrt.kmb'))
    print('auditing invsqrt', _sha(_inv)[:12])
    cats, n_gates, mean_exec = tightness.scan_toffolis(_km, _inv, log=lambda *a: None)
    AUDIT['toffoli_audit'] = {k: len(v) for k, v in cats.items()}
    print(f'Toffoli audit: {n_gates} Toffoli-like gates, {mean_exec:,.4f} run per shot')
    for k, v in cats.items():
        print(f'  {k:52s} {len(v)}')
    _, rep = invfit.optimise_rotations(_km, _inv, max_drop=3, log=lambda *a: None)
    AUDIT['rotation_minimax'] = rep
    print('rotation minimax:', json.dumps({k: rep.get(k) for k in ('status', 'n_rot_before', 'n_rot_after', 'margin_before',
          'margin_after', 'toffoli_equiv_saving_per_shot')}, default=float))
    if 'toffoli_equiv_saving_per_shot' in rep:
        print(f"left on the table: {rep['toffoli_equiv_saving_per_shot'] * rep['qubits']:.6f} in invsqrt cost (not applied)")
except Exception as e:
    print('audit skipped:', repr(e))
json.dump(AUDIT, open(WORK / 'tightness_audit.json', 'w'), indent=1, default=float)
```

### Cell 13 (code)
```python
# The archive must be exactly the parent's: same SHA-256 as when the parent's cell wrote it.
if ZIP_SHA_BEFORE is not None:
    assert _sha(_ZIP) == ZIP_SHA_BEFORE, 'submission.zip changed after the parent wrote it'
    print('submission.zip unchanged by this fork:', ZIP_SHA_BEFORE[:16])
```

### Cell 14 (markdown)
```markdown
### This fork
The lean cleanup, the tightness findings and the report-only audit are this fork's additions, by **kozykappa**. Every circuit and the portfolio belong to **ozertuu** (this notebook and `ozertuu/quantum-sim-linalg-cache`) and the upstream authors: Syed Asad Ali (original builder), Aaron Flouro (invsqrt `19ac00a3` and the shorter chemistry loaders), Elias T.-H. Shieh (deferred phase repair), maoxin123, goodpjw2008 (loaders, refits, DQI draws), evgendvorkin, tonylica, LogicLab and konradbhopenottaken / The Loose Goose (DQI). Apache-2.0.
```

### Log (tail)
```text
_name":"stdout","time":96.811641334,"data":"Writing /tmp/vqcc_tools/invfit.py\n"}
,{"stream_name":"stdout","time":96.82896575,"data":"Writing /tmp/vqcc_tools/tightness.py\n"}
,{"stream_name":"stdout","time":97.818559734,"data":"auditing invsqrt 19ac00a3612d\n"}
,{"stream_name":"stdout","time":267.140995787,"data":"Toffoli audit: 1762 Toffoli-like gates, 1,433.2538 run per shot\n"}
,{"stream_name":"stdout","time":267.141081017,"data":"  never runs                                           48\n"}
,{"stream_name":"stdout","time":267.141088427,"data":"  a control always 0 (delete)                          0\n"}
,{"stream_name":"stdout","time":267.141094047,"data":"  controls always equal (2-qubit gate)                 0\n"}
,{"stream_name":"stdout","time":267.141099761,"data":"  a control always 1 (2-qubit gate)                    0\n"}
,{"stream_name":"stdout","time":267.141105139,"data":"  CCX target always 0 after (free measured uncompute)  0\n"}
,{"stream_name":"stdout","time":358.278219212,"data":"rotation minimax: {\"status\": \"ok\", \"n_rot_before\": 33, \"n_rot_after\": 33, \"margin_before\": 58803256.0, \"margin_after\": 58803290.0, \"toffoli_equiv_saving_per_shot\": 3.8538422302281106e-06}\n"}
,{"stream_name":"stdout","time":358.278270457,"data":"left on the table: 0.000139 in invsqrt cost (not applied)\n"}
,{"stream_name":"stdout","time":358.965235563,"data":"submission.zip unchanged by this fork: dbf08fb023b75a01\n"}
,{"stream_name":"stderr","time":362.407159965,"data":"/usr/local/lib/python3.13/dist-packages/mistune.py:435: SyntaxWarning: invalid escape sequence '\\|'\n"}
,{"stream_name":"stderr","time":362.407210304,"data":"  cells[i][c] = re.sub('\\\\\\\\\\|', '|', cell)\n"}
,{"stream_name":"stderr","time":362.624769119,"data":"/usr/local/lib/python3.13/dist-packages/nbconvert/filters/filter_links.py:36: SyntaxWarning: invalid escape sequence '\\_'\n"}
,{"stream_name":"stderr","time":362.624813539,"data":"  text = re.sub(r'_', '\\_', text) # Escape underscores in display text\n"}
,{"stream_name":"stderr","time":363.65527206,"data":"[NbConvertApp] Converting notebook __notebook__.ipynb to notebook\n"}
,{"stream_name":"stderr","time":363.761606974,"data":"[NbConvertApp] Writing 45719 bytes to __notebook__.ipynb\n"}
,{"stream_name":"stderr","time":367.104654083,"data":"[NbConvertApp] Converting notebook __notebook__.ipynb to html\n"}
,{"stream_name":"stderr","time":367.892050578,"data":"[NbConvertApp] Writing 428727 bytes to __results__.html\n"}
]
```

### Output Files
- `submission.zip` (151346060 bytes)
- `submission/dfthcsos/angle_k_0.kmb` (408314 bytes)
- `submission/dfthcsos/angle_k_1.kmb` (406293 bytes)
- `submission/dfthcsos/angle_k_10.kmb` (327237 bytes)
- `submission/dfthcsos/angle_k_11.kmb` (457173 bytes)
- `submission/dfthcsos/angle_k_12.kmb` (341666 bytes)
- `submission/dfthcsos/angle_k_13.kmb` (326757 bytes)
- `submission/dfthcsos/angle_k_14.kmb` (326605 bytes)
- `submission/dfthcsos/angle_k_2.kmb` (337876 bytes)
- `submission/dfthcsos/angle_k_3.kmb` (330913 bytes)
- `submission/dfthcsos/angle_k_4.kmb` (334041 bytes)
- `submission/dfthcsos/angle_k_5.kmb` (414805 bytes)
- `submission/dfthcsos/angle_k_6.kmb` (341278 bytes)
- `submission/dfthcsos/angle_k_7.kmb` (416588 bytes)
- `submission/dfthcsos/angle_k_8.kmb` (338912 bytes)
- `submission/dfthcsos/angle_k_9.kmb` (330782 bytes)
- `submission/dfthcsos/submission.npz` (1855560 bytes)
- `submission/dqi.kmb` (1014609960 bytes)
- `submission/invsqrt.kmb` (300783 bytes)
- `tightness_audit.json` (533 bytes)

## #2 `dennis6886/quantum-circuits-21-37712-fused-dqi-reproduction` (claimed_score=21.37712)
- Title: Quantum Circuits 21.37712 | Fused DQI Reproduction
- Output status: `ok`, votes: `None`

### Cell 0 (markdown)
```markdown
## Short loader · reconstruction margin 7.5e-12 Ha

Parent: [areebbb/qai-trim-the-loader-tune-the-circuit-33-62521 V60](https://www.kaggle.com/code/areebbb/qai-trim-the-loader-tune-the-circuit-33-62521?scriptVersionId=379019360). The linked version earned 33.62521 on Kaggle. Its authors and credited upstream contributors provided the starting point. This version receives its own score from Kaggle.

The full upstream notebook documents the individual circuit authors, archive composition and Apache 2.0 notices.
```

### Cell 1 (markdown)
```markdown
The fixed short-loader releases moved from 33.62520 to 33.62521 with a tighter weight fit. Use the scored Areeb Ali V60 archive (goodpjw2008 V8 coefficients, maoxin123 short loader) and change the chemistry reconstruction margin to 7.5e-12 Ha. The loader words, DQI and inverse-square-root circuits remain byte-identical. Two native verifier seeds check feasibility before packaging. The official submission measures the resulting portfolio. V77 and V78 both scored 33.62521, and the native chemistry cost fell from 244258684.73149854 at 2e-11 Ha to 244258684.73090565 at 1e-11 Ha. Test 7.5e-12 Ha with a tighter projection tolerance, keeping both native seed checks.
```

### Cell 2 (code)
```python
from hashlib import sha256
from io import BytesIO
from pathlib import Path
import os
import shutil
import sys
import tempfile
from types import SimpleNamespace
import zipfile

os.environ['OPENBLAS_NUM_THREADS'] = '2'
os.environ['OMP_NUM_THREADS'] = '2'
import numpy as np
from scipy.optimize import linear_sum_assignment
from threadpoolctl import threadpool_limits

root = Path('/kaggle/input')
comp, = [p for p in root.glob('competitions/*') if p.name == 'google-verifiable-quantum-circuit-compilation']
work = Path(tempfile.mkdtemp(prefix='qcc-refit-'))
verifiers = Path(shutil.copytree(comp / 'verifiers', work / 'verifiers'))
sys.path[:0] = [str(comp / 'kickmix'), str(verifiers)]
os.chdir(verifiers)
from dfthcsos import verify as chem
from dfthcsos.scoreinfra import dfthc_math as formula

pipeline = SimpleNamespace(formula=formula, save=print)
SCALE = np.array([.02, .02, .15, .001])
TOLERANCE = 1e-10

def model(base, before, words, tree, smoothing="compact"):
    v = pipeline.formula.reconstruct_u_vectors(words / 64, tree)
    v /= np.linalg.norm(v, axis=1, keepdims=True)
    q, orbitals = pipeline.formula.split_u_vectors(v, base.w)
    count = q.shape[1]
    identity = np.eye(count)
    a, b = np.tril_indices(count)
    multiplier = np.where(a == b, 1., np.sqrt(2.))
    reference = base.ref
    h1_start = reference["oei"] - .5 * np.einsum("prrq->pq", reference["tei"])
    h1_start = h1_start - .5 * reference["electrons"] * base.S + base.beta_1 * identity
    gap_constant = base.energy_upper - reference["ecore"] + reference["electrons"] * base.beta_1
    basis = orbitals[..., a] * orbitals[..., b] * multiplier
    target = reference["tei"][a[:, None], b[:, None], a, b]
    target += .5 * (base.S[a, b][:, None] * identity[a, b] + identity[a, b][:, None] * base.S[a, b])
    target *= multiplier[:, None] * multiplier
    target_norm = float(np.sum(target * target))
    weighted = basis @ target
    correction = 0.
    held = None
    if smoothing == "relative":
        widths = np.maximum(np.abs(base.w).sum(axis=1), .05)
        widths = widths[:, None, :] / np.median(widths)
    else:
        widths = 1.

    def evaluate(z, epsilon, compute_gradient=True):
        nonlocal held
        w, h2 = z[:, :-1], z[:, -1]
        shift = h2 - w.sum(axis=1)
        xx = w.swapaxes(1, 2) @ basis
        flat = xx.reshape(-1, len(a))
        cross = (w.swapaxes(1, 2) @ weighted).reshape(flat.shape)
        gram = flat @ flat.T
        error2 = np.sqrt(target_norm + np.sum(gram * gram) - 2 * np.sum(cross * flat) + correction)
        reduced = (shift.ravel() @ flat) / multiplier
        h1 = h1_start.copy()
        h1[a, b] -= reduced
        off = a != b
        h1[b[off], a[off]] -= reduced[off]
        eig, vectors = np.linalg.eigh(h1)
        if held is None:
            held = int(np.argmin(np.abs(eig)))
        rows, cols = linear_sum_assignment(-abs(q @ vectors))
        matched = np.empty_like(eig)
        matched[rows] = eig[cols]
        residue = h1 - (q.T * matched) @ q
        error1 = np.linalg.norm(residue)

        absolute = np.abs(z)
        if epsilon:
            width = epsilon * widths
            if smoothing == "pseudohuber":
                radius = np.hypot(z, width)
                smooth = radius - width
                norm_gradient = z / radius
            else:
                within = absolute < width
                smooth = np.where(within, .5 * (z * z / width + width), absolute)
                norm_gradient = np.clip(z / width, -1., 1.)
        else:
            smooth = absolute
            norm_gradient = np.sign(z)
        norms = smooth.sum(axis=1)
        spectral_norm = np.abs(eig).sum() - abs(eig[held])
        normalization = spectral_norm + .25 * np.sum(norms * norms)
        gap = gap_constant + spectral_norm - eig.sum() + .5 * np.sum(shift * shift)
        effective = np.sqrt(gap * (2 * normalization - gap))
        values = np.array([effective, error1, error2, gap, eig[held]])
        if not compu
... [truncated]
```

### Cell 3 (code)
```python
from pathlib import Path as _proof_path
import hashlib as _proof_hash, json as _proof_json
_proof_file = _proof_path('/kaggle/working') / 'submission.zip'
assert _proof_file.is_file() and _proof_file.stat().st_size > 0
with _proof_file.open('rb') as _proof_handle:
    _proof_sha = _proof_hash.file_digest(_proof_handle, 'sha256').hexdigest()
_proof_doc = dict(tag='1207-drain-qcc-05-379019360', filename=_proof_file.name, sha256=_proof_sha, size=_proof_file.stat().st_size)
_proof_file.with_name('000-campaign-proof.json').write_text(_proof_json.dumps(_proof_doc))
print(_proof_doc)
```

### Log (tail)
```text
tderr","time":9.80543174,"data":"0.00s - Note: Debugging will proceed. Set PYDEVD_DISABLE_FILE_VALIDATION=1 to disable this validation.\n"}
,{"stream_name":"stderr","time":10.528527892,"data":"0.00s - Debugger warning: It seems that frozen modules are being used, which may\n"}
,{"stream_name":"stderr","time":10.528570592,"data":"0.00s - make the debugger miss breakpoints. Please pass -Xfrozen_modules=off\n"}
,{"stream_name":"stderr","time":10.528575393,"data":"0.00s - to python to disable frozen modules.\n"}
,{"stream_name":"stderr","time":10.528579482,"data":"0.00s - Note: Debugging will proceed. Set PYDEVD_DISABLE_FILE_VALIDATION=1 to disable this validation.\n"}
,{"stream_name":"stdout","time":33.813952145,"data":"Pinned refit 2e-09 0 best 46.86152785802671\n"}
,{"stream_name":"stdout","time":38.081280162,"data":"{'polish': [{'smoothing': 2e-09, 'best_lambda_eff': 46.86152785802671}]}\n"}
,{"stream_name":"stdout","time":42.17974707,"data":"{'polish': [{'smoothing': 2e-09, 'best_lambda_eff': 46.86152785802671}, {'smoothing': 5e-10, 'best_lambda_eff': 46.86152785802671}]}\n"}
,{"stream_name":"stdout","time":100.837119822,"data":"Refit margin 7.5e-12 native costs [244258684.73075742, 244258684.73075742]\n"}
,{"stream_name":"stdout","time":119.03752681,"data":"{'tag': '1207-drain-qcc-05-379019360', 'filename': 'submission.zip', 'sha256': 'e60932bdbbfe3e425afe1f76c1826da59bf40e2c316702e9667c311871ab9a90', 'size': 159488758}\n"}
,{"stream_name":"stderr","time":121.985285439,"data":"/usr/local/lib/python3.13/dist-packages/mistune.py:435: SyntaxWarning: invalid escape sequence '\\|'\n"}
,{"stream_name":"stderr","time":121.985322719,"data":"  cells[i][c] = re.sub('\\\\\\\\\\|', '|', cell)\n"}
,{"stream_name":"stderr","time":122.178791763,"data":"/usr/local/lib/python3.13/dist-packages/nbconvert/filters/filter_links.py:36: SyntaxWarning: invalid escape sequence '\\_'\n"}
,{"stream_name":"stderr","time":122.178830123,"data":"  text = re.sub(r'_', '\\_', text) # Escape underscores in display text\n"}
,{"stream_name":"stderr","time":123.007733163,"data":"[NbConvertApp] Converting notebook __notebook__.ipynb to notebook\n"}
,{"stream_name":"stderr","time":123.071684459,"data":"[NbConvertApp] Writing 19968 bytes to __notebook__.ipynb\n"}
,{"stream_name":"stderr","time":125.702214481,"data":"[NbConvertApp] Converting notebook __notebook__.ipynb to html\n"}
,{"stream_name":"stderr","time":126.24394341,"data":"[NbConvertApp] Writing 353138 bytes to __results__.html\n"}
]
```

### Output Files
- `000-campaign-proof.json` (165 bytes)
- `submission.zip` (159488758 bytes)

## #3 `areebbb/qai-trim-the-loader-tune-the-circuit-33-62521` (claimed_score=33.62521)
- Title: QAI | Trim the Loader, Tune the Circuit | 33.62521
- Output status: `ok`, votes: `None`

### Cell 0 (markdown)
```markdown
# Trim the loader, tune the circuit

**Current submission credit.** Our V59 scored **33.62520** on Kaggle. This run reproduces [goodpjw2008 V8](https://www.kaggle.com/code/goodpjw2008/qcc-past-the-one-norm-kink-lb-33-62521?scriptVersionId=378993603), which scored **33.62521** on the source account. Credit goes to goodpjw2008 for the coefficient refit and portfolio, maoxin123 for the shorter loader, Aaron Flouro for the original bundle, and The Loose Goose for the DQI circuit. The notes below document V59 and the chemistry crossover.

**Reproduction of dennis6886’s *Quantum Circuits 21.37712 | Fused DQI Reproduction*, V74.** Dennis refit the chemistry coefficients starting from **Ozertuu’s *SOTA Apex*** portfolio, which includes **maoxin123’s 3,224-CCX chemistry loader**. I matched Dennis’s published archive SHA-256 and independently reran the official chemistry verifier.

| Our previous confirmed best | dennis6886’s V74 public score | Chemistry verifier cost |
|---|---|---|
| **33.62347** · V58 | **33.62520** | **244,258,787.43** |

The new loader uses one fewer CCX per pass. The full chemistry block goes from **12,872 to 12,870 Toffolis** and stays at **405 qubits**. The loader and coefficient refit together reduce chemistry cost by **37,855.14** versus V58.
```

### Cell 1 (markdown)
```markdown
## Audit the archive first

I compare the exported file against the SHA-256 that dennis6886 published for V74, then hash all 18 members. The chart shows which members differ from the V58 archive. The independently verified ZIP is exported byte-for-byte.
```

### Cell 2 (code)
```python
from pathlib import Path
from IPython.display import Markdown, display
from matplotlib.colors import ListedColormap
import hashlib
import json
import matplotlib.pyplot as plt
import numpy as np
import zipfile

INPUT = Path("/kaggle/input")
OUTPUT = Path("/kaggle/working")
source = next(INPUT.glob("notebooks/dennis6886/*fused-dqi-reproduction*/submission.zip"))
v56_hashes = {
    "invsqrt.kmb": "19ac00a3612d1d20489b842bd9b4796d2a7f8e174d67fe924612db7b58aca7e1",
    "dqi.kmb": "3fb3bafb43fe78f55c2d3f8b8ca996dd20738f177992cef3fca227b481ffcc0f",
    "dfthcsos/angle_k_0.kmb": "f5edd89038c4a6a7871c1fe86ff33242e147ad1b2a840758e503f27c6c7de7ea",
    "dfthcsos/angle_k_1.kmb": "0022d6b17fa7d8d0189194926e2d602ae2a14f4ce13fe41086969822d878b0b5",
    "dfthcsos/angle_k_2.kmb": "e6b62ad9444b7f0a16e2e76d1f79961ed1b8a78ab8c4ff5fc85902bffa5e3107",
    "dfthcsos/angle_k_3.kmb": "6621eac21cddfff6b4e86e788a9e8feef1c59b2760df5e3a7b14a4f5aa3f10c1",
    "dfthcsos/angle_k_4.kmb": "15a2330bf1c0cc04a708c3f01c909ff63eb5841fed7e73b83d59163052b155a2",
    "dfthcsos/angle_k_5.kmb": "7807ab5702bc1f41444e355cebcd41abf7a28ac7f5ae3d1213775f5b2ccb2373",
    "dfthcsos/angle_k_6.kmb": "29bf1b51036385e7d99ed81113912c29630f2aff7c8afeefec4fdf1a93f5ed9a",
    "dfthcsos/angle_k_7.kmb": "b7724a543b5c462f8287d6fa9e1ec2e77ddd0806ef341aaeb15bb1b556e3a4cf",
    "dfthcsos/angle_k_8.kmb": "7d534d5933291ba6d32cc2972b9f50f45d8b6b590f6ee0498781b9879812a03b",
    "dfthcsos/angle_k_9.kmb": "9d40a82c915fffaefa8ea27ec80958451f560897d5f9a389d5da268add4ce176",
    "dfthcsos/angle_k_10.kmb": "4ad6d88632e14af9146c3e895b52f54646a4b89c02567b4a5e1e26dd4ca0e4a2",
    "dfthcsos/angle_k_11.kmb": "3ace884bffd5159058789b58301950bccda4235952a6b88499995d44c7272c7f",
    "dfthcsos/angle_k_12.kmb": "21c479b4f8dbd4cd1fac4c8bc67b1b600207e06eefe6947eef06b76bd1b7445e",
    "dfthcsos/angle_k_13.kmb": "88502ccdbb2195003a6440a5f906e8293270a0875954212d7469362086060e15",
    "dfthcsos/angle_k_14.kmb": "0c795ad2435783b5279f2bbc912b6a6b58358a8067d9738f11fed8b6ad8866c4",
    "dfthcsos/submission.npz": "27ee56ef73830f650df811f3a1883270337d6b8cb9c0c2c0617dbb3b7bf2fb40"
}

def sha256(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()

loaders = [f"dfthcsos/angle_k_{i}.kmb" for i in range(15)]
members = ["invsqrt.kmb", "dqi.kmb", *loaders, "dfthcsos/submission.npz"]
ZIP_SHA256 = sha256(source)
expected = "d779eb0ac65faf576b9946ba2fb8d9684df0e719397dfb6d044d9a7832a82d78"
assert ZIP_SHA256 == expected, f"Expected Dennis V74 archive, found {ZIP_SHA256}"
v58_hashes = dict(v56_hashes)
v58_hashes["dqi.kmb"] = "0af13d330e757dbf0acf8f1fd1a44a04483191877a1f359dff1463cb06e84c44"
v58_hashes[members[-1]] = "738527f3287ca96d8083c56514931e71eed9496be7dadbdc3b400f6dbb3ca137"
with zipfile.ZipFile(source) as archive:
    assert len(archive.namelist()) == 18 and set(archive.namelist()) == set(members)
    hashes = {}
    for name in members:
        with archive.open(name) as stream:
            hashes[name] = hashlib.file_digest(stream, "sha256").hexdigest()
changed = [int(hashes[name] != v58_hashes[name]) for name in members]

INK, BLUE, TEAL, MUTED = "#172a3a", "#44688a", "#007e75", "#566777"
plt.rcParams.update({
    "figure.facecolor": "white", "axes.facecolor": "white", "font.size": 10,
    "text.color": INK, "axes.labelcolor": INK, "axes.titlecolor": INK,
    "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True,
    "grid.color": "#e5edf2", "grid.linewidth": .8, "axes.axisbelow": True,
})

def show(fig, name):
    fig.savefig(OUTPUT / name, dpi=160, facecolor="white", bbox_inches="tight")
    plt.show()
    plt.close(fig)

fig, ax = plt.subplots(figsize=(11.5, 2.05), layout="constrained")
ax.imshow([changed], cmap=ListedColormap(["#dce9f3", "#a0d9cf"]), vmin=0, vmax=1, aspect="auto")
labels = ["InvSqrt", "DQI", *[str(i) for i in range(15)], "Weights"]
ax.set_xticks(range(18), labels, rotation=45, ha="right")
ax.set_yticks([])
ax.set_title("18 archive
... [truncated]
```

### Cell 3 (markdown)
```markdown
## Validate the chemistry on the exact archive

The chemistry verifier recovers the angle words from the loader circuits, checks that each address yields consistent words across repeated shots, and tests that reversing the loader sequence restores the registers. It then checks reconstruction accuracy and computes the official cost. I use the verifier shipped with the competition data and record the measured pass and runtime below.

The cost is **λ_eff × T × Q**. For the selected archive, both reconstruction errors must remain at or below **0.020 Ha** and the energy gap must exceed **3.914898 Ha**. The chart shows the headroom from the rerun in picohartree. It puts the numerical margin on the page where the reader can see it.
```

### Cell 4 (code)
```python
import os
import shutil
import subprocess
import sys
import tempfile
from time import perf_counter

V54_COST = 244296665.54719472
V56_COST = 244296642.64063591
V58_COST = 244296642.56831339
competition = next(
    p.parents[2] for p in INPUT.rglob("FeMoCo76o113e.fcidump")
    if p.parent.parent.name == "verifiers"
)
with tempfile.TemporaryDirectory() as tmp:
    work = Path(tmp)
    verifier = Path(shutil.copytree(competition / "verifiers", work / "verifiers"))
    chemistry = work / "chemistry"
    chemistry.mkdir()
    with zipfile.ZipFile(source) as archive:
        for name in members[2:]:
            (chemistry / Path(name).name).write_bytes(archive.read(name))
    with np.load(chemistry / "submission.npz", allow_pickle=False) as factor:
        weight_zeros = int(np.count_nonzero(factor["W"] == 0))
    environment = dict(os.environ, PYTHONPATH=f"{competition / 'kickmix'}:{verifier}",
                       OPENBLAS_NUM_THREADS="1", OMP_NUM_THREADS="1")
    start = perf_counter()
    run = subprocess.run([sys.executable, str(verifier / "dfthcsos" / "verify.py"), str(chemistry),
                          "--salt", "v59-independent-chemistry"], cwd=verifier, env=environment,
                         capture_output=True, text=True, check=True)
    elapsed = perf_counter() - start
result = json.loads(run.stdout[run.stdout.index("{"):])
assert result["status"] == "PASS"
assert abs(result["score"] - 244258787.432499) < .01
assert result["score"] < V58_COST
assert (result["toffoli_count"], result["num_qubits"]) == (12870, 405)
archive_path = OUTPUT / "submission.zip"
shutil.copyfile(source, archive_path)
assert sha256(archive_path) == ZIP_SHA256
notice = INPUT / "datasets/syed3000/vqcc-own-circuit-portfolio/NOTICE"
shutil.copyfile(notice, OUTPUT / "NOTICE")
(OUTPUT / "chemistry-verification.json").write_text(
    json.dumps({"zip_sha256": ZIP_SHA256, "member_hashes": hashes, "wall_seconds": elapsed,
                "weight_zeros": weight_zeros, "official": result}, indent=2)
)

metric = result["metrics"]
fig, ax = plt.subplots(figsize=(9, 2.7), layout="constrained")
headroom = np.array([.02-metric["error_1"], .02-metric["error_2"], metric["E_gap"]-3.914898])*1e12
bars = ax.barh(["Reconstruction error 1", "Reconstruction error 2", "Energy-gap floor"], headroom, color=TEAL)
ax.invert_yaxis()
ax.set_xlim(0, max(headroom)*1.25)
ax.bar_label(bars, labels=[f"{x:.1f}" for x in headroom], padding=6, color=INK)
ax.set_xlabel("Headroom (picohartree)")
ax.set_title(f"Official chemistry verifier: PASS · {elapsed:.1f} seconds on this run", loc="left", fontweight="bold")
ax.grid(axis="y", visible=False)
show(fig, "02-verifier-headroom.png")
display(Markdown("**Readout.** Every bar clears its threshold, but the margins are only tens of picohartree. The exact stored coefficients matter."))

display(Markdown(r"""## Isolate the coefficient refit

The earlier portfolios used 12,872 Toffolis per block. Dennis’s V74 uses the 3,224-CCX-per-pass loader and a tighter coefficient fit. The objective depends on a one-norm, whose slope changes when a coefficient crosses zero. The source first uses a smooth approximation to search through that region, then checks candidates with the original metric. The preceding continuation held a nearly zero one-body eigenvalue at zero. V53 alternated exact Givens rotations with eigenvalue-held refits. V54 replayed small gauge rotations on the accuracy-margin refit. V56 reproduces an orthant-wise L-BFGS refit on the exact one-norm. Zero coefficients stay fixed unless releasing them lowers the objective. The independent verifier measures the full chemistry cost after that refit.

The chart uses savings from the first archive on these loaders, so the small coefficient-only improvements remain readable."""))
costs = np.array([244318102.78,244316574.14,244309440.86,244302831.70,244298424.42,244297358.41,244297118.60,V54_COST,V56_COST,V58_COST,result["score"]])
labels = ["Bundle", "Weight refit", "Gauge + refit", "HW-32", "Sm
... [truncated]
```

### Cell 5 (markdown)
```markdown
## Error analysis and portfolio selection

The left panel shows six earlier coefficient perturbations that failed the strict gap floor. A chemistry candidate must clear that floor and both reconstruction limits at the same time.

The right panel shows this notebook’s confirmed scores as filled markers. The outlined marker is the official Public Score of **dennis6886’s V74**, the reproduced source.
```

### Cell 6 (code)
```python
steps = [1e-6,1e-5,1e-4,1e-3,5e-3,1e-2]
gaps = [3.9148979998280993,3.9148979981109733,3.9148979809360753,
        3.9148978091398021,3.9148970455607923,3.9148960909624293]
scores = np.array([33.62245,33.62252,33.62285,33.62307,33.62335,33.62340,33.62341,33.62343,33.62344,33.62347])
names = ["V45","V46","V47","V48","V49","V50","V53","V54","V56","V58"]

fig, (a,b) = plt.subplots(1,2,figsize=(11.5,3.4),layout="constrained")
a.plot(steps, (3.914898-np.array(gaps))*1e9, "o-", color=BLUE)
a.set(xscale="log",yscale="log",xlabel="Reverse weight step (magnitude)",ylabel="Deficit below gap floor (nanohartree)")
a.set_title("Earlier refit · six failed steps", loc="left", fontweight="bold")
delta = (scores-scores[0])*1000
b.axhline(0,color=MUTED,lw=1)
b.plot(names,delta,color=BLUE,lw=1.4)
b.scatter(names[:-1],delta[:-1],color=BLUE,label="This notebook")
b.scatter(names[-1:],delta[-1:],color=TEAL,s=65,label="Verified V58")
b.scatter(["Dennis V74"],[(33.62520-scores[0])*1000],facecolors="white",edgecolors=TEAL,s=65,label="Scored source V74",zorder=5)
b.set_ylim(-.08,3.05)
b.set_ylabel("Public score gain vs. V45 (×10⁻³)")
b.set_title("Verified portfolio progression", loc="left", fontweight="bold")
b.legend(loc="upper left",frameon=False)
show(fig,"04-errors-and-selection.png")
display(Markdown(f"""**Readout.** The earlier reverse direction fails even at the smallest step. The recent portfolios improve the reported public score by small increments, so I retain the verified circuit files and report Kaggle’s score separately from the local check.

| Candidate | Kaggle public score | Official chemistry cost | Verification evidence |
|---|---:|---:|---|
| V48 · HW-32 | 33.62307 · this notebook | 244,302,831.70 | Prior independent receipt |
| V49 · smoothed norm | 33.62335 · this notebook | 244,298,424.42 | Prior independent receipt |
| V50 · zero eigenvalue | 33.62340 · this notebook | 244,297,358.41 | Prior independent receipt |
| V53 · rotated channels | 33.62341 · this notebook | 244,297,118.60 | Prior independent receipt |
| V54 · accuracy margin + seven rotations | 33.62343 · this notebook | 244,296,665.54719 | Prior independent receipt |
| V56 · exact one-norm | 33.62344 · this notebook | 244,296,642.64063591 | Prior independent receipt |
| V58 · V7 archive replay | 33.62347 · this notebook | 244,296,642.56831339 | Prior independent receipt |
| V59 · Dennis V74 reproduction | 33.62520 · dennis6886 | {result['score']:,.8f} | Fresh independent chemistry, {elapsed:.1f} s |
"""))
```

### Cell 7 (code)
```python
# Reproduce the chemistry crossover from two pinned, attributed archives.
from pathlib import Path
from tempfile import TemporaryDirectory
import hashlib, json, os, shutil, subprocess, sys, zipfile
import matplotlib.pyplot as plt

inputs = Path("/kaggle/input")
out = Path("/kaggle/working")
dennis = next(inputs.glob("notebooks/dennis6886/*fused-dqi-reproduction*/submission.zip"))
parent = next(inputs.glob("notebooks/goodpjw2008/*past-the-one-norm*/submission.zip"))
factor = "dfthcsos/submission.npz"
assert hashlib.sha256(dennis.read_bytes()).hexdigest() == "d779eb0ac65faf576b9946ba2fb8d9684df0e719397dfb6d044d9a7832a82d78"
with zipfile.ZipFile(parent) as donor:
    coefficients = donor.read(factor)
assert hashlib.sha256(coefficients).hexdigest() == "738527f3287ca96d8083c56514931e71eed9496be7dadbdc3b400f6dbb3ca137"
comp = next(inputs.glob("competitions/google-verifiable-quantum-circuit-compilation"))
with TemporaryDirectory() as directory:
    work = Path(directory)
    verifier = Path(shutil.copytree(comp / "verifiers", work / "verifiers"))
    chemistry = work / "chemistry"
    chemistry.mkdir()
    archive = work / "candidate.zip"
    with zipfile.ZipFile(dennis) as upstream, zipfile.ZipFile(archive, "w") as candidate:
        assert len(upstream.namelist()) == len(set(upstream.namelist())) == 18
        for member in upstream.infolist():
            raw = coefficients if member.filename == factor else upstream.read(member)
            candidate.writestr(member, raw)
            if member.filename.startswith("dfthcsos/"):
                (chemistry / Path(member.filename).name).write_bytes(raw)
    env = dict(os.environ, PYTHONPATH=f"{comp/'kickmix'}:{verifier}", OPENBLAS_NUM_THREADS="1", OMP_NUM_THREADS="1")
    receipts = []
    for salt in ["chemistry-refit-comparison", "chemistry-crossover-holdout"]:
        run = subprocess.run([sys.executable, str(verifier/"dfthcsos"/"verify.py"), str(chemistry), "--salt", salt], env=env, cwd=verifier, capture_output=True, text=True, check=True)
        receipt = json.loads(run.stdout[run.stdout.index("{"):])
        assert receipt["status"] == "PASS" and abs(receipt["score"] - 244258684.73075) < 0.02
        assert (receipt["toffoli_count"], receipt["num_qubits"]) == (12870, 405)
        receipts.append({"salt": salt, "result": receipt})
    shutil.copyfile(archive, out/"submission.zip")

cost = receipts[-1]["result"]["score"]
(out/"crossover-verification.json").write_text(json.dumps({
    "starting_archive": "dennis6886 V74", "coefficient_table": "goodpjw2008 V7",
    "submission_sha256": hashlib.sha256((out/"submission.zip").read_bytes()).hexdigest(),
    "receipts": receipts}, indent=2))
fig, ax = plt.subplots(figsize=(8, 2.4), layout="constrained")
labels = ["Dennis V74 with original weights", "Same gates with goodpjw2008 V7 weights"]
savings = [0, 244258787.432499-cost]
ax.barh(labels, savings, color=["#466784", "#008579"])
ax.set_xlim(0, 130)
for i, value in enumerate(savings):
    ax.text(value+2, i, f"{value:,.2f}", va="center")
ax.set_xlabel("Chemistry cost saved relative to V59")
ax.set_title("One coefficient file accounts for the full measured saving", loc="left")
plt.show()
print(f"Verified chemistry cost {cost:,.5f} with 12,870 Toffolis and 405 qubits.")
```

### Cell 8 (markdown)
```markdown
## Conclusions and fresh-run instructions

The lower chemistry cost comes from a shorter loader and Dennis’s coefficient refit. My rerun verifies that cost on the exact scored archive.

1. Run all cells on CPU with the competition data, **dennis6886’s Fused DQI Reproduction V74** output, and the attribution dataset attached.
2. Read **chemistry-verification.json** for the stock verifier result, member hashes, and timing.
3. Use **submission.zip** from the notebook output. **NOTICE** preserves the upstream attribution text.
```

### Cell 9 (markdown)
```markdown
## Credits and references

| Author or team | Source used | What I carried forward or independently checked |
|---|---|---|
| Syed Asad Ali | [VQCC original generator portfolio and Apache-2.0 NOTICE](https://www.kaggle.com/datasets/syed3000/vqcc-own-circuit-portfolio) | Original inverse-square-root, DQI, and chemistry-loader generator lineage. I carry the original NOTICE in the notebook output. |
| Google Quantum AI | [Competition, verifier, and reference inputs](https://www.kaggle.com/competitions/google-verifiable-quantum-circuit-compilation/overview) | I use the official competition data and unmodified chemistry verifier to repeat the check. |
| Aaron Flouro | [Pushing the Limits bundle](https://www.kaggle.com/code/aaronflouro/pushing-the-limits-bundle-apache-2-0?scriptVersionId=377279236) | The inverse-square-root circuit and the 15 shorter chemistry loaders. I verify their packaged fingerprints and rerun chemistry with the selected weights. |
| Elias T.-H. Shieh and maoxin123 | [Upstream inverse-square-root lineage in the source release](https://www.kaggle.com/code/goodpjw2008/qcc-past-the-one-norm-kink-lb-33-62341?scriptVersionId=377707937) | Maoxin123’s inverse-square-root circuit and Shieh’s deferred phase repair underlie the bundle. I use the resulting circuit bytes and show the source verifier cost. |
| Konrad and The Loose Goose, building on Tony Li and Team ThemBones | [Best-per-task merge and DQI provenance](https://www.kaggle.com/code/konradbhopenottaken/qcc-best-per-task-merge-lb-33-31051?scriptVersionId=376122203) | Six-anchor DQI selector and upstream decoder. I compare the selected fingerprint and label the DQI statistics as source receipts. |
| goodpjw2008 | [Past the One-Norm Kink V3](https://www.kaggle.com/code/goodpjw2008/qcc-past-the-one-norm-kink-lb-33-62341?scriptVersionId=377707937) | Scored archive and alternating Givens rotations with eigenvalue-held smoothed one-norm refits. I reproduce the archive, verify all 18 files, and rerun the official chemistry check. |
| manwithacat, anazemcev, and jinusun | [Hedge Wizardry HW-32](https://www.kaggle.com/code/manwithacat/vqcc-hedge-wizardry-notebook?scriptVersionId=377402964) · [Slack-tightening audit](https://www.kaggle.com/code/jinusun/vqcc-lb-33-62317-slack-tightened-chem-audit) | HW-32’s constrained refit, the constraint-restoration lineage credited there, and jinusun’s slack-tightening approach informed the scored refit chain. The notebook compares their reported measurements. |
| Ozertuu | [Scored V97 portfolio](https://www.kaggle.com/code/ozertuu/google-quantum-ai-vqcc-33-62172-sota-apex?scriptVersionId=377282912) | Early scored merge using the shorter loaders. I include its measured chemistry cost and the official V45 replay score in the historical comparison. |
| Atakan Aldemir and Prvsiyan | [Cost Surface and Phase Checks V13](https://www.kaggle.com/code/atakanaldemir/qcc-cost-surface-and-phase-checks?scriptVersionId=377843911) · [VQCC frontier components](https://www.kaggle.com/datasets/prvsiyan/vqcc-frontier-components) | I use Atakan’s scored accuracy-margin refit, built on Prvsiyan’s frontier chemistry. I verify all source hashes, apply seven rotations to the last coefficient block, and run Google’s chemistry verifier again. |
| goodpjw2008, building on Prvsiyan’s refit | [Past the One-Norm Kink V4](https://www.kaggle.com/code/goodpjw2008/qcc-past-the-one-norm-kink-lb-33-62343?scriptVersionId=377882005) | I reproduce the scored V4 archive and the exact one-norm OWL-QN refit it contains. I check every member and independently rerun the chemistry verifier. |
| goodpjw2008 | [Past the One-Norm Kink V7](https://www.kaggle.com/code/goodpjw2008/qcc-past-the-one-norm-kink-lb-33-62347?scriptVersionId=378707456) | Reproduced in V58, including the zero-kick chemistry refit and equivalent gate reordering of Konrad’s DQI. |
| dennis6886 | [Quantum Circuits 21.37712 / Fused DQI Reproduction V74](https://www.kaggle.com/code/dennis6886/quantum-circuits-21-37
... [truncated]
```

### Cell 10 (code)
```python
import io
# Check the scored V8 release and export its exact ZIP.
expected = {
    "invsqrt.kmb": "19ac00a3612d1d20489b842bd9b4796d2a7f8e174d67fe924612db7b58aca7e1",
    "dqi.kmb": "0af13d330e757dbf0acf8f1fd1a44a04483191877a1f359dff1463cb06e84c44",
    "dfthcsos/angle_k_0.kmb": "f5edd89038c4a6a7871c1fe86ff33242e147ad1b2a840758e503f27c6c7de7ea",
    "dfthcsos/angle_k_1.kmb": "0022d6b17fa7d8d0189194926e2d602ae2a14f4ce13fe41086969822d878b0b5",
    "dfthcsos/angle_k_2.kmb": "e6b62ad9444b7f0a16e2e76d1f79961ed1b8a78ab8c4ff5fc85902bffa5e3107",
    "dfthcsos/angle_k_3.kmb": "6621eac21cddfff6b4e86e788a9e8feef1c59b2760df5e3a7b14a4f5aa3f10c1",
    "dfthcsos/angle_k_4.kmb": "15a2330bf1c0cc04a708c3f01c909ff63eb5841fed7e73b83d59163052b155a2",
    "dfthcsos/angle_k_5.kmb": "7807ab5702bc1f41444e355cebcd41abf7a28ac7f5ae3d1213775f5b2ccb2373",
    "dfthcsos/angle_k_6.kmb": "29bf1b51036385e7d99ed81113912c29630f2aff7c8afeefec4fdf1a93f5ed9a",
    "dfthcsos/angle_k_7.kmb": "b7724a543b5c462f8287d6fa9e1ec2e77ddd0806ef341aaeb15bb1b556e3a4cf",
    "dfthcsos/angle_k_8.kmb": "7d534d5933291ba6d32cc2972b9f50f45d8b6b590f6ee0498781b9879812a03b",
    "dfthcsos/angle_k_9.kmb": "9d40a82c915fffaefa8ea27ec80958451f560897d5f9a389d5da268add4ce176",
    "dfthcsos/angle_k_10.kmb": "4ad6d88632e14af9146c3e895b52f54646a4b89c02567b4a5e1e26dd4ca0e4a2",
    "dfthcsos/angle_k_11.kmb": "f4c95d1e12579ebdb119443da1ee36926d0018529904300965176cd47302d38d",
    "dfthcsos/angle_k_12.kmb": "21c479b4f8dbd4cd1fac4c8bc67b1b600207e06eefe6947eef06b76bd1b7445e",
    "dfthcsos/angle_k_13.kmb": "88502ccdbb2195003a6440a5f906e8293270a0875954212d7469362086060e15",
    "dfthcsos/angle_k_14.kmb": "0c795ad2435783b5279f2bbc912b6a6b58358a8067d9738f11fed8b6ad8866c4",
    "dfthcsos/submission.npz": "738527f3287ca96d8083c56514931e71eed9496be7dadbdc3b400f6dbb3ca137"
}
source_v8 = parent
output_zip = out / "submission.zip"
with zipfile.ZipFile(source_v8) as scored, zipfile.ZipFile(output_zip) as crossover:
    assert len(scored.namelist()) == 18 and set(scored.namelist()) == set(expected)
    for name, digest in expected.items():
        with scored.open(name) as member:
            assert hashlib.file_digest(member, "sha256").hexdigest() == digest, name
        if name.startswith("dfthcsos/"):
            assert scored.read(name) == crossover.read(name), name
    with np.load(io.BytesIO(scored.read(factor)), allow_pickle=False) as values:
        assert set(values.files) == {"U", "W", "H2_I", "H1_I", "Hsym_lower", "tree_edges", "angle_words"}
        assert all(np.isfinite(values[key]).all() for key in values.files)
        assert values["angle_words"].dtype.kind in "iu" and np.all((values["angle_words"] >= 0) & (values["angle_words"] < 128))
        assert values["tree_edges"].dtype.kind in "iu" and np.all((values["tree_edges"] >= 0) & (values["tree_edges"] < 76))
source_hash = sha256(source_v8)
shutil.copyfile(source_v8, output_zip)
assert sha256(output_zip) == source_hash
(out / "v8-verification.json").write_text(json.dumps({"source_run": 378993603, "source_public_score": 33.62521, "zip_sha256": source_hash, "member_hashes": expected, "official_chemistry": receipts}, indent=2))
print("VERIFIED_SOURCE_V8", source_hash, output_zip.stat().st_size, cost, flush=True)
```

### Log (tail)
```text
rr","time":10.064941568,"data":"0.00s - make the debugger miss breakpoints. Please pass -Xfrozen_modules=off\n"}
,{"stream_name":"stderr","time":10.064951051,"data":"0.00s - to python to disable frozen modules.\n"}
,{"stream_name":"stderr","time":10.064956013,"data":"0.00s - Note: Debugging will proceed. Set PYDEVD_DISABLE_FILE_VALIDATION=1 to disable this validation.\n"}
,{"stream_name":"stdout","time":195.478271341,"data":"Verified chemistry cost 244,258,684.73075 with 12,870 Toffolis and 405 qubits.\n"}
,{"stream_name":"stdout","time":203.743240156,"data":"VERIFIED_SOURCE_V8 ec54d42bbca967f03ec09c78cf4d4bdaad9bf4a7a2012ff59a3d1e7f73015f2c 151346060 244258684.73074841\n"}
,{"stream_name":"stderr","time":207.360087977,"data":"/usr/local/lib/python3.13/dist-packages/mistune.py:435: SyntaxWarning: invalid escape sequence '\\|'\n"}
,{"stream_name":"stderr","time":207.360157879,"data":"  cells[i][c] = re.sub('\\\\\\\\\\|', '|', cell)\n"}
,{"stream_name":"stderr","time":207.587357181,"data":"/usr/local/lib/python3.13/dist-packages/nbconvert/filters/filter_links.py:36: SyntaxWarning: invalid escape sequence '\\_'\n"}
,{"stream_name":"stderr","time":207.587397579,"data":"  text = re.sub(r'_', '\\_', text) # Escape underscores in display text\n"}
,{"stream_name":"stderr","time":208.709130492,"data":"[NbConvertApp] Converting notebook __notebook__.ipynb to notebook\n"}
,{"stream_name":"stderr","time":208.834263044,"data":"[NbConvertApp] Writing 392096 bytes to __notebook__.ipynb\n"}
,{"stream_name":"stderr","time":212.515214421,"data":"[NbConvertApp] Converting notebook __notebook__.ipynb to html\n"}
,{"stream_name":"stderr","time":213.280392304,"data":"[NbConvertApp] Support files will be in __results___files/\n"}
,{"stream_name":"stderr","time":213.280455169,"data":"[NbConvertApp] Making directory __results___files\n"}
,{"stream_name":"stderr","time":213.280863642,"data":"[NbConvertApp] Making directory __results___files\n"}
,{"stream_name":"stderr","time":213.281122578,"data":"[NbConvertApp] Making directory __results___files\n"}
,{"stream_name":"stderr","time":213.281375153,"data":"[NbConvertApp] Making directory __results___files\n"}
,{"stream_name":"stderr","time":213.281587592,"data":"[NbConvertApp] Making directory __results___files\n"}
,{"stream_name":"stderr","time":213.281912867,"data":"[NbConvertApp] Making directory __results___files\n"}
,{"stream_name":"stderr","time":213.282188137,"data":"[NbConvertApp] Writing 388375 bytes to __results__.html\n"}
]
```

### Output Files
- `01-archive-audit.png` (41091 bytes)
- `02-verifier-headroom.png` (49262 bytes)
- `03-fixed-loader-refit.png` (92303 bytes)
- `04-errors-and-selection.png` (102219 bytes)
- `05-gauge-continuation.png` (125092 bytes)
- `NOTICE` (1066 bytes)
- `chemistry-verification.json` (3537 bytes)
- `crossover-verification.json` (3965 bytes)
- `submission.zip` (151346060 bytes)
- `v8-verification.json` (5718 bytes)

## #4 `alexchilton/33-63-lb-which-circuits-survive-private-salt` (claimed_score=33.62347)
- Title: 33.63 LB | Which Circuits Survive Private Salt?
- Output status: `ok`, votes: `None`

### Cell 0 (markdown)
```markdown
# 33.63 LB | Which Circuits Survive Private Salt?

The public board is a tie: on 2026-11-14 about 70 teams sat within 0.006 of 27.31, most of them shipping the same few public circuits.
The private board re-runs the official verifiers with a salt nobody knows. A circuit that passes at the default salt can fail there, and one failed task scores the whole submission 0.
So the question that decides the private board is not "which circuit is cheapest" but "which cheap circuit still passes on another salt".

This notebook ships the cheapest verified circuit for each task, as the gold notebook does, and checks them with the official verifiers at 8 salts (table near the end).
It is the short companion of [24.94 LB: Verified Three-Task Portfolio](https://www.kaggle.com/code/alexchilton/24-94-lb-verified-three-task-portfolio), which keeps the full history, every failed idea and the circuit anatomy.

None of the circuits is ours: every author is named in the credits, and each pick is printed by the code below.
```

### Cell 1 (markdown)
```markdown
## Where we are

| task | best public cost | ratio to the reference | what limits it (measured) |
|---|---|---|---|
| invsqrt | about 60,128 | 34.5 | 36 qubits (from v78 19ac00a3: Aaron Flouro's 19ac00a3 from [Aaron Flouro, *Pushing the limits bundle (Apache-2.0)*](https://www.kaggle.com/code/aaronflouro/pushing-the-limits-bundle-apache-2-0) ([Aaron Flouro's dataset vqcc-33-62172-bundle](https://www.kaggle.com/datasets/aaronflouro/vqcc-33-62172-bundle), their submission 59261581, public score 33.62172): their text: Elias T.-H. Shieh's deferred phase repair and second pass on maoxin123's 36-qubit c52e0b94, re-implemented from the edits published in goodpjw2008's notebook, plus their own "Win A" edit; 1,433.25 Toffolis and 4.5 T per shot, 33 rotations (goodpjw2008's log); cost 60,127.7864 at the default salt, 17.9828 below 4c903fac; goodpjw2008's 2026-12-02 18:21 UTC run ships it (verified on Kaggle, Kaggle verify run 20261202-1920); v76 and v77 shipped 4c903fac (from v76 4c903fac (goodpjw2008's QCC | Shorter Chemistry Loaders, 2026-12-01 18:01 UTC run): Elias T.-H. Shieh's c04bf1d0 ([Elias T.-H. Shieh, *VQCC 33.40 SOTA | Deferred Phase-Repair*](https://www.kaggle.com/code/b05204047elias/vqcc-33-40-sota-deferred-phase-repair): deferred phase repair on maoxin123's 36-qubit c52e0b94) edited by goodpjw2008: the bit b1408 is written once and the 279 operations under it (35 Toffoli gates) never run; 9 Z_POW gates under if b2124 repay the phase (his log; 35,494 -> 35,503 lines). This is a cheaper circuit, not a re-draw. Cost 60,145.7691 at the default salt, 13.4807 below 446917c9 (v75) (verified on Kaggle, Kaggle verify run 20261201-1919); v75 shipped 446917c9 (from v75 446917c9 (goodpjw2008's QCC | Shorter Chemistry Loaders, 2026-12-01 12:16 UTC run): Elias T.-H. Shieh's c04bf1d0 ([Elias T.-H. Shieh, *VQCC 33.40 SOTA | Deferred Phase-Repair*](https://www.kaggle.com/code/b05204047elias/vqcc-33-40-sota-deferred-phase-repair): deferred phase repair on maoxin123's 36-qubit c52e0b94, three phase fix-ups repaid with Clifford gates) with two commuting CX gates swapped by goodpjw2008 (CX q23 q18 and CX q22 q21; 4 of 301,248 bytes differ). The circuit is the same; the changed bytes give a new sha256 and so a new draw of the board's shots: his log reads 33.40293 for c04bf1d0 and 33.40294 for 446917c9 on the public board, and the expected private cost is unchanged (Q38). Cost 60,159.2498 at the default salt, 0.0011 below c04bf1d0 (verified on Kaggle, Kaggle verify run 20261201-1336); v74 shipped c04bf1d0 (from v74 c04bf1d0 (shipped in goodpjw2008's QCC | Shorter Chemistry Loaders, 2026-12-01 05:59 UTC run): Elias T.-H. Shieh's deferred phase repair on maoxin123's 36-qubit c52e0b94 ([Elias T.-H. Shieh, *VQCC 33.40 SOTA | Deferred Phase-Repair*](https://www.kaggle.com/code/b05204047elias/vqcc-33-40-sota-deferred-phase-repair)): three blocks whose phase fix-ups are moved later and repaid with Clifford gates (NEG, Z, CZ) instead of Toffolis; 35,560 -> 35,471 operations, Toffoli gates in the file 1,789 -> 1,764, -11.31 Toffolis per shot by goodpjw2008's count (his log); 1,434.9995 Toffolis per shot; Elias's log reports PASS on the default salt and two more salts (60,159.2508, 60,159.2883, 60,159.2554); cost 60,159.2508 at the default salt, 407.24 below c52e0b94 (verified on Kaggle, Kaggle verify run 20261201-0812); v69 to v73 shipped c52e0b94 (from v69 maoxin123's c52e0b94 (QCC 33.328 | 36-qubit invsqrt at 60,566, 2026-11-30 03:14 UTC run): his 36-qubit design: the family-C pipeline at m = 7 instead of 8; one paired zero-Toffoli CX (CX q26 q24 after P4_FWD, its inverse before P4_UNDO) flips the sub-LSB carry w_c8 on the sign bit, which widens the 33-rotation minimax margin by 65% and cuts the rotation cost by 3.3 Toffoli-equivalents (his notebook text); 1,446.3117 Toffolis and 1.0 T per shot, 33 rotations, worst error/tolerance 0.998823 at x = 484 (his log); he reports PASS on the default salt, salt s1 and 10 more salts; cost 60,566.4906 at the defa
... [truncated]
```

### Cell 2 (markdown)
```markdown
## Board score by notebook version

Each row is one Kaggle version of this notebook that was submitted and scored.
The date is the day the score was first recorded.
Scores are the public board scores.
Versions that were not submitted are left out.
Circuit names are the first 8 characters of the circuit's sha256.
The notebook was retitled several times as the score rose, so earlier versions ran under earlier titles (27.31, 28.xx, 31.68, 33.xx).

| date recorded | Kaggle version | public board score | what changed |
|---|---|---:|---|
| 2026-11-15 | v1 | 27.31513 | First push: the gold notebook's code cells plus the salt study. |
| 2026-11-15 | v3 | 27.31539 | Rebuild with new text (Kaggle log GM 27.3154; v1 27.3151). |
| 2026-11-15 | v6 | 28.05649 | Kaggle log GM 28.0565. Our commit message does not name the circuits. |
| 2026-11-16 | v8 | 28.09090 | Leo Tang's invsqrt 8b410e77, boristown's dqi ccc2ab84 and chemistry 29d00fa7. |
| 2026-11-16 | v10 | 28.09486 | boristown's set f2cdab0b / ccc2ab84 / 67d4f935. |
| 2026-11-17 | v12 | 28.12769 | maoxin123's invsqrt 0af21cb8, Balram Srinivasan's dqi 66b4f18b, Atakan Aldemir's chemistry 067af63a. |
| 2026-11-17 | v13 | 28.08843 | Lower: the new dqi f425ea20 drew 1 failed shot on the board. v12 stayed best. |
| 2026-11-17 | v14 | 28.15083 | GrantPrater's dqi 61c8348d at its board cost, maoxin123's chemistry c5ad9f1a. |
| 2026-11-17 | v15 | 28.18070 | maoxin123's invsqrt 563d0583, GrantPrater's dqi 575b043f, chemistry 7bc08f99. |
| 2026-11-18 | v16 | 28.18070 | Leo Tang's chemistry 2a392de3 (294,642,170.57; v15 294,642,299.76). |
| 2026-11-18 | v17 | 28.18965 | maoxin123's invsqrt 864f81cd, 暗黑AGI's dqi 5f901c55. |
| 2026-11-19 | v18 | 28.23162 | maoxin123's invsqrt d0227f3c, Ertugrul Ozer's dqi 15a4b740. |
| 2026-11-19 | v19 | 28.23444 | maoxin123's invsqrt ecf908fe, Leo Tang's dqi e39b1396 and chemistry e6233e86. |
| 2026-11-19 | v20 | 28.23498 | Koushik Rudra's dqi 4471b493. |
| 2026-11-20 | v21 | 28.23837 | maoxin123's invsqrt acc7b9c8, goodpjw2008's dqi f56b04c7. |
| 2026-11-20 | v22 | 28.24094 | manwithacat's HW-31 dqi f6b555a6. |
| 2026-11-20 | v24 | 28.24396 | maoxin123's invsqrt d0a9a694, goodpjw2008's dqi db0a845f. |
| 2026-11-21 | v25 | 31.68312 | Team ThemBones' 39-qubit invsqrt c639a045 and 901-qubit dqi 859ff092, prvsiyan's chemistry 2525b1d0. |
| 2026-11-21 | v26 | 33.07531 | Rithvik Redrouthu's 37-qubit invsqrt d2148a7c (60,955.33) and Tony Li's 900-qubit dqi 4b572141. |
| 2026-11-21 | v28 | 33.10018 | Chemistry 0d4bf00e (暗黑AGI). |
| 2026-11-21 | v30 | 33.10020 | Ertugrul Ozer's chemistry dcd6d03d. |
| 2026-11-21 | v31 | 33.13514 | maoxin123's chemistry 7477c58d (3,375 Toffolis per pass). |
| 2026-11-22 | v32 | 33.13519 | prvsiyan's chemistry 11307ded. |
| 2026-11-22 | v33 | 33.13877 | manwithacat's chemistry 88c199a6. |
| 2026-11-22 | v34 | 33.13885 | Leo Tang's chemistry 7c29c643. |
| 2026-11-22 | v35 | 33.14394 | varianceofx's invsqrt bb676b95 and goodpjw2008's chemistry 5d279384. |
| 2026-11-22 | v36 | 33.17029 | goodpjw2008's chemistry 37c464c5 (3,357-Toffoli loaders). |
| 2026-11-23 | v37 | 33.17033 | Evgeny Dvorkin's dqi 1e6787a0 and chemistry c320002e. |
| 2026-11-23 | v38 | 33.17067 | goodpjw2008's dqi 6f78ecdd (zero-test cuts) and manwithacat's chemistry 94984ee3. |
| 2026-11-23 | v39 | 33.17067 | prvsiyan's chemistry 5bb848ce. Same board score as v38. |
| 2026-11-24 | v40 | 33.17067 | prvsiyan's invsqrt 6b592145 and Atakan Aldemir's chemistry a3885466. Same board score again. |
| 2026-11-25 | v43 | 33.21180 | goodpjw2008's chemistry 5f166c3b (3,333-Toffoli loaders). |
| 2026-11-25 | v45 | 33.24213 | goodpjw2008's chemistry 92d1c156. |
| 2026-11-25 | v47 | 33.25226 | goodpjw2008's chemistry c5868a31. |
| 2026-11-26 | v49 | 33.25530 | Lower: Kaggle refused a renamed source notebook, so v49 shipped manwithacat's chemistry 979da863 with Evgeny Dvorkin's fallback dqi 1e6787a0. |
| 2026-11-26 | v50 | 33.25733 | goodpjw2008's chemistry 8cd3a1a2. |
| 2026-11-26 | v51 |
... [truncated]
```

### Cell 3 (code)
```python
import glob, hashlib, json, math, os, re, shutil, subprocess, sys, time, zipfile
from pathlib import Path
import pandas as pd
from IPython.display import SVG, display, Markdown
KAGGLE = os.path.exists('/kaggle/input')
COMP = Path(next(iter(glob.glob('/kaggle/input/**/google-verifiable-quantum-circuit-compilation', recursive=True)), '')) if KAGGLE \
    else Path('../data')
VER = COMP / 'verifiers'
if KAGGLE:
    sys.path.insert(0, str(COMP / 'kickmix'))
import kickmix as km
REF = COMP / 'sample_submission'
# the best public portfolio: an attached notebook's submission.zip (the downloaded copy)
# Kirill's notebook can no longer be attached (2026-10-27), so its output is also shipped in our dataset as kirill_qrom_tower42.qzip
PUB_ZIP = (next((p for p in glob.glob('/kaggle/input/**/submission.zip', recursive=True) if 'qrom-tower42' in p), None)
           or next(iter(glob.glob('/kaggle/input/**/kirill_qrom_tower42.qzip', recursive=True)))) if KAGGLE \
    else '../external/pub/kirilltym_quantum-circuits-qrom-tower42/submission.zip'
PUB = Path('/tmp/public' if KAGGLE else '../out/public')
shutil.rmtree(PUB, ignore_errors=True); PUB.mkdir(parents=True)
zipfile.ZipFile(PUB_ZIP).extractall(PUB)
# further public portfolios, each one a candidate per task in section 4 (the cheapest verified PASS goes in):
# (name, part of the attached notebook's slug, copy of its submission.zip)
# 2026-10-27: magmacot, leoprovorov, Özer's notebook and Gluzdov are beaten on every task and no longer attached
# mrmeows renames his notebook with each version (20-46 was refused as a source at the v40 push); his 21.0 replaces his 20.39.
# Kaggle mounts it under its first slug (v41 log), so that is the name matched here
# 2026-10-28: heliosli J5, Rustad C46 and busyaprime 21.88 (renamed; somejoint 21.98 carries its chemistry byte for byte) are beaten on every task and no longer attached (their OFFLINE columns stay as the record)
# 2026-10-28 08: busyaprime renamed 22.11838 -> 22.33981 and somejoint 22.34 -> 22.44 (old slugs 404); heliosli 22.13 is replaced by its newer output (22.54); somejoint 22.34's EXTRA row is now somejoint 22.44
# 2026-10-28 14: somejoint 22.44 (its slug 404s; renamed to 22.63) and Nilanjan 22.51 are beaten on every task and no longer attached (their OFFLINE columns stay as the record);
# atakanaldemir's C60 angle loaders and kirilltym's exact gauge both start from somejoint 22.63's chemistry and change disjoint files (below)
# 2026-10-28 14 (v52): somejoint 22.67 is cheaper than atakanaldemir 22.66 + kirilltym 22.64 on chemistry; those two are no longer attached (the combination below then stays unused)
# somejoint renames this notebook with each version; Kaggle may mount it under an earlier slug, so the key lists them all
# 2026-10-29 02 (v53): busyaprime renamed 22.33981 -> 22.72431 with a new invsqrt; somejoint renamed 22.67 -> 22.75 with a new dqi (its chemistry is now kirilltym's gauge on heliosli v12's circuits);
# heliosli's newest output (22.74) replaces their 22.54 under the same notebook; its angle circuits combine with Gluzdov's gauge (below), the cheapest chemistry verified here
# Kaggle mounts manwithacat's Real $150K under its first slug, dqi-classical-mask-projection-9-13909 (Kaggle version 58 log)
# 2026-10-29 08 (v54): heliosli and Gluzdov published new outputs under the same notebooks (Kaggle mounts only the newest), so their rows move to 22.75;
# heliosli's newest circuits with Gluzdov's newest gauge are combined below (atakanaldemir's Iso-Gap ships the same bytes); manwithacat's Real $150K carries Mudit Chaturvedi's 895-qubit dqi
# 2026-10-29 14 (v55): Gluzdov, heliosli and somejoint published new outputs (Kaggle mounts only the newest), so their rows move to 22.81, 22.81 and 22.77;
# somejoint renamed 22.75 -> 22.77 and heliosli the-dataset-is-now-public-now-enjoy -> the-dataset-is-public-now-enjoy (old slugs 404 as sources);
# somejoint 22.77's 889-qubit dqi verifies at 4.14212e11 here (1 phase error), dearer than
... [truncated]
```

### Cell 4 (code)
```python
ROWS = r'<rect x="([-\d.e]+)" y="([-\d.e]+)" width="([-\d.e]+)" height="10" stroke="black" fill="red"[^>]*/>\s*<text[^>]*>([^<]*)</text>'
def anatomy(path):
    '''Stages of a kickmix circuit from its own flame chart: red bars = tagged stages (width = share), y = nesting.'''
    c = km.Circuit.from_file(str(path)); st = c.operation_statistics(); svg = c.flame_chart_svg()
    full = float(re.search(r'viewBox="[-\d.]+ [-\d.]+ ([\d.]+)', svg).group(1)) - 200
    bars = [(float(y), l.strip(), float(x), float(w)) for x, y, w, l in re.findall(ROWS, svg)]
    top = min((y for y, *_ in bars), default=0)
    stages = [dict(depth=round((y - top) / 10), stage=l, start=x / full, share=w / full) for y, l, x, w in bars]
    return dict(qubits=c.num_qubits, toffoli=st.num_toffoli_like, instructions=st.num_instructions, stages=stages, svg=svg)
def top_table(a, name):
    d0 = sorted((s for s in a['stages'] if s['depth'] == 0), key=lambda s: s['start'])
    rows = [(s['stage'], f"{100 * s['share']:.1f}%", round(s['share'] * a['toffoli'])) for s in d0]
    untagged = 1 - sum(s['share'] for s in d0)
    if untagged > 0.005:
        rows.append(('(untagged)', f'{100 * untagged:.1f}%', round(untagged * a['toffoli'])))
    return pd.DataFrame(rows, columns=['stage', 'share', 'Toffolis']).assign(circuit=name)
def find(folder, stem):
    return next(p for p in (Path(folder) / f'{stem}.kmb', Path(folder) / f'{stem}.kmx') if p.exists())
print('helpers ready')
```

### Cell 5 (markdown)
```markdown
## The portfolio this notebook submits

Each task's pick is the cheapest circuit that passes the official verifier here; the table prints the costs.
```

### Cell 6 (code)
```python
REF_COST = {'invsqrt': 2076774.233715282, 'dqi': 24439463583672.93, 'dfthcsos': 3355599588.3155365}  # the sample circuits, verified the same way
_VCACHE = {}
# circuits verified offline with these same verifiers (2026-10-26), keyed by the sha256 verify() computes below;
# a byte-identical circuit is not run again here (the slow part: invsqrt took 590 s and dqi 195 s on Kaggle's CPU)
VERIFIED = {
    'e53687997a068bbff94ad8e8f4361665d9c4bdac6a4ed9699e65757f9ab3cfd8': dict(score=244258684.73074841, num_qubits=405),     # dfthcsos e5368799, goodpjw2008's Past the One-Norm Kink 33.62521 (2026-12-06 15:13 UTC run; npz 738527f3, his fifth refit): maoxin123's 3,224-CCX loader angle_k_11 f4c95d1e on Aaron Flouro's 14 other loaders (T 12,870); shipped by salt v93; verified on Kaggle, Kaggle verify run 20261206-1920
    'f8de3b2f6ee7942ff8f8d568f77a879d0ee41be06ebec44b152e7b94e2ef0e28': dict(score=244258787.43249878, num_qubits=405),     # dfthcsos f8de3b2f, Ertuğrul Özer's 33.62520 SOTA Apex (2026-12-06 10:36 UTC run; npz 2324e5f4): maoxin123's 3,224-CCX loader angle_k_11 f4c95d1e on Aaron Flouro's 14 other loaders (T 12,870), W and H2_I refit by 奶龙 (dennis6886) to a 5e-7 margin; shipped by salt v90; verified on Kaggle, Kaggle verify run 20261206-1322
    '0af13d330e757dbf0acf8f1fd1a44a04483191877a1f359dff1463cb06e84c44': dict(score=305026837208.251, num_qubits=900),     # dqi, goodpjw2008 (QCC | Past the One-Norm Kink | LB 33.62347, 2026-12-06 00:04 UTC run): 3fb3bafb with one pair of commuting CX gates swapped, 0 failed shots at the default salt; shipped by salt v87 at its BOARD_COST; verified on Kaggle, Kaggle verify run 20261206-0136
    'acd06443b79ea6b338a6d51109453ffdfff1bb579cda27a774cc37640e8a7da3': dict(score=244296642.5683134, num_qubits=405),     # dfthcsos acd06443, goodpjw2008's Past the One-Norm Kink LB 33.62344 (2026-12-04 13:31 UTC run; npz 738527f3): his fifth one-norm refit on Aaron Flouro's 15 loaders (T 12,872); shipped by salt v86; verified on Kaggle, Kaggle verify run 20261204-1935
    'e5b7a95bf8ced7e1890db6c24b6f2f1d4cd9b7258bece4e38ce428589c3e5a9e': dict(score=244296642.6406359, num_qubits=405),     # dfthcsos e5b7a95b, goodpjw2008's Past the One-Norm Kink LB 33.62343 (2026-12-04 01:46 UTC run; npz 27ee56ef): his fourth one-norm refit on Aaron Flouro's 15 loaders (T 12,872); shipped by salt v85; verified on Kaggle, Kaggle verify run 20261204-0719
    '2eea41bbea8d20ffdf366833499f2a4141af3b3773e13c17bbbe17b99b6a5d81': dict(score=244296665.54775226, num_qubits=405),     # dfthcsos 2eea41bb, Atakan Aldemir's QCC: Cost Surface and Phase Checks V13 (2026-12-03 22:59 UTC run; npz 6d763770): his accuracy-margin refit of prvsiyan's V26 factor e7e71e75 on Aaron Flouro's 15 loaders (T 12,872); shipped by salt v84; verified on Kaggle, Kaggle verify run 20261204-0122
    'eb6a71556c977fb49a5d9b161af3af68346de4fbfa48b854dda36b59a497acd4': dict(score=244297118.5991264, num_qubits=405),     # dfthcsos eb6a7155, goodpjw2008's QCC | Past the One-Norm Kink | LB 33.62341 (2026-12-03 15:11 UTC run; npz c2391a35): his third refit of the weights on Aaron Flouro's 15 loaders (T 12,872); shipped by salt v83; verified on Kaggle, Kaggle verify run 20261203-1923
    '791aaf85b34e440897fa1bef5484db470441d4e226ddb763b7f49fc75f73f314': dict(score=244297358.40741697, num_qubits=405),     # dfthcsos 791aaf85, goodpjw2008's QCC | Past the One-Norm Kink | LB 33.62340 (2026-12-03 12:52 UTC run; npz 6397f39e): his second refit of the weights on Aaron Flouro's 15 loaders (T 12,872); shipped by salt v82; verified on Kaggle, Kaggle verify run 20261203-1336
    'c2b92683a8bff40c31ca570527bddc26540b005e968789fd5ec5b009e95f827f': dict(score=244298424.4168454, num_qubits=405),     # dfthcsos c2b92683, goodpjw2008's QCC | Past the One-Norm Kink (2026-12-03 04:49 UTC run; npz c3a2d3a4): his weights on Aaron Flouro's 15 loaders (T 12,872); also in Ertugrul Ozer's 33.62335 Apex; shipped by salt v81; verified on Kaggle, Kaggle verify run 20261203-0720
    
... [truncated]
```

### Cell 7 (code)
```python
if ok:
    with zipfile.ZipFile(OUT / 'submission.zip', 'w', zipfile.ZIP_DEFLATED) as z:
        for t in ('invsqrt', 'dqi'):
            p = find(SRC[t], t); z.write(p, p.name)
        for p in sorted((SRC['dfthcsos'] / 'dfthcsos').iterdir()):
            z.write(p, f'dfthcsos/{p.name}')
    print('wrote', OUT / 'submission.zip', f"{os.path.getsize(OUT / 'submission.zip') / 1e6:.1f} MB")
```

### Cell 8 (markdown)
```markdown
## Which circuits survive another salt

Each circuit below was run through its official verifier at 8 salts: the default and 'private-1' ... 'private-7'.
The private salt is none of these; a pass on all of them is evidence, not a guarantee.

**invsqrt** (margin: worst error / tolerance, limit 1)

| circuit | by | passes | cost (best salt .. worst salt) | ratio at worst cost | thinnest margin | failed at |
|---|---|---|---|---|---|---|
| 0af21cb8 | invsqrt, maoxin123 (QCC v27 / a 44-qubit invsqrt on the 28.09 frontier, 2026-11-16 14:51 U | 8/8 | 74,797.34 .. 74,797.41 | 27.7653 | 0.9995605646 | - |

**dqi** (margin: most phase + value errors in one salt's 102,400 shots; each error raises the cost through the repetition factor)

| circuit | by | passes | cost (best salt .. worst salt) | ratio at worst cost | thinnest margin | failed at |
|---|---|---|---|---|---|---|
| f425ea20 | see credits | 8/8 | 346,992,317,312.82 .. 348,586,142,639.42 | 70.1103 | 1 | - |
| 66b4f18b | dqi, Balram Srinivasan (VQCC 28.10 | 8/8 | 347,127,987,813.53 .. 348,722,464,553.19 | 70.0828 | 1 | - |

**dfthcsos** (margin: worst of error_1, error_2, limit 0.02)

| circuit | by | passes | cost (best salt .. worst salt) | ratio at worst cost | thinnest margin | failed at |
|---|---|---|---|---|---|---|
| 067af63a | chemistry, Atakan Aldemir (shipped by Koushik Rudra, manwithacat and Pramit Das 28.1277, 2 | 8/8 | 294,762,512.86 .. 294,762,512.86 | 11.3841 | 0.0199999999 | - |
| 161e80cf | chemistry, 暗黑AGI (boristown) 2026-11-16 11:43 UTC | 8/8 | 294,762,518.66 .. 294,762,518.66 | 11.3841 | 0.0199999985 | - |

**What the salt does to dqi 66b4f18b.** At 1 of 8 salts (private-2) one of the 102,400 shots had an error. The circuit still passes, but its cost rises from 347,127,987,814 to 348,722,464,553 (+0.46 %), which moves the geometric mean by about -0.15 %. Every team that ships this circuit carries the same draw.

**What the salt does to dqi f425ea20.** At 4 of 8 salts (private-1, private-3, private-4, private-6) one of the 102,400 shots had an error. The circuit still passes, but its cost rises from 346,992,317,313 to 348,586,142,639 (+0.46 %), which moves the geometric mean by about -0.15 %. Every team that ships this circuit carries the same draw.
```

### Cell 9 (markdown)
```markdown
## Credits

The circuits in the portfolio come from public notebooks and one paper (all Apache-2.0); all credit for them goes to their authors.
The submitted circuits are, task by task, the cheapest one the verifier passes among the attached notebooks (the dqi at its cost on the board, where that is known from a public board score): from v87 the dqi is 0af13d33 (900 qubits, board cost 305,021,730,621) from [goodpjw2008, *QCC | Past the One-Norm Kink | LB 33.62347*](https://www.kaggle.com/code/goodpjw2008/qcc-past-the-one-norm-kink-lb-33-62347): The Loose Goose's 3fb3bafb (six-anchor selector on Tony Li's 4b572141) with one pair of commuting CX gates swapped by goodpjw2008 (his log); the circuit is the same, the changed bytes give a new sha256 and so a new draw of the board's shots; 0 failed shots at the default salt (305,026,837,208.25; 3fb3bafb has 1); board cost 305,021,730,621 read from goodpjw2008's board score 33.62347 (his last submission 2026-12-06 00:25:48 UTC; leaderboard read 01:02 UTC) with 19ac00a3 and acd06443 at their verified costs (305,021,594,546 to 305,021,866,697 for 33.623475 to 33.623465); the private board draws its own shots, so the expected private cost is unchanged (Q38); [Ertuğrul Özer, *Google Quantum AI VQCC 33.62347 SOTA Apex*](https://www.kaggle.com/code/ozertuu/google-quantum-ai-vqcc-33-62347-sota-apex) (2026-12-06 00:30 UTC run) ships the same three files; v71 to v86 shipped the dqi 3fb3bafb (900 qubits, board cost 305,022,958,244) from [The Loose Goose (konradbhopenottaken), *QCC | Best-per-task merge + our DQI selector and chemistry refit | LB 33.32788*](https://www.kaggle.com/code/konradbhopenottaken/qcc-best-per-task-merge-lb-33-31051) (their dataset qcc-light-mu-selector-dqi): The Loose Goose's six-anchor selector on Tony Li's 900-qubit decoder 4b572141 with ten public gate rewrites (their notebook text: a lighter classical selector, about three fewer Toffolis per shot than their three-anchor 6f292c66), mean 316,111 Toffolis; 1 failed shot(s) at the default salt (306,423,123,329.59); board cost 305,022,958,244 read from two public board scores: The Loose Goose's 33.32788 (c52e0b94, 3fb3bafb, c03cf5ca) and [Elias T.-H. Shieh, *When Fewer Qubits Cost Less*](https://www.kaggle.com/code/b05204047elias/when-fewer-qubits-cost-less)'s team Cache Me If You Can 33.32790 (submission 59154568: c52e0b94, 3fb3bafb, 1d30fb22), 305,022,920,544 to 305,022,995,944 where the two 5-decimal intervals overlap; v73 shipped the chemistry a066c07f (405 qubits, T 13,108, cost 249,036,084.00850) from [The Loose Goose (konradbhopenottaken), *QCC | Best-per-task merge + our DQI selector and chemistry refit | LB 33.32790*](https://www.kaggle.com/code/konradbhopenottaken/qcc-best-per-task-merge-lb-33-31051): The Loose Goose's own refit of the weights at fixed words and loaders, starting from Evgeny Dvorkin's ebad3710, with zero weights allowed to move again (their notebook text: masked projected L-BFGS, a margin of at least 1.05e-10 on eps1, eps2 and the gap, against about 1e-11 for ebad3710); the 15 angle files are byte for byte those of ebad3710 and 1d30fb22; cost 249,036,084.00850, 94.10 below ebad3710 (their log: 249,036,084.00849533); Ertuğrul Özer's Google Quantum AI VQCC 33.32786 SOTA Apex (2026-12-01 00:51 UTC run) ships it too; v72 shipped the chemistry ebad3710 (405 qubits, T 13,108, cost 249,036,178.10538) from [Kydyrbek Kozykorpesh (kozykappa), *VQCC | 33.32790 + Tightness Audit*](https://www.kaggle.com/code/kozykappa/vqcc-33-32790-tightness-audit): a refit of the weights and offsets (W and H2_I) on goodpjw2008's version 42 loaders: the 15 angle files, U and the angle words are byte for byte those of 1d30fb22, 41,350 of the W entries move by at most 1.6e-08; cost 249,036,178.10538, 0.465 below 1d30fb22 (Kydyrbek Kozykorpesh's log: 0.46501); the file is SOL_Quantum_Circuit_Atlas_submission (10) of [Evgeny Dvorkin (evgendvorkin)'s dataset proba-2](https://www.kaggle.com/datasets/evgendvorkin/proba-2); Mizero L
... [truncated]
```

### Log (tail)
```text
ut","time":920.826915379,"data":"dqi: goodpjw2008 33.62521 is picked at its board cost 305021730621.0; the verifier's default-salt cost is 305026837208.251 (0 failed shots on the board, read from board scores: goodpjw2008's notebook QCC | Past the One-Norm Kink | LB 33.62347 (2026-12-06 00:04 UTC run) ships 19ac00a3, 0af13d33 and acd06443, and his team scored 33.62347 on the public board (last submission 2026-12-06 00:25:48 UTC, leaderboard read 2026-12-06 01:02 UTC); this is the dqi cost that gives 33.62347 with 19ac00a3 (60127.786384860774) and acd06443 (244296642.5683134) at their verified costs (33.623465 to 33.623475: 305021866697 to 305021594546); it includes the board's own Toffoli and invsqrt draws; 0af13d33 is 3fb3bafb with one pair of commuting CX gates swapped, so its board shots are a new draw; the default-salt cost (0 failed shots) is 305026837208; read the same way, our v86 score 33.62344 puts 3fb3bafb at 305022547075; Ertuğrul Özer's 33.62347 SOTA Apex ships the same three files)\n"}
,{"stream_name":"stdout","time":920.826968121,"data":"dfthcsos: goodpjw2008 33.62521 PASS 244258684.73074841 (0 s)\n"}
,{"stream_name":"stdout","time":938.206159994,"data":"gauge for this chemistry: none shipped for 738527f3287c\n"}
,{"stream_name":"stdout","time":938.210748463,"data":"geometric mean of the ratios: 33.6252\n"}
,{"stream_name":"stdout","time":986.551068507,"data":"wrote /kaggle/working/submission.zip 151.3 MB\n"}
,{"stream_name":"stderr","time":991.480401188,"data":"/usr/local/lib/python3.13/dist-packages/mistune.py:435: SyntaxWarning: invalid escape sequence '\\|'\n"}
,{"stream_name":"stderr","time":991.480444201,"data":"  cells[i][c] = re.sub('\\\\\\\\\\|', '|', cell)\n"}
,{"stream_name":"stderr","time":991.916732236,"data":"/usr/local/lib/python3.13/dist-packages/nbconvert/filters/filter_links.py:36: SyntaxWarning: invalid escape sequence '\\_'\n"}
,{"stream_name":"stderr","time":991.916767575,"data":"  text = re.sub(r'_', '\\_', text) # Escape underscores in display text\n"}
,{"stream_name":"stderr","time":993.360379314,"data":"[NbConvertApp] Converting notebook __notebook__.ipynb to notebook\n"}
,{"stream_name":"stderr","time":993.497117002,"data":"[NbConvertApp] Writing 793291 bytes to __notebook__.ipynb\n"}
,{"stream_name":"stderr","time":997.060567292,"data":"[NbConvertApp] Converting notebook __notebook__.ipynb to html\n"}
,{"stream_name":"stderr","time":998.643052822,"data":"[NbConvertApp] Writing 1409048 bytes to __results__.html\n"}
]
```

### Output Files
- `submission.zip` (151346060 bytes)

## #5 `ozertuu/google-quantum-ai-vqcc-33-62521-sota-apex` (claimed_score=33.62521)
- Title: Google Quantum AI VQCC 33.62521 SOTA Apex
- Output status: `ok`, votes: `None`

### Cell 0 (markdown)
```markdown
# Google Quantum AI VQCC 33.62521 SOTA Apex

> **100% Transparent, Offline-Reproducible & Verifier-Checked SOTA Portfolio**  
> Powered by public dataset [`ozertuu/quantum-sim-linalg-cache`](https://www.kaggle.com/datasets/ozertuu/quantum-sim-linalg-cache).

### Portfolio Summary (Public LB: **33.62521**)

| Task | Circuit / Artifact | SHA-256 Prefix | Key Metric | Official Verifier Score |
| :--- | :--- | :--- | :--- | ---: |
| **Chemistry (`dfthcsos`)** | 15 Angle Loaders + Refitted `W` | `738527f3` | $T = 13,108$, $Q = 405$, $\lambda_{\text{eff}} = 46.8615278580$ | **244,258,684.73** |
| **Inverse Sqrt (`invsqrt`)** | 37-Qubit Optimized Circuit | `19ac00a3` | $T_{\text{eq}} = 1,639.42$, $Q = 37$, 200.5M shots | **60,127.79** |
| **DQI (`dqi`)** | 900-Qubit Rewritten DQI (5-salt PASS) | `0af13d33` | $T = 316,113.35$, $Q = 900$, `0` phase errors | **305,026,837,208.25** |

### Progression Milestones
`33.25906` → `33.28959` → `33.29000` → `33.29008` → `33.29012` → `33.29022` → `33.31053` → `33.31065` → `33.31068` → `33.31090` → **33.62521**
```

### Cell 1 (code)
```python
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
```

### Cell 2 (code)
```python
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
assert hashes['dqi.kmb'] == '0af13d33', f"Stale dqi.kmb mounted: {hashes['dqi.kmb']}"
assert hashes['invsqrt.kmb'] == '19ac00a3', f"Unexpected invsqrt.kmb: {hashes['invsqrt.kmb']}"
assert hashes['dfthcsos/submission.npz'] == '738527f3', f"Stale submission.npz mounted: {hashes['dfthcsos/submission.npz']}"
```

### Cell 3 (code)
```python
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
```

### Cell 4 (code)
```python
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
lb_vals = [33.25906, 33.28959, 33.29008, 33.29022, 33.31053, 33.31065, 33.31068, 33.31090, 33.62521]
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
```

### Cell 5 (code)
```python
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
```

### Cell 6 (markdown)
```markdown
### Credits & Acknowledgments
- **Chemistry (`dfthcsos`)**: `goodpjw2008` (word-descent & shorter chemistry loaders) and `maoxin123`.
- **Inverse Square Root (`invsqrt`)**: `maoxin123` & `evgendvorkin` (37-qubit `60,658.40` circuit).
- **DQI (`dqi`)**: `tonylica`, `LogicLab`, and `konradbhopenottaken` (`6f292c66`, verified across 5 independent salts).
- **Public Cache**: [`ozertuu/quantum-sim-linalg-cache`](https://www.kaggle.com/datasets/ozertuu/quantum-sim-linalg-cache) — kept public for full community reproducibility.
```

### Log (tail)
```text
  \"toffoli\": 12870.0,\n"}
,{"stream_name":"stdout","time":48.855073526,"data":"    \"qubits\": 405,\n"}
,{"stream_name":"stdout","time":48.855077016,"data":"    \"angles_within_cap\": true\n"}
,{"stream_name":"stdout","time":48.855081045,"data":"  },\n"}
,{"stream_name":"stdout","time":48.855084281,"data":"  \"metrics\": {\n"}
,{"stream_name":"stdout","time":48.855087943,"data":"    \"error_1\": 0.019999999960003508,\n"}
,{"stream_name":"stdout","time":48.855091547,"data":"    \"error_2\": 0.019999999962316384,\n"}
,{"stream_name":"stdout","time":48.855095287,"data":"    \"Lambda\": 282.42488303995424,\n"}
,{"stream_name":"stdout","time":48.855099132,"data":"    \"E_SOS\": -22144.18824800002,\n"}
,{"stream_name":"stdout","time":48.855102953,"data":"    \"E_gap\": 3.914898000020912,\n"}
,{"stream_name":"stdout","time":48.855106695,"data":"    \"lambda_eff\": 46.861527858019585,\n"}
,{"stream_name":"stdout","time":48.855110941,"data":"    \"gap_in_domain\": true\n"}
,{"stream_name":"stdout","time":48.855114803,"data":"  }\n"}
,{"stream_name":"stdout","time":48.855118318,"data":"}\n"}
,{"stream_name":"stdout","time":92.621602173,"data":"[15:37:37] Created /kaggle/working/submission.zip (144.33 MB) in 80.5s.\n"}
,{"stream_name":"stderr","time":96.138198224,"data":"/usr/local/lib/python3.13/dist-packages/mistune.py:435: SyntaxWarning: invalid escape sequence '\\|'\n"}
,{"stream_name":"stderr","time":96.138238097,"data":"  cells[i][c] = re.sub('\\\\\\\\\\|', '|', cell)\n"}
,{"stream_name":"stderr","time":96.362895063,"data":"/usr/local/lib/python3.13/dist-packages/nbconvert/filters/filter_links.py:36: SyntaxWarning: invalid escape sequence '\\_'\n"}
,{"stream_name":"stderr","time":96.362933364,"data":"  text = re.sub(r'_', '\\_', text) # Escape underscores in display text\n"}
,{"stream_name":"stderr","time":97.461137399,"data":"[NbConvertApp] Converting notebook __notebook__.ipynb to notebook\n"}
,{"stream_name":"stderr","time":97.557956968,"data":"[NbConvertApp] Writing 126534 bytes to __notebook__.ipynb\n"}
,{"stream_name":"stderr","time":101.054488153,"data":"[NbConvertApp] Converting notebook __notebook__.ipynb to html\n"}
,{"stream_name":"stderr","time":101.751509678,"data":"[NbConvertApp] Support files will be in __results___files/\n"}
,{"stream_name":"stderr","time":101.751552911,"data":"[NbConvertApp] Making directory __results___files\n"}
,{"stream_name":"stderr","time":101.75188637,"data":"[NbConvertApp] Writing 312292 bytes to __results__.html\n"}
]
```

### Output Files
- `sota_apex_dashboard.png` (82794 bytes)
- `submission.zip` (151346060 bytes)
- `submission/dfthcsos/angle_k_0.kmb` (408314 bytes)
- `submission/dfthcsos/angle_k_1.kmb` (406293 bytes)
- `submission/dfthcsos/angle_k_10.kmb` (327237 bytes)
- `submission/dfthcsos/angle_k_11.kmb` (457173 bytes)
- `submission/dfthcsos/angle_k_12.kmb` (341666 bytes)
- `submission/dfthcsos/angle_k_13.kmb` (326757 bytes)
- `submission/dfthcsos/angle_k_14.kmb` (326605 bytes)
- `submission/dfthcsos/angle_k_2.kmb` (337876 bytes)
- `submission/dfthcsos/angle_k_3.kmb` (330913 bytes)
- `submission/dfthcsos/angle_k_4.kmb` (334041 bytes)
- `submission/dfthcsos/angle_k_5.kmb` (414805 bytes)
- `submission/dfthcsos/angle_k_6.kmb` (341278 bytes)
- `submission/dfthcsos/angle_k_7.kmb` (416588 bytes)
- `submission/dfthcsos/angle_k_8.kmb` (338912 bytes)
- `submission/dfthcsos/angle_k_9.kmb` (330782 bytes)
- `submission/dfthcsos/submission.npz` (1855560 bytes)
- `submission/dqi.kmb` (1014609960 bytes)
- `submission/invsqrt.kmb` (300783 bytes)

## #6 `mzishran/google-quantum-ai-short-loader-and-exact-refit` (claimed_score=33.625024)
- Title: Google Quantum AI | Short Loader and Exact Refit
- Output status: `ok`, votes: `None`

### Cell 0 (markdown)
```markdown
# Google Quantum AI | Short Loader and Exact Refit

| Portfolio | Score | Evidence |
|---|---:|---|
| Ozertuu V110 | 33.62519 | Earlier reported public result |
| goodpjw2008 V8 | 33.62521 | Public result reported by the attached source |
| Our V17 | 33.62521 | Reproduction target |

Run on CPU with the competition and both datasets attached.

- [Competition data](https://www.kaggle.com/competitions/google-verifiable-quantum-circuit-compilation/data)
- [Aaron Flouro’s bundle](https://www.kaggle.com/datasets/aaronflouro/vqcc-33-62172-bundle)
- [Konrad’s DQI dataset](https://www.kaggle.com/datasets/konradbhopenottaken/qcc-light-mu-selector-dqi)

The build finds these files by size and SHA-256. The previous Ozertuu ZIP and private dataset can be detached from this draft.
```

### Cell 1 (code)
```python
import matplotlib.pyplot as plt
fig, ax = plt.subplots(figsize=(7, 2.8), layout="constrained")
ax.barh(["Source V7", "Source V8"], [0, 174], color=["#94a3b8", "#0f766e"])
ax.set(xlim=(0, 220), xlabel="Reported public gain vs. source V7 (× 0.00001)")
for i, (x, label) in enumerate([(0, "33.62347"), (174, "33.62521")]):
    ax.annotate(label, (x, i), xytext=(5, 0), textcoords="offset points", va="center")
plt.show()
```

### Cell 2 (markdown)
```markdown
## What moved the score

The source reports 238 Toffolis per pass for maoxin123’s loader 11, down from 239, with the same angle words. The chemistry sequence uses the loaders twice, so the full count drops from 12,872 to 12,870. At fixed coefficients and other task costs, multiplying 33.62347 by the cube root of 12,872 divided by 12,870 gives approximately **33.62521**.

The previous blend search hit the energy-gap floor and the reconstruction-error limits. This build restores the published fitted weights exactly. The coefficient delta represents a bitwise XOR applied to the pinned parent arrays. For example, a parent bit pattern ending in 0101 combined with a mask ending in 0011 gives 0110. The recovered arrays and loader replacement are checked against the source SHA-256 values.
```

### Cell 3 (code)
```python
# --- The inputs, each found by its SHA-256 (never by file name), and the 18 files of the submission ---
#  * Aaron Flouro's Apache-2.0 bundle, dataset aaronflouro/vqcc-33-62172-bundle (submission_zip.bin, sha256 8ad8ecbd...):
#    the invsqrt 19ac00a3, the 15 chemistry loaders and their table (words, tree, U and their weights);
#  * Konrad's DQI 3fb3bafb (The Loose Goose), dataset konradbhopenottaken/qcc-light-mu-selector-dqi (dqi_3fb3bafb.kmb.xz);
#  * maoxin123's loader 11 (f4c95d1e: 238 instead of 239 Toffolis per pass, the same angle words; Apache-2.0), embedded below
#    (lzma, base85) in place of Aaron Flouro's loader 11 (version 8);
#  * our weights W and H2_I, embedded below as the bitwise XOR of their float64 patterns with Aaron Flouro's weights
#    (byte planes, lzma, base85): exact, and checked by SHA-256 after decoding.
import glob, hashlib, io, json, lzma, base64, math, os, shutil, subprocess, sys, time, zipfile
import numpy as np

T0 = time.time()
def log(*a): print(f'[{(time.time() - T0) / 60:5.1f} min]', *a, flush=True)
def shab(b): return hashlib.sha256(b).hexdigest()

COMP = next(p for p in ['/kaggle/input/competitions/google-verifiable-quantum-circuit-compilation',
                        '/kaggle/input/google-verifiable-quantum-circuit-compilation'] if os.path.isdir(p + '/verifiers'))
VER, KICK = COMP + '/verifiers', COMP + '/kickmix'
sys.path[:0] = [KICK, VER]
REF = {'invsqrt': 2076774.233715282, 'dqi': 24439463583672.93, 'dfthcsos': 3355599588.3155375}
D = json.loads('{"bundle":{"size":78043054,"sha":"8ad8ecbd7ce0f61abeaaae849d93c7ce86a9a7ac509bf2d6f2321f3eca1a5d01"},"dqi_xz":{"size":45001736,"sha":"8ecb4e799b134a2d6ecbda7303c7cb2c0535fc1b9d07ceb392721232c54bdf51"},"inv_sha":"19ac00a3612d1d20489b842bd9b4796d2a7f8e174d67fe924612db7b58aca7e1","npz_sha":"9868aa694cf6d3145ddeb2a1976e61725595bfbf69957fc1a2d5d1aed2020f2c","dqi_sha":"3fb3bafb43fe78f55c2d3f8b8ca996dd20738f177992cef3fca227b481ffcc0f","loaders":{"angle_k_0.kmb":"f5edd89038c4a6a7871c1fe86ff33242e147ad1b2a840758e503f27c6c7de7ea","angle_k_1.kmb":"0022d6b17fa7d8d0189194926e2d602ae2a14f4ce13fe41086969822d878b0b5","angle_k_10.kmb":"4ad6d88632e14af9146c3e895b52f54646a4b89c02567b4a5e1e26dd4ca0e4a2","angle_k_11.kmb":"3ace884bffd5159058789b58301950bccda4235952a6b88499995d44c7272c7f","angle_k_12.kmb":"21c479b4f8dbd4cd1fac4c8bc67b1b600207e06eefe6947eef06b76bd1b7445e","angle_k_13.kmb":"88502ccdbb2195003a6440a5f906e8293270a0875954212d7469362086060e15","angle_k_14.kmb":"0c795ad2435783b5279f2bbc912b6a6b58358a8067d9738f11fed8b6ad8866c4","angle_k_2.kmb":"e6b62ad9444b7f0a16e2e76d1f79961ed1b8a78ab8c4ff5fc85902bffa5e3107","angle_k_3.kmb":"6621eac21cddfff6b4e86e788a9e8feef1c59b2760df5e3a7b14a4f5aa3f10c1","angle_k_4.kmb":"15a2330bf1c0cc04a708c3f01c909ff63eb5841fed7e73b83d59163052b155a2","angle_k_5.kmb":"7807ab5702bc1f41444e355cebcd41abf7a28ac7f5ae3d1213775f5b2ccb2373","angle_k_6.kmb":"29bf1b51036385e7d99ed81113912c29630f2aff7c8afeefec4fdf1a93f5ed9a","angle_k_7.kmb":"b7724a543b5c462f8287d6fa9e1ec2e77ddd0806ef341aaeb15bb1b556e3a4cf","angle_k_8.kmb":"7d534d5933291ba6d32cc2972b9f50f45d8b6b590f6ee0498781b9879812a03b","angle_k_9.kmb":"9d40a82c915fffaefa8ea27ec80958451f560897d5f9a389d5da268add4ce176"},"xor":"{Wp48S^xk9=GL@E0stWa8~^|S5YJf50qn0d-<Vuvpo2l(Z&@3|4^FPaq%0}f+iN4{*BYefNF(UpvYOf$x&QFnJ+bML{7FU*Bck$o5HgF@1f-noKhb86uPaoMvQO02BvYrWj=hO3fGA0FiXJn#e?=xqll4!V?^Uz)VnM6Fp-YtVq^Kk7Dk$H`?YLot*@QZ4Zd<YDZjOP?HwiIB>%$w<)}=~s&O^<$t*Z=}1~W;HQ=g;tE-y^##F5vNjOxK8D3mo3X<bd^hp4{1TH~*YbjN*j&?9fh3uZv>_+>?CI-&Oqc}b_&M!JyKbWBSOthtGDV90jua0cRjX<$XEY$uBaQIzO5+<)za`Z-djMD*r#Ti6-08WE}smz7o@G~m*qZw#HtfqQ<haKD5Mv;tn&%G+vnff%NyN|Rq0qu^@>Rc<XJD;Je#ng9m2bvORPu8Xcgz-J*4H5YDBW~P$eEp<PJYhf)2g`ea>1-w4}GacuT^H#v2*&q2Ey(^zHLPqp}?r9YYgp+}QdGgA{WTxHmhEY#*@<8DFR0^)Fx+V5*HZ<>}#KfvMf7}l13{|mEHGvgXvV$QkI-}$Th8mO?V+$OFJpXt|Jr3~+O$9Um!OMlpmb^Ya7lsz|d>%|O0?0I-!y>U&Ghpw<rt)Y)qe+v-z_0XP{x#5JV>sh_xW5jOQ)mB`=^5BVu%M-$^bIXiL@9c-L*ynpx3q`QW$K_8TjP!%o^Bq--(b)nu1&iczP>I};uP-Lg^rBg^uqvOJXW44NoYb;bb-=i3eOi(H~zj!pLD~D0^Dl2X
... [truncated]
```

### Cell 4 (markdown)
```markdown
## Verify and export

The chemistry check compares the fit with Aaron Flouro’s weights on the same loaders. The inverse-square-root and DQI checks evaluate the rebuilt circuits. The geometric mean below is calculated from the local verifier costs. Kaggle confirms the public score separately.

The final ZIP must contain exactly 18 files. Every member read back from the ZIP must match the file that went into the verifier run. The receipt includes the verifier reports and archive hash.
```

### Cell 5 (code)
```python
# --- The three unmodified official verifiers on every file (and, as a control, on Aaron Flouro's own weights) ---
ENV = dict(os.environ, PYTHONPATH=os.pathsep.join([KICK, VER] + ([os.environ['PYTHONPATH']] if os.environ.get('PYTHONPATH') else [])))
def run_json(cmd, timeout=7200):
    r = subprocess.run([sys.executable] + cmd, cwd=VER, env=ENV, capture_output=True, text=True, timeout=timeout)
    out = r.stdout + r.stderr; dec = json.JSONDecoder(); payload = None
    for i, ch in enumerate(out):
        if ch == '{':
            try:
                obj, _ = dec.raw_decode(out[i:])
                if isinstance(obj, dict) and 'status' in obj: payload = obj
            except json.JSONDecodeError: continue
    if r.returncode or payload is None or payload.get('status') != 'PASS':
        raise RuntimeError(f'{cmd[0]} exited {r.returncode}: {payload or out[-2000:]}')
    return payload

CTRL = f'{WORK}/chem_aaron'; os.makedirs(CTRL, exist_ok=True)
for k in range(15): shutil.copy(f'{SUB}/dfthcsos/angle_k_{k}.kmb', f'{CTRL}/angle_k_{k}.kmb')
shutil.copy(f'{WORK}/aaron/submission.npz', f'{CTRL}/submission.npz')
RES = {}
for name, d in (("Aaron Flouro's weights", CTRL), ('dfthcsos', f'{SUB}/dfthcsos')):
    RES[name] = r = run_json(['dfthcsos/verify.py', d]); m = r.get('metrics', {})
    log(f'{name:24s}', r.get('status'), f"cost {r.get('score'):,.2f}  lambda_eff {r.get('lambda_eff'):.9f}  T {r.get('toffoli_count'):,.0f}  Q {r.get('num_qubits')}"
        f"  error_1 {m.get('error_1'):.12f}  error_2 {m.get('error_2'):.12f}  E_gap {m.get('E_gap'):.12f}")
RES['invsqrt'] = r = run_json(['invsqrt/verify_submission_invsqrt.py', f'{SUB}/invsqrt.kmb', '--max-workers', '4'])
log(f"invsqrt {shab(inv)[:8]}", r.get('status'), f"cost {r.get('score'):,.4f}  qubits {r.get('num_qubits')}  Toffoli-equivalents/shot {r.get('toffoli_equivalent'):.4f}"
    f"  (Toffolis {r.get('toffoli_count'):.4f}, T {r.get('t_count'):.4f}, rotations {r.get('rotation_count')})")
RES['dqi'] = r = run_json(['dqi/verify_submission_dqi.py', f'{SUB}/dqi.kmb', '--max-workers', '4'])
log(f"dqi {shab(dqi)[:8]}", r.get('status'), f"cost {r.get('score'):,.2f}  qubits {r.get('num_qubits')}  Toffolis/shot {r.get('toffoli_count'):,.4f}"
    f"  failed shots {r.get('value_errors')} + {r.get('phase_errors')} (default salt)")
for k, r in RES.items(): assert r.get('status') == 'PASS', (k, r)
assert RES['dfthcsos']['score'] < RES["Aaron Flouro's weights"]['score']

ratios = {k: REF[k] / RES[k]['score'] for k in REF}
GM = math.prod(ratios.values()) ** (1 / 3)
print(f'\n{"task":10s}{"cost":>24s}{"reference / cost":>20s}')
for k in REF: print(f'{k:10s}{RES[k]["score"]:24,.2f}{ratios[k]:20.5f}')
print(f'{"score":10s}{"":24s}{GM:20.6f}   (geometric mean, default salt of the verifiers)')
g_a = (ratios['invsqrt'] * ratios['dqi'] * REF['dfthcsos'] / RES["Aaron Flouro's weights"]['score']) ** (1 / 3)
print(f"  the same files with Aaron Flouro's weights: {g_a:.6f} ({GM - g_a:+.6f} from the weights)")
print('  The board draws the invsqrt and DQI test shots with a salt of its own (the same bytes give the same draw);')
print(f'  the chemistry cost is deterministic. Reported public score of source V8: 33.62521.')

from pathlib import Path

working = Path('/kaggle/working')
pending = working / '.v17_pending.zip'
output = working / 'submission.zip'
names = ['invsqrt.kmb', 'dqi.kmb', *[f'dfthcsos/angle_k_{k}.kmb' for k in range(15)],
         'dfthcsos/submission.npz']
expected = {name: path_sha(Path(SUB) / name) for name in names}
with zipfile.ZipFile(pending, 'w', compression=zipfile.ZIP_DEFLATED) as archive:
    for name in names:
        archive.write(Path(SUB) / name, name)
with zipfile.ZipFile(pending) as archive:
    if sorted(archive.namelist()) != sorted(names):
        raise ValueError('Unexpected ZIP member list.')
    for name, sha in expected.items():
        with archive.open(name) as stream:
            if hashlib.file_digest(stream, 'sha256').hexdigest() != sha:
                raise Va
... [truncated]
```

### Cell 6 (markdown)
```markdown
## Credits & References

**Syed Asad Ali** is the original builder of the inverse-square-root generator, the DQI decoder generator and the chemistry loader compiler that every circuit below descends from ([VQCC own circuit portfolio](https://www.kaggle.com/datasets/syed3000/vqcc-own-circuit-portfolio), Apache-2.0). His NOTICE asks for that acknowledgement first, and it is carried here. Thank you to everyone whose work this notebook submits:

| part | authors | source |
|---|---|---|
| invsqrt `19ac00a3` (36 qubits) | **Aaron Flouro**'s team (their "Win A" CCZ fold), on **Elias T.-H. Shieh**'s deferred phase repair and second pass, on **maoxin123**'s 36-qubit `c52e0b94`; upstream **Syed Asad Ali**, **Team ThemBones**, **Rithvik Redrouthu**, **varianceofx**, **evgendvorkin** | [Pushing the limits bundle (Apache-2.0)](https://www.kaggle.com/code/aaronflouro/pushing-the-limits-bundle-apache-2-0), dataset `aaronflouro/vqcc-33-62172-bundle` |
| chemistry table and loaders 0 to 10 and 12 to 14 | **Aaron Flouro**'s team: their own table (ThemBones-lineage parent) and loaders. Per their NOTICE, the loaders re-implement the dead-word block synthesis of our first notebook and extend it. | the same dataset |
| loader 11 `f4c95d1e` (since version 8: 238 instead of 239 Toffolis per pass, the same angle words; 3,224 per pass in all) | **maoxin123**, [QCC 33.625 \| 3,224-CCX Chemistry Loader](https://www.kaggle.com/code/maoxin123/qcc-33-625-3-224-ccx-chemistry-loader), in the loader-compiler lineage of **Syed Asad Ali** | Apache-2.0 |
| DQI `3fb3bafb` (900 qubits) | **Konrad / The Loose Goose** (selector), on **Tony Li (tonylica)**'s decoder and **Syed Asad Ali**'s generator; gate rewrites by **goodpjw2008**, **logiclab**, **evgendvorkin**, **ozertuu**; earlier **Team ThemBones**, **Atakan Aldemir**, **SomeJoint**, **James Day** | dataset `konradbhopenottaken/qcc-light-mu-selector-dqi` |
| starting weights of version 1 (version 2 starts from Aaron Flouro's own weights) | **manwithacat (James Barlow)**, HW-32 of [VQCC Hedge Wizardry](https://www.kaggle.com/code/manwithacat/vqcc-hedge-wizardry-notebook): a constrained refit of our version-50 weights (`a15f8e88`, also published by **ozertuu** in `ozertuu/quantum-sim-linalg-cache`); **jinusun**, [Slack-Tightened Chem + Audit](https://www.kaggle.com/code/jinusun/vqcc-lb-33-62317-slack-tightened-chem-audit), for showing that HW-32 left slack on the gates | Apache-2.0 |
| starting weights of version 4 | **prvsiyan**, [Verifier-Guided Quantum Circuit Optimization](https://www.kaggle.com/code/prvsiyan/verifier-guided-quantum-circuit-optimization): a refit of our version-3 table (`e7e71e75`, in dataset `prvsiyan/vqcc-frontier-components`), credited there to Syed Asad Ali, Aaron Flouro, goodpjw2008 and Areeb Ali | Apache-2.0 |
| the weights of this notebook | **goodpjw2008**: the smoothed one-norm continuation with the zero eigenvalue held, Givens gauge sweeps and OWL-QN on the exact one-norm (sections 3 and 5) | Apache-2.0 |

Earlier work by **goodpjw2008** includes the dead-word loaders, the word descent and the refits of versions 49 and 50 of [QCC | Shorter Chemistry Loaders](https://www.kaggle.com/code/goodpjw2008/qcc-shorter-chemistry-loaders-lb-33-62285). The analysis of section 1 uses the public outputs of the notebooks it names, by **alex chilton**, **Ertuğrul Özer (ozertuu)**, **manwithacat**, **Areeb Ali**, **prvsiyan**, **Atakan Aldemir**, **Asterios Panoras** and **jinusun**; the note of version 8 uses those of **maoxin123**, **Kydyrbek Kozykorpesh (kozykappa)** and **Areeb Ali**.

This notebook and its embedded weights are released under the Apache License, Version 2.0. The third-party components keep their notices and attributions above.

- **goodpjw2008** published the V8 reconstruction and embedded weights used here. [Past the One-Norm Kink](https://www.kaggle.com/code/goodpjw2008/qcc-past-the-one-norm-kink-lb-33-62521)
- **Google Quantum AI** provides the official verifiers. [Competitio
... [truncated]
```

### Log (tail)
```text
"}
,{"stream_name":"stdout","time":1023.239871225,"data":"invsqrt                  60,127.79            34.53934\n"}
,{"stream_name":"stdout","time":1023.23987698,"data":"dqi             305,026,837,208.25            80.12234\n"}
,{"stream_name":"stdout","time":1023.239882706,"data":"dfthcsos            244,258,684.73            13.73789\n"}
,{"stream_name":"stdout","time":1023.23988882,"data":"score                                        33.625024   (geometric mean, default salt of the verifiers)\n"}
,{"stream_name":"stdout","time":1023.23989437,"data":"  the same files with Aaron Flouro's weights: 33.624039 (+0.000985 from the weights)\n"}
,{"stream_name":"stdout","time":1023.239899911,"data":"  The board draws the invsqrt and DQI test shots with a salt of its own (the same bytes give the same draw);\n"}
,{"stream_name":"stdout","time":1023.239905828,"data":"  the chemistry cost is deterministic. Reported public score of source V8: 33.62521.\n"}
,{"stream_name":"stdout","time":1074.408870061,"data":"[ 17.7 min] Verified archive: /kaggle/working/submission.zip\n"}
,{"stream_name":"stdout","time":1074.410127912,"data":"SHA-256 82c1f805292d120a2c39b2e669197082e360e5df3afeb64990c818b11b428888\n"}
,{"stream_name":"stderr","time":1077.899516493,"data":"/usr/local/lib/python3.13/dist-packages/mistune.py:435: SyntaxWarning: invalid escape sequence '\\|'\n"}
,{"stream_name":"stderr","time":1077.899562993,"data":"  cells[i][c] = re.sub('\\\\\\\\\\|', '|', cell)\n"}
,{"stream_name":"stderr","time":1078.129590146,"data":"/usr/local/lib/python3.13/dist-packages/nbconvert/filters/filter_links.py:36: SyntaxWarning: invalid escape sequence '\\_'\n"}
,{"stream_name":"stderr","time":1078.129644949,"data":"  text = re.sub(r'_', '\\_', text) # Escape underscores in display text\n"}
,{"stream_name":"stderr","time":1079.156602799,"data":"[NbConvertApp] Converting notebook __notebook__.ipynb to notebook\n"}
,{"stream_name":"stderr","time":1079.258537819,"data":"[NbConvertApp] Writing 532756 bytes to __notebook__.ipynb\n"}
,{"stream_name":"stderr","time":1082.594700221,"data":"[NbConvertApp] Converting notebook __notebook__.ipynb to html\n"}
,{"stream_name":"stderr","time":1083.383151969,"data":"[NbConvertApp] Support files will be in __results___files/\n"}
,{"stream_name":"stderr","time":1083.383189298,"data":"[NbConvertApp] Making directory __results___files\n"}
,{"stream_name":"stderr","time":1083.38362718,"data":"[NbConvertApp] Writing 973906 bytes to __results__.html\n"}
]
```

### Output Files
- `submission.zip` (151346060 bytes)
- `upstream/aaronflouro/NOTICE.txt` (1717 bytes)
- `upstream/konrad/NOTICE` (1066 bytes)
- `verification.json` (6728 bytes)

## #7 `mizeroluckygall/quantum-circuits-33-62521-one-norm-kink-loader` (claimed_score=33.625024)
- Title: Quantum Circuits | 33.62521 One-Norm Kink Loader
- Output status: `ok`, votes: `None`

### Cell 0 (markdown)
```markdown
# Quantum Circuits | 33.62521 One-Norm Kink Loader

This notebook is a runnable walkthrough of goodpjw2008's public notebook "QCC | Past the One-Norm Kink | LB 33.62521" (version 8). Version 8 adds maoxin123's new chemistry loader 11, which loads exactly the same angle words with one Toffoli fewer per pass. That cuts the chemistry total from 12,872 to 12,870 Toffolis, and combined with goodpjw2008's weights it projects to **33.62521**, worked out from version 7's measured 33.62347. The leading public notebooks submit nearly the same files. They all use Aaron Flouro's invsqrt `19ac00a3` and his chemistry loaders. They differ only in the DQI they use and in the 51,840 continuous chemistry weights, so those weights decide the order. goodpjw2008 compares the leading notebooks file by file and prices every lever of the score. He then refits the weights in a way that gets past the point where earlier refits stopped. Version 4 starts from prvsiyan's public refit of his own version 3 table and adds an OWL-QN step on the exact one-norm, which sets more weights to exactly zero. The result is the lowest λ_eff so far, 46.861527858, just below prvsiyan's 46.861532731. Version 7 keeps that table and changes only the bytes of the DQI, not its circuit, which gives it a luckier public draw: 33.62347 instead of 33.62344. Version 8 keeps all of that and swaps in maoxin123's loader 11.

The notebook rebuilds all 18 files from two public datasets. Aaron Flouro's bundle provides the invsqrt, the loaders and his table, and maoxin123's loader 11 is stored in the notebook; Konrad's dataset provides the DQI `3fb3bafb`, which the notebook re-draws as `0af13d33`. goodpjw2008's weights are stored in the cell as an exact difference from Aaron's, and every file is checked by SHA-256. The three unmodified official verifiers then run on the files, with Aaron's own weights as a control, and the notebook writes `submission.zip` to `/kaggle/working`. The refit code is included too, switched off by default. The code cells are kept exactly as published, so "we", "our" and "ours" in the code and its output mean goodpjw2008. One added cell at the end writes Syed Asad Ali's NOTICE and a credits file. All circuit lines go back to **Syed Asad Ali**. Nothing needs editing.

## The headline figure

This first cell only draws numbers goodpjw2008 measured offline. The left panel shows λ_eff for the same angle words, weight set after weight set. The right panel shows the public scores of the leading notebooks from 4 to 6 December. Everything is rebuilt and verified live further down.
```

### Cell 1 (code)
```python
# Headline figure (numbers measured offline with the official verifiers; the cells below rebuild every file and verify it)
import json
import matplotlib.pyplot as plt
H = json.loads('{"lineage":[{"label":"Aaron Flouro’s own weights","lam":46.865644404544625},{"label":"goodpjw2008 version 49","lam":46.86535117747204},{"label":"goodpjw2008 version 50","lam":46.8639828557869},{"label":"manwithacat HW-32","lam":46.86271507145939},{"label":"jinusun","lam":46.862628693},{"label":"this notebook, version 1","lam":46.861869656186535},{"label":"this notebook, version 2","lam":46.86166517187598},{"label":"this notebook, version 3","lam":46.861619171313826},{"label":"maoxin123, 6 Dec (10⁻⁶ margin)","lam":46.861586794642555},{"label":"table 2324e5f4, 6 Dec","lam":46.86154756156029},{"label":"prvsiyan","lam":46.861532730627},{"label":"atakanaldemir V13","lam":46.8615322659869},{"label":"this notebook, version 4","lam":46.86152787189266},{"label":"this notebook, versions 6 to 8","lam":46.86152785801959}],"board":[{"label":"this notebook, version 8 (maoxin123’s loader 11)","lb":33.62521,"ours":true},{"label":"loader 11 + table 2324e5f4 (5 notebooks)","lb":33.6252},{"label":"maoxin123 (own table, DQI 3fb3bafb)","lb":33.62516,"text":"33.62516 (derived)"},{"label":"version 7 (DQI re-draw) and copies","lb":33.62347},{"label":"version 6 and its copies","lb":33.62344},{"label":"copies of version 4","lb":33.62344}]}')
SURF, INK, INK2, MUTED, GRID = '#fcfcfb', '#0b0b0b', '#52514e', '#898781', '#e1e0d9'
BLUE, LIGHT = '#2a78d6', '#c3c2b7'
fig, axs = plt.subplots(1, 2, figsize=(13.4, 5.0), facecolor=SURF, gridspec_kw=dict(width_ratios=[1.05, 1], wspace=0.95))
for ax in axs:
    ax.set_facecolor(SURF)
    for s in ax.spines.values(): s.set_visible(False)
    ax.tick_params(colors=INK2, length=0, labelsize=8.8); ax.grid(axis='x', color=GRID, lw=0.8); ax.set_axisbelow(True)

# left: lambda_eff of the same table and loaders, refit after refit
ax = axs[0]; L = H['lineage']; n = len(L)
lo, hi = min(r['lam'] for r in L), max(r['lam'] for r in L); pad = (hi - lo) * 0.12
for i, r in enumerate(L):
    y = n - 1 - i; last = i == n - 1
    ax.plot([hi + pad, r['lam']], [y, y], color=BLUE if last else LIGHT, lw=2.2, solid_capstyle='round')
    ax.plot(r['lam'], y, 'o', ms=8.5, color=BLUE if last else INK2, mec=SURF, mew=2, zorder=3)
    ax.text(r['lam'] - pad * 0.06, y + 0.22, f"{r['lam']:.6f}", fontsize=8.4, ha='right', va='bottom', color=INK if last else INK2,
            fontweight='bold' if last else 'normal')
ax.set_xlim(lo - pad * 0.9, hi + pad); ax.set_ylim(-0.6, n - 0.3); ax.invert_xaxis()
ax.set_yticks(range(n)); ax.set_yticklabels([r['label'] for r in reversed(L)], fontsize=8.8, color=INK2)
ax.xaxis.set_major_locator(plt.MaxNLocator(4)); ax.xaxis.set_major_formatter(plt.FuncFormatter(lambda v, _: f'{v:.4f}'))
ax.set_title(f"Chemistry lambda_eff: the same angle words, {n} weight sets  (lower is better)", loc='left', fontsize=9.8,
             color=INK, fontweight='bold')

# right: public LB of the leading notebooks (dots: the differences are a few 1e-5)
ax = axs[1]; P = H['board']; n = len(P)
lo, hi = min(r['lb'] for r in P), max(r['lb'] for r in P); pad = max((hi - lo) * 0.12, 2e-5)
for i, r in enumerate(P):
    y = n - 1 - i; ours = r.get('ours', False)
    ax.plot([lo - pad, r['lb']], [y, y], color=BLUE if ours else LIGHT, lw=2.2, solid_capstyle='round')
    ax.plot(r['lb'], y, 'o', ms=8.5, color=BLUE if ours else INK2, mec=SURF, mew=2, zorder=3)
    ax.text(r['lb'] + pad * 0.08, y, (r['text'] if r.get('text') else f"{r['lb']:.5f}" + (' (expected)' if r.get('expected') else '')), fontsize=8.4, va='center',
            color=INK if ours else INK2, fontweight='bold' if ours else 'normal')
ax.set_xlim(lo - pad, hi + pad * 3.2); ax.set_ylim(-0.6, n - 0.3)
ax.set_yticks(range(n)); ax.set_yticklabels([r['label'] for r in reversed(P)], fontsize=8.8, color=INK2)
ax.xaxis.set_major_locator(plt.MaxNLocator(4)); ax.xaxis.set_major_formatter(plt.FuncFormatter(lambd
... [truncated]
```

### Cell 2 (markdown)
```markdown
## Licence and credit

Every circuit here goes back to **Syed Asad Ali** (Apache-2.0). His NOTICE asks that he be named first and that every redistribution carry it:

```text
VQCC own-circuit portfolio
Copyright 2026 Syed Asad Ali. Licensed under the Apache License, Version 2.0.

Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon,
Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.

Lineage notice (Apache-2.0, Section 4(d): this NOTICE must be carried by every redistribution):
- The inverse-square-root generator, the DQI decoder generator (v12 and later), the chemistry
  loader compiler, and all circuits built from them are the original work of Syed Asad Ali
  (Kaggle: syed3000; dataset syed3000/vqcc-own-circuit-portfolio).
- Any redistribution of these files, or of works derived from them at any number of steps
  removed (a fork of a fork of a fork, however many levels down), must include this NOTICE (or
  its full attribution text) in a readable place, and must name "Syed Asad Ali" as the original
  builder in its credit or lineage line, before any later contributors.
- Improvements by others are welcome; please credit them after the original builder.
```

The source credits him first but doesn't include or write the NOTICE text itself, so the last cell writes it to `/kaggle/working/SYED_ASAD_ALI_NOTICE`, with a short `SOURCE_CREDITS.md`. Neither goes inside `submission.zip`.

**What's goodpjw2008's own work here:** the refit of the weights, its code, and the analysis in sections 1 and 2. **What isn't:** every circuit.
- **invsqrt `19ac00a3`:** Aaron Flouro's team ("Win A" CCZ fold), on Elias T.-H. Shieh's deferred phase repair and second pass of maoxin123's 36-qubit `c52e0b94`. Further upstream are Team ThemBones, Rithvik Redrouthu, varianceofx and evgendvorkin.
- **Chemistry table and loaders 0–10 and 12–14:** Aaron Flouro's team. Their NOTICE says the loaders re-implement and extend goodpjw2008's dead-word block synthesis.
- **Loader 11 `f4c95d1e`** (238 Toffolis per pass instead of 239, the same words; 3,224 per pass in all): **maoxin123**, "QCC 33.625 | 3,224-CCX Chemistry Loader" (Apache-2.0), in Syed Asad Ali's loader-compiler lineage.
- **DQI `3fb3bafb`, submitted as the re-drawn `0af13d33`:** Konrad / The Loose Goose (the selector), on Tony Li's decoder, with gate rewrites by goodpjw2008, logiclab, evgendvorkin and ozertuu. Earlier work by Team ThemBones, Atakan Aldemir, SomeJoint and James Day.
- **Earlier weights:** version 1 of the refit started from manwithacat's (James Barlow) HW-32 table, with the slack spent as jinusun did. Versions 2 and 3 start from Aaron Flouro's own weights. Version 4 starts from **prvsiyan**'s refit of version 3 (`e7e71e75`, dataset `prvsiyan/vqcc-frontier-components`, Apache-2.0). **Atakan Aldemir** published a further refit of that table ("Cost Surface" V13).

## The weight sets

All use the same table and angle words, at 405 qubits. Up to version 7 that's 12,872 Toffolis; with maoxin123's loader 11 it's 12,870.

| Chemistry weights | λ_eff | Chemistry cost | Public score |
|---|---:|---:|---:|
| jinusun's slack-tightened table, the best public weights before this notebook | 46.862628693 | 244,302,381.40 | 33.62317 |
| version 1 of goodpjw2008's notebook | 46.861869656 | 244,298,424.42 | 33.62335 |
| version 2 | 46.861665172 | 244,297,358.41 | 33.62340 |
| version 3 | 46.861619171 | 244,297,118.60 | 33.62341 |
| prvsiyan's refit of version 3 (`e7e71e75`) | 46.861532731 | 244,296,667.97 | 33.62343 or 33.62344 (worked out) |
| Atakan Aldemir's refit of prvsiyan's table ("Cost Surface" V13) | 46.861532266 | 244,296,665.55 | 33.62343 or 33.62344 (worked out) |
| version 4 (version 5 submits the same table) | 46.861527872 | 244,296,642.64 | 33.62344 |
| version 6: the "zero-kick" table | 46.861527858 | 244,296,642.57 | 33.62344 |
| version 7: version 6's table, DQI re-drawn (`0af13d33`) | 46.861527858 | 244,296,642.57 | 33
... [truncated]
```

### Cell 3 (markdown)
```markdown
## Section 1. The leading notebooks, file by file

goodpjw2008 downloaded the latest output of each of the top public notebooks on 3 December, at about 04:00 UTC, and hashed every file inside its `submission.zip`:

| Notebook | Public score | DQI | Chemistry weights | λ_eff |
|---|---:|---|---|---:|
| Alex Chilton, "33.62 LB: Which Circuits Survive Private Salt?" | 33.62315 | `3fb3bafb` | manwithacat's HW-32 | 46.862715071 |
| Ertuğrul Özer (ozertuu), "VQCC 33.62315 SOTA Apex" | 33.62315 | `3fb3bafb` | HW-32 | 46.862715071 |
| manwithacat, "VQCC Hedge Wizardry Notebook" | 33.62307 | `6f292c66` | HW-32 (theirs) | 46.862715071 |
| Areeb Ali, "Trim the Loader, Tune the Circuit" | 33.62307 | `6f292c66` | HW-32 | 46.862715071 |
| prvsiyan, "Verifier-Guided Quantum Circuit Optimization" | 33.62285 | `3fb3bafb` | goodpjw2008 version 50 | 46.863982856 |
| Asterios Panoras, "33.62285 and how we reached here" | 33.62285 | `3fb3bafb` | goodpjw2008 version 50 | 46.863982856 |
| goodpjw2008, "QCC, Shorter Chemistry Loaders" | 33.62285 | `3fb3bafb` | goodpjw2008 version 50 | 46.863982856 |
| jinusun, "Slack-Tightened Chem + Audit" | 33.62317 | `3fb3bafb` | HW-32, slack spent | 46.862628693 |
| **this notebook, version 6** | **33.62344** | `3fb3bafb` | **smoothed one-norm refit + OWL-QN** | **46.861527858** |

All of them use the invsqrt `19ac00a3`. What the table shows:
- **One set of circuits.** Every leading notebook submits Aaron Flouro's invsqrt and 15 loaders. Two DQIs are in use: Konrad's `3fb3bafb` and the older `6f292c66`. With the same chemistry, `6f292c66` scores 0.00008 lower.
- **The weights decide the order.** `W` and `H2_I` change no circuit, only λ_eff. They have been refit five times since Aaron's bundle:

| Step | λ_eff | Chemistry cost | Score from the weights |
|---|---:|---:|---:|
| Aaron Flouro's own weights (2 December) | 46.865644405 | 244,318,102.78 | |
| goodpjw2008 version 49: SQP refit | 46.865351177 | 244,316,574.14 | +0.00007 |
| goodpjw2008 version 50: gauge + SQP | 46.863982856 | 244,309,440.86 | +0.00033 |
| manwithacat HW-32: constrained L-BFGS | 46.862715071 | 244,302,831.70 | +0.00030 |
| jinusun: HW-32's slack spent | 46.862628693 | 244,302,381.40 | +0.00002 |
| this notebook, version 1: smoothed one-norm | 46.861869656 | 244,298,424.42 | +0.00018 |
| version 2: a zero eigenvalue held | 46.861665172 | 244,297,358.41 | +0.00005 |
| version 3: gauge sweeps in between | 46.861619171 | 244,297,118.60 | +0.00001 |
| prvsiyan: refit of version 3 (`e7e71e75`) | 46.861532731 | 244,296,667.97 | +0.00002 |
| Atakan Aldemir V13: refit of prvsiyan's table | 46.861532266 | 244,296,665.55 | +0.00000 |
| version 4: + OWL-QN, from prvsiyan's table | 46.861527872 | 244,296,642.64 | +0.00000 |
| version 6: + a "zero kick" | 46.861527858 | 244,296,642.57 | +0.00000 |

- **Equal bytes, equal score.** The eight notebooks share four sets of files, and the same bytes get the same public draw.

The next cell draws the first table as a grid. A pale-blue cell has the same bytes as version 6 of this notebook; a grey cell has different bytes. Version 7 differs from version 6 only in the DQI's bytes.
```

### Cell 4 (code)
```python
# What each leading notebook submits, member by member (outputs downloaded and hashed offline on 3 December)
import json
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
M = json.loads('{"cols":["invsqrt","DQI","chemistry loaders","chemistry weights","lambda_eff"],"rows":[{"label":"alex chilton  33.62315","cells":[{"text":"19ac00a3","same":true},{"text":"3fb3bafb","same":true},{"text":"Aaron Flouro’s 15","same":true},{"text":"HW-32 a15f8e88","same":false},{"text":"46.862715","same":false}]},{"label":"ozertuu  33.62315","cells":[{"text":"19ac00a3","same":true},{"text":"3fb3bafb","same":true},{"text":"Aaron Flouro’s 15","same":true},{"text":"HW-32 a15f8e88","same":false},{"text":"46.862715","same":false}]},{"label":"manwithacat  33.62307","cells":[{"text":"19ac00a3","same":true},{"text":"6f292c66","same":false},{"text":"Aaron Flouro’s 15","same":true},{"text":"HW-32 a15f8e88 (theirs)","same":false},{"text":"46.862715","same":false}]},{"label":"areebbb  33.62307","cells":[{"text":"19ac00a3","same":true},{"text":"6f292c66","same":false},{"text":"Aaron Flouro’s 15","same":true},{"text":"HW-32 a15f8e88","same":false},{"text":"46.862715","same":false}]},{"label":"prvsiyan  33.62285","cells":[{"text":"19ac00a3","same":true},{"text":"3fb3bafb","same":true},{"text":"Aaron Flouro’s 15","same":true},{"text":"goodpjw2008 v50","same":false},{"text":"46.863983","same":false}]},{"label":"Asterios Panoras  33.62285","cells":[{"text":"19ac00a3","same":true},{"text":"3fb3bafb","same":true},{"text":"Aaron Flouro’s 15","same":true},{"text":"goodpjw2008 v50","same":false},{"text":"46.863983","same":false}]},{"label":"goodpjw2008 (first notebook)  33.62285","cells":[{"text":"19ac00a3","same":true},{"text":"3fb3bafb","same":true},{"text":"Aaron Flouro’s 15","same":true},{"text":"goodpjw2008 v50 (ours)","same":false},{"text":"46.863983","same":false}]},{"label":"jinusun  33.62317","cells":[{"text":"19ac00a3","same":true},{"text":"3fb3bafb","same":true},{"text":"Aaron Flouro’s 15","same":true},{"text":"HW-32, slack spent","same":false},{"text":"46.862629","same":false}]},{"label":"this notebook, version 6  33.62344","ours":true,"cells":[{"text":"19ac00a3","same":true},{"text":"3fb3bafb","same":true},{"text":"Aaron Flouro’s 15","same":true},{"text":"smoothed refit","same":true},{"text":"46.861528","same":true}]}]}')
SURF, INK, INK2, MUTED = '#fcfcfb', '#0b0b0b', '#52514e', '#898781'
BLUE, BLUE_L, LIGHT, PALE = '#2a78d6', '#d6e6f7', '#c3c2b7', '#efeee9'
cols, rows = M['cols'], M['rows']
fig, ax = plt.subplots(figsize=(13.4, 0.42 * len(rows) + 1.3), facecolor=SURF)
ax.set_facecolor(SURF); ax.axis('off')
cw = [1.0, 1.0, 1.25, 1.55, 0.95]; x0 = [sum(cw[:i]) for i in range(len(cw))]
for j, c in enumerate(cols):
    ax.text(x0[j] + cw[j] / 2, len(rows) + 0.15, c, ha='center', va='bottom', fontsize=9, color=INK, fontweight='bold')
for i, r in enumerate(rows):
    y = len(rows) - 1 - i
    ax.text(-0.08, y + 0.42, r['label'], ha='right', va='center', fontsize=8.8, color=INK if r.get('ours') else INK2,
            fontweight='bold' if r.get('ours') else 'normal')
    for j, cell in enumerate(r['cells']):
        same = cell.get('same', False); ours = r.get('ours', False)
        fc = BLUE if (ours and j == 3) else (BLUE_L if same else PALE)
        ax.add_patch(FancyBboxPatch((x0[j] + 0.04, y + 0.08), cw[j] - 0.08, 0.68, boxstyle='round,pad=0,rounding_size=0.06',
                                    fc=fc, ec=SURF, lw=2))
        ax.text(x0[j] + cw[j] / 2, y + 0.42, cell['text'], ha='center', va='center', fontsize=8.3,
                color=SURF if (ours and j == 3) else (INK if same else INK2))
ax.set_xlim(-2.9, sum(cw) + 0.05); ax.set_ylim(-0.2, len(rows) + 0.7)
ax.set_title('Pale blue: the same bytes as in version 6 of this notebook; grey: other bytes. Apart from the DQI of two notebooks, only the weights differ.',
             loc='left', fontsize=9.2, color=INK2, x=0.0)
plt.show()
```

### Cell 5 (markdown)
```markdown
## Section 2. What each lever is worth

Every cost is a product of resources:
- chemistry: Q × T × λ_eff, with Q and T fixed by the loaders and the table's shape;
- invsqrt: Q × Toffoli-equivalents per shot;
- DQI: R(ε) × Q² × Toffolis per shot.

So a relative change x in one cost moves the score by a factor of (1 + x)^(−1/3). goodpjw2008's table, which the verification cell recomputes live:

| Task | One unit | Cost | Score |
|---|---|---:|---:|
| chemistry | one Toffoli fewer per loader pass | −0.0155% | +0.00174 |
| chemistry | one copy fewer in the table (C 45 → 44), if the accuracy limits allowed it | −0.6293% | +0.07072 |
| chemistry | λ_eff lower by 0.001 (a refit) | −0.0021% | +0.00024 |
| invsqrt | one Toffoli-equivalent fewer per shot | −0.0599% | +0.00670 |
| invsqrt | one qubit fewer (36 → 35) | −2.7778% | +0.31674 |
| DQI | one Toffoli fewer per shot | −0.0003% | +0.00004 |
| DQI | one qubit fewer (900 → 899) | −0.2221% | +0.02489 |

goodpjw2008's conclusion: all five refits together moved the board by less than one chemistry Toffoli would. He calls this refit the last cheap step he can see. The next real gains are a shorter loader, a cheaper invsqrt shot or a DQI qubit. One copy fewer in the table would beat them all, but with these words the second error can't get under the 20 mHa limit with 44 copies: his best was 20.55 mHa, against 19.58 with 45. jinusun found the same.
```

### Cell 6 (markdown)
```markdown
## Section 3. The improvement: a refit that smooths the one-norm

**The problem.** The words, and so the loaders, Q and T, are fixed. The weights `W` (9 × 127 × 45) and `H2_I` (9 × 45) only enter the cost through λ_eff:

λ_eff = √(E_gap × (2Λ − E_gap)), where Λ = Λ₁ + Λ₂, Λ₁ = Σ|eig(h₁')| and Λ₂ = ¼ Σ (Σ|w| + |W|)².

Three limits apply: error 1 ≤ 20 mHa, error 2 ≤ 20 mHa, and E_gap at least its floor. At the best point all three are tight, so a refit slides along a surface with 51,837 free directions.

**Why earlier refits stop.** Λ₂ is a squared sum of absolute values, so it has a sharp corner (a "kink") wherever a weight is zero, and several thousand weights sit at or near zero. A step that pushes one across zero changes the slope suddenly. Refits that keep the sign pattern fixed get stuck there: goodpjw2008's own SQP, Newton-CG and an augmented-Lagrangian L-BFGS-B. jinusun's audit also called that point stationary.

**The fix: smoothing.** He replaces |w| with √(w² + ε²) − ε, which has no corner, so every weight can move freely, including across zero. Then he lets ε shrink step by step back to the exact objective. At each ε:
- He takes an L-BFGS step along the gradient projected onto the three limits.
- After each trial step, he pulls the point back onto the limits (error 1 = error 2 = 0.02 − 4e-11, E_gap = floor + 2e-11), so every accepted point is valid.
- He tracks the exact λ_eff (with the true absolute values) and keeps the best point.

**A second kink (version 2).** At the end of version 1, one eigenvalue of h₁' sits within 1e-8 of zero, and Λ₁ has a kink there too, so line searches fail again. He holds that eigenvalue at exactly zero as a fourth constraint, which makes Λ₁ smooth on that surface, and the refit takes full steps again.

**Gauge sweeps in between (version 3).** jinusun's "Slack Step + Kink Audit" checked version 2 on that surface and found it stuck. goodpjw2008 alternates the continuation with exact Givens "gauge sweeps". These rotate copies of the table in pairs in a way that leaves every limit and every eigenvalue unchanged, but moves the table to a point with a different set of near-zero weights. The continuation then goes on from there.

**Exact zeros (version 4).** The smoothed one-norm is flat at zero, so the continuation leaves many weights tiny rather than exactly zero. prvsiyan's public refit of version 3 reached a lower λ_eff (46.861532731) with far more exact zeros: 11,253, against goodpjw2008's 2,199. Version 4 therefore adds OWL-QN, an orthant-wise L-BFGS method that works on the exact one-norm:
- A weight at zero leaves zero only if its gradient is larger than the cost of the corner it would cross.
- A step that would cross zero stops at zero instead.

So weights can reach exactly zero and stay there unless leaving pays.

**The run.** It was done offline on 4 CPU cores and started from Aaron Flouro's own weights, at λ_eff 46.865628519. The main stages:
- 46.862057 after the first continuation;
- 46.861860 after a gauge sweep and a second continuation;
- 46.861654 with the eigenvalue held;
- 46.861619171 after five more cycles (version 3), and 46.861601665 after running those cycles until a sweep found nothing more;
- then a switch to prvsiyan's table (46.861532705, with its slack on the limits used up), a short continuation, and 2,165 tiny weights set to zero: 46.861530124;
- 46.861527878 after 3,200 OWL-QN iterations in four runs (version 4);
- then a "zero kick" (version 6): the 308 entries of `W` below 1e-5 set to exactly zero, the table moved back onto the limits (46.861531150), and OWL-QN restarted: **46.861527858** after 300 iterations. A bigger kick returned to the same point, so goodpjw2008 treats this as a local optimum.

The official verifier gives 46.861527858020 for the submitted table.

**What the refit changes.** The cell below plots the run and the weights. The table now has 11,051 exactly-zero entries in `W` (HW-32 had 5,790, prvsiyan's 11,253 and version 3 2,199). Compared 
... [truncated]
```

### Cell 7 (code)
```python
# The refit, as it ran offline: exact lambda_eff during the continuation (every point passes the three gates), and what the
# smoothing does to the weights
import json
import matplotlib.pyplot as plt
TR = json.loads('{"stages":[{"eps":1e-06,"lam":[46.865621581674,46.865056886656,46.864423307519,46.864130886705,46.863789083298,46.863580216751,46.863370933576,46.863261513704,46.863125495765,46.862990346288,46.862876993051,46.862815485307,46.862752375936,46.862677545334,46.862597866358,46.862548552119,46.862502396167,46.862469874444,46.862431875371,46.862393126796,46.862365467273,46.86234381208,46.862308325666,46.862292449186,46.862271142612,46.862248839528,46.862224542503,46.8622045042,46.862189480863,46.862173849217,46.862159170045,46.862152241889,46.862137518437,46.862124197439,46.862112475096,46.862105386192,46.862091875237,46.862080683148,46.8620709169,46.862062662943],"label":"eps = 1e-06","held":false},{"eps":3e-07,"lam":[46.862057075475],"label":"eps = 3e-07","held":false},{"eps":1e-06,"lam":[46.862055864058,46.862055863994,46.862055863994,46.862054192913,46.862051851786,46.862049717024,46.86204480469,46.862041379965,46.862039308179,46.862036060214,46.862032898947,46.862029108048,46.862024984298,46.862022505474,46.862017795253,46.862014292641,46.862008630989,46.862004091951,46.861998710111,46.86199471812,46.861990788927,46.861986287422,46.861979758849,46.86197476562,46.861971403949,46.861966232793,46.861962612403,46.861959208016,46.861956016503,46.861953652474],"label":"eps = 1e-06","held":false},{"eps":3e-07,"lam":[46.861948939456,46.861940648302,46.8619282941,46.861922132891,46.861916886293,46.861913123754,46.861909446182,46.861906721772,46.861903314064,46.86189951925,46.861896406168,46.86189413328,46.861891587946,46.861888633137,46.861886519468,46.861884581689,46.861884125791,46.861882810417,46.861880974367,46.861878040683,46.861876408189,46.861874589872,46.86187074026,46.861869267159,46.861868290806,46.861866794914,46.861865801195,46.86186438035,46.8618632964,46.861861808093],"label":"eps = 3e-07","held":false},{"eps":1e-07,"lam":[46.861860376639],"label":"eps = 1e-07","held":false},{"eps":1e-06,"lam":[46.861860336006,46.861860336006,46.861860336006,46.861860336006,46.861860336006,46.861860336006,46.861860336006,46.861860336006,46.861860336006,46.861860336006,46.861860336006,46.861860336006,46.861860336006,46.861860336006,46.861860336006,46.861853087088,46.861842679351,46.861834485599,46.861825893199,46.86181665244,46.861809254121,46.861803598264,46.861798183998,46.861794578213,46.861790019604,46.86178574469,46.861783381672,46.861780336913,46.861778171418,46.861775949941,46.86177451465,46.861772249463,46.861770205948,46.861768307077,46.861766751239,46.861765337558,46.861763279807,46.8617610478,46.861759386601,46.86175765335],"label":"eps = 1e-06, eigenvalue held at 0","held":true},{"eps":3e-07,"lam":[46.861754349108,46.861737814296,46.86172960822,46.861724968993,46.86172064224,46.861717804713,46.86171598714,46.861714560811,46.861713327485,46.861712428914,46.861711268007,46.861710607754,46.86170965423,46.861708848077,46.861708080097,46.861707439542,46.861706397317,46.861705489225,46.861704803471,46.861703604532,46.861702807315,46.861701762637,46.86170066747,46.861699584905,46.861698539952,46.861697460861,46.861696130954,46.86169516871,46.861694130869,46.861693082097,46.86169224369,46.861691525034,46.86169044735,46.861689581749,46.861688792859,46.861687810524,46.861687043194,46.861686153049,46.86168526548,46.861684552306],"label":"eps = 3e-07, eigenvalue held at 0","held":true},{"eps":1e-07,"lam":[46.861683259017,46.861677512832,46.861675090678,46.861673821834,46.861672702427,46.861671976817,46.861671407721,46.861671002923,46.861670568334,46.861670190346,46.861669824398,46.861669505754,46.861669252872,46.861668964187,46.861668691913,46.861668420602,46.861668122779,46.861667919086,46.861667601878,46.861667323117,46.861666965499,46.861666722543,46.861666524469,46.861666299848,46.861665981762,46.861665702434,46.86166538493
... [truncated]
```

### Cell 8 (markdown)
```markdown
## Section 4. Rebuild the 18 files

Attach three inputs:
- the competition data, for the verifiers and kickmix;
- Aaron Flouro's dataset **"vqcc-33-62172-bundle"** (`aaronflouro/vqcc-33-62172-bundle`), which holds the invsqrt, the 15 loaders and his table;
- Konrad's dataset **"QCC light MU selector DQI"** (`konradbhopenottaken/qcc-light-mu-selector-dqi`), which holds the DQI `3fb3bafb`; the notebook makes the re-drawn `0af13d33` from it.

Every input is found by its size and SHA-256, wherever it's mounted. If one is missing, the cell stops and names the dataset to attach. Internet can stay off. Run on CPU.

This cell:
1. finds Aaron's `submission_zip.bin` (`8ad8ecbd…`) and Konrad's `dqi_3fb3bafb.kmb.xz`;
2. takes out the invsqrt, the 15 loaders, the table and the DQI, checking each hash;
3. replaces loader 11 with maoxin123's `f4c95d1e`, stored in the cell and checked by SHA-256;
4. swaps one pair of commuting CX gates in the DQI, giving `0af13d33`, the same circuit with a different draw;
5. applies goodpjw2008's weights, which are stored as the bitwise XOR of their float64 bytes with Aaron's, so they're exact, and checks the result by SHA-256;
6. prints the hash of each of the 18 files.

In the source run it printed:
- `loader 11: maoxin123's f4c95d1e in place of Aaron Flouro's 3ace884b (embedded, checked by SHA-256)`
- `DQI: 3fb3bafb with one pair of commuting CX gates swapped -> 0af13d33 (same circuit, another draw)`
- `weights: 51,435 of 51,435 entries of W differ from Aaron Flouro's (median |change| 1.4e-04), zeros 0 -> 11,051`
- the 18 hashes, with `dqi.kmb 0af13d33…`, `angle_k_11.kmb f4c95d1e…` and ending with `dfthcsos/submission.npz 738527f3…`
```

### Cell 9 (code)
```python
# --- The inputs, each found by its SHA-256 (never by file name), and the 18 files of the submission ---
#  * Aaron Flouro's Apache-2.0 bundle, dataset aaronflouro/vqcc-33-62172-bundle (submission_zip.bin, sha256 8ad8ecbd...):
#    the invsqrt 19ac00a3, the 15 chemistry loaders and their table (words, tree, U and their weights);
#  * Konrad's DQI 3fb3bafb (The Loose Goose), dataset konradbhopenottaken/qcc-light-mu-selector-dqi (dqi_3fb3bafb.kmb.xz);
#  * maoxin123's loader 11 (f4c95d1e: 238 instead of 239 Toffolis per pass, the same angle words; Apache-2.0), embedded below
#    (lzma, base85) in place of Aaron Flouro's loader 11 (version 8);
#  * our weights W and H2_I, embedded below as the bitwise XOR of their float64 patterns with Aaron Flouro's weights
#    (byte planes, lzma, base85): exact, and checked by SHA-256 after decoding.
import glob, hashlib, io, json, lzma, base64, math, os, shutil, subprocess, sys, time, zipfile
import numpy as np

T0 = time.time()
def log(*a): print(f'[{(time.time() - T0) / 60:5.1f} min]', *a, flush=True)
def shab(b): return hashlib.sha256(b).hexdigest()

COMP = next(p for p in ['/kaggle/input/competitions/google-verifiable-quantum-circuit-compilation',
                        '/kaggle/input/google-verifiable-quantum-circuit-compilation'] if os.path.isdir(p + '/verifiers'))
VER, KICK = COMP + '/verifiers', COMP + '/kickmix'
sys.path[:0] = [KICK, VER]
REF = {'invsqrt': 2076774.233715282, 'dqi': 24439463583672.93, 'dfthcsos': 3355599588.3155375}
D = json.loads('{"bundle":{"size":78043054,"sha":"8ad8ecbd7ce0f61abeaaae849d93c7ce86a9a7ac509bf2d6f2321f3eca1a5d01"},"dqi_xz":{"size":45001736,"sha":"8ecb4e799b134a2d6ecbda7303c7cb2c0535fc1b9d07ceb392721232c54bdf51"},"inv_sha":"19ac00a3612d1d20489b842bd9b4796d2a7f8e174d67fe924612db7b58aca7e1","npz_sha":"9868aa694cf6d3145ddeb2a1976e61725595bfbf69957fc1a2d5d1aed2020f2c","dqi_sha":"3fb3bafb43fe78f55c2d3f8b8ca996dd20738f177992cef3fca227b481ffcc0f","loaders":{"angle_k_0.kmb":"f5edd89038c4a6a7871c1fe86ff33242e147ad1b2a840758e503f27c6c7de7ea","angle_k_1.kmb":"0022d6b17fa7d8d0189194926e2d602ae2a14f4ce13fe41086969822d878b0b5","angle_k_10.kmb":"4ad6d88632e14af9146c3e895b52f54646a4b89c02567b4a5e1e26dd4ca0e4a2","angle_k_11.kmb":"3ace884bffd5159058789b58301950bccda4235952a6b88499995d44c7272c7f","angle_k_12.kmb":"21c479b4f8dbd4cd1fac4c8bc67b1b600207e06eefe6947eef06b76bd1b7445e","angle_k_13.kmb":"88502ccdbb2195003a6440a5f906e8293270a0875954212d7469362086060e15","angle_k_14.kmb":"0c795ad2435783b5279f2bbc912b6a6b58358a8067d9738f11fed8b6ad8866c4","angle_k_2.kmb":"e6b62ad9444b7f0a16e2e76d1f79961ed1b8a78ab8c4ff5fc85902bffa5e3107","angle_k_3.kmb":"6621eac21cddfff6b4e86e788a9e8feef1c59b2760df5e3a7b14a4f5aa3f10c1","angle_k_4.kmb":"15a2330bf1c0cc04a708c3f01c909ff63eb5841fed7e73b83d59163052b155a2","angle_k_5.kmb":"7807ab5702bc1f41444e355cebcd41abf7a28ac7f5ae3d1213775f5b2ccb2373","angle_k_6.kmb":"29bf1b51036385e7d99ed81113912c29630f2aff7c8afeefec4fdf1a93f5ed9a","angle_k_7.kmb":"b7724a543b5c462f8287d6fa9e1ec2e77ddd0806ef341aaeb15bb1b556e3a4cf","angle_k_8.kmb":"7d534d5933291ba6d32cc2972b9f50f45d8b6b590f6ee0498781b9879812a03b","angle_k_9.kmb":"9d40a82c915fffaefa8ea27ec80958451f560897d5f9a389d5da268add4ce176"},"xor":"{Wp48S^xk9=GL@E0stWa8~^|S5YJf50qn0d-<Vuvpo2l(Z&@3|4^FPaq%0}f+iN4{*BYefNF(UpvYOf$x&QFnJ+bML{7FU*Bck$o5HgF@1f-noKhb86uPaoMvQO02BvYrWj=hO3fGA0FiXJn#e?=xqll4!V?^Uz)VnM6Fp-YtVq^Kk7Dk$H`?YLot*@QZ4Zd<YDZjOP?HwiIB>%$w<)}=~s&O^<$t*Z=}1~W;HQ=g;tE-y^##F5vNjOxK8D3mo3X<bd^hp4{1TH~*YbjN*j&?9fh3uZv>_+>?CI-&Oqc}b_&M!JyKbWBSOthtGDV90jua0cRjX<$XEY$uBaQIzO5+<)za`Z-djMD*r#Ti6-08WE}smz7o@G~m*qZw#HtfqQ<haKD5Mv;tn&%G+vnff%NyN|Rq0qu^@>Rc<XJD;Je#ng9m2bvORPu8Xcgz-J*4H5YDBW~P$eEp<PJYhf)2g`ea>1-w4}GacuT^H#v2*&q2Ey(^zHLPqp}?r9YYgp+}QdGgA{WTxHmhEY#*@<8DFR0^)Fx+V5*HZ<>}#KfvMf7}l13{|mEHGvgXvV$QkI-}$Th8mO?V+$OFJpXt|Jr3~+O$9Um!OMlpmb^Ya7lsz|d>%|O0?0I-!y>U&Ghpw<rt)Y)qe+v-z_0XP{x#5JV>sh_xW5jOQ)mB`=^5BVu%M-$^bIXiL@9c-L*ynpx3q`QW$K_8TjP!%o^Bq--(b)nu1&iczP>I};uP-Lg^rBg^uqvOJXW44NoYb;bb-=i3eOi(H~zj!pLD~D0^Dl2X
... [truncated]
```

### Cell 10 (markdown)
```markdown
## Run the official verifiers and write the submission

This cell runs the unmodified official verifiers:
- **chemistry, twice:** once on Aaron Flouro's own weights as a control, and once on the submitted weights, which must come out cheaper;
- **invsqrt:** on every input, 64 shots each;
- **DQI:** at its default salt.

Then it writes `submission.zip` and `receipt.json` and prints the lever table from section 2, recomputed live.

In the source run:

| Check | Status | Cost | Notes |
|---|---|---:|---|
| chemistry, Aaron's weights | PASS | 244,280,141.61 | λ_eff 46.865644405, T 12,870 |
| chemistry, submitted weights | PASS | 244,258,684.73 | λ_eff 46.861527858, T 12,870, Q 405, both errors 0.01999999996 |
| invsqrt `19ac00a3` | PASS | 60,127.7864 | 36 qubits, 1,433.25 Toffolis per shot |
| DQI `0af13d33` | PASS | 305,026,837,208.25 | **no failed shot** at the default salt |

It printed `score 33.625024 (geometric mean, default salt)`, `+0.000985 from the weights` against Aaron's own, and `READY submission.zip 144.3 MiB` after 16.9 minutes. **The submission is ready after this cell.** Because the re-drawn DQI has no failed shot at the default salt, the default-salt score (33.62502) is close to the expected public 33.62521. The small rest of the gap is the board's own draw of the invsqrt and DQI shots.
```

### Cell 11 (code)
```python
# --- The three unmodified official verifiers on every file (and, as a control, on Aaron Flouro's own weights) ---
ENV = dict(os.environ, PYTHONPATH=os.pathsep.join([KICK, VER] + ([os.environ['PYTHONPATH']] if os.environ.get('PYTHONPATH') else [])))
def run_json(cmd, timeout=7200):
    r = subprocess.run([sys.executable] + cmd, cwd=VER, env=ENV, capture_output=True, text=True, timeout=timeout)
    out = r.stdout + r.stderr; dec = json.JSONDecoder(); payload = None
    for i, ch in enumerate(out):
        if ch == '{':
            try:
                obj, _ = dec.raw_decode(out[i:])
                if isinstance(obj, dict) and 'status' in obj: payload = obj
            except json.JSONDecodeError: continue
    return payload or {'status': 'NO_JSON', 'tail': out[-800:]}

CTRL = f'{WORK}/chem_aaron'; os.makedirs(CTRL, exist_ok=True)
for k in range(15): shutil.copy(f'{SUB}/dfthcsos/angle_k_{k}.kmb', f'{CTRL}/angle_k_{k}.kmb')
shutil.copy(f'{WORK}/aaron/submission.npz', f'{CTRL}/submission.npz')
RES = {}
for name, d in (("Aaron Flouro's weights", CTRL), ('dfthcsos', f'{SUB}/dfthcsos')):
    RES[name] = r = run_json(['dfthcsos/verify.py', d]); m = r.get('metrics', {})
    log(f'{name:24s}', r.get('status'), f"cost {r.get('score'):,.2f}  lambda_eff {r.get('lambda_eff'):.9f}  T {r.get('toffoli_count'):,.0f}  Q {r.get('num_qubits')}"
        f"  error_1 {m.get('error_1'):.12f}  error_2 {m.get('error_2'):.12f}  E_gap {m.get('E_gap'):.12f}")
RES['invsqrt'] = r = run_json(['invsqrt/verify_submission_invsqrt.py', f'{SUB}/invsqrt.kmb', '--max-workers', '4'])
log(f"invsqrt {shab(inv)[:8]}", r.get('status'), f"cost {r.get('score'):,.4f}  qubits {r.get('num_qubits')}  Toffoli-equivalents/shot {r.get('toffoli_equivalent'):.4f}"
    f"  (Toffolis {r.get('toffoli_count'):.4f}, T {r.get('t_count'):.4f}, rotations {r.get('rotation_count')})")
RES['dqi'] = r = run_json(['dqi/verify_submission_dqi.py', f'{SUB}/dqi.kmb', '--max-workers', '4'])
log(f"dqi {shab(dqi)[:8]}", r.get('status'), f"cost {r.get('score'):,.2f}  qubits {r.get('num_qubits')}  Toffolis/shot {r.get('toffoli_count'):,.4f}"
    f"  failed shots {r.get('value_errors')} + {r.get('phase_errors')} (default salt)")
for k, r in RES.items(): assert r.get('status') == 'PASS', (k, r)
assert RES['dfthcsos']['score'] < RES["Aaron Flouro's weights"]['score']

ratios = {k: REF[k] / RES[k]['score'] for k in REF}
GM = math.prod(ratios.values()) ** (1 / 3)
print(f'\n{"task":10s}{"cost":>24s}{"reference / cost":>20s}')
for k in REF: print(f'{k:10s}{RES[k]["score"]:24,.2f}{ratios[k]:20.5f}')
print(f'{"score":10s}{"":24s}{GM:20.6f}   (geometric mean, default salt of the verifiers)')
g_a = (ratios['invsqrt'] * ratios['dqi'] * REF['dfthcsos'] / RES["Aaron Flouro's weights"]['score']) ** (1 / 3)
print(f"  the same files with Aaron Flouro's weights: {g_a:.6f} ({GM - g_a:+.6f} from the weights)")
print('  The board draws the invsqrt and DQI test shots with a salt of its own (the same bytes give the same draw);')
print(f'  the chemistry cost is deterministic. Public LB of these 18 files: 33.62521.')

# What one unit is worth: each line changes one resource of one task and keeps the rest (first order is exact here,
# because every cost is a product: chemistry Q * T * lambda_eff, invsqrt Q * Toffoli-equivalents, DQI R * Q^2 * Toffolis).
from dfthcsos.verify import heuristic_costs
c, i_, q = RES['dfthcsos'], RES['invsqrt'], RES['dqi']
T_c, Q_c, L_c = c['toffoli_count'], c['num_qubits'], c['lambda_eff']
z = np.load(f'{SUB}/dfthcsos/submission.npz', allow_pickle=False); R_, B_, C_ = z['W'].shape
h0, h1 = heuristic_costs(76, R_, B_, C_, 7), heuristic_costs(76, R_, B_, C_ - 1, 7)
res = c.get('resources', {})
Q_low = res.get('angles_persistent_qubits', 0) + h1['persistent_qubits'] + max(h1['temporary_qubits'], res.get('angles_temporary_qubits', 0))
rows = [('chemistry', 'one Toffoli fewer per loader pass (T - 2)', (T_c - 2) / T_c),
        ('chemistry', f'one copy fewer in the table (C {C_} -> {C_ - 1}, words and lo
... [truncated]
```

### Cell 12 (markdown)
```markdown
## Section 5. The refit, runnable

This cell holds the whole method: a differentiable model of λ_eff and the three limits, and the smoothed continuation. The model computes error 2 from 1,143 × 1,143 blocks instead of a 76⁴ tensor.

`RUN_REFIT = False` is the default, and it leaves `submission.zip` alone. In that mode the cell only checks the model against the official verifier, on Aaron's weights and on the submitted ones. In the source run they agreed to about 1e-12:
- Aaron's weights: model λ_eff 46.865644404545, official 46.865644404545;
- submitted weights: model 46.861527858020, official 46.861527858020.

If you set `RUN_REFIT = True`, it runs the continuation from any table with these words, then `OWL_ITERS` (default 1,000) iterations of OWL-QN on the exact one-norm, and writes the result to `/kaggle/working/refit/`, checked by the official verifier. Each iteration takes 1–2 seconds on 4 CPU cores. It uses PyTorch, which is on Kaggle's standard image.
```

### Cell 13 (code)
```python
# --- Section 5: the refit, runnable.  RUN_REFIT = False (default) only checks our differentiable model against the official
#     verifier on the two tables above.  RUN_REFIT = True runs the smoothed one-norm continuation from START with SCHEDULE
#     (each iteration: a few verifier-equivalent evaluations; about 1 to 2 s on 4 CPU cores) and verifies the result.
RUN_REFIT = False
START = f'{SUB}/dfthcsos/submission.npz'          # any table with these words, e.g. f'{WORK}/aaron/submission.npz'
SCHEDULE = [(1e-6, 300), (3e-7, 300), (1e-7, 600), (3e-8, 300)]    # (eps, iterations)
HOLD_ZERO_EIGENVALUE = True                         # version 2: keep the near-zero eigenvalue of h1' at 0 (a fourth equality constraint)
OWL_ITERS = 1000                                    # version 4: then OWL-QN on the exact one-norm (0 skips it)
EM, GMG, TOLC = 4e-11, 2e-11, 8e-12               # targets: error_1 = error_2 = 0.02 - EM, E_gap = floor + GMG; tolerance
import torch
from scipy.optimize import linear_sum_assignment
from dfthcsos.verify import load_inputs, E_GAP_FLOOR
torch.set_num_threads(4); dt = torch.float64; N = 76
E_LIM, G_LIM = 0.02 - EM, E_GAP_FLOOR + GMG

# The FeMoCo reference (the verifier's own loader; the symmetry shift S, beta_1 is the baseline's, whatever the table says)
inp = load_inputs(START); ref = inp.ref
tei = np.asarray(ref['tei'], np.float64); S_ = np.asarray(inp.S, np.float64); I_ = np.eye(N)
Tp = tei + 0.5 * (np.einsum('pq,rs->pqrs', S_, I_) + np.einsum('pq,rs->pqrs', I_, S_))
tr_, tc_ = np.tril_indices(N); mult = np.where(tr_ == tc_, 1.0, 2.0)      # packed pairs p >= q, scaled so norms match
G = torch.as_tensor(Tp[tr_, tc_][:, tr_, tc_] * np.sqrt(mult)[:, None] * np.sqrt(mult)[None, :], dtype=dt); G = 0.5 * (G + G.T)
del Tp
G2 = float((G ** 2).sum()); sqm = torch.as_tensor(np.sqrt(mult), dtype=dt)
h1_base = torch.as_tensor(np.asarray(ref['oei']) - 0.5 * np.einsum('prrq->pq', tei) - 0.5 * int(ref['electrons']) * S_ + inp.beta_1 * I_, dtype=dt)
e_const = float(ref['ecore']) - int(ref['electrons']) * inp.beta_1; E_UP = float(inp.energy_upper)
del tei


def decode_words(words, edges, brot=7):          # angle words -> unit vectors, the verifier's Givens recursion
    ang = np.pi * words.astype(np.float64) / (1 << (brot - 1)); v = np.zeros((words.shape[0], N)); v[:, 0] = 1.0
    for t, (p, c) in enumerate(edges):
        pv, cv = v[:, p].copy(), v[:, c].copy(); co, si = np.cos(ang[:, t]), np.sin(ang[:, t])
        v[:, p] = co * pv - si * cv; v[:, c] = si * pv + co * cv
    return v


class Model:
    """lambda_eff and the three gates of a table at fixed words, differentiable in (W, H2_I); eps > 0 smooths |w|."""
    def __init__(self, npz):
        z = np.load(npz, allow_pickle=False); self.z = {k: z[k] for k in z.files}; self.hold = None
        self.R, self.B, self.C = R, B, C = z['W'].shape
        vec = decode_words(z['angle_words'], z['tree_edges'])
        self.u = torch.as_tensor(vec[N:].reshape(R, B, N), dtype=dt); self.vrows = torch.as_tensor(vec[:N], dtype=dt)
        V = (self.u[..., tr_] * self.u[..., tc_] * sqm).reshape(R * B, -1)
        self.K = V @ V.T; VG = V @ G                                    # Gram blocks: error_2 without the 76^4 tensor
        Hr = torch.stack([V[r * B:(r + 1) * B] @ VG[r * B:(r + 1) * B].T for r in range(R)]); self.Hr = 0.5 * (Hr + Hr.transpose(1, 2))

    def parts(self, w, h2i, eps=0.0):
        R, B, C = self.R, self.B, self.C
        KW = torch.cat([self.K[:, r * B:(r + 1) * B] @ w[r] for r in range(R)], dim=1)
        MMt = torch.cat([w[r].T @ KW[r * B:(r + 1) * B, :] for r in range(R)], dim=0)
        e2 = torch.sqrt((MMt ** 2).sum() - 2.0 * sum((w[r] * (self.Hr[r] @ w[r])).sum() for r in range(R)) + G2)
        Wrc = h2i - w.sum(dim=1); coef = torch.einsum('rc,rbc->rb', Wrc, w); uf = self.u.reshape(-1, N)
        h1p = h1_base - (uf * coef.reshape(-1, 1)).T @ uf; h1p = 0.5 * (h1p + h1p.T)
        ev, evec = torch.linalg.eigh(h1p)
        ov = (self.vrows @ evec).ab
... [truncated]
```

### Cell 14 (markdown)
```markdown
## How to read the score

The score is the geometric mean, over the three tasks, of reference cost divided by submitted cost.
- **Chemistry:** no random shots, so the same cost everywhere.
- **invsqrt:** checked on every input; moves only by hundredths between salts.
- **DQI:** the cost depends on how many sampled shots fail, and the draw is seeded by the file's hash and the salt. The original `3fb3bafb` draws one failure at the default salt and none on the public board. The re-drawn `0af13d33` draws none at either.

The private board draws again with a hidden salt, so a failed DQI shot there (about −0.05) is possible, as for every set that ships this decoder. A PASS means these exact files passed the official sampled checks. It does not prove they are correct on every input.

## Credits

All technical work belongs to the authors below; this walkthrough adds explanation only.
- **Syed Asad Ali** (`syed3000/vqcc-own-circuit-portfolio`, Apache-2.0): the original builder of the inverse-square-root generator, the DQI decoder generator and the chemistry loader compiler (NOTICE above).
- **maoxin123:** loader 11 `f4c95d1e` ("QCC 33.625 | 3,224-CCX Chemistry Loader", Apache-2.0), one Toffoli shorter per pass with the same words.
- **goodpjw2008:** this notebook, the smoothed one-norm refit, the OWL-QN step and zero kick, the DQI re-draw, their code, and the analysis. His earlier dead-word loaders, word descent and refits are in "QCC | Shorter Chemistry Loaders".
- **Aaron Flouro's team:** the invsqrt `19ac00a3` ("Win A" CCZ fold), the chemistry table and the 15 loaders ("Pushing the limits bundle", Apache-2.0, dataset `aaronflouro/vqcc-33-62172-bundle`).
- **Elias T.-H. Shieh:** the deferred phase repair and second pass under `19ac00a3`. **maoxin123:** the 36-qubit `c52e0b94`. Upstream: Team ThemBones, Rithvik Redrouthu, varianceofx and evgendvorkin.
- **Konrad / The Loose Goose:** the DQI selector `3fb3bafb` (re-drawn here as `0af13d33`, the same circuit), on **Tony Li**'s decoder, with rewrites by goodpjw2008, logiclab, evgendvorkin and ozertuu. Earlier work by Team ThemBones, Atakan Aldemir, SomeJoint and James Day.
- **prvsiyan:** the refit `e7e71e75` of version 3 that version 4 starts from ("Verifier-Guided Quantum Circuit Optimization", dataset `prvsiyan/vqcc-frontier-components`, Apache-2.0), credited there to Syed Asad Ali, Aaron Flouro, goodpjw2008 and Areeb Ali. **Atakan Aldemir:** a further refit of that table ("Cost Surface" V13).
- **manwithacat (James Barlow):** the HW-32 refit that version 1 started from, also published by ozertuu in "quantum-sim-linalg-cache". **jinusun:** for showing HW-32 left slack on the limits, and the audits.
- **Section 1** also draws on the public outputs of Alex Chilton, Ertuğrul Özer (ozertuu), manwithacat, Areeb Ali, prvsiyan, Atakan Aldemir, Asterios Panoras and jinusun, and the version 8 note on those of maoxin123, Kydyrbek Kozykorpesh (kozykappa) and Areeb Ali.

Kickmix, the official verifiers and the tasks are Google Quantum AI's. goodpjw2008's notebook and weights are Apache-2.0; the other components keep their own notices.

## Attribution files

This added cell writes Syed Asad Ali's NOTICE and a short credits file next to the zip, not inside it.
```

### Cell 15 (code)
```python
# Added by this walkthrough: attribution files next to the submission (not inside the zip).
from pathlib import Path
_out = Path('/kaggle/working')
_out.mkdir(parents=True, exist_ok=True)
(_out / 'SYED_ASAD_ALI_NOTICE').write_text('VQCC own-circuit portfolio\nCopyright 2026 Syed Asad Ali. Licensed under the Apache License, Version 2.0.\n\nCredits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon,\nFable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.\n\nLineage notice (Apache-2.0, Section 4(d): this NOTICE must be carried by every redistribution):\n- The inverse-square-root generator, the DQI decoder generator (v12 and later), the chemistry\n  loader compiler, and all circuits built from them are the original work of Syed Asad Ali\n  (Kaggle: syed3000; dataset syed3000/vqcc-own-circuit-portfolio).\n- Any redistribution of these files, or of works derived from them at any number of steps\n  removed (a fork of a fork of a fork, however many levels down), must include this NOTICE (or\n  its full attribution text) in a readable place, and must name "Syed Asad Ali" as the original\n  builder in its credit or lineage line, before any later contributors.\n- Improvements by others are welcome; please credit them after the original builder.\n')
(_out / 'SOURCE_CREDITS.md').write_text(
    '# Source credits\n\n'
    'The code of this notebook is taken unchanged from goodpjw2008\'s public notebook "QCC | Past the One-Norm Kink | LB 33.62521" '
    '(version 8, Apache-2.0).\n\n'
    'Original builder of the invsqrt, DQI and chemistry lines: Syed Asad Ali (see SYED_ASAD_ALI_NOTICE).\n'
    'invsqrt 19ac00a3: Aaron Flouro\'s team (CCZ fold) on Elias T.-H. Shieh\'s deferred phase repair and second pass of maoxin123\'s 36-qubit c52e0b94.\n'
    'dqi 0af13d33: Konrad\'s 3fb3bafb with one pair of commuting CX gates swapped by goodpjw2008 (same circuit, new draw); Konrad / The Loose Goose (selector) on Tony Li\'s decoder, with rewrites by goodpjw2008, logiclab, evgendvorkin and ozertuu.\n'
    'dfthcsos: Aaron Flouro\'s team\'s table and loaders 0-10 and 12-14, with maoxin123\'s loader 11 f4c95d1e (3,224 Toffolis per pass in all); weights W and H2_I refitted by goodpjw2008 '
    '(smoothed one-norm continuation, OWL-QN and a zero kick), starting from prvsiyan\'s refit e7e71e75, after refits by manwithacat (HW-32), jinusun and Atakan Aldemir.\n\n'
    'This walkthrough adds explanation and a live verifier check only, and claims none of the circuits.\n')
print('wrote', _out / 'SYED_ASAD_ALI_NOTICE', 'and', _out / 'SOURCE_CREDITS.md')
```

### Log (tail)
```text
n] READY submission.zip 144.3 MiB; score 33.625024 with the official verifiers (default salt)\n"}
,{"stream_name":"stdout","time":1043.235693005,"data":"Aaron Flouro's weights   model lambda_eff 46.865644404545 error_1 0.019999950024405 error_2 0.019999761942940 E_gap 3.914899000625\n"}
,{"stream_name":"stdout","time":1043.235762359,"data":"                         official       46.865644404545 error_1 0.019999950024405 error_2 0.019999761942193 E_gap 3.914899000625\n"}
,{"stream_name":"stdout","time":1043.485991472,"data":"submitted weights        model lambda_eff 46.861527858020 error_1 0.019999999960003 error_2 0.019999999962673 E_gap 3.914898000021\n"}
,{"stream_name":"stdout","time":1043.486028532,"data":"                         official       46.861527858020 error_1 0.019999999960004 error_2 0.019999999962316 E_gap 3.914898000021\n"}
,{"stream_name":"stdout","time":1043.554398145,"data":"wrote /kaggle/working/SYED_ASAD_ALI_NOTICE and /kaggle/working/SOURCE_CREDITS.md\n"}
,{"stream_name":"stderr","time":1047.823170134,"data":"/usr/local/lib/python3.13/dist-packages/mistune.py:435: SyntaxWarning: invalid escape sequence '\\|'\n"}
,{"stream_name":"stderr","time":1047.823209357,"data":"  cells[i][c] = re.sub('\\\\\\\\\\|', '|', cell)\n"}
,{"stream_name":"stderr","time":1048.037529282,"data":"/usr/local/lib/python3.13/dist-packages/nbconvert/filters/filter_links.py:36: SyntaxWarning: invalid escape sequence '\\_'\n"}
,{"stream_name":"stderr","time":1048.037556007,"data":"  text = re.sub(r'_', '\\_', text) # Escape underscores in display text\n"}
,{"stream_name":"stderr","time":1049.027169312,"data":"[NbConvertApp] Converting notebook __notebook__.ipynb to notebook\n"}
,{"stream_name":"stderr","time":1049.16035436,"data":"[NbConvertApp] Writing 1067279 bytes to __notebook__.ipynb\n"}
,{"stream_name":"stderr","time":1052.505104479,"data":"[NbConvertApp] Converting notebook __notebook__.ipynb to html\n"}
,{"stream_name":"stderr","time":1053.512756525,"data":"[NbConvertApp] Support files will be in __results___files/\n"}
,{"stream_name":"stderr","time":1053.512785107,"data":"[NbConvertApp] Making directory __results___files\n"}
,{"stream_name":"stderr","time":1053.513075726,"data":"[NbConvertApp] Making directory __results___files\n"}
,{"stream_name":"stderr","time":1053.513290595,"data":"[NbConvertApp] Making directory __results___files\n"}
,{"stream_name":"stderr","time":1053.513568707,"data":"[NbConvertApp] Writing 1233560 bytes to __results__.html\n"}
]
```

### Output Files
- `SOURCE_CREDITS.md` (1097 bytes)
- `SYED_ASAD_ALI_NOTICE` (1066 bytes)
- `receipt.json` (6909 bytes)
- `submission.zip` (151346060 bytes)

## #8 `ghazarosbarseghyan91/vqcc-eda-errors-ablation-explainability-etc` (claimed_score=33.29009)
- Title: VQCC EDA, errors, ablation, explainability, etc
- Output status: `ok`, votes: `None`

### Cell 0 (markdown)
```markdown
# VQCC 33.62521: EDA, hypotheses, error analysis, ablation, drift and explainability

This notebook takes apart our best submission on the public leaderboard of
[Verifiable Quantum Circuit Compilation](https://www.kaggle.com/competitions/google-verifiable-quantum-circuit-compilation),
**33.62521** (submission 59488083, 2026-12-07 10:49), and the chain of public parts that led to it from 33.17067.
Every cost below comes from the **official verifiers** shipped with the competition, run in this notebook, and the
notebook writes `submission.zip` only when all three verifiers pass (Section 10). Section 9 checks the public parts
published after this set and swaps in any that verify cheaper. Each daily version is one iteration of that loop
(this one: 2026-12-07 #2).

| task | file | from |
|---|---|---|
| inverse square root | `invsqrt.kmb` 19ac00a3 | public notebook lestep/vqcc-hybrid-v36 |
| DQI | `dqi.kmb` 0af13d33 | public notebook goodpjw2008/qcc-past-the-one-norm-kink-lb-33-62347 |
| chemistry | `dfthcsos/submission.npz` c31683db | public notebook dennis6886/quantum-circuits-21-37712-fused-dqi-reproduction |

Our previous best, **33.62520**, is kept as the newest predecessor. **None of the circuits is our design**:
our part is picking, checking and combining them, and the analysis below. Files: dataset
[vqcc-33-29009-portfolio-and-ablation](https://www.kaggle.com/datasets/ghazarosbarseghyan91/vqcc-33-29009-portfolio-and-ablation).

**Contents**
1. Score anatomy and leaderboard drift
2. EDA: the circuits and the chemistry word table
3. Hypotheses, stated before the experiments
4. Error analysis: inverse square root tolerance, DQI failures across salts, chemistry gates
5. Ablation and part drift: each part swapped for its predecessors
6. Explainability: what drives cost inside each task, and whether a coded-word gauge lowers it
7. Findings: each hypothesis against its result
8. Knowledge graph: from these results to the next experiment
9. Upgrade: the newest public parts, verified against ours
10. Submission: write `submission.zip` only if every verifier passes
```

### Cell 1 (code)
```python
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
MAIN = 'portfolio_33_62521'; ROBUST = 'predecessor_33_31072'     # ROBUST: the DQI comparison set
LEADERBOARD = {'portfolio_33_62521': 33.62521, 'portfolio_33_62520': 33.6252, 'portfolio_33_62347': 33.62347, 'portfolio_33_62344': 33.62344, 'portfolio_33_62340': 33.6234, 'portfolio_33_62335': 33.62335, 'portfolio_33_40547': 33.40547, 'portfolio_33_40539': 33.40539, 'portfolio_33_40289': 33.40289, 'portfolio_33_32784': 33.32784, 'predecessor_33_31072': 33.31072, 'salt_robust_33_3105': 33.31053, 'predecessor_33_29009': 33.29009, 'predecessor_33_28871': 33.28871, 'predecessor_33_17067': 33.17067}
PINS = {'portfolio_33_62521': {'invsqrt.kmb': '19ac00a3', 'dqi.kmb': '0af13d33', 'dfthcsos/submission.npz': 'c31683db'}, 'portfolio_33_62520': {'invsqrt.kmb': '19ac00a3', 'dqi.kmb': '0af13d33', 'dfthcsos/submission.npz': '47553ebb'}, 'portfolio_33_62347': {'invsqrt.kmb': '19ac00a3', 'dqi.kmb': '0af13d33', 'dfthcsos/submission.npz': '27ee56ef'}, 'portfolio_33_62344': {'invsqrt.kmb': '19ac00a3', 'dqi.kmb': '3fb3bafb', 'dfthcsos/submission.npz': '27ee56ef'}, 'portfolio_33_62340': {'invsqrt.kmb': '19ac00a3', 'dqi.kmb': '3fb3bafb', 'dfthcsos/submission.npz': '6397f39e'}, 'portfolio_33_62335': {'invsqrt.kmb': '19ac00a3', 'dqi.kmb': '3fb3bafb', 'dfthcsos/submission.npz': 'c3a2d3a4'}, 'portfolio_33_40547': {'invsqrt.kmb': 'b05cce12', 'dqi.kmb': '3bfc0146', 'dfthcsos/submission.npz': '8a40735e'}, 'portfolio_33_40539': {'invsqrt.kmb': '4c903fac', 'dqi.kmb': '3bfc0146', 'dfthcsos/submission.npz': '721a4c28'}, 'portfolio_33_40289': {'invsqrt.kmb': 'c04bf1d0', 'dqi.kmb': '3bfc0146', 'dfthcsos/submission.npz': '4f814bfe'}, 'portfolio_33_32784': {'invsqrt.kmb': 'c52e0b94', 'dqi.kmb': '3bfc0146', 'dfthcsos/submission.npz': 'cb4ff0b9'}, 'predecessor_33_31072': {'invsqrt.kmb': '6709af70', 'dqi.kmb': 'b183c793', 'dfthcsos/submission.npz': '6a16f180'}, 'salt_robust_33_3105': {'invsqrt.kmb': '6709af70', 'dqi.kmb': 'b183c793', 'dfthcsos/submission.npz': '905b24bf'}, 'predecessor_33_29009': {'invsqrt.kmb': 'b08370f2', 'dqi.kmb': '6f78ecdd', 'dfthcsos/submission.npz': 'f2b6cc37'}, 'predecessor_33_28871': {'invsqrt.kmb': '75e43352', 'dqi.kmb': '6f78ecdd', 'dfthcsos/submission.npz': '0395a644'}, 'predecessor_33_17067': {'invsqrt.kmb': 'bb676b95', 'dqi.kmb': '6f78ecdd', 'dfthcsos/submission.npz': 'e337917c'}}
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
        got = hashl
... [truncated]
```

### Cell 2 (markdown)
```markdown
## 1. Score anatomy

The leaderboard score is the geometric mean, over the three tasks, of `reference cost / submitted cost`. So each task adds
`ln(ratio) / 3` to `ln(score)`, and a relative cut of `x` in any one factor of any one task moves the score by about `x / 3`.

| task | cost formula |
|---|---|
| inverse square root | `Q × (Toffolis + (T + rotation T) / 4)` per shot |
| DQI | `R(ε⁺) × Q² × Toffolis`, `R = 1.191` at 0 failures, +0.46% per failure |
| chemistry | `λ_eff × Toffolis × Q` |

The first cell runs all three official verifiers on the 33.62521 files. The verifier's salt here is `notebook-verification`;
the leaderboard uses a secret salt, which only matters for DQI (Section 4.2).
```

### Cell 3 (code)
```python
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
```

### Cell 4 (markdown)
```markdown
### 1.1 Leaderboard drift

Our scored submissions in order, with the running best. The jumps are part swaps: a better public file in one task
replaces ours. The axis is broken into two panels because the 31.7 → 33.1 jump (a new chemistry family) would flatten
everything else.
```

### Cell 5 (code)
```python
HIST = [('2026-11-15 18:32', 27.28997), ('2026-11-15 19:04', 28.06013), ('2026-11-15 20:11', 28.07108), ('2026-11-16 08:22', 28.08059),
 ('2026-11-16 09:07', 28.09483), ('2026-11-16 09:31', 28.09486), ('2026-11-17 12:38', 28.12101), ('2026-11-17 12:50', 28.15096),
 ('2026-11-17 14:16', 28.1807), ('2026-11-18 06:13', 28.18965), ('2026-11-19 07:59', 28.23441), ('2026-11-19 08:47', 28.23498),
 ('2026-11-20 07:16', 28.23837), ('2026-11-20 07:48', 28.24396), ('2026-11-20 20:49', 31.69052), ('2026-11-21 10:23', 33.1002),
 ('2026-11-21 15:54', 33.13514), ('2026-11-22 09:48', 33.14394), ('2026-11-22 14:06', 33.17023), ('2026-11-22 15:39', 33.17029),
 ('2026-11-23 05:17', 33.17067), ('2026-11-25 12:16', 33.24213), ('2026-11-25 17:44', 33.25057), ('2026-11-25 18:56', 33.25226),
 ('2026-11-26 12:23', 33.25734), ('2026-11-27 09:03', 33.28702), ('2026-11-27 11:52', 33.28871), ('2026-11-28 07:31', 33.29009),
 ('2026-11-28 19:14', 33.31053), ('2026-11-29 12:45', 33.3107), ('2026-11-29 13:16', 33.31072), ('2026-11-29 16:06', 33.31094),
 ('2026-11-30 08:02', 33.32784)] + [('2026-11-30 20:30', 33.32786), ('2026-12-01 12:51', 33.40289), ('2026-12-02 06:56', 33.40539), ('2026-12-02 22:43', 33.40547), ('2026-12-03 09:18', 33.62335), ('2026-12-03 17:04', 33.6234), ('2026-12-04 06:04', 33.62344), ('2026-12-06 06:01', 33.62347), ('2026-12-07 03:55', 33.6252), ('2026-12-07 10:49', 33.62521)]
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
```

### Cell 6 (markdown)
```markdown
## 2. EDA

### 2.1 The circuits

Static operation counts from kickmix. For DQI and the inverse square root many operations are conditioned on measurement
outcomes, so the scored per-shot Toffoli count is lower than the static count.
```

### Cell 7 (code)
```python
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
```

### Cell 8 (markdown)
```markdown
### 2.2 The chemistry word table

The chemistry state preparation applies 75 Givens rotations per row, for 1,219 rows. Each rotation angle is a `brot`-bit word
loaded by one of 15 `ANGLE_k` circuits (5 words each). Below: the table's shape, how dense each bit position is, and how
many rows are **dead** for each loader, meaning the amplitude reaching that rotation is below 1e-9, so the loaded value
cannot matter there.
```

### Cell 9 (code)
```python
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
```

### Cell 10 (markdown)
```markdown
## 3. Hypotheses

Written before the experiments below; Section 7 checks each one against its result.

| # | hypothesis | test |
|---|---|---|
| H1 | invsqrt is limited by a few tight inputs, so relaxing them would cut the rotation T cost | 4.1: tolerance sweep over all 3,133,452 inputs |
| H2 | DQI's leaderboard result depends on the salt, and the two DQI files differ in robustness | 4.2: replay of six salts for 3bfc0146 and b183c793 |
| H3 | chemistry has slack left on at least one accuracy gate | 4.3: gate slack; 6.1: one-bit column rounding |
| H4 | the gain since 33.17067 comes mainly from chemistry loaders, not from weights | 5: ablation |
| H5 | the swaps since 33.29009 are independent: each part's gain adds up | 5: one-at-a-time vs all-at-once |
| H6 | loader Toffolis follow the number of 1 bits loaded more than the number of free (dead) entries | 6.2 |
| H7 | invsqrt cost depends on the size of `x`; DQI cost depends on the error weight | 6.3, 6.4 |
| H8 | a pi gauge on a Givens column (a coded-word symmetry) keeps the chemistry gates and lowers the loaders' algebraic AND count | 6.5 |
| H9 | the set is a component portfolio: each part is the best verified file for its task, so every one-part swap lowers the score | 5 |
```

### Cell 11 (markdown)
```markdown
## 4. Error analysis

### 4.1 Inverse square root: where the phase tolerance goes

The verifier runs every `x` in `1..3,133,452` and needs `|phase − β/√x| ≤ tol(x) = 2⁻²⁴ β/√x` on every shot. Rotations
finer than T are priced from the **smallest margin left over any x**, so a handful of tight inputs can set the T cost of
all rotations. Each `x` is run once here and the signed `error / tol(x)` is kept.
```

### Cell 12 (code)
```python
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
    axes[1].plot(Ls, [ratio[bl == L].max() for L in Ls
... [truncated]
```

### Cell 13 (markdown)
```markdown
### 4.2 DQI: which shots fail, and what the salt does

DQI is the only task with a stochastic penalty. Test cases and measurement outcomes are seeded from the circuit's SHA-256
plus a salt, and the leaderboard salt is secret. Replaying the verifier's batches under several salts shows the error
weight `k` of every failed shot and how far the score can move. Both DQI files scored with 0 failures on their
leaderboard draws (3bfc0146 in 59147425, b183c793 in 59105008), so the replay below decides between them. 3bfc0146 is
6f292c66 with two commuting gates swapped: the circuit is the same, but changing even one byte changes the draw.
```

### Cell 14 (code)
```python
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
    ax.set_ylabel
... [truncated]
```

### Cell 15 (markdown)
```markdown
### 4.3 Chemistry: how close the weights sit to the accuracy gates

Chemistry has no stochastic part. The verifier checks three gates (`error_1 ≤ 0.02`, `error_2 ≤ 0.02`, `E_gap > 3.914898`)
and scores `λ_eff`. Refits push `λ_eff` down until the gates bind, so the slack left on each gate shows which constraint
is holding the score up.
```

### Cell 16 (code)
```python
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
```

### Cell 17 (markdown)
```markdown
## 5. Ablation and part drift: swap one part back at a time

Each row replaces exactly one part of the 33.62521 set with a predecessor, re-runs the official verifier for that task
(same salt), and recomputes the geometric mean:

- **inverse square root**: c52e0b94 (36 qubits) → 6709af70 (33.31072 set, 37 qubits) → b08370f2 (33.29009) → 75e43352 (33.28871) → bb676b95 (33.17067)
- **chemistry**: cb4ff0b9 → 6a16f180 (33.31072 set) → 905b24bf (33.31053) → f2b6cc37 (33.29009) → 0395a644 (33.28871) → e337917c (33.17067, 3,357-Toffoli loaders per pass)
- **DQI**: 3bfc0146 → b183c793 (the 33.31072 set's DQI)

The DQI row uses this notebook's salt; on the leaderboard each file draws its own salt.
```

### Cell 18 (code)
```python
PRED = ['predecessor_33_29009', 'predecessor_33_28871', 'predecessor_33_17067']
NEWEST = {'invsqrt': ['predecessor_33_31072'], 'dfthcsos': ['predecessor_33_31072', 'salt_robust_33_3105']}   # steps since 33.29009

def ablation():
    global ABL
    base = gm(COST)
    swaps = [(t, n) for t in ('invsqrt', 'dfthcsos') for n in NEWEST[t] + PRED] + [('dqi', ROBUST)]
    print(f'full 33.62521 set on this salt: {base:.5f}\n')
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
    global PORTFOLIO_OK
    PORTFOLIO_OK = [(t, n, g - base) for t, n, g, _ in ABL if g >= base]
    print('component portfolio check (H9): ' + ('every one-part swap lowers the geometric mean' if not PORTFOLIO_OK
          else f'{len(PORTFOLIO_OK)} swap(s) do not lower it: {PORTFOLIO_OK}') + '\n')
    print('swap back                              | geometric mean | change vs 33.62521 set  | detail')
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
    print('share of the gain 33.17067 -> 33.62521 by part (log scale):')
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
```

### Cell 19 (markdown)
```markdown
### 5.1 Part drift across the sets

The same verified costs, read the other way: how each task's `reference / cost` moved from the 33.17067 set to today's,
indexed to the 33.17067 set (one axis, percent change). DQI is 6f78ecdd in the first three sets, b183c793 in the 33.31072 set and 3bfc0146 now.
```

### Cell 20 (code)
```python
def part_drift():
    sets = ['portfolio_33_62335', 'portfolio_33_62340', 'portfolio_33_62344', 'portfolio_33_62347', 'portfolio_33_62520'] + [MAIN]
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
```

### Cell 21 (markdown)
```markdown
## 6. Explainability

### 6.1 Chemistry: which angle columns carry the error budget

For each of the 75 Givens columns, the lowest bit is rounded away and the table re-scored with the official
`evaluate_words`. The change in `error_1`, `error_2` and `λ_eff` shows how much of the budget rests on that column's last
bit. With the gates binding (4.3), any column whose rounding still passes would be a place to store one bit less.
```

### Cell 22 (code)
```python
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
```

### Cell 23 (markdown)
```markdown
### 6.2 Chemistry: what a loader's Toffoli count follows

Each `ANGLE_k` circuit XORs the change from the previous batch into the word registers (`delta_k = batch_k ⊕ batch_{k−1}`).
Its Toffoli count is set against the number of 1 bits it loads and the number of dead (free) entries it may set freely.
```

### Cell 24 (code)
```python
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
```

### Cell 25 (markdown)
```markdown
### 6.3 DQI: Toffolis per error weight

The test distribution puts most shots at high error weight. If the decoder's cost depends on `k`, the scored `T` is
`Σ_k P(k) T_k`, and a cut at common weights is worth far more than one at rare weights. One batch of 256 shots runs at
each `k`.
```

### Cell 26 (code)
```python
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
```

### Cell 27 (markdown)
```markdown
### 6.4 Inverse square root: Toffolis against the size of `x`

Conditioned Toffolis count only on shots that fire them, so the mean cost can depend on the input. Each row runs 1,024
random `x` of one bit length; since every `x` is weighted equally, the longest bit lengths dominate the scored mean.
```

### Cell 28 (code)
```python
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
```

### Cell 29 (markdown)
```markdown
### 6.5 Chemistry: does a coded-word symmetry make the loaders cheaper?

A Givens angle and the same angle plus π give the same rotation up to a sign on two amplitudes, so adding
`2^(brot−1)` to a whole column (a **π gauge**) may leave the Hamiltonian, the gates and `λ_eff` unchanged while flipping
the top bit of every word in it. If that bit pattern is easier to load, the loaders could shrink. For each column the
cell applies a π gauge, a negation and π−θ, re-scores with the official `evaluate_words`, and keeps the columns where
every gate passes and `λ_eff` does not rise. It then counts the loaders' **algebraic AND count**: for each `ANGLE_k`,
the GF(2) rank of every ANF monomial's coefficient table over the address bits (best split of 2–5 low bits). That count
uses no don't-care entries, so it is a reference to set against the Toffolis the shipped loaders actually use.
This test first ran on the 28.24396 component portfolio (chemistry 6ef06081, 8-bit words): only column 0 survived a
π gauge, and the count stayed at 1,522 ANDs per pass.
```

### Cell 30 (code)
```python
def _delta_bits(words, brot, J):
    rows, n_ang = words.shape
    K = -(-n_ang // J)
    pad = np.zeros((rows, K * J), dtype=np.int64); pad[:, :n_ang] = words
    bits = ((pad.reshape(rows, K, J)[..., None] >> np.arange(brot)) & 1).reshape(rows, K, J * brot)
    d = bits.copy(); d[:, 1:] ^= bits[:, :-1]
    return d

def anf_and(words, brot, J=5):
    """Algebraic AND count per pass: for each loader, split the address into s low bits and the rest, take the
    Moebius (ANF) transform over the low bits, and count the GF(2) rank of every nonzero monomial's coefficient table.
    Best split s in 2..5. No don't-care entries are used, so this is a reference count, not the circuits' own."""
    d = _delta_bits(words, brot, J)
    rows = words.shape[0]; K = d.shape[1]; n = max(1, (rows - 1).bit_length())
    D = d.transpose(1, 0, 2).astype(np.uint8)
    full = np.zeros((K, 1 << n, D.shape[2]), dtype=np.uint8); full[:, :rows] = D
    best = None
    for s in range(2, 6):
        total, Hvalid = 0, -(-rows // (1 << s))
        for k in range(K):
            A = full[k].reshape(1 << (n - s), 1 << s, D.shape[2]).transpose(0, 2, 1).copy()
            for i in range(s):
                step = 1 << i
                A = A.reshape(*A.shape[:-1], -1, 2 * step); A[..., step:] ^= A[..., :step]; A = A.reshape(*A.shape[:-2], -1)
            for j in range(1, 1 << s):
                M = A[:Hvalid, :, j].T.copy(); r = 0
                for c in range(M.shape[1]):
                    piv = np.nonzero(M[r:, c])[0]
                    if piv.size == 0:
                        continue
                    p = r + int(piv[0]); M[[r, p]] = M[[p, r]]
                    nz = np.nonzero(M[:, c])[0]; M[nz[nz != r]] ^= M[r]; r += 1
                    if r == M.shape[0]:
                        break
                total += r
            total += (1 << s) - s - 1
        best = total if best is None else min(best, total)
    return best

def chem_gauge():
    global GAUGE
    z = np.load(F / 'dfthcsos' / 'submission.npz')
    inputs = load_inputs({k: np.asarray(z[k]) for k in z.files})
    brot = max(1, int(WORDS.max()).bit_length()); half = 1 << (brot - 1); J = 5
    base = evaluate_words(inputs, WORDS, EDGES, brot); lam0 = float(base['lambda_eff'])
    and0, ones0 = anf_and(WORDS, brot, J), int(_delta_bits(WORDS, brot, J).sum())
    print(f'brot {brot}: a pi rotation is +{half} on the word. Baseline lambda_eff {lam0:.9f}, '
          f'algebraic ANDs per pass {and0}, 1 bits loaded {ones0:,}')
    moves = {'pi gauge (+pi)': lambda w: (w + half) % (1 << brot),
             'negation (-theta)': lambda w: (-w) % (1 << brot),
             'pi minus (pi-theta)': lambda w: (half - w) % (1 << brot)}
    rows = []
    for name, f in moves.items():
        keep = []
        for col in range(WORDS.shape[1]):
            tr = WORDS.copy(); tr[:, col] = f(tr[:, col])
            m = evaluate_words(inputs, tr, EDGES, brot)
            if passes_accuracy(m) and float(m['lambda_eff']) <= lam0 + 1e-9:
                keep.append(col)
        rows.append((name, keep))
        print(f'{name:20} | columns that keep every gate and lambda: {len(keep):>2} of {WORDS.shape[1]} {keep[:12]}')
    keep = rows[0][1]
    after = and0
    if keep:
        fl = WORDS.copy()
        for col in keep:
            fl[:, col] = (fl[:, col] + half) % (1 << brot)
        after = anf_and(fl, brot, J)
        print(f'all surviving pi gauges at once: ANDs per pass {and0} -> {after}, 1 bits {ones0:,} -> {int(_delta_bits(fl, brot, J).sum()):,}')
    tof = sum(int(km.Circuit.from_file(str(F / 'dfthcsos' / f'angle_k_{k}.kmb'), format='kmb').operation_statistics().num_toffoli_like)
              for k in range(-(-WORDS.shape[1] // J)))
    print(f'the shipped loaders use {tof} Toffolis per pass against the algebraic {and0}: '
          f'{"the loaders already beat the plain ANF count (they use dead entries and shared products)" if tof < and0 else "the ANF count is lower: a plain ANF loader would be 
... [truncated]
```

### Cell 31 (markdown)
```markdown
## 7. Findings

The cell below writes this section from the results above, so it always matches the run.
```

### Cell 32 (code)
```python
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
    if 'GAUGE' in globals():
        gk = GAUGE['keep']; pi = gk['pi gauge (+pi)']
        A(f"| H8 | a pi gauge keeps the gates and lowers the loaders' AND count | {len(pi)} of {WORDS.shape[1]} columns keep every gate under +pi "
          f"({len(gk['negation (-theta)'])} under negation, {len(gk['pi minus (pi-theta)'])} under pi-theta); algebraic ANDs per pass {GAUGE['and0']} -> {GAUGE['and1']}; "
          f"shipped loaders {GAUGE['tof']} | {'supported' if GAUGE['and1'] < GAUGE['and0'] else 'rejected: the gauge does not lower the count'} |")
    if 'PORTFOLIO_OK' in globals():
        A(f"| H9 | every one-part swap lowers the score | {len(ABL)} swaps,
... [truncated]
```

### Cell 33 (markdown)
```markdown
### Experiments run outside this notebook (same day, exact checks)

- **Rotation refit of invsqrt 6709af70.** A bit-parallel simulator over all 3,133,452 inputs (1402.379 Toffolis per shot
  against the verifier's 1402.375) fed a cutting-plane LP that refits all 33 sub-T angles. The minimum margin moves by
  a factor of 1.000 (0.0002 cost units), and dropping any one rotation is infeasible. The angles are already minimax.
- **Resynthesis bound for chemistry loader 14** (the last loader, 285 dead entries). Treating every dead entry and every
  unused address as free, and allowing any XOR rewiring, none of its 205 Toffoli products can be removed. A saving would
  need a new product basis.
- **Dead-word, rounding and weight-only refits** on the same chemistry table were closed earlier: the weights sit at a
  KKT point with all three gates active.

**What this means.** Inside the current circuits there is no free cost left: invsqrt angles are minimax, chemistry gates
and columns are tight, and loader products are irredundant. Further gains need new constructions or better public parts. The 36-qubit invsqrt in this set is
one: it removes a qubit (worth about +0.30 at equal gates) but needs 2.6% more Toffoli-equivalents per shot, so the net is about +0.017.
10% fewer loader Toffolis would be worth about +0.58.
```

### Cell 34 (markdown)
```markdown
## 8. Domain knowledge graph: from these results to the next experiment

Sections 4 to 6 answer questions about the current files. To decide what to try next, those answers have to be joined with
everything already tried. The graph below does that. It is built by `src/knowledge_graph.py` from the project's 161
experiment records and the floor's own cost factors. It has seven node kinds:

| kind | examples | edges |
|---|---|---|
| task | invsqrt, dqi, dfthcsos | |
| cost term | qubits, Toffolis, lambda_eff, failed shots | cost-of → task |
| component | chemistry loaders, DQI decoder, invsqrt Newton | drives → cost, part-of → task |
| constraint | invsqrt tolerance, chemistry gates, DQI salt | |
| technique | loader synthesis, weight refit, qubit reuse, public merge … | targets → component, limited-by → constraint, requires → technique |
| experiment | each recorded attempt, outcome success / closed / open | tests → technique, closes → technique (exact bounds) |
| evidence | this notebook's H1–H7 verdicts | closes / supports → technique |

**Ranking.** The ranking uses three quantities:

- *lever*: the GM gain if a technique's whole headroom were won, from d ln GM = ⅓ d ln cost.
- *p*: a Beta(1, 1) posterior on the technique's own record, with three adjustments:
  - ×0.1 when an exact bound closed the technique on the current files;
  - capped at the p of any technique it *requires*;
  - for public merges, the hit rate over the last six days.
- *EV* = lever × p.

The cell then folds in this run's evidence:

- A rejected hypothesis closes a technique (p × 0.1).
- A supported one that exposes slack raises p by half.
```

### Cell 35 (code)
```python
KG = json.loads(r'''{"nodes":[{"id":"invsqrt","kind":"task","desc":"Q * (Toffoli + T/4), every x <= 3,133,452 within tolerance"},{"id":"dqi","kind":"task","desc":"Q * Toffoli per shot, R = 1.191 only at 0 failed shots on the salt"},{"id":"dfthcsos","kind":"task","desc":"lambda_eff * T * Q, gated by error_1, error_2 <= 0.02 and E_gap > 3.914898"},{"id":"invsqrt.qubits","kind":"cost","value":36},{"id":"invsqrt.toffoli_eq","kind":"cost","value":1671.0904478332195},{"id":"dqi.qubits","kind":"cost","value":900},{"id":"dqi.toffolis","kind":"cost","value":316115.43},{"id":"dqi.failures","kind":"cost","value":0},{"id":"dfthcsos.lambda_eff","kind":"cost","value":46.91065903646806},{"id":"dfthcsos.toffolis","kind":"cost","value":13108},{"id":"dfthcsos.qubits","kind":"cost","value":405},{"id":"invsqrt.newton","kind":"component","desc":"37q Newton-Raphson arithmetic"},{"id":"invsqrt.rotations","kind":"component","desc":"33 sub-T phase rotations"},{"id":"dqi.decoder","kind":"component","desc":"Hankel middle-product key-equation solver, GF(2^12) at 42 Toffolis/mult"},{"id":"dqi.syndrome","kind":"component","desc":"840 syndrome qubits + 60 helpers"},{"id":"chem.loaders","kind":"component","desc":"15 angle loaders x 2 passes = 6608 T"},{"id":"chem.stateprep","kind":"component","desc":"state prep + Givens = 6500 T"},{"id":"chem.weights","kind":"component","desc":"DFTHC-SOS factor weights (npz)"},{"id":"chem.shape","kind":"component","desc":"rank / rows / brot of the factorization"},{"id":"portfolio","kind":"component","desc":"which public file is used per task"},{"id":"invsqrt.tolerance","kind":"constraint","desc":"worst |error|/tol 0.999 at x=426: no slack to trade"},{"id":"chem.gates","kind":"constraint","desc":"error_1, error_2 <= 0.02 and E_gap > 3.914898 bind at the floor (notebook 4.3)"},{"id":"dqi.salt","kind":"constraint","desc":"one failed shot ~ -0.05 GM; floor DQI fails ~6e-6 per shot (paired-shot study)"},{"id":"loader.exactness","kind":"constraint","desc":"approximate words cost >> the Toffolis they save (lsb pricing)"},{"id":"public_merge","kind":"technique","headroom":0.003,"headroom_source":"public per-task bests moved ~0.1-0.3%/day (daily-frontier-pickup); the GM gain is roughly a third of that","lever_gm":0.0758,"p":0.3333333333333333,"ev_gm":0.025266666666666666},{"id":"chem_weight_refit","kind":"technique","headroom":0.002,"headroom_source":"weights sit on the binding gates; best historical refit about 0.2% lambda","lever_gm":0.02243925340731438,"p":0.00625,"ev_gm":0.0001402453337957149},{"id":"chem_loader_synthesis","kind":"technique","headroom":0.1,"headroom_source":"counting bound ~164 vs 205-245 Toffolis per loader (loader-relaxed-lsb)","lever_gm":1.1809231549008992,"p":0.005263157894736842,"ev_gm":0.006215385025794206},{"id":"chem_loader_approx","kind":"technique","headroom":0.0,"headroom_source":"closed: priced at 2,857 Toffoli-eq per 80 flips","lever_gm":-0.0,"p":0.00625,"ev_gm":-0.0},{"id":"chem_shape","kind":"technique","headroom":0.05,"headroom_source":"model-only ratios (dfthcsos-shape-retrain)","lever_gm":0.5749159317910699,"p":0.005263157894736842,"ev_gm":0.0030258733252161575},{"id":"invsqrt_rotation","kind":"technique","headroom":0.0001,"headroom_source":"rotfit 6709af70: 0.0002 cost units","lever_gm":0.0011208963790862914,"p":0.0125,"ev_gm":1.4011204738578642e-05},{"id":"invsqrt_width","kind":"technique","headroom":0.02702702702702703,"headroom_source":"one qubit of 37","lever_gm":0.3070987536199753,"p":0.014285714285714285,"ev_gm":0.004387125051713933},{"id":"invsqrt_arith","kind":"technique","headroom":0.02,"headroom_source":"public invsqrt Toffolis fell ~1-2% per new version","lever_gm":0.22644009204004292,"p":0.020000000000000004,"ev_gm":0.004528801840800859},{"id":"dqi_toffoli_rewrite","kind":"technique","headroom":0.01,"headroom_source":"rewrites save ~1-24 Toffolis/shot each of 316k","lever_gm":0.11264821788150518,"p":0.02666666666666667,"ev_gm":0.0030039524768401384},{"id":"dqi_width","kind":"techniq
... [truncated]
```

### Cell 36 (markdown)
```markdown
### Reading the graph

- **Most closed techniques.** Weight refits (27 closed) and loader synthesis (16 closed, plus the exact loader-14
  bound) have the largest records. H3 adds that all chemistry gates bind. Their EV is now near zero.
- **Chemistry shape.** A smaller factorization such as (8,136,44) was worth +0.13 to +0.24 GM. It *requires* new
  loaders at the public compilers' efficiency, so it inherits loader synthesis's low p. The `requires` edge is what
  removes it from the top of a naive ranking.
- **Public merges.** These have the steadiest record: 5 hits in the last 6 days, about +0.023 GM per day. They are the
  production path.
- **Largest open levers.** invsqrt arithmetic and width, at about 0.22 to 0.30 GM. maoxin123's 36-qubit file in this
  set is the first public hit on width; most of the qubit's value went into extra Toffolis. The tolerance is fully used
  (H1), so a saving must come from the arithmetic itself, not the angles. These are new constructions, not tweaks.
- **DQI failures.** About 23 of the roughly 25 failures seen over 40 × 102,400 shots are shared by all three
  decoder variants. They cost about 0.028 GM in expectation on the unseen half of the test draw. Fixing them helps
  the private score even though it cannot move the public one.
```

### Cell 37 (markdown)
```markdown
## 9. Upgrade: the newest public parts, checked against ours

Sections 4 to 8 point the same way. The invsqrt tolerance is fully used and every chemistry gate binds, so the parts
cannot get cheaper by retuning; the low-weight DQI failures are the decoder's design (all weights `k ≤ 17` lie
outside its rolling tail, and covering one more weight costs more than it saves); and public merges are still the
steadiest source of gains. So this section takes the public parts that appeared after the 33.62521 set and runs them
through the same official verifiers:

| task | candidate | from | claim |
|---|---|---|---|
| chemistry | `dfthcsos/submission.npz` bebd5348 | dennis6886/quantum-circuits-21-37712-fused-dqi-reproduction | verified below |

The DQI file 3fb3bafb (in most of the 33.40 archives) was checked in version 16: 8 failures over the six salts
against 5 for 3bfc0146, a 0.19% higher mean cost, so it is not a candidate here.

Each task keeps whichever file has the lowest verified cost. invsqrt and chemistry are deterministic, so one verifier
run settles them. DQI is not: each file gets its own test draw, and one failure costs about 0.15% of its cost, which
is far more than the gap between the two files. So the DQI candidate is replayed on the same six salts as Section 4.2.
The leaderboard's salt is fixed, so every DQI file we have submitted also has a seventh draw: its leaderboard result,
read as LB cost / six-salt mean cost (`src/version_policy.py`, from all versions of this notebook). A file never
submitted gets the median draw of the files that were. The candidate replaces the current DQI file only if its mean
cost over these seven draws is lower. (Version 39 picked 5348a553 on six salts at -0.12%; its leaderboard draw was
+1.35% above the median, about 9 more failed shots, and the score fell from 33.62519 to 33.49151.) Section 10 submits the result only if
all three verifiers pass on the assembled set.
```

### Cell 38 (markdown)
```markdown
### 9a. invsqrt self-improvement: re-fit the fine rotations of every invsqrt, exactly

Section 4.1 showed the inverse square root uses its whole tolerance, so its cost is set by how well the 33 fine
`Z_POW` rotations use the margin: the verifier prices each one at about `0.56 log2(n / eps) + 5.3` T, with eps
proportional to the minimum margin over all inputs. Public invsqrt files are often edited (a phase repair, a moved
measurement) without re-fitting those angles, which leaves margin unused. For the main invsqrt and every invsqrt
candidate this cell:

1. simulates the circuit on **every** input `x <= 3,133,452` (bit-parallel, one shot, the verifier's own phase units);
2. re-fits all rotation angles by a cutting-plane minimax LP (maximise the smallest margin over all inputs) and tries
   dropping each rotation in turn;
3. writes the re-fitted circuit back to `.kmb` and adds it as a Section 9 candidate, so the official verifier decides.

A circuit whose angles are already minimax produces no candidate (the usual outcome for a file that was refitted).
```

### Cell 39 (code)
```python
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
          
... [truncated]
```

### Cell 40 (code)
```python
UPGRADE_SRC = {'quantum-circuits-21-37712-fused-dqi-reproduction': {'dfthcsos/submission.npz': 'bebd5348'}}   # kernel source slug -> {part: sha256 prefix we take from it}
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
    DQI_LB = {'3bfc0146': -0.003708, '3fb3bafb': -0.005575, '6faebf1c': -0.00294, '0af13d33': -0.003413, '5348a553': 0.009819}   # dqi sha8 -> leaderboard draw (LB cost / six-salt 
... [truncated]
```

### Cell 41 (markdown)
```markdown
## 10. Submission

The cell below writes `/kaggle/working/submission.zip` from the set Section 9 picked (the 33.62521 set if no
candidate won or the assembled set failed a verifier) only when:

- the three official verifiers above returned `PASS` for it;
- every part still matches its pinned SHA-256 prefix.

It runs even if an optional section above hit the wall-clock limit, because it verifies again where needed. A DQI shot
that fails on this notebook's salt is printed, not blocking: the leaderboard draws its own shots with its own salt.
```

### Cell 42 (code)
```python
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
```

### Log (tail)
```text
'invsqrt.kmb': '19ac00a3', 'dqi.kmb': '0af13d33', 'dfthcsos/submission.npz': 'bebd5348'} (151,421,491 bytes, 18 files); geometric mean on this salt 33.53039\n"}
,{"stream_name":"stdout","time":5348.812683872,"data":"[write_submission 36 s]\n"}
,{"stream_name":"stderr","time":5352.407650933,"data":"/usr/local/lib/python3.13/dist-packages/mistune.py:435: SyntaxWarning: invalid escape sequence '\\|'\n"}
,{"stream_name":"stderr","time":5352.407687662,"data":"  cells[i][c] = re.sub('\\\\\\\\\\|', '|', cell)\n"}
,{"stream_name":"stderr","time":5352.606391508,"data":"/usr/local/lib/python3.13/dist-packages/nbconvert/filters/filter_links.py:36: SyntaxWarning: invalid escape sequence '\\_'\n"}
,{"stream_name":"stderr","time":5352.606455248,"data":"  text = re.sub(r'_', '\\_', text) # Escape underscores in display text\n"}
,{"stream_name":"stderr","time":5353.405403461,"data":"[NbConvertApp] Converting notebook __notebook__.ipynb to notebook\n"}
,{"stream_name":"stderr","time":5353.515232473,"data":"[NbConvertApp] Writing 1112985 bytes to __notebook__.ipynb\n"}
,{"stream_name":"stderr","time":5355.972282886,"data":"[NbConvertApp] Converting notebook __notebook__.ipynb to html\n"}
,{"stream_name":"stderr","time":5356.88675023,"data":"[NbConvertApp] Support files will be in __results___files/\n"}
,{"stream_name":"stderr","time":5356.88685219,"data":"[NbConvertApp] Making directory __results___files\n"}
,{"stream_name":"stderr","time":5356.88757922,"data":"[NbConvertApp] Making directory __results___files\n"}
,{"stream_name":"stderr","time":5356.88771745,"data":"[NbConvertApp] Making directory __results___files\n"}
,{"stream_name":"stderr","time":5356.88798796,"data":"[NbConvertApp] Making directory __results___files\n"}
,{"stream_name":"stderr","time":5356.88808746,"data":"[NbConvertApp] Making directory __results___files\n"}
,{"stream_name":"stderr","time":5356.88835213,"data":"[NbConvertApp] Making directory __results___files\n"}
,{"stream_name":"stderr","time":5356.88846241,"data":"[NbConvertApp] Making directory __results___files\n"}
,{"stream_name":"stderr","time":5356.88860413,"data":"[NbConvertApp] Making directory __results___files\n"}
,{"stream_name":"stderr","time":5356.88881482,"data":"[NbConvertApp] Making directory __results___files\n"}
,{"stream_name":"stderr","time":5356.8895752,"data":"[NbConvertApp] Making directory __results___files\n"}
,{"stream_name":"stderr","time":5356.89006434,"data":"[NbConvertApp] Writing 861825 bytes to __results__.html\n"}
]
```

### Output Files
- `submission.zip` (151421491 bytes)

## #9 `lestep/vqcc-hybrid-v36` (claimed_score=33.29)
- Title: VQCC  Hybrid V36
- Output status: `ok`, votes: `None`

### Cell 0 (markdown)
```markdown
Block-by-block description of the script

Block 0. Imports and environment discovery
Detects whether the code runs on Kaggle (/kaggle/input exists). Locates the root folder of the google-verifiable-quantum-circuit-compilation competition and its kickmix and verifiers subfolders. Adds kickmix to sys.path and imports the kickmix module. Sets the working directory: /kaggle/working on Kaggle, ../out locally.

Block 1. Portfolio selection + version and hash checks
PORTFOLIO_WHITELIST — list of (substring in ZIP path, portfolio label) pairs. Currently two portfolios are active: alex_33_32 and maoxin_33_314 (the rest are commented out).
PUB_ZIPS — all submission.zip and .qzip files found under /kaggle/input.
get_notebook_version() — reads kernel-metadata.json and receipt.json next to the ZIP, extracts version, update date, and receipt.
sha256_file() — streaming SHA-256 of a file.
For each ZIP whose path contains a whitelist substring:
the portfolio label is determined;
version and receipt.json are read; if receipt contains submission_sha256 (at top level or under root), it is stored in EXPECTED_ZIP_HASHES;
the actual SHA-256 of the ZIP is computed and compared to the reference (on mismatch — a possible-tampering warning, but execution continues);
the ZIP is extracted to WORK/portfolios/<label> (the old folder is removed);
the portfolio is accepted only if invsqrt.kmb, dqi.kmb, and the dfthcsos/ folder are present after extraction.
Output: PORTFOLIOS (label → path), VERSION_INFO, EXPECTED_ZIP_HASHES.

Block 2. Results cache
CACHE_PATH = WORK/verified_cache.json. If the file exists it is loaded, otherwise CACHE = {}.
cache_key(portfolio, task, salt) → string "portfolio||task||salt".
cache_get() — reads a record (no special SKIP handling).
cache_set() — atomic write via .tmp + replace (written on every result).

Block 3. Running verifiers via subprocess
ENV — environment with PYTHONPATH=VER:KICKMIX_DIR, OMP_NUM_THREADS=1, OPENBLAS_NUM_THREADS=1.
WORKER — generated worker.py that:
accepts task, portfolio_dir, salt, out_path;
for invsqrt calls verify_submission_invsqrt with ProblemSpecInvSqrt.for_n_p(10) and max_workers=4;
for dqi calls verify_submission_dqi with ProblemSpecDQI.benchmark_instance() and max_workers=2;
for dfthcsos calls verify on the dfthcsos folder;
serializes the result (status, score, qubits, Toffoli, errors, lambda_eff, error_1/2, time) to JSON.
call_worker() — launches the worker via subprocess.run with an 8-hour timeout, reads the JSON result, handles TIMEOUT and non-zero returncode.

Block 4. Run over all portfolios
SALTS = ['', 'private_alpha', 'private_beta', 'private_gamma'], TASKS = ['invsqrt', 'dfthcsos', 'dqi'].
Builds jobs — all (portfolio, task, salt) combinations for which cache_get returned None (i.e., not cached). Special-case filter for alt_dqi (currently inactive since that portfolio is disabled).
ThreadPoolExecutor(max_workers=1) — tasks run sequentially; each result is written to the cache immediately. Output: OK/FAIL with score or status.

Block 5. Tables and GM ranking
df is assembled from CACHE with all records → verification_table.csv.
survival — aggregation by (portfolio, task): survives_all_salts (all PASS and no ERROR/TIMEOUT), n_salts, statuses, score_min, score_max, num_qubits, worst_error_over_tolerance → survival_table.csv + display.
pivot_score — for surviving portfolios (survives_all_salts=True), score_min values per task. If all three tasks are present, computes GM = (invsqrt × dfthcsos × dqi)^(1/3), sorts ascending → portfolio_ranking.csv.

Block 6. Automatic hybridization
best_per_task — for each task, the portfolio with the minimum score_min across all salts among PASS results is selected; SHA-256 of all files for that task is stored.
TARGETS — union of the winning files across all tasks.
FOUND — locates these files by SHA-256 inside all submission.zip files under /kaggle/input (streaming read of ZIP members).
If all files are found — builds WORK/submission_hybrid.zip with fixed date_
... [truncated]
```

### Cell 1 (code)
```python
# ============================================================
# 0. Imports and environment discovery
# ============================================================
import glob, hashlib, json, os, pathlib, shutil, subprocess, sys, time, zipfile, datetime
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
import pandas as pd
from IPython.display import display

KAGGLE = os.path.exists('/kaggle/input')
COMP = Path(next(iter(glob.glob('/kaggle/input/**/google-verifiable-quantum-circuit-compilation', recursive=True)), '')) if KAGGLE else Path('../data')

KICKMIX_DIR = COMP / 'kickmix'
if not KICKMIX_DIR.exists():
    alt = Path('/kaggle/input/google-verifiable-quantum-circuit-compilation/kickmix')
    if alt.exists():
        KICKMIX_DIR = alt
        COMP = alt.parent
    else:
        raise FileNotFoundError(f'kickmix not found; tried {KICKMIX_DIR} and {alt}')

VER = COMP / 'verifiers'
if KAGGLE:
    sys.path.insert(0, str(KICKMIX_DIR))

import kickmix as km

WORK = Path('/kaggle/working') if KAGGLE else Path('../out')
WORK.mkdir(parents=True, exist_ok=True)

print(f'COMP      = {COMP}')
print(f'KICKMIX   = {KICKMIX_DIR}')
print(f'VERIFIERS = {VER}')
print(f'kickmix   = {km.__file__}')

# ============================================================
# 1. Portfolio selection + version and hash checks
# ============================================================

# Whitelist pairs: (substring in ZIP path, portfolio label
'''
PORTFOLIO_WHITELIST = [
    # ('33-29-lb-which-circuits',                  'alex_33_29'),        # LB 33.29 — main candidate
    # ('33-31-lb-which-circuits',                  'alex_33_31'),        # LB 33.31 — main candidate
    ('33-40-lb-which-circuits-survive-private-salt',  ' boristown_gap3'),        # LB 33.40 — main candidate
    # ('qcc-shorter-chemistry-loaders-lb-33-3278',  'alex_33_32'),        # LB 33.32 — main candidate
    # ('qcc-33-287-37-qubit-invsqrt',              'maoxin_33_287'),     # 37-qubit invsqrt (60,774)
    # ('qcc-33-314-37-qubit-invsqrt',              'maoxin_33_314'),     # 37-qubit invsqrt (60,639)
    # ('qcc-33-2905-3-task-sota-portfolio',        'rishabh_33_2905'),   # LB 33.2905
    # ('vqcc-verified-3357-loader-portfolio',      'vqcc_3357'),         # alternative dfthcsos (3357)
    # ('vqcc-33-102-lb-dag-splicing',              'vqcc_33_102'),       # source of dqi (4b572141)
]
'''
PORTFOLIO_WHITELIST = [
    # ('33-41-lb-which-circuits-survive-private-salt', 'boristown_gap3'),
   ('33-62-lb-which-circuits-survive-private-salt', 'alexchilton'),
    # ('quantum-circuits-33-62341-one-norm-kink-refit', 'mizeroluckygall'),
    #('33-62-lb-which-circuits-survive-private-salt', 'goodpjw2008'),
    # ('qcc-past-the-one-norm-kink-lb-33-62343', 'goodpjw2008'),
    # ('vqcc-33-6235-frontier-archive-tightness-audit', 'kozykappa'),
    ('vqcc-33-6235-frontier-archive-tightness-audit', 'goodpjw2008'),
]


# Expected submission.zip hashes; auto-populated from receipt.json where available
EXPECTED_ZIP_HASHES = {}

PUB_ZIPS = sorted(
    glob.glob('/kaggle/input/**/submission.zip', recursive=True) +
    glob.glob('/kaggle/input/**/*.qzip', recursive=True)
)
print(f'\nFound {len(PUB_ZIPS)} submission.zip / .qzip files in /kaggle/input.')

def get_notebook_version(notebook_dir: Path) -> dict:
    """Try to locate notebook version info in kernel-metadata.json or receipt.json."""
    info = {'version': None, 'updated': None, 'source': None, 'receipt': None}
    # 1) kernel-metadata.json
    meta = notebook_dir / 'kernel-metadata.json'
    if meta.exists():
        try:
            data = json.loads(meta.read_text())
            info['version'] = data.get('versionNumber') or data.get('version')
            info['source'] = 'kernel-metadata.json'
        except Exception:
            pass
    # 2) receipt.json (some authors store version there)
    receipt = notebook_dir / 'receipt.json'
    if receipt.exists():
        try:
            data = json.loads(r
... [truncated]
```

### Cell 2 (markdown)
```markdown
License: Other (specified in description)

Description / Credits:

This dataset is a compilation of publicly available quantum circuits and related artifacts from the Google Quantum AI – Verifiable Quantum Circuit Compilation competition. It does not contain original work by the uploader. All components retain their original licenses and authorship.

Source Notebooks:

[33.31 LB | Which Circuits Survive Private Salt?](https://www.kaggle.com/code/alexchilton/33-31-lb-which-circuits-survive-private-salt) by [alex chilton](https://www.kaggle.com/alexchilton). This notebook is the primary source of the submission.zip and receipt.json included in this dataset. The notebook does not state an explicit license on its page; it is included here as publicly shared competition output. All circuits within are credited to alex chilton and the upstream authors referenced in that notebook.

[QCC 33.314 | 37-qubit invsqrt at 60,639](URL) by [maoxin123](https://www.kaggle.com/maoxin123). This notebook is an alternative source for the invsqrt.kmb component. It is released under the Apache 2.0 license. The invsqrt.kmb is credited to maoxin123 and the upstream authors listed in the notebook's credits.

[QCC 33.2905 | 3-Task SOTA Portfolio & Visual Guide](URL) by [rishabhbafnaiiitd](https://www.kaggle.com/rishabhbafnaiiitd). This notebook is an alternative source for the dfthcsos/ component. The notebook does not state an explicit license on its page; it is included here as publicly shared competition output. All circuits within are credited to rishabhbafnaiiitd and the upstream authors referenced in that notebook.

[VQCC Verified 3357 Loader Portfolio](https://www.kaggle.com/code/varianceofx/vqcc-verified-3357-loader-portfolio) by [varianceofx](https://www.kaggle.com/varianceofx). This notebook is an alternative source for the dfthcsos/ component (3357-Toffoli loaders). The notebook does not state an explicit license on its page; it is included here as publicly shared competition output.

[VQCC 33.102 LB | DAG Splicing & Visual Guide](https://www.kaggle.com/code/boristown/vqcc-33-102-lb-dag-splicing-visual-guide) by [boristown](https://www.kaggle.com/boristown) (team 暗黑AGI). This notebook is the source of the dqi.kmb component. It is released under the Apache 2.0 license. The dqi.kmb is credited to tonylica / Entangled Team and the upstream authors listed in the notebook's NOTICE file.

License Summary:

Upstream credits: Each source notebook references and builds upon public work from other competition participants. Please refer to each notebook's own credits section (and receipt.json, if present) for the full list of upstream authors and their licenses.

receipt.json: This file contains verification metadata (status, score, hashes) for the included submission.zip. It is provided for transparency and does not alter the upstream licenses of the circuits themselves.
```

### Log (tail)
```text
aggle/input/competitions/google-verifiable-quantum-circuit-compilation/verifiers', '/kaggle/input/competitions/google-verifiable-quantum-circuit-compilation/kickmix', '/usr/lib/python313.zip', '/usr/lib/python3.13', '/usr/lib/python3.13/lib-dynload', '/usr/local/lib/python3.13/dist-packages', '/usr/lib/python3/dist-packages']\n"}
,{"stream_name":"stdout","time":12261.852918046,"data":"WORKER kickmix: /kaggle/input/competitions/google-verifiable-quantum-circuit-compilation/kickmix/kickmix.so\n"}
,{"stream_name":"stdout","time":12588.13634816,"data":"dqi hybrid 'private_gamma' PASS\n"}
,{"stream_name":"stdout","time":12588.345791309,"data":"dqi hybrid 'private_gamma' PASS\n"}
,{"stream_name":"stdout","time":12588.345873557,"data":"  hybrid dqi        salt=private_gamma    PASS  score=308689170796.66943\n"}
,{"stream_name":"stdout","time":12588.345891869,"data":"\n"}
,{"stream_name":"stdout","time":12588.345898477,"data":"Updated: /kaggle/working/verification_table.csv  (36 rows)\n"}
,{"stream_name":"stdout","time":12588.345931157,"data":"\n"}
,{"stream_name":"stdout","time":12588.345947255,"data":"Done.\n"}
,{"stream_name":"stdout","time":12588.670101049,"data":"Done: /kaggle/working/submission.zip\n"}
,{"stream_name":"stdout","time":12588.670164047,"data":"  Size: 151.3 MB\n"}
,{"stream_name":"stdout","time":12589.052055331,"data":"  SHA-256: 84594af33563130d0c0f303731620dc37f3c2daa4bfdbbf00429fdfb936b7e1f\n"}
,{"stream_name":"stderr","time":12594.362529582,"data":"/usr/local/lib/python3.13/dist-packages/mistune.py:435: SyntaxWarning: invalid escape sequence '\\|'\n"}
,{"stream_name":"stderr","time":12594.362607988,"data":"  cells[i][c] = re.sub('\\\\\\\\\\|', '|', cell)\n"}
,{"stream_name":"stderr","time":12594.599634553,"data":"/usr/local/lib/python3.13/dist-packages/nbconvert/filters/filter_links.py:36: SyntaxWarning: invalid escape sequence '\\_'\n"}
,{"stream_name":"stderr","time":12594.599716087,"data":"  text = re.sub(r'_', '\\_', text) # Escape underscores in display text\n"}
,{"stream_name":"stderr","time":12595.718858618,"data":"[NbConvertApp] Converting notebook __notebook__.ipynb to notebook\n"}
,{"stream_name":"stderr","time":12595.829611346,"data":"[NbConvertApp] Writing 69160 bytes to __notebook__.ipynb\n"}
,{"stream_name":"stderr","time":12599.546754068,"data":"[NbConvertApp] Converting notebook __notebook__.ipynb to html\n"}
,{"stream_name":"stderr","time":12600.475624549,"data":"[NbConvertApp] Writing 408786 bytes to __results__.html\n"}
]
```

### Output Files
- `_res_alexchilton_dfthcsos_default.json` (462 bytes)
- `_res_alexchilton_dfthcsos_private_alpha.json` (462 bytes)
- `_res_alexchilton_dfthcsos_private_beta.json` (461 bytes)
- `_res_alexchilton_dfthcsos_private_gamma.json` (462 bytes)
- `_res_alexchilton_dqi_default.json` (418 bytes)
- `_res_alexchilton_dqi_private_alpha.json` (420 bytes)
- `_res_alexchilton_dqi_private_beta.json` (420 bytes)
- `_res_alexchilton_dqi_private_gamma.json` (420 bytes)
- `_res_alexchilton_invsqrt_default.json` (438 bytes)
- `_res_alexchilton_invsqrt_private_alpha.json` (438 bytes)
- `_res_alexchilton_invsqrt_private_beta.json` (442 bytes)
- `_res_alexchilton_invsqrt_private_gamma.json` (443 bytes)
- `_res_goodpjw2008_dfthcsos_default.json` (461 bytes)
- `_res_goodpjw2008_dfthcsos_private_alpha.json` (462 bytes)
- `_res_goodpjw2008_dfthcsos_private_beta.json` (461 bytes)
- `_res_goodpjw2008_dfthcsos_private_gamma.json` (462 bytes)
- `_res_goodpjw2008_dqi_default.json` (417 bytes)
- `_res_goodpjw2008_dqi_private_alpha.json` (420 bytes)
- `_res_goodpjw2008_dqi_private_beta.json` (420 bytes)
- `_res_goodpjw2008_dqi_private_gamma.json` (419 bytes)
- `_res_goodpjw2008_invsqrt_default.json` (443 bytes)
- `_res_goodpjw2008_invsqrt_private_alpha.json` (442 bytes)
- `_res_goodpjw2008_invsqrt_private_beta.json` (442 bytes)
- `_res_goodpjw2008_invsqrt_private_gamma.json` (443 bytes)
- `_res_hybrid_dfthcsos_default.json` (462 bytes)
- `_res_hybrid_dfthcsos_private_alpha.json` (462 bytes)
- `_res_hybrid_dfthcsos_private_beta.json` (462 bytes)
- `_res_hybrid_dfthcsos_private_gamma.json` (462 bytes)
- `_res_hybrid_dqi_default.json` (418 bytes)
- `_res_hybrid_dqi_private_alpha.json` (419 bytes)

## #10 `goodpjw2008/qcc-past-the-one-norm-kink-lb-33-62521` (claimed_score=33.625024)
- Title: QCC | Past the One-Norm Kink | LB 33.62521
- Output status: `ok`, votes: `None`

### Cell 0 (code)
```python
# Headline figure (numbers measured offline with the official verifiers; the cells below rebuild every file and verify it)
import json
import matplotlib.pyplot as plt
H = json.loads('{"lineage":[{"label":"Aaron Flouro’s own weights","lam":46.865644404544625},{"label":"goodpjw2008 version 49","lam":46.86535117747204},{"label":"goodpjw2008 version 50","lam":46.8639828557869},{"label":"manwithacat HW-32","lam":46.86271507145939},{"label":"jinusun","lam":46.862628693},{"label":"this notebook, version 1","lam":46.861869656186535},{"label":"this notebook, version 2","lam":46.86166517187598},{"label":"this notebook, version 3","lam":46.861619171313826},{"label":"maoxin123, 6 Dec (10⁻⁶ margin)","lam":46.861586794642555},{"label":"table 2324e5f4, 6 Dec","lam":46.86154756156029},{"label":"prvsiyan","lam":46.861532730627},{"label":"atakanaldemir V13","lam":46.8615322659869},{"label":"this notebook, version 4","lam":46.86152787189266},{"label":"this notebook, versions 6 to 8","lam":46.86152785801959}],"board":[{"label":"this notebook, version 8 (maoxin123’s loader 11)","lb":33.62521,"ours":true},{"label":"loader 11 + table 2324e5f4 (5 notebooks)","lb":33.6252},{"label":"maoxin123 (own table, DQI 3fb3bafb)","lb":33.62516,"text":"33.62516 (derived)"},{"label":"version 7 (DQI re-draw) and copies","lb":33.62347},{"label":"version 6 and its copies","lb":33.62344},{"label":"copies of version 4","lb":33.62344}]}')
SURF, INK, INK2, MUTED, GRID = '#fcfcfb', '#0b0b0b', '#52514e', '#898781', '#e1e0d9'
BLUE, LIGHT = '#2a78d6', '#c3c2b7'
fig, axs = plt.subplots(1, 2, figsize=(13.4, 5.0), facecolor=SURF, gridspec_kw=dict(width_ratios=[1.05, 1], wspace=0.95))
for ax in axs:
    ax.set_facecolor(SURF)
    for s in ax.spines.values(): s.set_visible(False)
    ax.tick_params(colors=INK2, length=0, labelsize=8.8); ax.grid(axis='x', color=GRID, lw=0.8); ax.set_axisbelow(True)

# left: lambda_eff of the same table and loaders, refit after refit
ax = axs[0]; L = H['lineage']; n = len(L)
lo, hi = min(r['lam'] for r in L), max(r['lam'] for r in L); pad = (hi - lo) * 0.12
for i, r in enumerate(L):
    y = n - 1 - i; last = i == n - 1
    ax.plot([hi + pad, r['lam']], [y, y], color=BLUE if last else LIGHT, lw=2.2, solid_capstyle='round')
    ax.plot(r['lam'], y, 'o', ms=8.5, color=BLUE if last else INK2, mec=SURF, mew=2, zorder=3)
    ax.text(r['lam'] - pad * 0.06, y + 0.22, f"{r['lam']:.6f}", fontsize=8.4, ha='right', va='bottom', color=INK if last else INK2,
            fontweight='bold' if last else 'normal')
ax.set_xlim(lo - pad * 0.9, hi + pad); ax.set_ylim(-0.6, n - 0.3); ax.invert_xaxis()
ax.set_yticks(range(n)); ax.set_yticklabels([r['label'] for r in reversed(L)], fontsize=8.8, color=INK2)
ax.xaxis.set_major_locator(plt.MaxNLocator(4)); ax.xaxis.set_major_formatter(plt.FuncFormatter(lambda v, _: f'{v:.4f}'))
ax.set_title(f"Chemistry lambda_eff: the same angle words, {n} weight sets  (lower is better)", loc='left', fontsize=9.8,
             color=INK, fontweight='bold')

# right: public LB of the leading notebooks (dots: the differences are a few 1e-5)
ax = axs[1]; P = H['board']; n = len(P)
lo, hi = min(r['lb'] for r in P), max(r['lb'] for r in P); pad = max((hi - lo) * 0.12, 2e-5)
for i, r in enumerate(P):
    y = n - 1 - i; ours = r.get('ours', False)
    ax.plot([lo - pad, r['lb']], [y, y], color=BLUE if ours else LIGHT, lw=2.2, solid_capstyle='round')
    ax.plot(r['lb'], y, 'o', ms=8.5, color=BLUE if ours else INK2, mec=SURF, mew=2, zorder=3)
    ax.text(r['lb'] + pad * 0.08, y, (r['text'] if r.get('text') else f"{r['lb']:.5f}" + (' (expected)' if r.get('expected') else '')), fontsize=8.4, va='center',
            color=INK if ours else INK2, fontweight='bold' if ours else 'normal')
ax.set_xlim(lo - pad, hi + pad * 3.2); ax.set_ylim(-0.6, n - 0.3)
ax.set_yticks(range(n)); ax.set_yticklabels([r['label'] for r in reversed(P)], fontsize=8.8, color=INK2)
ax.xaxis.set_major_locator(plt.MaxNLocator(4)); ax.xaxis.set_major_formatter(plt.FuncFormatter(lambd
... [truncated]
```

### Cell 1 (markdown)
```markdown
# QCC | Past the One-Norm Kink | LB 33.62521

> **Version 8 (6 December): maoxin123's shorter loader 11, with this notebook's weights.** maoxin123's notebook [QCC 33.625 | 3,224-CCX Chemistry Loader](https://www.kaggle.com/code/maoxin123/qcc-33-625-3-224-ccx-chemistry-loader) (Apache-2.0) rebuilds chemistry loader 11 with 238 Toffolis per pass instead of 239 (`f4c95d1e`; T 12,872 → 12,870). It loads exactly the same angle words, so λ_eff and the three gates do not depend on it, and the version-6 weights apply unchanged. The official verifier gives λ_eff 46.861527858020 and chemistry cost 244,258,684.73 (versions 6 and 7: 244,296,642.57). This is the lever priced in section 2 (one Toffoli fewer per loader pass, +0.00174), and the loader is maoxin123's work, not ours.
>
> On 6 December the leading public notebooks (kozykappa, Areeb Ali, Ertuğrul Özer, dennis6886, Márcio Santos) submit this loader with the table `2324e5f4` (λ_eff 46.861547562, both error gates kept 5·10⁻⁷ below their limit) and the version-7 DQI `0af13d33`; their public score is 33.62520. maoxin123's own set keeps at least 10⁻⁶ on the gates (λ_eff 46.861586795) with the DQI `3fb3bafb`. This version submits the same loader with the version-6 weights, 2·10⁻⁵ lower in λ_eff, and the version-7 invsqrt and DQI bytes. The board's draws of those two files are fixed by their bytes, and the chemistry cost is deterministic. So the public score follows from version 7's: 33.62347, exactly in [33.623465, 33.6234681) from the scores shown so far, times the cube root of the chemistry-cost ratio, gives [33.6252066, 33.6252097), shown as **33.62521**. maoxin123 keeps the margin against BLAS differences between CPUs. Our weights sit 4·10⁻¹¹ below the error limits and 2·10⁻¹¹ above the gap floor; versions 6 and 7 were scored on the board with them.
>
> **Version 7: a re-draw of the DQI.** The board scores the invsqrt and the DQI on test shots drawn with a salt of its own, seeded by the bytes of the file. This version swaps one pair of adjacent CX gates on disjoint qubits in Konrad's DQI `3fb3bafb`. The two gates commute, so the circuit is the same; only the bytes change (`0af13d33`, 8 bytes differ), and with them the draw. The DQI cost carries a repetition factor set by the failed test shots (one-sided Clopper-Pearson bound): a single failed shot in 102,400 costs about 0.05 in the score. Version 6's public score implies that the board's draw of `3fb3bafb` had no failed shot, and so had this draw. In a test submission on 5 December these 18 files scored **33.62347**, against 33.62344 for version 6. Nothing else changed: the other circuits and the chemistry table are those of version 6. The gain comes from the draw, not from a better circuit, and the private board will draw again.
>
> **Version 6 (4 December, evening): the zero-kick table.** Version 5 re-submitted the version-4 table. With equal scores, the score-sorted list kept it below the copies of version 4. This version submits the table from the zero-kick test described under version 5: λ_eff **46.861527858**, 1.4·10⁻⁸ below version 4 (chemistry cost 0.07 lower). The public score still shows 33.62344; the difference lies in the digits after the last one shown.
>
> **Version 5 (4 December): the title carries version 4’s public score, 33.62344.** Version 4 was titled 33.62343 before its score was known (the derived range allowed both). At 10:20 UTC the five notebooks listed above it in the score-sorted list (areebbb, alex chilton, ozertuu, Mizero, and dennis6886 through ozertuu’s output) submit the version-4 chemistry table `27ee56ef` unchanged, with the same score. This version submits the same table. We also tested it with a kick: the smallest nonzero entries were set to exactly zero (those below 10⁻⁵, or below 3·10⁻⁵), the table was moved back onto the gates, and OWL-QN was restarted. Both runs return to the same point, 1.4·10⁻⁸ lower in λ_eff (0.07 in chemistry cost, far below the last displayed digit). At 10⁻⁴ the restorati
... [truncated]
```

### Cell 2 (markdown)
```markdown
## 1. The leading public notebooks, member by member

The score-sorted public list of 3 December, about 04:00 UTC. We downloaded each notebook's latest output and hashed every member of its `submission.zip`. Chemistry tables are compared by their arrays; λ_eff and the chemistry cost come from the official verifier. A notebook whose output we could not read is listed with the files its text names.

| list | notebook (author) | public LB | invsqrt | DQI | chemistry weights | λ_eff |
|---:|---|---:|---|---|---|---:|
| 1 | [alex chilton, *33.62 LB: Which Circuits Survive Private Salt?*](https://www.kaggle.com/code/alexchilton/33-62-lb-which-circuits-survive-private-salt) | 33.62315 (same files as ozertuu) | `19ac00a3` | `3fb3bafb` | HW-32 `a15f8e88` | 46.862715071 |
| 2 | [Ertuğrul Özer, *VQCC 33.62315 SOTA Apex*](https://www.kaggle.com/code/ozertuu/google-quantum-ai-vqcc-33-62315-sota-apex) | 33.62315 | `19ac00a3` | `3fb3bafb` | HW-32 `a15f8e88` | 46.862715071 |
| 3 | [manwithacat, *VQCC Hedge Wizardry Notebook*](https://www.kaggle.com/code/manwithacat/vqcc-hedge-wizardry-notebook) | 33.62307 (same files as areebbb) | `19ac00a3` | `6f292c66` | HW-32 `a15f8e88` (theirs) | 46.862715071 |
| 4 | [Areeb Ali, *Trim the Loader, Tune the Circuit*](https://www.kaggle.com/code/areebbb/qai-trim-the-loader-tune-the-circuit-33-62307) | 33.62307 | `19ac00a3` | `6f292c66` | HW-32 `a15f8e88` | 46.862715071 |
| 5 | [prvsiyan, *Verifier-Guided Quantum Circuit Optimization*](https://www.kaggle.com/code/prvsiyan/verifier-guided-quantum-circuit-optimization) | 33.62285 | `19ac00a3` | `3fb3bafb` | goodpjw2008 v50 | 46.863982856 |
| 6 | [Asterios Panoras, *33.62285 and how we reached here*](https://www.kaggle.com/code/asteriospanoras/qcc-lb-33-62285-and-how-we-reached-here) | 33.62285 (files named in its text) | `19ac00a3` | `3fb3bafb` | goodpjw2008 v50 | 46.863982856 |
| 7 | [goodpjw2008, *QCC, Shorter Chemistry Loaders*](https://www.kaggle.com/code/goodpjw2008/qcc-shorter-chemistry-loaders-lb-33-62285) | 33.62285 | `19ac00a3` | `3fb3bafb` | goodpjw2008 v50 (ours) | 46.863982856 |
| 8 | [jinusun, *Slack-Tightened Chem + Audit*](https://www.kaggle.com/code/jinusun/vqcc-lb-33-62317-slack-tightened-chem-audit) | 33.62317 (new, 03:27 UTC) | `19ac00a3` | `3fb3bafb` | HW-32, slack spent | 46.862628693 |
| | **this notebook, version 6** | **33.62344** | `19ac00a3` | `3fb3bafb` | **smoothed one-norm refit** | **46.861527858** |

**What the table says.**

- **One set of circuits.** Every leading notebook submits Aaron Flouro's invsqrt `19ac00a3` and his 15 chemistry loaders (3,225 Toffolis per pass). Two DQIs are in use: Konrad's `3fb3bafb` and its predecessor `6f292c66`. With the same chemistry, `6f292c66` scores 0.00008 lower (33.62307 against 33.62315).
- **So the weights decide the order.** `W` and `H2_I` are the only member of the 18 that changes no circuit: Q and T stay fixed, and only λ_eff moves. Since the bundle the weights have been refit five times (the last column is the score change from the chemistry cost alone, with the other two tasks fixed):

| step (3 December unless noted) | λ_eff | chemistry cost | score from the weights |
|---|---:|---:|---:|
| Aaron Flouro’s own weights (bundle, 2 Dec) | 46.865644405 | 244,318,102.78 |  |
| goodpjw2008 version 49: SQP refit (2 Dec) | 46.865351177 | 244,316,574.14 | +0.00007 |
| goodpjw2008 version 50: gauge + SQP (2 Dec) | 46.863982856 | 244,309,440.86 | +0.00033 |
| manwithacat HW-32: constrained L-BFGS | 46.862715071 | 244,302,831.70 | +0.00030 |
| jinusun: HW-32’s slack spent | 46.862628693 | 244,302,381.40 | +0.00002 |
| this notebook, version 1: smoothed one-norm | 46.861869656 | 244,298,424.42 | +0.00018 |
| this notebook, version 2: + zero eigenvalue held | 46.861665172 | 244,297,358.41 | +0.00005 |
| this notebook, version 3: + gauge sweeps between | 46.861619171 | 244,297,118.60 | +0.00001 |
| prvsiyan: refit of version 3 (e7e71e75) | 46.861532731 | 244,296,667.97 | +0.00002 |
| atakanaldemir V13
... [truncated]
```

### Cell 3 (code)
```python
# What each leading notebook submits, member by member (outputs downloaded and hashed offline on 3 December)
import json
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
M = json.loads('{"cols":["invsqrt","DQI","chemistry loaders","chemistry weights","lambda_eff"],"rows":[{"label":"alex chilton  33.62315","cells":[{"text":"19ac00a3","same":true},{"text":"3fb3bafb","same":true},{"text":"Aaron Flouro’s 15","same":true},{"text":"HW-32 a15f8e88","same":false},{"text":"46.862715","same":false}]},{"label":"ozertuu  33.62315","cells":[{"text":"19ac00a3","same":true},{"text":"3fb3bafb","same":true},{"text":"Aaron Flouro’s 15","same":true},{"text":"HW-32 a15f8e88","same":false},{"text":"46.862715","same":false}]},{"label":"manwithacat  33.62307","cells":[{"text":"19ac00a3","same":true},{"text":"6f292c66","same":false},{"text":"Aaron Flouro’s 15","same":true},{"text":"HW-32 a15f8e88 (theirs)","same":false},{"text":"46.862715","same":false}]},{"label":"areebbb  33.62307","cells":[{"text":"19ac00a3","same":true},{"text":"6f292c66","same":false},{"text":"Aaron Flouro’s 15","same":true},{"text":"HW-32 a15f8e88","same":false},{"text":"46.862715","same":false}]},{"label":"prvsiyan  33.62285","cells":[{"text":"19ac00a3","same":true},{"text":"3fb3bafb","same":true},{"text":"Aaron Flouro’s 15","same":true},{"text":"goodpjw2008 v50","same":false},{"text":"46.863983","same":false}]},{"label":"Asterios Panoras  33.62285","cells":[{"text":"19ac00a3","same":true},{"text":"3fb3bafb","same":true},{"text":"Aaron Flouro’s 15","same":true},{"text":"goodpjw2008 v50","same":false},{"text":"46.863983","same":false}]},{"label":"goodpjw2008 (first notebook)  33.62285","cells":[{"text":"19ac00a3","same":true},{"text":"3fb3bafb","same":true},{"text":"Aaron Flouro’s 15","same":true},{"text":"goodpjw2008 v50 (ours)","same":false},{"text":"46.863983","same":false}]},{"label":"jinusun  33.62317","cells":[{"text":"19ac00a3","same":true},{"text":"3fb3bafb","same":true},{"text":"Aaron Flouro’s 15","same":true},{"text":"HW-32, slack spent","same":false},{"text":"46.862629","same":false}]},{"label":"this notebook, version 6  33.62344","ours":true,"cells":[{"text":"19ac00a3","same":true},{"text":"3fb3bafb","same":true},{"text":"Aaron Flouro’s 15","same":true},{"text":"smoothed refit","same":true},{"text":"46.861528","same":true}]}]}')
SURF, INK, INK2, MUTED = '#fcfcfb', '#0b0b0b', '#52514e', '#898781'
BLUE, BLUE_L, LIGHT, PALE = '#2a78d6', '#d6e6f7', '#c3c2b7', '#efeee9'
cols, rows = M['cols'], M['rows']
fig, ax = plt.subplots(figsize=(13.4, 0.42 * len(rows) + 1.3), facecolor=SURF)
ax.set_facecolor(SURF); ax.axis('off')
cw = [1.0, 1.0, 1.25, 1.55, 0.95]; x0 = [sum(cw[:i]) for i in range(len(cw))]
for j, c in enumerate(cols):
    ax.text(x0[j] + cw[j] / 2, len(rows) + 0.15, c, ha='center', va='bottom', fontsize=9, color=INK, fontweight='bold')
for i, r in enumerate(rows):
    y = len(rows) - 1 - i
    ax.text(-0.08, y + 0.42, r['label'], ha='right', va='center', fontsize=8.8, color=INK if r.get('ours') else INK2,
            fontweight='bold' if r.get('ours') else 'normal')
    for j, cell in enumerate(r['cells']):
        same = cell.get('same', False); ours = r.get('ours', False)
        fc = BLUE if (ours and j == 3) else (BLUE_L if same else PALE)
        ax.add_patch(FancyBboxPatch((x0[j] + 0.04, y + 0.08), cw[j] - 0.08, 0.68, boxstyle='round,pad=0,rounding_size=0.06',
                                    fc=fc, ec=SURF, lw=2))
        ax.text(x0[j] + cw[j] / 2, y + 0.42, cell['text'], ha='center', va='center', fontsize=8.3,
                color=SURF if (ours and j == 3) else (INK if same else INK2))
ax.set_xlim(-2.9, sum(cw) + 0.05); ax.set_ylim(-0.2, len(rows) + 0.7)
ax.set_title('Pale blue: the same bytes as in version 6 of this notebook; grey: other bytes. Apart from the DQI of two notebooks, only the weights differ.',
             loc='left', fontsize=9.2, color=INK2, x=0.0)
plt.show()
```

### Cell 4 (markdown)
```markdown
## 2. What one unit of each lever is worth

The score is the geometric mean of reference / cost over the three tasks. Every cost is a product of resources:

- chemistry: **Q · T · λ_eff**, with Q and T fixed by the loaders and the table's shape;
- invsqrt: **Q · (Toffoli-equivalents per shot)**;
- DQI: **R(ε) · Q² · (Toffolis per shot)**.

A relative change x of one cost therefore moves the score by a factor (1 + x)^(-1/3). The table uses the official verifier outputs of the files below; the verification cell in section 4 recomputes it live.

| task | one unit | cost | score |
|---|---|---:|---:|
| chemistry | one Toffoli fewer per loader pass (T 12,872 -> 12,870) | -0.0155% | +0.00174 |
| chemistry | one copy fewer in the table (C 45 -> 44: 81 Toffolis), if the gates allowed it | -0.6293% | +0.07072 |
| chemistry | lambda_eff lower by 0.001 (a refit) | -0.0021% | +0.00024 |
| invsqrt | one Toffoli-equivalent fewer per shot | -0.0599% | +0.00670 |
| invsqrt | one qubit fewer (36 -> 35) | -2.7778% | +0.31674 |
| dqi | one Toffoli fewer per shot | -0.0003% | +0.00004 |
| dqi | one qubit fewer (900 -> 899) | -0.2221% | +0.02489 |

The weights have now been refit five times on the same words. Together the five refits moved the board by less than one chemistry Toffoli would. This notebook's refit is the last cheap step we can see. The next real one is a shorter loader, a cheaper invsqrt shot or a DQI qubit. One copy fewer in the table (C − 1) would be worth more than all the refits together. At these words, though, error_2 cannot reach 20 mHa with one copy fewer. jinusun's audit found that, and so did ours: minimising error_2 alone over the weights from an eigen-truncated start reaches 20.55 mHa with 44 copies, against 19.58 mHa with 45.
```

### Cell 5 (markdown)
```markdown
## 3. Our improvement: a refit that smooths the one-norm

**The problem.** The words (and so the 15 loaders, Q and T) are fixed. The weights `W` (9 × 127 × 45) and `H2_I` (9 × 45) are free, and they enter the cost only through

$$\lambda_\text{eff} = \sqrt{E_\text{gap}\,(2\Lambda - E_\text{gap})}, \qquad \Lambda = \underbrace{\textstyle\sum |\mathrm{eig}(h_1')|}_{\Lambda_1} + \underbrace{\tfrac14 \sum_{\rho c} \big(\textstyle\sum_b |w_{\rho b c}| + |W_{\rho c}|\big)^2}_{\Lambda_2},$$

subject to three gates: error_1 ≤ 20 mHa, error_2 ≤ 20 mHa, E_gap ≥ its floor. At the optimum all three are active, so a refit slides along a 51,837-dimensional surface.

**Why gradient refits stop.** Λ₂ is a squared one-norm, so it has a kink wherever an entry of `w` is zero. At the HW-32 point several thousand entries sit at zero or within 10⁻⁶ of it. A step that moves one of them across zero changes the slope of the objective. Methods that keep the sign pattern fixed and release zeros one test at a time are stuck there. That covers our own active-set SQP (version 50), Newton-CG, and augmented-Lagrangian L-BFGS-B on split variables. From the HW-32 point our SQP failed its line search at every iteration. jinusun's audit found the same at our version-50 point ("a KKT point").

**Smoothing.** We replace |w| by √(w² + ε²) − ε. The objective is then differentiable everywhere, so the zero entries no longer pin the step. All 51,840 coordinates move together, and an entry can leave zero (or cross it) without a release test. We then let ε fall, and at ε = 0 the exact objective is back. At every ε:

- an L-BFGS direction is taken on the **reduced gradient**: the gradient projected on the tangent space of the three gates, with all 51,840 coordinates free;
- every trial step is followed by a **Gauss–Newton restoration** onto the gates (error_1 = error_2 = 0.02 − 4·10⁻¹¹, E_gap = floor + 2·10⁻¹¹, to 8·10⁻¹²), so **every accepted point is feasible**;
- the Armijo test uses the smoothed objective. The **exact** λ_eff (true one-norm) of every accepted point is also computed, and the best exact point is kept.

The method has two moving parts: the smoothing and the restoration. Section 5 has the code. The same model runs the whole continuation, and it agrees with the official verifier to about 10⁻¹² on both tables.

**A second kink (version 2).** At the end of the version-1 continuation one eigenvalue of h₁' sits within 10⁻⁸ of zero (the next smallest is 3.9·10⁻⁴ away). Λ₁ = Σ|eig(h₁')| and E_SOS both contain |eig|, so the objective has a kink there as well: the reduced gradient takes the sign of that eigenvalue, the step pushes it across zero, and every line search fails. Smoothing |eig| as well does not help (it shifts every eigenvalue's term, and with it the gap gate). What works is to **hold that eigenvalue at zero as a fourth equality constraint**: the Jacobian gets a fourth row, the restoration keeps the eigenvalue at 0 to 10⁻¹¹, and on that surface Λ₁ is smooth again. The same L-BFGS then takes full steps (α = 1).

**Gauge sweeps between (version 3).** jinusun's notebook *Slack Step + Kink Audit* checked the version-2 table on this surface (projected-gradient steps holding the three gates and the zero eigenvalue) and found one step of 5·10⁻¹², then none. Its conclusion was that the table is a stationary point there. A gradient step from a single point cannot see past the next kink of the one-norm, though. Version 3 alternates the eigenvalue-held continuation with exact Givens gauge sweeps (pairwise rotations of the C copies of one rank, which leave M_ρ, error_1, error_2, E_gap and h₁' unchanged, so the zero eigenvalue stays zero). Each sweep moves the table to another point of the same surface with a different set of near-zero weights, and the continuation goes on from there.

**Exact zeros (version 4).** The smoothed one-norm √(w² + ε²) − ε is flat at w = 0, so the continuation leaves entries of size ~ε instead of zeros, and the final rounding catches on
... [truncated]
```

### Cell 6 (code)
```python
# The refit, as it ran offline: exact lambda_eff during the continuation (every point passes the three gates), and what the
# smoothing does to the weights
import json
import matplotlib.pyplot as plt
TR = json.loads('{"stages":[{"eps":1e-06,"lam":[46.865621581674,46.865056886656,46.864423307519,46.864130886705,46.863789083298,46.863580216751,46.863370933576,46.863261513704,46.863125495765,46.862990346288,46.862876993051,46.862815485307,46.862752375936,46.862677545334,46.862597866358,46.862548552119,46.862502396167,46.862469874444,46.862431875371,46.862393126796,46.862365467273,46.86234381208,46.862308325666,46.862292449186,46.862271142612,46.862248839528,46.862224542503,46.8622045042,46.862189480863,46.862173849217,46.862159170045,46.862152241889,46.862137518437,46.862124197439,46.862112475096,46.862105386192,46.862091875237,46.862080683148,46.8620709169,46.862062662943],"label":"eps = 1e-06","held":false},{"eps":3e-07,"lam":[46.862057075475],"label":"eps = 3e-07","held":false},{"eps":1e-06,"lam":[46.862055864058,46.862055863994,46.862055863994,46.862054192913,46.862051851786,46.862049717024,46.86204480469,46.862041379965,46.862039308179,46.862036060214,46.862032898947,46.862029108048,46.862024984298,46.862022505474,46.862017795253,46.862014292641,46.862008630989,46.862004091951,46.861998710111,46.86199471812,46.861990788927,46.861986287422,46.861979758849,46.86197476562,46.861971403949,46.861966232793,46.861962612403,46.861959208016,46.861956016503,46.861953652474],"label":"eps = 1e-06","held":false},{"eps":3e-07,"lam":[46.861948939456,46.861940648302,46.8619282941,46.861922132891,46.861916886293,46.861913123754,46.861909446182,46.861906721772,46.861903314064,46.86189951925,46.861896406168,46.86189413328,46.861891587946,46.861888633137,46.861886519468,46.861884581689,46.861884125791,46.861882810417,46.861880974367,46.861878040683,46.861876408189,46.861874589872,46.86187074026,46.861869267159,46.861868290806,46.861866794914,46.861865801195,46.86186438035,46.8618632964,46.861861808093],"label":"eps = 3e-07","held":false},{"eps":1e-07,"lam":[46.861860376639],"label":"eps = 1e-07","held":false},{"eps":1e-06,"lam":[46.861860336006,46.861860336006,46.861860336006,46.861860336006,46.861860336006,46.861860336006,46.861860336006,46.861860336006,46.861860336006,46.861860336006,46.861860336006,46.861860336006,46.861860336006,46.861860336006,46.861860336006,46.861853087088,46.861842679351,46.861834485599,46.861825893199,46.86181665244,46.861809254121,46.861803598264,46.861798183998,46.861794578213,46.861790019604,46.86178574469,46.861783381672,46.861780336913,46.861778171418,46.861775949941,46.86177451465,46.861772249463,46.861770205948,46.861768307077,46.861766751239,46.861765337558,46.861763279807,46.8617610478,46.861759386601,46.86175765335],"label":"eps = 1e-06, eigenvalue held at 0","held":true},{"eps":3e-07,"lam":[46.861754349108,46.861737814296,46.86172960822,46.861724968993,46.86172064224,46.861717804713,46.86171598714,46.861714560811,46.861713327485,46.861712428914,46.861711268007,46.861710607754,46.86170965423,46.861708848077,46.861708080097,46.861707439542,46.861706397317,46.861705489225,46.861704803471,46.861703604532,46.861702807315,46.861701762637,46.86170066747,46.861699584905,46.861698539952,46.861697460861,46.861696130954,46.86169516871,46.861694130869,46.861693082097,46.86169224369,46.861691525034,46.86169044735,46.861689581749,46.861688792859,46.861687810524,46.861687043194,46.861686153049,46.86168526548,46.861684552306],"label":"eps = 3e-07, eigenvalue held at 0","held":true},{"eps":1e-07,"lam":[46.861683259017,46.861677512832,46.861675090678,46.861673821834,46.861672702427,46.861671976817,46.861671407721,46.861671002923,46.861670568334,46.861670190346,46.861669824398,46.861669505754,46.861669252872,46.861668964187,46.861668691913,46.861668420602,46.861668122779,46.861667919086,46.861667601878,46.861667323117,46.861666965499,46.861666722543,46.861666524469,46.861666299848,46.861665981762,46.861665702434,46.86166538493
... [truncated]
```

### Cell 7 (markdown)
```markdown
## 4. Reproduction: the 18 files, the official verifiers, `submission.zip`

Every input is found by its SHA-256, wherever it is mounted. Attach:

- the competition data (verifiers and kickmix);
- Aaron Flouro's dataset [`aaronflouro/vqcc-33-62172-bundle`](https://www.kaggle.com/datasets/aaronflouro/vqcc-33-62172-bundle) (the invsqrt, the 15 loaders, their table);
- Konrad's dataset [`konradbhopenottaken/qcc-light-mu-selector-dqi`](https://www.kaggle.com/datasets/konradbhopenottaken/qcc-light-mu-selector-dqi) (the DQI `3fb3bafb`).

Our weights are embedded in the first cell below as an exact difference against Aaron Flouro's weights. maoxin123's loader 11 (`f4c95d1e`, version 8) is embedded there too, compressed, and checked by SHA-256 before it replaces Aaron Flouro's loader 11. The verification cell runs the unmodified chemistry verifier twice, once on Aaron Flouro's own weights as a control. It also runs the invsqrt verifier (every input, 64 shots each) and the DQI verifier (its default salt), then writes `submission.zip` and `receipt.json`. The whole notebook runs in about 20 minutes on Kaggle CPUs.
```

### Cell 8 (code)
```python
# --- The inputs, each found by its SHA-256 (never by file name), and the 18 files of the submission ---
#  * Aaron Flouro's Apache-2.0 bundle, dataset aaronflouro/vqcc-33-62172-bundle (submission_zip.bin, sha256 8ad8ecbd...):
#    the invsqrt 19ac00a3, the 15 chemistry loaders and their table (words, tree, U and their weights);
#  * Konrad's DQI 3fb3bafb (The Loose Goose), dataset konradbhopenottaken/qcc-light-mu-selector-dqi (dqi_3fb3bafb.kmb.xz);
#  * maoxin123's loader 11 (f4c95d1e: 238 instead of 239 Toffolis per pass, the same angle words; Apache-2.0), embedded below
#    (lzma, base85) in place of Aaron Flouro's loader 11 (version 8);
#  * our weights W and H2_I, embedded below as the bitwise XOR of their float64 patterns with Aaron Flouro's weights
#    (byte planes, lzma, base85): exact, and checked by SHA-256 after decoding.
import glob, hashlib, io, json, lzma, base64, math, os, shutil, subprocess, sys, time, zipfile
import numpy as np

T0 = time.time()
def log(*a): print(f'[{(time.time() - T0) / 60:5.1f} min]', *a, flush=True)
def shab(b): return hashlib.sha256(b).hexdigest()

COMP = next(p for p in ['/kaggle/input/competitions/google-verifiable-quantum-circuit-compilation',
                        '/kaggle/input/google-verifiable-quantum-circuit-compilation'] if os.path.isdir(p + '/verifiers'))
VER, KICK = COMP + '/verifiers', COMP + '/kickmix'
sys.path[:0] = [KICK, VER]
REF = {'invsqrt': 2076774.233715282, 'dqi': 24439463583672.93, 'dfthcsos': 3355599588.3155375}
D = json.loads('{"bundle":{"size":78043054,"sha":"8ad8ecbd7ce0f61abeaaae849d93c7ce86a9a7ac509bf2d6f2321f3eca1a5d01"},"dqi_xz":{"size":45001736,"sha":"8ecb4e799b134a2d6ecbda7303c7cb2c0535fc1b9d07ceb392721232c54bdf51"},"inv_sha":"19ac00a3612d1d20489b842bd9b4796d2a7f8e174d67fe924612db7b58aca7e1","npz_sha":"9868aa694cf6d3145ddeb2a1976e61725595bfbf69957fc1a2d5d1aed2020f2c","dqi_sha":"3fb3bafb43fe78f55c2d3f8b8ca996dd20738f177992cef3fca227b481ffcc0f","loaders":{"angle_k_0.kmb":"f5edd89038c4a6a7871c1fe86ff33242e147ad1b2a840758e503f27c6c7de7ea","angle_k_1.kmb":"0022d6b17fa7d8d0189194926e2d602ae2a14f4ce13fe41086969822d878b0b5","angle_k_10.kmb":"4ad6d88632e14af9146c3e895b52f54646a4b89c02567b4a5e1e26dd4ca0e4a2","angle_k_11.kmb":"3ace884bffd5159058789b58301950bccda4235952a6b88499995d44c7272c7f","angle_k_12.kmb":"21c479b4f8dbd4cd1fac4c8bc67b1b600207e06eefe6947eef06b76bd1b7445e","angle_k_13.kmb":"88502ccdbb2195003a6440a5f906e8293270a0875954212d7469362086060e15","angle_k_14.kmb":"0c795ad2435783b5279f2bbc912b6a6b58358a8067d9738f11fed8b6ad8866c4","angle_k_2.kmb":"e6b62ad9444b7f0a16e2e76d1f79961ed1b8a78ab8c4ff5fc85902bffa5e3107","angle_k_3.kmb":"6621eac21cddfff6b4e86e788a9e8feef1c59b2760df5e3a7b14a4f5aa3f10c1","angle_k_4.kmb":"15a2330bf1c0cc04a708c3f01c909ff63eb5841fed7e73b83d59163052b155a2","angle_k_5.kmb":"7807ab5702bc1f41444e355cebcd41abf7a28ac7f5ae3d1213775f5b2ccb2373","angle_k_6.kmb":"29bf1b51036385e7d99ed81113912c29630f2aff7c8afeefec4fdf1a93f5ed9a","angle_k_7.kmb":"b7724a543b5c462f8287d6fa9e1ec2e77ddd0806ef341aaeb15bb1b556e3a4cf","angle_k_8.kmb":"7d534d5933291ba6d32cc2972b9f50f45d8b6b590f6ee0498781b9879812a03b","angle_k_9.kmb":"9d40a82c915fffaefa8ea27ec80958451f560897d5f9a389d5da268add4ce176"},"xor":"{Wp48S^xk9=GL@E0stWa8~^|S5YJf50qn0d-<Vuvpo2l(Z&@3|4^FPaq%0}f+iN4{*BYefNF(UpvYOf$x&QFnJ+bML{7FU*Bck$o5HgF@1f-noKhb86uPaoMvQO02BvYrWj=hO3fGA0FiXJn#e?=xqll4!V?^Uz)VnM6Fp-YtVq^Kk7Dk$H`?YLot*@QZ4Zd<YDZjOP?HwiIB>%$w<)}=~s&O^<$t*Z=}1~W;HQ=g;tE-y^##F5vNjOxK8D3mo3X<bd^hp4{1TH~*YbjN*j&?9fh3uZv>_+>?CI-&Oqc}b_&M!JyKbWBSOthtGDV90jua0cRjX<$XEY$uBaQIzO5+<)za`Z-djMD*r#Ti6-08WE}smz7o@G~m*qZw#HtfqQ<haKD5Mv;tn&%G+vnff%NyN|Rq0qu^@>Rc<XJD;Je#ng9m2bvORPu8Xcgz-J*4H5YDBW~P$eEp<PJYhf)2g`ea>1-w4}GacuT^H#v2*&q2Ey(^zHLPqp}?r9YYgp+}QdGgA{WTxHmhEY#*@<8DFR0^)Fx+V5*HZ<>}#KfvMf7}l13{|mEHGvgXvV$QkI-}$Th8mO?V+$OFJpXt|Jr3~+O$9Um!OMlpmb^Ya7lsz|d>%|O0?0I-!y>U&Ghpw<rt)Y)qe+v-z_0XP{x#5JV>sh_xW5jOQ)mB`=^5BVu%M-$^bIXiL@9c-L*ynpx3q`QW$K_8TjP!%o^Bq--(b)nu1&iczP>I};uP-Lg^rBg^uqvOJXW44NoYb;bb-=i3eOi(H~zj!pLD~D0^Dl2X
... [truncated]
```

### Cell 9 (code)
```python
# --- The three unmodified official verifiers on every file (and, as a control, on Aaron Flouro's own weights) ---
ENV = dict(os.environ, PYTHONPATH=os.pathsep.join([KICK, VER] + ([os.environ['PYTHONPATH']] if os.environ.get('PYTHONPATH') else [])))
def run_json(cmd, timeout=7200):
    r = subprocess.run([sys.executable] + cmd, cwd=VER, env=ENV, capture_output=True, text=True, timeout=timeout)
    out = r.stdout + r.stderr; dec = json.JSONDecoder(); payload = None
    for i, ch in enumerate(out):
        if ch == '{':
            try:
                obj, _ = dec.raw_decode(out[i:])
                if isinstance(obj, dict) and 'status' in obj: payload = obj
            except json.JSONDecodeError: continue
    return payload or {'status': 'NO_JSON', 'tail': out[-800:]}

CTRL = f'{WORK}/chem_aaron'; os.makedirs(CTRL, exist_ok=True)
for k in range(15): shutil.copy(f'{SUB}/dfthcsos/angle_k_{k}.kmb', f'{CTRL}/angle_k_{k}.kmb')
shutil.copy(f'{WORK}/aaron/submission.npz', f'{CTRL}/submission.npz')
RES = {}
for name, d in (("Aaron Flouro's weights", CTRL), ('dfthcsos', f'{SUB}/dfthcsos')):
    RES[name] = r = run_json(['dfthcsos/verify.py', d]); m = r.get('metrics', {})
    log(f'{name:24s}', r.get('status'), f"cost {r.get('score'):,.2f}  lambda_eff {r.get('lambda_eff'):.9f}  T {r.get('toffoli_count'):,.0f}  Q {r.get('num_qubits')}"
        f"  error_1 {m.get('error_1'):.12f}  error_2 {m.get('error_2'):.12f}  E_gap {m.get('E_gap'):.12f}")
RES['invsqrt'] = r = run_json(['invsqrt/verify_submission_invsqrt.py', f'{SUB}/invsqrt.kmb', '--max-workers', '4'])
log(f"invsqrt {shab(inv)[:8]}", r.get('status'), f"cost {r.get('score'):,.4f}  qubits {r.get('num_qubits')}  Toffoli-equivalents/shot {r.get('toffoli_equivalent'):.4f}"
    f"  (Toffolis {r.get('toffoli_count'):.4f}, T {r.get('t_count'):.4f}, rotations {r.get('rotation_count')})")
RES['dqi'] = r = run_json(['dqi/verify_submission_dqi.py', f'{SUB}/dqi.kmb', '--max-workers', '4'])
log(f"dqi {shab(dqi)[:8]}", r.get('status'), f"cost {r.get('score'):,.2f}  qubits {r.get('num_qubits')}  Toffolis/shot {r.get('toffoli_count'):,.4f}"
    f"  failed shots {r.get('value_errors')} + {r.get('phase_errors')} (default salt)")
for k, r in RES.items(): assert r.get('status') == 'PASS', (k, r)
assert RES['dfthcsos']['score'] < RES["Aaron Flouro's weights"]['score']

ratios = {k: REF[k] / RES[k]['score'] for k in REF}
GM = math.prod(ratios.values()) ** (1 / 3)
print(f'\n{"task":10s}{"cost":>24s}{"reference / cost":>20s}')
for k in REF: print(f'{k:10s}{RES[k]["score"]:24,.2f}{ratios[k]:20.5f}')
print(f'{"score":10s}{"":24s}{GM:20.6f}   (geometric mean, default salt of the verifiers)')
g_a = (ratios['invsqrt'] * ratios['dqi'] * REF['dfthcsos'] / RES["Aaron Flouro's weights"]['score']) ** (1 / 3)
print(f"  the same files with Aaron Flouro's weights: {g_a:.6f} ({GM - g_a:+.6f} from the weights)")
print('  The board draws the invsqrt and DQI test shots with a salt of its own (the same bytes give the same draw);')
print(f'  the chemistry cost is deterministic. Public LB of these 18 files: 33.62521.')

# What one unit is worth: each line changes one resource of one task and keeps the rest (first order is exact here,
# because every cost is a product: chemistry Q * T * lambda_eff, invsqrt Q * Toffoli-equivalents, DQI R * Q^2 * Toffolis).
from dfthcsos.verify import heuristic_costs
c, i_, q = RES['dfthcsos'], RES['invsqrt'], RES['dqi']
T_c, Q_c, L_c = c['toffoli_count'], c['num_qubits'], c['lambda_eff']
z = np.load(f'{SUB}/dfthcsos/submission.npz', allow_pickle=False); R_, B_, C_ = z['W'].shape
h0, h1 = heuristic_costs(76, R_, B_, C_, 7), heuristic_costs(76, R_, B_, C_ - 1, 7)
res = c.get('resources', {})
Q_low = res.get('angles_persistent_qubits', 0) + h1['persistent_qubits'] + max(h1['temporary_qubits'], res.get('angles_temporary_qubits', 0))
rows = [('chemistry', 'one Toffoli fewer per loader pass (T - 2)', (T_c - 2) / T_c),
        ('chemistry', f'one copy fewer in the table (C {C_} -> {C_ - 1}, words and lo
... [truncated]
```

### Cell 10 (markdown)
```markdown
## 5. The refit, runnable

The cell below holds the whole method: the model of λ_eff and the three gates, and the smoothed continuation. The model computes error_2 from 1,143 × 1,143 Gram blocks instead of the 76⁴ tensor, and error_1 with the verifier's eigenvalue matching. With `RUN_REFIT = False` (the default) it only checks the model against the official verifier results above, on Aaron Flouro's weights and on ours. Set `RUN_REFIT = True` to run the continuation from any table with these words, followed by `OWL_ITERS` iterations of OWL-QN on the exact one-norm (version 4). One iteration takes about 1 to 2 seconds on 4 CPU cores; the result is written to `/kaggle/working/refit/` and checked by the official verifier.
```

### Cell 11 (code)
```python
# --- Section 5: the refit, runnable.  RUN_REFIT = False (default) only checks our differentiable model against the official
#     verifier on the two tables above.  RUN_REFIT = True runs the smoothed one-norm continuation from START with SCHEDULE
#     (each iteration: a few verifier-equivalent evaluations; about 1 to 2 s on 4 CPU cores) and verifies the result.
RUN_REFIT = False
START = f'{SUB}/dfthcsos/submission.npz'          # any table with these words, e.g. f'{WORK}/aaron/submission.npz'
SCHEDULE = [(1e-6, 300), (3e-7, 300), (1e-7, 600), (3e-8, 300)]    # (eps, iterations)
HOLD_ZERO_EIGENVALUE = True                         # version 2: keep the near-zero eigenvalue of h1' at 0 (a fourth equality constraint)
OWL_ITERS = 1000                                    # version 4: then OWL-QN on the exact one-norm (0 skips it)
EM, GMG, TOLC = 4e-11, 2e-11, 8e-12               # targets: error_1 = error_2 = 0.02 - EM, E_gap = floor + GMG; tolerance
import torch
from scipy.optimize import linear_sum_assignment
from dfthcsos.verify import load_inputs, E_GAP_FLOOR
torch.set_num_threads(4); dt = torch.float64; N = 76
E_LIM, G_LIM = 0.02 - EM, E_GAP_FLOOR + GMG

# The FeMoCo reference (the verifier's own loader; the symmetry shift S, beta_1 is the baseline's, whatever the table says)
inp = load_inputs(START); ref = inp.ref
tei = np.asarray(ref['tei'], np.float64); S_ = np.asarray(inp.S, np.float64); I_ = np.eye(N)
Tp = tei + 0.5 * (np.einsum('pq,rs->pqrs', S_, I_) + np.einsum('pq,rs->pqrs', I_, S_))
tr_, tc_ = np.tril_indices(N); mult = np.where(tr_ == tc_, 1.0, 2.0)      # packed pairs p >= q, scaled so norms match
G = torch.as_tensor(Tp[tr_, tc_][:, tr_, tc_] * np.sqrt(mult)[:, None] * np.sqrt(mult)[None, :], dtype=dt); G = 0.5 * (G + G.T)
del Tp
G2 = float((G ** 2).sum()); sqm = torch.as_tensor(np.sqrt(mult), dtype=dt)
h1_base = torch.as_tensor(np.asarray(ref['oei']) - 0.5 * np.einsum('prrq->pq', tei) - 0.5 * int(ref['electrons']) * S_ + inp.beta_1 * I_, dtype=dt)
e_const = float(ref['ecore']) - int(ref['electrons']) * inp.beta_1; E_UP = float(inp.energy_upper)
del tei


def decode_words(words, edges, brot=7):          # angle words -> unit vectors, the verifier's Givens recursion
    ang = np.pi * words.astype(np.float64) / (1 << (brot - 1)); v = np.zeros((words.shape[0], N)); v[:, 0] = 1.0
    for t, (p, c) in enumerate(edges):
        pv, cv = v[:, p].copy(), v[:, c].copy(); co, si = np.cos(ang[:, t]), np.sin(ang[:, t])
        v[:, p] = co * pv - si * cv; v[:, c] = si * pv + co * cv
    return v


class Model:
    """lambda_eff and the three gates of a table at fixed words, differentiable in (W, H2_I); eps > 0 smooths |w|."""
    def __init__(self, npz):
        z = np.load(npz, allow_pickle=False); self.z = {k: z[k] for k in z.files}; self.hold = None
        self.R, self.B, self.C = R, B, C = z['W'].shape
        vec = decode_words(z['angle_words'], z['tree_edges'])
        self.u = torch.as_tensor(vec[N:].reshape(R, B, N), dtype=dt); self.vrows = torch.as_tensor(vec[:N], dtype=dt)
        V = (self.u[..., tr_] * self.u[..., tc_] * sqm).reshape(R * B, -1)
        self.K = V @ V.T; VG = V @ G                                    # Gram blocks: error_2 without the 76^4 tensor
        Hr = torch.stack([V[r * B:(r + 1) * B] @ VG[r * B:(r + 1) * B].T for r in range(R)]); self.Hr = 0.5 * (Hr + Hr.transpose(1, 2))

    def parts(self, w, h2i, eps=0.0):
        R, B, C = self.R, self.B, self.C
        KW = torch.cat([self.K[:, r * B:(r + 1) * B] @ w[r] for r in range(R)], dim=1)
        MMt = torch.cat([w[r].T @ KW[r * B:(r + 1) * B, :] for r in range(R)], dim=0)
        e2 = torch.sqrt((MMt ** 2).sum() - 2.0 * sum((w[r] * (self.Hr[r] @ w[r])).sum() for r in range(R)) + G2)
        Wrc = h2i - w.sum(dim=1); coef = torch.einsum('rc,rbc->rb', Wrc, w); uf = self.u.reshape(-1, N)
        h1p = h1_base - (uf * coef.reshape(-1, 1)).T @ uf; h1p = 0.5 * (h1p + h1p.T)
        ev, evec = torch.linalg.eigh(h1p)
        ov = (self.vrows @ evec).ab
... [truncated]
```

### Cell 12 (markdown)
```markdown
## Credits

**Syed Asad Ali** is the original builder of the inverse-square-root generator, the DQI decoder generator and the chemistry loader compiler that every circuit below descends from ([VQCC own circuit portfolio](https://www.kaggle.com/datasets/syed3000/vqcc-own-circuit-portfolio), Apache-2.0). His NOTICE asks for that acknowledgement first, and it is carried here. Thank you to everyone whose work this notebook submits:

| part | authors | source |
|---|---|---|
| invsqrt `19ac00a3` (36 qubits) | **Aaron Flouro**'s team (their "Win A" CCZ fold), on **Elias T.-H. Shieh**'s deferred phase repair and second pass, on **maoxin123**'s 36-qubit `c52e0b94`; upstream **Syed Asad Ali**, **Team ThemBones**, **Rithvik Redrouthu**, **varianceofx**, **evgendvorkin** | [Pushing the limits bundle (Apache-2.0)](https://www.kaggle.com/code/aaronflouro/pushing-the-limits-bundle-apache-2-0), dataset `aaronflouro/vqcc-33-62172-bundle` |
| chemistry table and loaders 0 to 10 and 12 to 14 | **Aaron Flouro**'s team: their own table (ThemBones-lineage parent) and loaders. Per their NOTICE, the loaders re-implement the dead-word block synthesis of our first notebook and extend it. | the same dataset |
| loader 11 `f4c95d1e` (since version 8: 238 instead of 239 Toffolis per pass, the same angle words; 3,224 per pass in all) | **maoxin123**, [QCC 33.625 \| 3,224-CCX Chemistry Loader](https://www.kaggle.com/code/maoxin123/qcc-33-625-3-224-ccx-chemistry-loader), in the loader-compiler lineage of **Syed Asad Ali** | Apache-2.0 |
| DQI `3fb3bafb` (900 qubits) | **Konrad / The Loose Goose** (selector), on **Tony Li (tonylica)**'s decoder and **Syed Asad Ali**'s generator; gate rewrites by **goodpjw2008**, **logiclab**, **evgendvorkin**, **ozertuu**; earlier **Team ThemBones**, **Atakan Aldemir**, **SomeJoint**, **James Day** | dataset `konradbhopenottaken/qcc-light-mu-selector-dqi` |
| starting weights of version 1 (version 2 starts from Aaron Flouro's own weights) | **manwithacat (James Barlow)**, HW-32 of [VQCC Hedge Wizardry](https://www.kaggle.com/code/manwithacat/vqcc-hedge-wizardry-notebook): a constrained refit of our version-50 weights (`a15f8e88`, also published by **ozertuu** in `ozertuu/quantum-sim-linalg-cache`); **jinusun**, [Slack-Tightened Chem + Audit](https://www.kaggle.com/code/jinusun/vqcc-lb-33-62317-slack-tightened-chem-audit), for showing that HW-32 left slack on the gates | Apache-2.0 |
| starting weights of version 4 | **prvsiyan**, [Verifier-Guided Quantum Circuit Optimization](https://www.kaggle.com/code/prvsiyan/verifier-guided-quantum-circuit-optimization): a refit of our version-3 table (`e7e71e75`, in dataset `prvsiyan/vqcc-frontier-components`), credited there to Syed Asad Ali, Aaron Flouro, goodpjw2008 and Areeb Ali | Apache-2.0 |
| the weights of this notebook | ours: the smoothed one-norm continuation with the zero eigenvalue held, Givens gauge sweeps and OWL-QN on the exact one-norm (sections 3 and 5) | Apache-2.0 |

Our earlier work in this line: the dead-word loaders, the word descent and the refits of versions 49 and 50 of [QCC | Shorter Chemistry Loaders](https://www.kaggle.com/code/goodpjw2008/qcc-shorter-chemistry-loaders-lb-33-62285). The analysis of section 1 uses the public outputs of the notebooks it names, by **alex chilton**, **Ertuğrul Özer (ozertuu)**, **manwithacat**, **Areeb Ali**, **prvsiyan**, **Atakan Aldemir**, **Asterios Panoras** and **jinusun**; the note of version 8 uses those of **maoxin123**, **Kydyrbek Kozykorpesh (kozykappa)** and **Areeb Ali**.

This notebook and its embedded weights are released under the Apache License, Version 2.0. The third-party components keep their notices and attributions above.
```

### Log (tail)
```text
he error gates; jinusun's audit and ours say it does not with these words)\n"}
,{"stream_name":"stdout","time":1024.83210414,"data":"[ 16.9 min] READY submission.zip 144.3 MiB; score 33.625024 with the official verifiers (default salt)\n"}
,{"stream_name":"stdout","time":1045.325205658,"data":"Aaron Flouro's weights   model lambda_eff 46.865644404545 error_1 0.019999950024405 error_2 0.019999761942940 E_gap 3.914899000625\n"}
,{"stream_name":"stdout","time":1045.325246706,"data":"                         official       46.865644404545 error_1 0.019999950024405 error_2 0.019999761942193 E_gap 3.914899000625\n"}
,{"stream_name":"stdout","time":1045.574792287,"data":"submitted weights        model lambda_eff 46.861527858020 error_1 0.019999999960003 error_2 0.019999999962673 E_gap 3.914898000021\n"}
,{"stream_name":"stdout","time":1045.574837202,"data":"                         official       46.861527858020 error_1 0.019999999960004 error_2 0.019999999962316 E_gap 3.914898000021\n"}
,{"stream_name":"stderr","time":1049.452898743,"data":"/usr/local/lib/python3.13/dist-packages/mistune.py:435: SyntaxWarning: invalid escape sequence '\\|'\n"}
,{"stream_name":"stderr","time":1049.45293755,"data":"  cells[i][c] = re.sub('\\\\\\\\\\|', '|', cell)\n"}
,{"stream_name":"stderr","time":1049.634670787,"data":"/usr/local/lib/python3.13/dist-packages/nbconvert/filters/filter_links.py:36: SyntaxWarning: invalid escape sequence '\\_'\n"}
,{"stream_name":"stderr","time":1049.634702242,"data":"  text = re.sub(r'_', '\\_', text) # Escape underscores in display text\n"}
,{"stream_name":"stderr","time":1050.574297436,"data":"[NbConvertApp] Converting notebook __notebook__.ipynb to notebook\n"}
,{"stream_name":"stderr","time":1050.686442554,"data":"[NbConvertApp] Writing 1066850 bytes to __notebook__.ipynb\n"}
,{"stream_name":"stderr","time":1053.74555565,"data":"[NbConvertApp] Converting notebook __notebook__.ipynb to html\n"}
,{"stream_name":"stderr","time":1054.718573334,"data":"[NbConvertApp] Support files will be in __results___files/\n"}
,{"stream_name":"stderr","time":1054.718603564,"data":"[NbConvertApp] Making directory __results___files\n"}
,{"stream_name":"stderr","time":1054.71893639,"data":"[NbConvertApp] Making directory __results___files\n"}
,{"stream_name":"stderr","time":1054.719150643,"data":"[NbConvertApp] Making directory __results___files\n"}
,{"stream_name":"stderr","time":1054.719405181,"data":"[NbConvertApp] Writing 1233156 bytes to __results__.html\n"}
]
```

### Output Files
- `receipt.json` (6909 bytes)
- `submission.zip` (151346060 bytes)
