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
            data = json.loads(receipt.read_text())
            info['version'] = info['version'] or data.get('version') or data.get('root', {}).get('version')
            info['source'] = info['source'] or 'receipt.json'
            info['receipt'] = data
        except Exception:
            pass
    # 3) submission.zip mtime as a fallback update marker
    zp = notebook_dir / 'submission.zip'
    if zp.exists():
        mtime = datetime.datetime.fromtimestamp(zp.stat().st_mtime)
        info['updated'] = mtime.isoformat(timespec='seconds')
    return info

def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open('rb') as f:
        for chunk in iter(lambda: f.read(1 << 23), b''):
            h.update(chunk)
    return h.hexdigest()

PORTFOLIOS = {}
VERSION_INFO = {}
STAGE = WORK / 'portfolios'
STAGE.mkdir(exist_ok=True)

for zp in PUB_ZIPS:
    matched_name = None
    for needle, label in PORTFOLIO_WHITELIST:
        if needle in zp:
            matched_name = label
            break
    if matched_name is None:
        continue

    notebook_dir = Path(zp).parent
    version_info = get_notebook_version(notebook_dir)
    VERSION_INFO[matched_name] = version_info

    # Auto-populate EXPECTED_ZIP_HASHES from receipt.json
    if version_info['receipt']:
        receipt = version_info['receipt']
        # Look for the submission.zip hash in several possible places
        zip_hash = None
        if 'submission_sha256' in receipt:
            zip_hash = receipt['submission_sha256']
        elif 'root' in receipt:
            root = receipt['root']
            if 'submission_sha256' in root:
                zip_hash = root['submission_sha256']
            elif 'members_sha256' in root:
                # Member hashes exist but ZIP hash cannot always be derived from them
                pass
        if zip_hash:
            EXPECTED_ZIP_HASHES[matched_name] = zip_hash
            print(f'  OK   {matched_name}: ZIP hash from receipt.json = {zip_hash[:16]}...')

    # Version check
    expected_version = version_info.get('version')
    if expected_version:
        print(f'  OK   {matched_name}: version {expected_version}, updated {version_info["updated"] or "?"}')
    else:
        print(f'  WARN {matched_name}: version not found')

    # ZIP hash check
    actual_zip_hash = sha256_file(Path(zp))
    if matched_name in EXPECTED_ZIP_HASHES:
        if actual_zip_hash == EXPECTED_ZIP_HASHES[matched_name]:
            print(f'       ZIP hash matches: {actual_zip_hash[:16]}...')
        else:
            print(f'       WARN ZIP hash does NOT match:')
            print(f'         expected: {EXPECTED_ZIP_HASHES[matched_name][:16]}...')
            print(f'         actual:   {actual_zip_hash[:16]}...')
            print(f'         POSSIBLE TAMPERING! Proceeding with caution.')
    else:
        print(f'       ZIP hash (no reference): {actual_zip_hash[:16]}...')

    # Extraction
    name = matched_name
    suffix = 2
    while name in PORTFOLIOS:
        name = f'{matched_name}_{suffix}'
        suffix += 1

    dest = STAGE / name
    if dest.exists():
        shutil.rmtree(dest)
    dest.mkdir(parents=True)
    try:
        with zipfile.ZipFile(zp) as z:
            z.extractall(dest)
        if (dest / 'invsqrt.kmb').exists() and (dest / 'dqi.kmb').exists() and (dest / 'dfthcsos').is_dir():
            PORTFOLIOS[name] = dest
            print(f'       extracted to {dest}')
        else:
            print(f'  SKIP {name}: incomplete file set')
            shutil.rmtree(dest)
    except Exception as e:
        print(f'  ERR  {zp}: {e}')

print(f'\nValid portfolios to verify: {len(PORTFOLIOS)}')
for n in PORTFOLIOS:
    v = VERSION_INFO.get(n, {})
    print(f'  {n:<30} version={v.get("version", "?")}, updated={v.get("updated", "?")}')

if not PORTFOLIOS:
    print('\nNo portfolios to verify. Attach both notebooks via Add Data.')
    raise SystemExit(0)


# ============================================================
# 2. Results cache
# ============================================================
CACHE_PATH = WORK / 'verified_cache.json'
if CACHE_PATH.exists():
    with CACHE_PATH.open() as f:
        CACHE = json.load(f)
    print(f'\nCache loaded: {len(CACHE)} entries.')
else:
    CACHE = {}
    print('\nCache is empty.')

def cache_key(portfolio: str, task: str, salt: str) -> str:
    return f'{portfolio}||{task}||{salt}'

