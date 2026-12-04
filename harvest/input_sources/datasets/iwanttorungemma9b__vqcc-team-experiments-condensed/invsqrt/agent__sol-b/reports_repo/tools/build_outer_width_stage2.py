"""Compose independently proved outer/cleanup width reductions."""
from pathlib import Path
import json, re, argparse
from build_phase_cone_width import cone
W=Path('/workspaces/dfthc_work/sol_inv2')
p=argparse.ArgumentParser();p.add_argument('--source',default='out/analysis/syed_outer_width_stage1.kmx');p.add_argument('--map',default='out/analysis/syed_outer_width_stage1_equal_map.json');p.add_argument('--tag',default='syed_outer_width_stage2');p.add_argument('--deep-late',action='store_true');args=p.parse_args()
ls=(W/args.source).read_text().splitlines()
eq=json.loads((W/args.map).read_text())
def lift(n):
    for i,j,k in eq:
        if i<n<=j:return k+n-i
    raise ValueError(n)
fresh=max(int(b) for l in ls for b in re.findall(r'\bb(\d+)\b',l))+1
replace={};after={};deleted=set()
for n in [26255,26257,26342,26344,26428,26429]:deleted.add(lift(n))
replace[lift(26427)]=['CCX q21 q48 q50'];deleted.add(lift(26427))
block,phase=cone(ls,lift(26722),lift(26876),fresh);fresh=phase['new_bits'][1]
replace[lift(26722)]=block;deleted.update(range(lift(26722),lift(26876)+1))
# Long late lookup-product lifetime, optionally releasing six products jointly.
if not args.deep_late:
    after[lift(35954)]=[f'HMR q29 b{fresh}',f'CZ q21 q22 if b{fresh}'];fresh+=1
    replace[lift(37519)]=['CCX q21 q22 q29',ls[lift(37519)-1]];deleted.add(lift(37519))
else:
    def erasures(specs):
        global fresh
        body=[]
        for target,controls in specs:
            bit=fresh;fresh+=1
            body+=[f'HMR q{target} b{bit}',' '.join(['CZ' if len(controls)==2 else 'CCZ']+[f'q{j}' for j in controls]+['if',f'b{bit}'])]
        return body
    after[lift(36142)]=erasures([(29,[21,22]),(55,[14,21]),(54,[40,51]),(21,[28,51]),(22,[28,41]),(14,[28,40])])
    replace[lift(36739)]=['CCX q28 q40 q14','CCX q28 q51 q21','CCX q28 q41 q22','CCX q40 q51 q54','CCX q14 q21 q55',ls[lift(36739)-1]];deleted.add(lift(36739))
    after[lift(36742)]=erasures([(30,[14,22]),(60,[14,21,22]),(55,[14,21]),(14,[28,40])])
    replace[lift(37516)]=['CCX q28 q40 q14','CCX q21 q22 q29','CCX q14 q22 q30','CCX q14 q21 q55','CCX q14 q29 q60',ls[lift(37516)-1]];deleted.add(lift(37516))
# Reconstruct q21 only at its next contact, then cancel its old HMR phase.
bit=fresh;fresh+=1
after[lift(25987)]=[f'HMR q21 b{bit}']
replace[lift(26012)]=['CX q24 q21','CX q59 q24','CCX q0 q24 q21','CX q59 q24',f'Z q21 if b{bit}',ls[lift(26012)-1]];deleted.add(lift(26012))
out=[]
for n,l in enumerate(ls,1):
    out.extend(replace.get(n,[]))
    if n not in deleted:out.append(l)
    out.extend(after.get(n,[]))
tag=args.tag
(W/f'out/analysis/{tag}.kmx').write_text('\n'.join(out)+'\n')
(W/f'out/analysis/{tag}.json').write_text(json.dumps(dict(source=args.source,phase_cone=phase,
    low_product_extra=1,late_product_extra=1,deferred_flag_extra=1,phase_cone_expected_extra='-1/524288'),indent=2))
print('BUILT',len(out))
