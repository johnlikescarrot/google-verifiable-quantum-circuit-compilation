"""Locate the physical coefficient bits in the actual hand-tuned Q43 circuit."""
import json
import sys
from pathlib import Path

import numpy as np

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'q43_pair'))
from shared import run,scan
from port_fit import coef


def numerical(n,seed):
    rng=np.random.default_rng(seed)
    x=np.concatenate([np.arange(1,1025),rng.integers(1,3133453,n//2-1024)]+
        [rng.integers(1<<k,min(3133453,2<<k),n//24+(i<n//2%12))for i,k in enumerate(range(10,22))]).astype(np.int64)
    k=(21-(np.searchsorted(1<<np.arange(23),x,side='right')-1))//2
    v=np.sqrt(16*(x<<(2*k))).astype(np.int64)-4096
    D=np.array(coef['D'])[v]
    return [int.from_bytes(np.packbits((D>>j)&1,bitorder='little'),'little') for j in range(13)]


def collect(n,seed):
    ds=numerical(n,seed);one=(1<<n)-1
    lookup={v^(one if flip else 0):(j,flip)for j,v in enumerate(ds) for flip in (0,1)}
    snapshots=[];intervals=[];previous=();count=0;direct=[];best=[]
    def visit(row,op,q,b,rec,cm,full):
        nonlocal previous,count,best
        if op.name not in ('CCX','CCZ','HMR','CSWAP'):return
        phys={j:lookup[v] for j,v in enumerate(q)if v in lookup}
        bit0=tuple((j,k[1])for j,k in phys.items()if k[0]==0)
        if bit0!=previous:
            if previous:intervals[-1][1]=row-1
            if bit0:intervals.append([row,None,bit0])
            previous=bit0
        if len(phys)>=11 and (not best or row-best[-1][0]>=50):best.append((row,phys))
        if bit0 and op.name!='HMR' and any(w in op.qs for w,fl in bit0):
            direct.append((row,op.line,bit0,cm.bit_count()/n))
        if row in (5157,9550) or 5100<=row<=5200 and row%5==0:snapshots.append((row,phys))
    run(n,seed,visit)
    return dict(intervals=intervals,explicit_touches=direct,almost_full_D=best,divider_entry=snapshots)


if __name__=='__main__':
    r=collect(8192,25219);(HERE/'coef_ports.json').write_text(json.dumps(r,indent=1)+'\n')
    print('D0 segments',r['intervals'][:24],'last',r['intervals'][-10:])
    print('native paid touches',len(r['explicit_touches']),'full D samples',len(r['almost_full_D']))
    print('max spans',sorted(r['intervals'],key=lambda v:-(v[1]-v[0]))[:8])
    print('examples',[(a,{str(k):v for k,v in c.items() if v[0]==0})for a,c in r['almost_full_D'][::max(1,len(r['almost_full_D'])//9)]])