def cache_get(portfolio: str, task: str, salt: str):
    return CACHE.get(cache_key(portfolio, task, salt))

def cache_set(portfolio: str, task: str, salt: str, value: dict):
    CACHE[cache_key(portfolio, task, salt)] = value
    tmp = CACHE_PATH.with_suffix('.json.tmp')
    with tmp.open('w') as f:
        json.dump(CACHE, f, indent=2)
    tmp.replace(CACHE_PATH)

# ============================================================
# 3. Running verifiers via subprocess
# ============================================================
ENV = dict(
    os.environ,
    PYTHONPATH=f"{VER}:{KICKMIX_DIR}",
    PYTHONDONTWRITEBYTECODE='1',
    OMP_NUM_THREADS='1',
    OPENBLAS_NUM_THREADS='1',
)

WORKER = WORK / 'worker.py'
WORKER.write_text(r'''
import json, pathlib, sys, time, os
print('WORKER sys.path:', sys.path, flush=True)
import kickmix as km
print('WORKER kickmix:', km.__file__, flush=True)

task, portfolio_dir, salt, out_path = sys.argv[1:]
portfolio_dir = pathlib.Path(portfolio_dir)
started = time.monotonic()

def run():
    if task == 'invsqrt':
        from invsqrt import verify_submission_invsqrt as V
        c = km.Circuit.from_file(str(portfolio_dir / 'invsqrt.kmb'), format='kmb')
        spec = V.ProblemSpecInvSqrt.for_n_p(10)
        r = V.verify(c, spec, salt=salt, max_workers=4)
    elif task == 'dqi':
        from dqi import verify_submission_dqi as V
        c = km.Circuit.from_file(str(portfolio_dir / 'dqi.kmb'), format='kmb')
        spec = V.ProblemSpecDQI.benchmark_instance()
        r = V.verify(c, spec, salt=salt, max_workers=2)
    elif task == 'dfthcsos':
        from dfthcsos import verify as V
        r = V.verify(str(portfolio_dir / 'dfthcsos'), salt=salt)
    else:
        raise ValueError(task)
    return r

r = run()
row = dict(
    status=r['status'], score=r['score'], num_qubits=r['num_qubits'],
    toffoli_count=r.get('toffoli_count'), verified_shots=r.get('verified_shots'),
    worst_error_over_tolerance=r.get('worst_error_over_tolerance'),
    value_errors=r.get('value_errors'), phase_errors=r.get('phase_errors'),
    lambda_eff=r.get('lambda_eff'),
    error_1=(r['metrics']['error_1'] if 'metrics' in r else None),
    error_2=(r['metrics']['error_2'] if 'metrics' in r else None),
    seconds=time.monotonic() - started, runtime=km.__file__,
)
pathlib.Path(out_path).write_text(json.dumps(row, indent=2))
print(task, portfolio_dir.name, repr(salt), row['status'], flush=True)
''', encoding='utf-8')

def call_worker(portfolio: str, task: str, salt: str, timeout_s: int = 8 * 3600) -> dict:
    pdir = PORTFOLIOS[portfolio]
    salt_tag = salt.replace('/', '_') or 'default'
    out_path = WORK / f'_res_{portfolio}_{task}_{salt_tag}.json'
    if out_path.exists():
        out_path.unlink()
    cmd = [sys.executable, '-B', str(WORKER), task, str(pdir), salt, str(out_path)]
    try:
        proc = subprocess.run(cmd, env=ENV, timeout=timeout_s)
    except subprocess.TimeoutExpired:
        return dict(status=f'TIMEOUT: >{timeout_s}s')
    if proc.returncode != 0:
        return dict(status=f'ERROR: returncode={proc.returncode}')
    if not out_path.exists():
        return dict(status='ERROR: no output')
    return json.loads(out_path.read_text())

# ============================================================
# 4. Run over all portfolios (with alt_dqi filter)
# ============================================================
SALTS = ['', 'private_alpha', 'private_beta', 'private_gamma']
TASKS = ['invsqrt', 'dfthcsos', 'dqi']

jobs = []
for pname in PORTFOLIOS:
    for task in TASKS:
        if pname == 'alt_dqi' and task != 'dqi':
            continue  # skip invsqrt/dfthcsos for alt_dqi
        for salt in SALTS:
            if cache_get(pname, task, salt) is None:
                jobs.append((pname, task, salt))

print(f'\nTotal tasks: {len(jobs)} (the rest are already cached)')
if jobs:
    print(f'Estimated time: ~{len(jobs) * 5:.0f} minutes (rough estimate)')

