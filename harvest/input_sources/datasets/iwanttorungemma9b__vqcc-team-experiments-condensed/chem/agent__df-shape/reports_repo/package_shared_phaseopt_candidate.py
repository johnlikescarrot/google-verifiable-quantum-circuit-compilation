"""Package and hash the verified alternate shared-cache phase-cover build."""
from __future__ import annotations

import hashlib
import json
import shutil
from pathlib import Path

ROOT = Path('/home/user/work')
CAND = ROOT / 'out/candidates/public_clean_cover_late_shared_phaseopt'
SOURCE = ROOT / 'bundle/df_compiler/candidate_late/submission.npz'
DECOMP = ROOT / 'bundle/df_compiler/dfcx_decomp'
SCREEN = ROOT / 'out/experiments/shared_cache_phase_cover_alternatives.json'
PLANS_OUT = CAND / 'phase_plans.json'
CODE = [
    ROOT / 'out/screen_shared_phase_cover_alternatives.py',
    ROOT / 'out/build_shared_phase_cover_alternative.py',
    ROOT / 'out/emit_compliant_shared.py',
    ROOT / 'bundle/df_compiler/tools/emit_compliant.py',
    ROOT / 'bundle/df_compiler/tools/emit_clean_target_shared.py',
    ROOT / 'bundle/df_compiler/tools/phase_cover.py',
    ROOT / 'bundle/df_compiler/tools/loader_spec.py',
    ROOT / 'bundle/df_compiler/tools/xor_contract.py',
]


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open('rb') as f:
        for block in iter(lambda: f.read(1 << 20), b''):
            h.update(block)
    return h.hexdigest()


def main() -> None:
    screen = json.loads(SCREEN.read_text())
    phase_plans = {
        'source': str(SCREEN),
        'per_loader': {str(row['k']): row['best_phase_plan'] for row in screen
                       if row.get('best_phase_plan') is not None},
    }
    PLANS_OUT.write_text(json.dumps(phase_plans, indent=2) + '\n')
    stats = json.loads((CAND / 'build_stats.json').read_text())
    contract_runs = [json.loads((CAND / f'xor_contract_seed{s}.json').read_text())
                     for s in (12345, 98765)]
    official = [json.loads((CAND / f'verify_{s}.json').read_text())
                for s in ('default', 'robust-a', 'robust-b')]
    if sum(r['n_ccx'] for r in stats) != 4255 or max(r['qubits'] for r in stats) != 128:
        raise SystemExit('unexpected aggregate loader resources')
    if not all(r.get('all_ok') for r in contract_runs):
        raise SystemExit('XOR contract failed')
    if not all(r.get('status') == 'PASS' for r in official):
        raise SystemExit('official verifier failed')
    summary = {
        'status': 'PASS', 'trials_per_seed': 8, 'seeds': [12345, 98765],
        'circuits_per_seed': [len(r['per_circuit']) for r in contract_runs],
        'bad_outputs': sum(v['bad'] for r in contract_runs for v in r['per_circuit'].values()),
        'toffoli_per_pass': contract_runs[0]['toffoli'] / 2, 'runs': contract_runs,
    }
    (CAND / 'xor_contract.json').write_text(json.dumps(summary, indent=2) + '\n')
    artifacts = sorted(p for p in CAND.iterdir() if p.is_file() and p.name != 'PROVENANCE.md')
    lines = [
        '# Provenance', '',
        'This candidate uses the unchanged public `(R=8, B=143, C=44)` factorization and exact product decompositions in `bundle/df_compiler`. Six loaders (2, 5, 7, 9, 12, 14) use alternate optimal phase covers found by `screen_shared_phase_cover_alternatives.py`; the remaining loaders use the deterministic shared-cache cover. Each emitted circuit is self-checked on every valid address.', '',
        'The 15 loaders use 4,255 forward Toffolis/pass, with 128 qubits maximum. The official score is 303,797,040.1842402 (`lambda_eff=46.8935195217`, `T_total=15,172`, `Q_total=427`).', '',
        'The arbitrary-payload XOR contract passed all 15 loaders at 8 trials each for seeds 12345 and 98765 (zero bad word, phase, selection, or workspace results). The unmodified official verifier passed at default, `robust-a`, and `robust-b`, each with 78,080 verified shots.', '',
        '## Builder source hashes', '', '```text',
    ]
    lines.extend(f'{sha256(p)}  {p.relative_to(ROOT)}' for p in CODE)
    lines.extend(['```', '', '## Input and phase-plan hashes', '', '```text',
                  f'{sha256(SOURCE)}  {SOURCE.relative_to(ROOT)}',
                  f'{sha256(SCREEN)}  {SCREEN.relative_to(ROOT)}',
                  f'{sha256(PLANS_OUT)}  {PLANS_OUT.name}'])
    for k in range(15):
        name = f'public_lower{k}.npz' if k >= 11 else f'public_decomp{k}.npz'
        p = DECOMP / name
        lines.append(f'{sha256(p)}  {p.relative_to(ROOT)}')
    lines.extend(['```', '', '## Candidate artifact hashes', '', '```text'])
    lines.extend(f'{sha256(p)}  {p.name}' for p in artifacts)
    lines.extend(['```', ''])
    (CAND / 'PROVENANCE.md').write_text('\n'.join(lines))
    print(json.dumps({'xor_contract': summary['status'], 'official': [r['status'] for r in official],
                      'forward_loader_toffolis': sum(r['n_ccx'] for r in stats),
                      'score': official[0]['score'], 'artifacts': len(artifacts)}, indent=2))


if __name__ == '__main__':
    main()
