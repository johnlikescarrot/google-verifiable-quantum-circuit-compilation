# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0.
# Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Full-domain care tables of high coefficient bits at the pre-row cut."""
from pathlib import Path
import json,sys
import numpy as np
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE/'runtime/tools'))
import kmsim

def main():
    b=json.loads((HERE/'runtime/runs/baseline_raw/t13raw.build.json').read_text())
    cut=next(c for c in b['cuts'] if c['name']=='second_H3_ready')
    ops,regs=kmsim.parse((HERE/'runtime/runs/baseline_raw/t13raw.kmx').read_text())
    s=kmsim.Sim(ops,regs['x']);s.run(stop=cut['instruction_cut'])
    cols={f'{role}{i}':np.unpackbits(s.get(w).view(np.uint8),bitorder='little')[:s.n] for role,ww in cut['owners'].items() for i,w in enumerate(ww) if w!='None'}
    report=[]
    for target in [f'D{i}' for i in range(6,12)]+['H3']:
        names=[f'D{i}' for i in range(7,13)]+['H0','H1','H2','H3','v8','v10']
        names=[n for n in names if n!=target]
        key=sum(cols[n].astype(np.uint32)<<i for i,n in enumerate(names))
        uniq,idx=np.unique(key,return_index=True)
        y=cols[target].astype(np.uint32)
        exact=len(np.unique(key|(y<<len(names))))==len(uniq)
        report.append({'target':target,'inputs':names,'care_rows':len(uniq),'function':exact})
        if exact:
            rows=[[int((k>>i)&1) for i in range(len(names))]+[int(y[r])] for k,r in zip(uniq,idx)]
            (HERE/'search'/f'coef2_high_{target}.json').write_text(json.dumps({'inputs':names,'rows':rows,'full_domain_inputs':s.n,'source_cut':cut['name']}))
    (HERE/'search/coef2_high_report.json').write_text(json.dumps(report,indent=2))
    print(json.dumps(report,indent=1),flush=True)
if __name__=='__main__':main()
