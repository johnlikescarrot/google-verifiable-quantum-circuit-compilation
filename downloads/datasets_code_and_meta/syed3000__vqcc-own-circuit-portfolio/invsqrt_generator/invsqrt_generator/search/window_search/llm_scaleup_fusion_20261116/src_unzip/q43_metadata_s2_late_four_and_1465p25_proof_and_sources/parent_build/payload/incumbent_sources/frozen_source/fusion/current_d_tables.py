# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0.
# Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Full-domain care tables for another retired root bit through product forward."""
from pathlib import Path
import itertools
import json
import sys
import numpy as np

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE/'runtime/tools'))
import kmsim

def main():
    build=json.loads((HERE/'runtime/runs/baseline_raw/t13raw.build.json').read_text())
    cut=next(c for c in build['cuts'] if c['name']=='signed_product15')
    ops,regs=kmsim.parse((HERE/'runtime/runs/baseline_raw/t13raw.kmx').read_text())
    sim=kmsim.Sim(ops,regs['x']);sim.run(stop=cut['instruction_cut'])
    owner=cut['owners'];cols={}
    for prefix in ('v','D'):
        for i,w in enumerate(owner[prefix]):
            cols[f'{prefix}{i}']=np.unpackbits(sim.get(w).view(np.uint8),bitorder='little')[:sim.n]
    y=cols['v10'].astype(np.uint32)|(cols['v11'].astype(np.uint32)<<1)
    results=[]
    for start in (9,8,7,6):
        for extra in ([],['v9'],['v8'],['v8','v9'],['v7','v8','v9']):
            names=[f'D{i}' for i in range(start,13)]+extra
            key=sum(cols[n].astype(np.uint32)<<i for i,n in enumerate(names))
            uniq,idx=np.unique(key,return_index=True)
            exact=len(np.unique(key|(y<<len(names))))==len(uniq)
            results.append({'inputs':names,'rows':len(uniq),'joint_function':exact})
            if exact:
                rows=[[int((k>>i)&1) for i in range(len(names))]+[int(cols['v10'][r]),int(cols['v11'][r])] for k,r in zip(uniq,idx)]
                name=f'current_d_{start}_'+('_'.join(extra) or 'alone')
                (HERE/'search'/f'{name}.json').write_text(json.dumps({'inputs':names,'outputs':['v10','v11'],'rows':rows,'full_domain_inputs':sim.n,'source_cut':cut['name']}))
                for which,output in enumerate(('v10','v11')):
                    (HERE/'search'/f'{name}_{output}.json').write_text(json.dumps({'inputs':names,'rows':[r[:-2]+[r[-2+which]] for r in rows],'full_domain_inputs':sim.n}))
    (HERE/'search/current_d_tables_report.json').write_text(json.dumps(results,indent=2)+'\n')
    print(json.dumps(results,indent=1),flush=True)

if __name__=='__main__':main()
