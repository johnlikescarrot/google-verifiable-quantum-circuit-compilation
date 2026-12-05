"""Compose arbitrary-input custom width cuts before terminal HMR retiming."""
from pathlib import Path
import json,difflib,subprocess,sys
from carry_checkpoint import transform
from hoist_with_map import transform as hoist
from custom_outer_cuts import specialized_sum_block,flag_carry,tail_pair,phase_sum,prove
W=Path('/workspaces/dfthc_work/sol_inv2')
prove()
ls=(W/'inv_syed/syed_af846e54.kmx').read_text().splitlines()
chosen=json.loads((W/'out/analysis/syed_outer_width_stage1.json').read_text())['selected']
raw=transform(ls,chosen)
equal=[(i,j,k) for op,i,j,k,l in difflib.SequenceMatcher(None,ls,raw,autojunk=False).get_opcodes() if op=='equal']
def lift(n):
    for i,j,k in equal:
        if i<n<=j:return k+n-i
    raise ValueError(n)
specs=[(25155,25188,specialized_sum_block),(27716,27734,flag_carry),
       (27735,27739,tail_pair),(30244,30248,phase_sum)]
replace={};delete=set()
for start,stop,builder in specs:
    old=ls[start-1:stop];left,right=lift(start),lift(stop)
    assert raw[left-1:right]==old
    replace[left]=builder(old);delete.update(range(left,right+1))
out=[]
for n,l in enumerate(raw,1):
    out+=replace.get(n,[])
    if n not in delete:out.append(l)
new,_,meta=hoist(out)
pre='syed_outer_width_stage3_pre'
(W/f'out/analysis/{pre}.kmx').write_text('\n'.join(new)+'\n')
(W/f'out/analysis/{pre}.json').write_text(json.dumps(dict(source='inv_syed/syed_af846e54.kmx',checkpoints=chosen,
    custom_windows=[[s,t,b.__name__] for s,t,b in specs],hoist=meta),indent=2))
old=(W/'inv_syed/syed_hoist.kmx').read_text().splitlines()
equal=[(i,j,k) for op,i,j,k,l in difflib.SequenceMatcher(None,old,new,autojunk=False).get_opcodes() if op=='equal']
mapfile=f'out/analysis/{pre}_equal_map.json';(W/mapfile).write_text(json.dumps(equal))
subprocess.run([sys.executable,'-B','out/tools/build_outer_width_stage2.py','--source',f'out/analysis/{pre}.kmx',
    '--map',mapfile,'--tag','syed_outer_width_stage3'],cwd=W,check=True)
print('BUILT_STAGE3',flush=True)
