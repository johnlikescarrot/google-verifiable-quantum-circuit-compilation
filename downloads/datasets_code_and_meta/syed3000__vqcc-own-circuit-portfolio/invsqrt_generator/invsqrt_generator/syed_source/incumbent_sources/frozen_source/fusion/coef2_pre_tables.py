# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0.
# Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Exact full-domain care tables for retiring a5 across coefficient forward 2."""
from pathlib import Path
import itertools,json,sys
import numpy as np
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE/'runtime/tools'))
import kmsim

def main():
    build=json.loads((HERE/'runtime/runs/baseline_raw/t13raw.build.json').read_text())
    cut=next(c for c in build['cuts'] if c['name']=='second_H3_ready')
    ops,regs=kmsim.parse((HERE/'runtime/runs/baseline_raw/t13raw.kmx').read_text())
    sim=kmsim.Sim(ops,regs['x']);sim.run(stop=cut['instruction_cut'])
    cols={}
    for role,ww in cut['owners'].items():
        for i,w in enumerate(ww):
            if w!='None':cols[f'{role}{i}']=np.unpackbits(sim.get(w).view(np.uint8),bitorder='little')[:sim.n]
    output=cols['v10'].astype(np.uint32);reports=[]
    for start in (10,9,8,7):
        for extras in ([],['v8'],['H0'],['H1'],['H2'],['H3'],['H1','H2'],['H2','H3'],['v8','H2'],['H0','H1','H2'],['H0','H1','H2','H3']):
            names=[f'D{i}' for i in range(start,13)]+extras
            key=sum(cols[n].astype(np.uint32)<<i for i,n in enumerate(names))
            uniq,idx=np.unique(key,return_index=True)
            exact=len(np.unique(key|(output<<len(names))))==len(uniq)
            record={'inputs':names,'rows':len(uniq),'function':exact};reports.append(record)
            if exact:
                rows=[[int((k>>i)&1) for i in range(len(names))]+[int(output[r])] for k,r in zip(uniq,idx)]
                name='coef2_pre_'+str(start)+'_'+('_'.join(extras) or 'alone')
                (HERE/'search'/f'{name}.json').write_text(json.dumps({'inputs':names,'rows':rows,'full_domain_inputs':sim.n,'source_cut':cut['name']}))
    (HERE/'search/coef2_pre_tables_report.json').write_text(json.dumps(reports,indent=2)+'\n')
    print(json.dumps([r for r in reports if r['function']],indent=1),flush=True)
if __name__=='__main__':main()
