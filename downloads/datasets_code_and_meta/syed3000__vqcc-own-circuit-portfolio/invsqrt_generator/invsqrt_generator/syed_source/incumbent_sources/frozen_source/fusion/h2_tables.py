# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0.
# Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Expose retained a5 and R to the exact H2 reconstruction search."""
from pathlib import Path
import json,sys
import numpy as np
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE/'runtime/tools'))
import kmsim

def main():
    build=json.loads((HERE/'runtime/runs/baseline_raw/t13raw.build.json').read_text())
    cut=next(c for c in build['cuts'] if c['name']=='second_coefficient')
    ops,regs=kmsim.parse((HERE/'runtime/runs/baseline_raw/t13raw.kmx').read_text())
    sim=kmsim.Sim(ops,regs['x']);sim.run(stop=cut['instruction_cut'])
    cols={}
    for role,ww in cut['owners'].items():
        for i,w in enumerate(ww):
            if w!='None':cols[f'{role}{i}']=np.unpackbits(sim.get(w).view(np.uint8),bitorder='little')[:sim.n]
    output=cols['H2'].astype(np.uint32);reports=[]
    for extras in ([],['v10'],['v8'],['v8','v10'],['D8','v10'],['D8','v8','v10'],['D7','D8','v10']):
        names=['D9','D10','D11','D12','H0','H1']+extras
        key=sum(cols[n].astype(np.uint32)<<i for i,n in enumerate(names))
        uniq,idx=np.unique(key,return_index=True)
        assert len(np.unique(key|(output<<len(names))))==len(uniq)
        rows=[[int((k>>i)&1) for i in range(len(names))]+[int(output[r])] for k,r in zip(uniq,idx)]
        name='h2_'+('_'.join(extras) or 'baseline')
        (HERE/'search'/f'{name}.json').write_text(json.dumps({'inputs':names,'rows':rows,'full_domain_inputs':sim.n,'source_cut':cut['name']}))
        reports.append({'file':name+'.json','inputs':names,'care_rows':len(rows)})
    print(json.dumps(reports,indent=1),flush=True)
if __name__=='__main__':main()
