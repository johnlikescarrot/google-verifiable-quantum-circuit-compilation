import json
import subprocess
import sys
from pathlib import Path

python = '/home/user/work/research/venv313/bin/python'
checker = '/home/user/work/out/xor_contract_local.py'
root = Path('/home/user/work/prev_pm-chem/out')
out = Path('/home/user/work/out/loader_calibration')
out.mkdir(exist_ok=True)
candidates = {
  4: root/'pmchem_tensor_unsigned_j4_t1_l5',
  5: root/'pmchem_tensor_unsigned_j5_t1_l5',
  6: root/'pmchem_tensor_unsigned_j6_t1_l5',
}
for j, path in candidates.items():
  seeds = {}
  for seed in (12345, 67890):
    cmd = [python, '-I', checker, str(path), '8', str(seed)]
    p = subprocess.run(cmd, text=True, capture_output=True)
    (out/f'j{j}_seed{seed}.log').write_text(p.stdout + p.stderr)
    try:
      result = json.loads(p.stdout.splitlines()[-1])
    except Exception:
      result = {'all_ok': False, 'returncode': p.returncode, 'tail': p.stdout[-4000:], 'stderr': p.stderr[-4000:]}
    seeds[str(seed)] = result
    print(json.dumps({'J':j,'seed':seed,'returncode':p.returncode,'all_ok':result.get('all_ok'),'toffoli':result.get('toffoli')}), flush=True)
    if p.returncode or not result.get('all_ok'):
      break
  summary = {'J':j,'path':str(path),'seeds':seeds,'all_ok':len(seeds)==2 and all(x.get('all_ok') for x in seeds.values())}
  (out/f'j{j}_xor_contract.json').write_text(json.dumps(summary,indent=2)+'\n')
  if not summary['all_ok']:
    print('FAILED', j, file=sys.stderr, flush=True)
