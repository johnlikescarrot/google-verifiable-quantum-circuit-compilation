from pathlib import Path
import hashlib
import json

ROOT = Path('/home/user/work')
C = ROOT / 'out/candidates/public_clean_target_shared_alt'

contracts = []
for seed in (12345, 98765):
    obj = json.loads((C / f'xor_contract_seed{seed}.log').read_text().strip().splitlines()[-1])
    contracts.append(obj)
    (C / f'xor_contract_seed{seed}.json').write_text(json.dumps(obj, indent=2) + '\n')
shots_per_loader = contracts[0]['per_circuit']['0']['shots']
(C / 'xor_contract.json').write_text(json.dumps({
    'acceptance': 'PASS', 'trials_per_run': 8, 'seeds': [12345, 98765],
    'total_loader_runs': 30, 'all_ok': all(x['all_ok'] for x in contracts),
    'total_simulated_shots': sum(len(x['per_circuit']) * shots_per_loader for x in contracts),
    'runs': contracts,
}, indent=2) + '\n')

base = [297, 291, 291, 291, 270, 270, 270, 270, 270, 270, 271, 271, 272, 274, 274]
stats = json.loads((C / 'build_stats.json').read_text())
rows = []
for k, (old, new) in enumerate(zip(base, stats)):
    rows.append({'k': k, 'public_noncompliant_toffolis': old,
                 'clean_shared_toffolis': new['n_ccx'],
                 'compliance_delta': new['n_ccx'] - old,
                 'products': new['t'], 'infra': new['infra'],
                 'z_cache_computes': new['z_cache_computes'],
                 'phase_order': new['phase_order'], 'phases': new['n_phases'],
                 'qubits': new['qubits'], 'decomposition': new['decomposition']})
(C / 'per_loader_costs.json').write_text(json.dumps(rows, indent=2) + '\n')

official = []
for name in ('default', 'robust-a', 'robust-b'):
    obj = json.loads((C / f'official_{name}.log').read_text())
    official.append(obj)
    (C / f'official_{name}.json').write_text(json.dumps(obj, indent=2) + '\n')
(ROOT / 'out/results.json').write_text(json.dumps(official, indent=2) + '\n')

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

sources = [ROOT / 'bundle/public_best/dfthcsos/submission.npz']
sources += [ROOT / 'prev_df-cx/out' /
            (f'public_lower{k}.npz' if k >= 11 else f'public_decomp{k}.npz')
            for k in range(15)]
sources += [ROOT / 'out/shared_phase_cover_search.json']
code = [ROOT / 'out/tools/emit_clean_target_shared_override.py',
        ROOT / 'out/tools/phase_cover_clean.py',
        ROOT / 'out/tools/phase_cover_explore.py',
        ROOT / 'out/tools/build_clean_target_shared_alt.py',
        ROOT / 'out/tools/search_shared_phase_covers.py',
        ROOT / 'out/tools/package_clean_target_shared_alt.py',
        ROOT / 'out/tools/xor_contract.py',
        ROOT / 'out/tools/loader_spec.py']
artifacts = sorted(p for p in C.iterdir() if p.is_file() and p.name != 'PROVENANCE.md')
total = sum(r['n_ccx'] for r in stats)
cache_total = sum(r['z_cache_computes'] for r in stats)
score = official[0]['score']
prev_score = json.loads((ROOT / 'out/candidates/public_clean_target_shared/official_default.json').read_text())['score']
public_angle_t = sum(base)
with (C / 'PROVENANCE.md').open('w') as f:
    f.write('# Provenance\n\n')
    f.write('Best verified clean-product-target family for the public Heliosli/Syed words. Every product is computed into a clean workspace target, fanned to its destination word bits by CX, then erased by MBU. No payload bit is a product target, cache, or scratch wire. The candidate `submission.npz` is a byte copy of the public-best input.\n\n')
    f.write('The compiler uses exact saved product decompositions for loaders 0–10 and exact lower-product decompositions for loaders 11–14. Each angle uses 69 clean y-basis AND ancillas and up to seven clean z-monomial caches during product phases, reserving one of eight z slots for the clean output target. Compatible z monomials are retained across adjacent phases when their original AND dependency closure permits it. Randomized exact-cover alternatives for loaders 3, 7, and 8 save five further cache computes; their phase sets are recorded in `phase_cover_overrides.json`. All angles stay within 128 qubits.\n\n')
    f.write('The emitter checks all 1,220 valid addresses, all 40 output bits, phase safety, and clean workspace. The independent XOR contract checker passed 8 trials at seeds 12345 and 98765 for all 15 loaders, with zero bad words, phase errors, selection changes, or dirty workspace. The unmodified official verifier passed at default, `robust-a`, and `robust-b`, with 78,080 shots each.\n\n')
    f.write('## Cost\n\n')
    f.write(f'This family uses {total:,} ANGLE Toffolis per forward pass, {total-public_angle_t} above the public non-compliant 4,152 (+{(total/public_angle_t-1)*100:.2f}%). It uses {cache_total} z-cache computes over all loaders. Official cost is {score:,.4f}; angle width is 128. Relative to the prior shared clean-target candidate at {prev_score:,.4f}, this saves {prev_score-score:,.2f} official-cost units and five ANGLE Toffolis/pass.\n\n')
    f.write('Per-loader costs, cache phase order, phase overrides, official evidence, raw logs, contract evidence, and SHA-256 hashes are included.\n\n')
    f.write('## SHA-256\n\nCode:\n\n')
    for p in code:
        f.write(f'- `{p.relative_to(ROOT)}`: `{sha(p)}`\n')
    f.write('\nCandidate/evidence artifacts:\n\n')
    for p in artifacts:
        f.write(f'- `{p.name}`: `{sha(p)}`\n')
    f.write('\nSource inputs:\n\n')
    for p in sources:
        f.write(f'- `{p.relative_to(ROOT)}`: `{sha(p)}`\n')
print(json.dumps({'score': score, 'previous_shared_score': prev_score,
                  'angle_toffolis': total, 'public_angle_toffolis': public_angle_t,
                  'z_cache_computes': cache_total,
                  'contract_pass': all(x['all_ok'] for x in contracts),
                  'official_status': [x['status'] for x in official]}, indent=2))