MAX_WORKERS = 1
with ThreadPoolExecutor(max_workers=MAX_WORKERS) as pool:
    futures = {
        pool.submit(call_worker, pname, task, salt): (pname, task, salt)
        for (pname, task, salt) in jobs
    }
    for fut in as_completed(futures):
        pname, task, salt = futures[fut]
        try:
            result = fut.result()
        except Exception as e:
            result = dict(status=f'EXCEPTION: {e}')
        cache_set(pname, task, salt, result)
        if result.get('status') == 'PASS':
            print(f'  OK   {pname:<30} {task:<10} salt={salt or "<default>":<15}  score={result.get("score"):.3e}')
        else:
            print(f'  FAIL {pname:<30} {task:<10} salt={salt or "<default>":<15}  {result.get("status")}')

# ============================================================
# 5. Tables and GM ranking
# ============================================================
rows = []
for key, r in CACHE.items():
    parts = key.split('||')
    if len(parts) != 3:
        continue
    pname, task, salt = parts
    row = dict(r)
    row.update(portfolio=pname, task=task, salt=salt or '<default>')
    rows.append(row)

df = pd.DataFrame(rows)
df.to_csv(WORK / 'verification_table.csv', index=False)
print(f'\nSaved: {WORK / "verification_table.csv"}  ({len(df)} rows)')

survival = []
for (pname, task), grp in df.groupby(['portfolio', 'task']):
    statuses = grp['status'].tolist()
    all_pass = all(s == 'PASS' for s in statuses)
    any_error = any(str(s).startswith(('ERROR', 'EXCEPTION', 'TIMEOUT')) for s in statuses)
    scores = grp['score'].dropna().tolist() if 'score' in grp else []
    qubits = grp['num_qubits'].dropna().unique().tolist() if 'num_qubits' in grp else []
    worst = grp['worst_error_over_tolerance'].dropna().max() if 'worst_error_over_tolerance' in grp else None
    survival.append(dict(
        portfolio=pname, task=task,
        survives_all_salts=all_pass and not any_error,
        n_salts=len(statuses), statuses=statuses,
        score_min=min(scores) if scores else None,
        score_max=max(scores) if scores else None,
        num_qubits=qubits[0] if qubits else None,
        worst_error_over_tolerance=worst,
    ))

surv_df = pd.DataFrame(survival).sort_values(['task', 'portfolio'])
surv_df.to_csv(WORK / 'survival_table.csv', index=False)
print(f'Saved: {WORK / "survival_table.csv"}')
display(surv_df)

pivot_score = (
    surv_df[surv_df['survives_all_salts']]
    .pivot(index='portfolio', columns='task', values='score_min')
)
if not pivot_score.empty and set(['invsqrt', 'dfthcsos', 'dqi']).issubset(pivot_score.columns):
    pivot_score['GM'] = (pivot_score['invsqrt'] * pivot_score['dfthcsos'] * pivot_score['dqi']) ** (1/3)
    ranking = pivot_score.sort_values('GM')
    print('\n=== GM ranking (lower = better) ===')
    display(ranking)
    ranking.to_csv(WORK / 'portfolio_ranking.csv')
else:
    print('\nNot enough surviving portfolios for GM ranking.')
    ranking = None

# ============================================================
# 6. Automatic hybridization: best file per task
# ============================================================
def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open('rb') as f:
        for chunk in iter(lambda: f.read(1 << 23), b''):
            h.update(chunk)
    return h.hexdigest()

# 6a. For each portfolio/task find the best (minimum) score across all salts
#     and remember which portfolio produced that file.
best_per_task = {}  # task -> (portfolio, file_hash, score)
for pname in PORTFOLIOS:
    for task in TASKS:
        # Minimum score across all salts for this portfolio/task
        scores = []
        for salt in SALTS:
            r = cache_get(pname, task, salt)
            if r and r.get('status') == 'PASS' and r.get('score') is not None:
                scores.append(r['score'])
        if not scores:
            continue
        score_min = min(scores)

        # Identify the files that belong to this task
        if task == 'invsqrt':
            files = [('invsqrt.kmb', PORTFOLIOS[pname] / 'invsqrt.kmb')]
        elif task == 'dqi':
            files = [('dqi.kmb', PORTFOLIOS[pname] / 'dqi.kmb')]
        elif task == 'dfthcsos':
            files = []
            for i in range(15):
                name = f'dfthcsos/angle_k_{i}.kmb'
                files.append((name, PORTFOLIOS[pname] / name))
            files.append(('dfthcsos/submission.npz', PORTFOLIOS[pname] / 'dfthcsos/submission.npz'))

        # Compute hashes and record this portfolio if it is the best for the task
        if task not in best_per_task or score_min < best_per_task[task]['score']:
            file_hashes = {}
            for name, path in files:
                if not path.exists():
                    break
                file_hashes[name] = sha256_file(path)
            else:
                best_per_task[task] = {
                    'portfolio': pname,
                    'score': score_min,
                    'files': file_hashes,
                }

