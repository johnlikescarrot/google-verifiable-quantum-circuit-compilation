# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0.
# Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Enumerate endpoint cache schedules under the exact walk's scratch capacity model."""
from pathlib import Path
import itertools,json
import numpy as np
HERE=Path(__file__).resolve().parent

def main():
    basis=json.loads((HERE/'runtime/work/c10/narrow/research/ring26_phase/basis.json').read_text())
    slots=basis['slots'];pos={p:i for i,p in enumerate(slots)}
    feature=[max([0]+[(2 if pos[p] in (4,5) else 1) for p in (13+k,(12-k)%26) if pos[p]<=8]) for k in range(13)]
    keys=[(11,13,0,2),(10,14,0,3),(9,15,1,4),(7,17,3,6),(6,18,4,7),(5,19,5,8),(1,23,9,12)]
    masks=np.arange(1<<12,dtype=np.uint16)
    e=np.array([[(m>>(k-1)&1) if k else 0 for k in range(13)] for m in masks],dtype=np.int8)
    ec=e.sum(axis=1);adj=e.copy();adj[:,:12]+=e[:,1:]
    cap=np.array([4 if k<8 else 3 for k in range(13)])-feature
    best=-1;results=[]
    for rm in range(1<<len(keys)):
        r=np.array([sum(bool(rm>>i&1) and a<=k<=b for i,(_,_,a,b) in enumerate(keys)) for k in range(13)])
        free=cap-r-adj;valid=np.all(free>=0,axis=1);f=(free>=1)
        scores=ec+f.sum(axis=1)+rm.bit_count();scores[~valid]=-999
        peak=int(scores.max())
        if peak<best:continue
        if peak>best:best=peak;results=[]
        for ix in np.flatnonzero(scores==best):
            results.append({'E_HOLD':[i+1 for i in range(12) if int(masks[ix])>>i&1],'F_HOLD':np.flatnonzero(f[ix]).tolist(),'R2':[list(keys[i]) for i in range(len(keys)) if rm>>i&1],'modelled_total_holds':best})
    out={'status':'EXHAUSTIVE_INTERVAL_CAPACITY_MODEL_NOT_NATIVE_PROOF','feature_scratch':feature,'capacity_after_feature':cap.tolist(),'maximum_holds':best,'optimal_schedules':results}
    (HERE/'search/endpoint_hold_schedules.json').write_text(json.dumps(out,indent=2)+'\n')
    print({k:v for k,v in out.items() if k!='optimal_schedules'});print('ties',len(results));print(results[:5])
if __name__=='__main__':main()
