#!/usr/bin/env python3
"""Build the best XOR-compliant family with relaxed cache transitions."""
from __future__ import annotations
import hashlib,json,os,shutil,subprocess
from pathlib import Path

ROOT=Path('/home/user/work')
PY=ROOT/'prev_df-cx/out/venv/bin/python'
BASE_BUILDER=ROOT/'out/tools/build_cap8s_v3_candidate.py'
BASE=ROOT/'out/candidates/public_clean_target_cap8s_v3'
AFFINE_PARENT=ROOT/'out/candidates/public_clean_target_cap8s_affine_k2k8k10_v1'
CAND=ROOT/'out/candidates/public_clean_target_cap8s_relaxed_affine_k0k2k8k10_v1'
EMITTER=ROOT/'out/tools/emit_affine_loader.py'
MAPS={2:([1,2,4,9],8),8:([1,2,4,8],1),10:([3,1,4,8],1)}

def run(cmd,env=None): subprocess.run([str(x) for x in cmd],check=True,env=env)

def write_hashes():
    files=sorted(p for p in CAND.rglob('*') if p.is_file() and p.name!='SHA256SUMS')
    lines=[]
    for p in files:
        h=hashlib.sha256(p.read_bytes()).hexdigest()
        lines.append(f'{h}  {p.relative_to(CAND).as_posix()}')
    (CAND/'SHA256SUMS').write_text('\n'.join(lines)+'\n')

