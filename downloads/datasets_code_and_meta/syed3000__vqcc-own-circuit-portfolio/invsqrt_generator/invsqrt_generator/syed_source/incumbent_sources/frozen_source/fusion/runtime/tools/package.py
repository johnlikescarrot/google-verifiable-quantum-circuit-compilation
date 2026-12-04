#!/usr/bin/env python3
# Copyright 2026 Syed Asad Ali. SPDX-License-Identifier: Apache-2.0.
# Credits: Opus and Astra.
"""Package a qualified composed candidate (runs/NAME) as one self-contained folder deliver/NAME.

    python tools/package.py NAME [--note "..."]

Contents: the circuit (kmb, kmx), QUALIFICATION.json, the exact native proof, the four kme logs,
and the complete generator: the candidate10 base bundle (hash-checked zip), every own tool, the
patch modules, and the reports of the mechanical passes. Refuses to package anything whose
QUALIFICATION.json is not QUALIFIED or whose hashes disagree. Writes FILES_SHA256.json, then a
zip of the folder next to it and prints both SHA-256 values.
"""
from pathlib import Path
import argparse, hashlib, json, shutil, zipfile, datetime

FG = Path(__file__).resolve().parents[1]
BASE_ZIP = FG / 'inputs/candidate10/fusion_invsqrt_q48_candidate10_qualified.zip'
BASE_ZIP_SHA = '1327fcb6745453fdcb070c75363998889d55e6997b4de957bffab6f42776c2f9'
MAC_ENGINE = Path('/Users/asad.ali/Quantum-Kaggle/local_team/dqi_arch/mac_runtime/kickmix.cpython-313-darwin.so')
TOOLS = ['env.sh', 'macrun.py', 'build_variant.py', 'prove_any.py', 'kmx_to_kmb.py', 'pipeline.sh', 'compose.sh',
         'qualify.sh', 'official.sh', 'package.py', 'postpass.py', 'hold_pass.py', 'kmsim.py', 'audit_affine.py', 'audit_pairs.py',
         'merge_zpow.py', 'audit_runs.py', 'audit_funcdep.py', 'refit_angles.py', 'record.py', 'savings.py', 'audit_rank.py', 'audit_debts.py', 'audit_debts_later.py', 'audit_quadmap.py']


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('name')
    ap.add_argument('--note', default='')
    ap.add_argument('--extra', action='append', default=[],
                    help='file or directory (relative to FG) the patches load by path; copied to generator/fg/<path>')
    args = ap.parse_args()
    name = args.name
    run = FG / 'runs' / name
    final = run / 'final'
    q = json.loads((final / 'QUALIFICATION.json').read_text())
    assert q['status'] == 'QUALIFIED_EXACT_PROOF_AND_FOUR_KME_SALTS', q['status']
    assert q['kmb_sha256'] == sha(final / f'{name}.kmb') and q['kmx_sha256'] == sha(final / f'{name}.kmx')
    proof = json.loads((final / f'{name}.proof.json').read_text())
    assert proof['status'] == 'PASS_EXACT_NATIVE_TEXT_ALL_REQUESTED_INPUTS_ALL_HMR_TRANSCRIPTS'
    assert proof['circuit_sha256'] == q['kmb_sha256'] and proof['proved_inputs'] == 3133452
    assert sha(BASE_ZIP) == BASE_ZIP_SHA
    out = FG / 'deliver' / name
    assert not out.exists(), f'{out} already exists; packages are written once'
    (out / 'proof').mkdir(parents=True)
    (out / 'kme').mkdir()
    gen = out / 'generator'
    (gen / 'tools').mkdir(parents=True)
    (gen / 'patches').mkdir()
    (gen / 'base').mkdir()
    (gen / 'mechanical_passes').mkdir()
    for suffix in ('.kmb', '.kmx', '.build.json'):
        shutil.copy2(final / f'{name}{suffix}', out / f'{name}{suffix}')
    shutil.copy2(final / 'QUALIFICATION.json', out / 'QUALIFICATION.json')
    shutil.copy2(final / f'{name}.proof.json', out / 'proof' / f'{name}.proof.json')
    shutil.copy2(final / 'prove.log', out / 'proof' / 'prove.log')
    for s in ('default', '1', '2', '3'):
        shutil.copy2(final / f'kme_{s}.log', out / 'kme' / f'kme_{s}.log')
    official = final / 'OFFICIAL.json'
    official_note = 'Official Python verifier: not run for this candidate (kme only).'
    if official.exists():
        o = json.loads(official.read_text())
        assert o['status'] == 'OFFICIAL_PYTHON_VERIFIER_FOUR_SALTS_PASS' and o['kmb_sha256'] == q['kmb_sha256']
        (out / 'official').mkdir()
        shutil.copy2(official, out / 'official' / 'OFFICIAL.json')
        for s in ('default', '1', '2', '3'):
            shutil.copy2(final / f'official_{s}.log', out / 'official' / f'official_{s}.log')
        official_note = ('Official Python verifier (unchanged `verify_submission_invsqrt.py`, default batch 256, Mac kickmix engine), '
                         f"four salts PASS: default {o['scores']['default']:.6f}, 1 {o['scores']['1']:.6f}, 2 {o['scores']['2']:.6f}, "
                         f"3 {o['scores']['3']:.6f}; maximum **{o['maximum_measured_cost']:.6f}** (`official/`).")
    for tool in TOOLS:
        shutil.copy2(FG / 'tools' / tool, gen / 'tools' / tool)
    order_file = run / 'PATCH_ORDER.txt'
    beside = []
    if order_file.exists():
        lines = [line.split() for line in order_file.read_text().splitlines() if line.strip()]
        patches = [run / name for kind, name in lines if kind == 'patch']
        beside = [run / name for kind, name in lines if kind == 'with']
        shutil.copy2(order_file, gen / 'patches' / 'PATCH_ORDER.txt')
    else:
        patches = sorted(run.glob('*.py'))
    for p in patches + beside:
        if p.is_dir():
            shutil.copytree(p, gen / 'patches' / p.name)
        else:
            shutil.copy2(p, gen / 'patches' / p.name)
    shutil.copy2(BASE_ZIP, gen / 'base' / BASE_ZIP.name)
    extras = []
    for item in args.extra:
        source = FG / item
        target = gen / 'fg' / item
        target.parent.mkdir(parents=True, exist_ok=True)
        if source.is_dir():
            shutil.copytree(source, target)
        else:
            shutil.copy2(source, target)
        extras.append(item)
    shutil.copy2(run / 'build' / f'{name}raw.build.json', gen / 'mechanical_passes' / f'{name}raw.build.json')
    shutil.copy2(run / 'build' / f'{name}raw.kmx', gen / 'mechanical_passes' / f'{name}raw.kmx')
    for f in sorted(final.glob('s*.json')) + sorted(final.glob('r*.audit.json')) + sorted(final.glob('*.log')):
        if f.name.startswith('kme_') or f.name == 'prove.log':
            continue
        shutil.copy2(f, gen / 'mechanical_passes' / f.name)
    scores = q['scores']
    model = json.loads((final / f'{name}.build.json').read_text())['cost_model']
    patch_lines = '\n'.join(f'- `generator/patches/{p.name}` (SHA-256 `{sha(p)}`)' for p in patches) or '- none'
    patch_args = ' '.join(f'--patch generator/patches/{p.name}' for p in patches)
    extra_lines = ', '.join(f'`generator/fg/{e}`' for e in extras) or 'none'
    readme = f"""# Fusion invsqrt candidate `{name}`: Q{q['Q']}, maximum measured cost {q['maximum_measured_cost']:.4f}

Copyright 2026 Syed Asad Ali. Apache-2.0. Credits: Opus and Astra.

Packaged {datetime.datetime.now().astimezone().isoformat(timespec='seconds')}. No competition submission was made.
{args.note}

## Result (measured on the Mac, native arm64)

| Salt | Cost (kme) | Mean Toffolis | Verified shots |
|---|---:|---:|---:|
| default | {scores['default']:.6f} | {q['toffoli_count']['default']:.6f} | 200,540,928 |
| 1 | {scores['1']:.6f} | {q['toffoli_count']['1']:.6f} | 200,540,928 |
| 2 | {scores['2']:.6f} | {q['toffoli_count']['2']:.6f} | 200,540,928 |
| 3 | {scores['3']:.6f} | {q['toffoli_count']['3']:.6f} | 200,540,928 |

**Maximum over the four salts: {q['maximum_measured_cost']:.6f}** at Q{q['Q']}.
Exact expectation of the emitted circuit: {model['toffoli_like']} Toffoli-like, {model['T']:.0f} T, {model['generic_rotations']:.0f} generic
rotations (rotation charge {model['rotation_charge']:.6f}); modelled cost {model['modelled_cost']:.4f} (modelled, not measured).

- Circuit: `{name}.kmb` SHA-256 `{q['kmb_sha256']}`; `{name}.kmx` SHA-256 `{q['kmx_sha256']}`.
- Exact native proof: `proof/{name}.proof.json` (SHA-256 `{q['proof_sha256']}`): status
  `{proof['status']}`, all {proof['proved_inputs']:,} official inputs, every transcript of
  {proof['independent_HMR_variables']} HMR variables, exact phase equal to the frozen 50-bit ring26 oracle
  (digest `{proof['phase_units50_sha256']}`), input restored, scratch zero, resets on zero. Unchanged candidate07
  exact50 checker, oracle and its 5 positive + 9 negative self-tests.
- Verifier: `kme/kme_{{default,1,2,3}}.log`: the Rust kickmix-engine verifier driving the official
  `verify_submission_invsqrt.py` semantics (64 shots per input, original tolerance). On candidate10 this verifier
  reproduced the official default-salt receipt to the last digit (85,468.65187030888).
- {official_note}

## Generator (own code only)

Base: candidate10's complete hash-pinned generator tree, `generator/base/{BASE_ZIP.name}`
(SHA-256 `{BASE_ZIP_SHA}`), unmodified. No pinned source file is edited: patch modules replace functions on the live
module objects (`generator/tools/build_variant.py`), so every hash check in the frozen sources still runs.

Patches applied, in order:
{patch_lines}

Files the patches load by path (same relative layout under the working folder FG): {extra_lines}

Then the mechanical passes (`generator/tools/pipeline.sh`), each driven by a full-domain scan of all 3,133,452 inputs:
recomputed AND products held on a spare wire (`audit_pairs.py`, `hold_pass.py`), Toffoli-like gates whose product
is affine in the live wires replaced by Clifford or HMR + CZ (`audit_affine.py`, `postpass.py`). Their reports and the
pre-pass text are in `generator/mechanical_passes/`.

## Reproduce

```bash
# layout expected by generator/tools/env.sh: FG = this push's working folder
unzip generator/base/{BASE_ZIP.name} -d $FG/work/c10
cp {MAC_ENGINE} $FG/work/c10/narrow/base/official/kickmix/     # macOS engine beside the pinned Linux one
arch -arm64 /Library/Frameworks/Python.framework/Versions/3.13/bin/python3.13 -m venv $FG/.venv && $FG/.venv/bin/python -m pip install numpy==2.2.4
source generator/tools/env.sh
$MG $PY generator/tools/macrun.py generator/tools/build_variant.py --out OUT/build --name {name}raw --Q {q['Q']} {patch_args}
generator/tools/pipeline.sh OUT/build/{name}raw.kmx OUT/final {name} {q['Q']}   # passes + compile + exact proof
generator/tools/qualify.sh OUT/final {name}                                # kme, salts default 1 2 3
```
The emitted `{name}.kmb` must have SHA-256 `{q['kmb_sha256']}`.
"""
    (out / 'README.md').write_text(readme)
    files = {}
    for f in sorted(p for p in out.rglob('*') if p.is_file()):
        files[str(f.relative_to(out))] = dict(bytes=f.stat().st_size, sha256=sha(f))
    (out / 'FILES_SHA256.json').write_text(json.dumps(dict(name=name, files=files), indent=1) + '\n')
    archive = FG / 'deliver' / f'{name}.zip'
    with zipfile.ZipFile(archive, 'w', zipfile.ZIP_DEFLATED) as z:
        for f in sorted(p for p in out.rglob('*') if p.is_file()):
            z.write(f, str(Path(name) / f.relative_to(out)))
    result = dict(folder=str(out), manifest_sha256=sha(out / 'FILES_SHA256.json'), zip=str(archive),
                  zip_sha256=sha(archive), zip_bytes=archive.stat().st_size, kmb_sha256=q['kmb_sha256'],
                  maximum_measured_cost=q['maximum_measured_cost'])
    (FG / 'deliver' / f'{name}.DELIVERY.json').write_text(json.dumps(result, indent=1) + '\n')
    print(json.dumps(result, indent=1))


if __name__ == '__main__':
    main()