# 6b. Build TARGETS from the best files of each task
TARGETS = {}
for task, info in best_per_task.items():
    TARGETS.update(info['files'])
    print(f'  {task:<10} best: {info["portfolio"]:<30} score={info["score"]:.3e}')

if not TARGETS:
    print('\nCould not determine best files for hybrid.')
else:
    # 6c. Locate these files in the attached submission.zip files by hash
    def sha256_zip_member(z, name):
        h = hashlib.sha256()
        with z.open(name) as f:
            for chunk in iter(lambda: f.read(1 << 23), b''):
                h.update(chunk)
        return h.hexdigest()

    FOUND = {}
    for zp in sorted(glob.glob('/kaggle/input/**/submission.zip', recursive=True)):
        try:
            with zipfile.ZipFile(zp) as z:
                names = set(z.namelist())
                for name, target_hash in TARGETS.items():
                    if name in FOUND or name not in names:
                        continue
                    if sha256_zip_member(z, name) == target_hash:
                        FOUND[name] = (zp, z.read(name))
        except Exception:
            pass

    missing = sorted(set(TARGETS) - set(FOUND))
    if missing:
        print(f'\nMissing for hybrid: {missing}')
        print('Make sure all source portfolios are attached.')
    else:
        out_zip = WORK / 'submission_hybrid.zip'
        with zipfile.ZipFile(out_zip, 'w', compression=zipfile.ZIP_DEFLATED, compresslevel=6) as z:
            for name in sorted(TARGETS):
                _, data = FOUND[name]
                info = zipfile.ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
                info.compress_type = zipfile.ZIP_DEFLATED
                info.create_system = 3
                info.external_attr = 0o100644 << 16
                z.writestr(info, data)
        print(f'\nHybrid built: {out_zip}')
        print(f'  Size: {out_zip.stat().st_size / 1e6:.1f} MB')
        print(f'  SHA-256: {hashlib.sha256(out_zip.read_bytes()).hexdigest()}')

# ============================================================
# 7. Hybrid verification
# ============================================================
HYBRID_DIR = WORK / 'hybrid'
if HYBRID_DIR.exists():
    shutil.rmtree(HYBRID_DIR)
HYBRID_DIR.mkdir(parents=True)
if (WORK / 'submission_hybrid.zip').exists():
    with zipfile.ZipFile(WORK / 'submission_hybrid.zip') as z:
        z.extractall(HYBRID_DIR)
    PORTFOLIOS['hybrid'] = HYBRID_DIR
    print('\nVerifying hybrid...')
    for task in TASKS:
        for salt in SALTS:
            if cache_get('hybrid', task, salt) is None:
                r = call_worker('hybrid', task, salt)
                cache_set('hybrid', task, salt, r)
                print(f'  hybrid {task:<10} salt={salt or "<default>":<15}  {r.get("status")}  score={r.get("score", "—")}')
    # Rebuild tables including the hybrid
    rows = []
    for key, r in CACHE.items():
        parts = key.split('||')
        if len(parts) != 3:
            continue
        pname, task, salt = parts
        row = dict(r)
        row.update(portfolio=pname, task=task, salt=salt or '<default>')
        rows.append(row)
    df = pd.DataFrame(rows)
    df.to_csv(WORK / 'verification_table.csv', index=False)
    print(f'\nUpdated: {WORK / "verification_table.csv"}  ({len(df)} rows)')
else:
    print('\nHybrid not built, skipping hybrid verification.')

print('\nDone.')

# ============================================================
# 8. Rename submission_hybrid.zip → submission.zip
# ============================================================
import shutil
from pathlib import Path

WORK = Path('/kaggle/working')
src = WORK / 'submission_hybrid.zip'
dst = WORK / 'submission.zip'

if not src.exists():
    print(f'File not found: {src}')
    print('Run the hybrid build first (section 6).')
else:
    shutil.copy(src, dst)
    print(f'Done: {dst}')
    print(f'  Size: {dst.stat().st_size / 1e6:.1f} MB')
    print(f'  SHA-256: {__import__("hashlib").sha256(dst.read_bytes()).hexdigest()}')