def main():
    run([PY,BASE_BUILDER])
    CAND.mkdir(parents=True,exist_ok=True)
    shutil.copytree(BASE,CAND,dirs_exist_ok=True)
    for pat in ('official_*.json','official_*.err','xor_contract*.json','xor_contract*.log'):
        for p in CAND.glob(pat): p.unlink()
    (CAND/'decompositions').mkdir(exist_ok=True);(CAND/'plans').mkdir(exist_ok=True);(CAND/'code').mkdir(exist_ok=True)
    stats=json.loads((CAND/'build_stats.json').read_text());by_k={int(x['k']):x for x in stats}
    for k in range(15):
        name=f'public_lower{k}.npz' if k>=11 else f'public_decomp{k}.npz'
        src=ROOT/'prev_df-cx/out'/name
        shutil.copy2(src,CAND/'decompositions'/f'source_{name}')
        by_k[k]['out']=f'angle_k_{k}.kmb'
        if k not in (0,*MAPS): by_k[k]['decomposition']=f'decompositions/source_{name}'
    # Use the exact relaxed 11-cache phase plan for k0.
    k0_dest=CAND/'plans/relaxed_plan_k0.json'
    if not k0_dest.exists():
        shutil.copy2(ROOT/'out/affine_trials/k0_relaxed/identity_miss6.plan.json',k0_dest)
    env=os.environ.copy();env['PLAN_IN']=str(CAND/'plans/relaxed_plan_k0.json');env['PLAN_OUT']=str(CAND/'plans/plan_k0.json')
    p=subprocess.run([str(PY),str(EMITTER),'--k','0','--decomp',str(ROOT/'prev_df-cx/out/public_decomp0.npz'),
        '--words',str(CAND/'submission.npz'),'--out',str(CAND/'angle_k_0.kmb'),
        '--decomp-out',str(CAND/'decompositions/affine_decomp0.npz'),
        '--rows','1','2','4','8','--offset','0'],env=env,text=True,capture_output=True,check=True)
    r=json.loads(p.stdout);by_k[0].update(r);by_k[0].update({'emitter':'cap8s_affine_relaxed',
        'decomposition':'decompositions/affine_decomp0.npz','plan_path':'plans/plan_k0.json'})
    # Re-emit the three fully-screened affine z-coordinate wins from their exact plans.
    for k,(rows,offset) in MAPS.items():
        plan_dst=CAND/'plans'/f'affine_plan_k{k}.json'
        if not plan_dst.exists():shutil.copy2(AFFINE_PARENT/'plans'/f'affine_plan_k{k}.json',plan_dst)
        env=os.environ.copy();env['PLAN_IN']=str(plan_dst);env['PLAN_OUT']=str(plan_dst)
        p=subprocess.run([str(PY),str(EMITTER),'--k',str(k),
            '--decomp',str(ROOT/'prev_df-cx/out'/f'public_decomp{k}.npz'),
            '--words',str(CAND/'submission.npz'),'--out',str(CAND/f'angle_k_{k}.kmb'),
            '--decomp-out',str(CAND/'decompositions'/f'affine_decomp{k}.npz'),
            '--rows',*[str(x) for x in rows],'--offset',str(offset)],
            env=env,text=True,capture_output=True,check=True)
        r=json.loads(p.stdout);by_k[k].update(r);by_k[k].update({'emitter':'cap8s_affine',
            'decomposition':f'decompositions/affine_decomp{k}.npz',
            'plan_path':f'plans/affine_plan_k{k}.json'})
    (CAND/'build_stats.json').write_text(json.dumps(stats,indent=2)+'\n')
    transforms={'0':{'rows':[1,2,4,8],'offset':0,'definition':'z_old=M z_new XOR offset',
                     'cache_planner':'relaxed transition closure'},
                **{str(k):{'rows':rows,'offset':offset,'definition':'z_old=M z_new XOR offset'} for k,(rows,offset) in MAPS.items()}}
    (CAND/'affine_transforms.json').write_text(json.dumps(transforms,indent=2)+'\n')
    extra={'screen_affine_low_z.py':'out/tools/screen_affine_low_z.py',
           'screen_nonlinear_low_z.py':'out/tools/screen_nonlinear_low_z.py',
           'screen_y_permutation_basis.py':'out/tools/screen_y_permutation_basis.py',
           'prove_affine_k0_helly.py':'out/tools/prove_affine_k0_helly.py',
           'relaxed_seq_zplan.py':'out/tools/relaxed_seq_zplan.py',
           'test_relaxed_loader.py':'out/tools/test_relaxed_loader.py',
           'test_relaxed_k0_affine.py':'out/tools/test_relaxed_k0_affine.py',
           'build_relaxed_affine_candidate.py':'out/tools/build_relaxed_affine_candidate.py',
           'emit_affine_loader.py':'out/tools/emit_affine_loader.py'}
    for name,src in extra.items():shutil.copy2(ROOT/src,CAND/'code'/name)
    research=CAND/'research';research.mkdir(exist_ok=True)
    for name in ('affine_low_z_screen.json','nonlinear_low_z_screen.json','y_permutation_basis_screen.json',
                 'affine_k0_helly_bounds.json','affine_k0_p9_11.json','k0_relaxed_cache_screen.json',
                 'k0_weak_affine_exact_floor.json','affine_k3_affine_screen.json'):
        src=ROOT/'out'/name
        if src.exists():shutil.copy2(src,research/name)
    shutil.copy2(AFFINE_PARENT/'affine_low_z_screen.json',CAND/'affine_low_z_screen.json')
    (CAND/'REBUILD.sh').write_text('#!/usr/bin/env bash\nset -euo pipefail\n'
        '/home/user/work/prev_df-cx/out/venv/bin/python '
        '/home/user/work/out/tools/build_relaxed_affine_candidate.py\n')
    (CAND/'REBUILD.sh').chmod(0o755)
    total=sum(int(x['n_ccx']) for x in stats)
    (CAND/'PROVENANCE.md').write_text(
        '# Relaxed-cache affine clean-target ANGLE family\n\n'
        f'Candidate construction emits {total:,} ANGLE Toffolis per forward pass at 128 qubits per angle. '
        'It begins from the exact public-word cap8s_v3 decompositions, reduces loader 0 from 12 to 11 z-cache computes '
        'with a relaxed sequence planner, then applies the exhaustive affine wins on loaders 2, 8, and 10.\n\n'
        'The relaxed planner requires a valid monomial factorization when a cache is newly computed, when a cache is '
        'erased, and for final cleanup. It allows a retained cache to remain live after its compute-time factors expire. '
        'The exact emitter checks all 1,220 valid addresses, arbitrary payload XOR, selection restoration, phase correction, '
        'and clean workspace.\n\n'
        'The build copies the 4,250-Toffoli parent, emits k0 from `plans/relaxed_plan_k0.json`, and emits k2/k8/k10 from '
        'their saved affine plans. Run `./REBUILD.sh`, then rerun the XOR-contract checker and official verifier salts. '
        'Verification JSONs are added after those checks. The family is derived from the public Heliosli words; see '
        '`affine_transforms.json`, `build_stats.json`, and `research/` for maps, counts, and search bounds.\n')
    write_hashes()
    print(json.dumps({'candidate':str(CAND),'ccx_total':total,
        'per_loader':[int(x['n_ccx']) for x in stats],
        'qubits_max':max(int(x['qubits']) for x in stats)},indent=2))

if __name__=='__main__':main()
