"""Build the exact one-Toffoli q29 eviction on the 13b5 base."""
from pathlib import Path
import hashlib, json, re, shutil
import kickmix as km

W = Path('/workspaces/dfthc_work/sol_inv2')
source = 'out/analysis/lead_13b5bf7a.kmx'
proof_path = W / 'out/analysis/lead_13b5bf7a_width_exact_certificates.json'
proof = json.loads(proof_path.read_text())
record = next(r for r in proof['certified']
              if r['target'] == 29 and r['start'] == 34999 and r['stop'] == 36349
              and r['erase']['terms'] == [[21, 22]]
              and r['reload']['terms'] == [[21, 22]])
lines = (W / source).read_text().splitlines()
start, stop = record['start'], record['stop']
for n in range(start + 1, stop):
    assert 'q29' not in lines[n - 1].split(), (n, lines[n - 1])
assert record['errors'] == []
assert not lines[start - 1].startswith('PUSH_CONDITION')
assert not lines[stop - 1].startswith('PUSH_CONDITION')
maxbit = max(int(v) for line in lines for v in re.findall(r'\bb(\d+)\b', line))
fresh = maxbit + 1
out = []
for n, line in enumerate(lines, 1):
    if n == stop:
        out.append('CCX q21 q22 q29')
    out.append(line)
    if n == start:
        out.extend([f'HMR q29 b{fresh}', f'CZ q21 q22 if b{fresh}'])

circuit = km.Circuit('\n'.join(out))
dest = W / 'out/candidates/lead_13b5bf7a_q29_v1'
dest.mkdir(exist_ok=False)
circuit.to_file(str(dest / 'invsqrt.kmb'), format='kmb')
circuit.to_file(str(dest / 'invsqrt.kmx'), format='kmx')
shutil.copy2(proof_path, dest / 'width_certificates.json')
sha = hashlib.sha256((dest / 'invsqrt.kmb').read_bytes()).hexdigest()
(dest / 'PROVENANCE.md').write_text(f'''# 13b5bf7a q29 width component

Built from `{source}` (parent KMB SHA-256 `13b5bf7a18bce52a19c17e929869b852c0a1bb58d1d49bd7781570cc9ca762c9`) using `out/tools/build_lead_13b5_q29_eviction.py`. Candidate KMB SHA-256: `{sha}`.

The exact all-input/all-outcome certificate proves q29 = q21*q22 at source boundary {start}. HMR erasure uses the exact correction `CZ q21 q22 if b{fresh}`; q29 is restored with `CCX q21 q22 q29` before boundary {stop}. This frees four late 62-live intervals for +1 expected Toffoli. This is a width component, not a standalone score improvement.
''')
print(json.dumps(dict(candidate=str(dest), sha256=sha, start=start, stop=stop,
                      covered_peaks=record['covered_peaks'], added_mean_toffoli=1), indent=2))
