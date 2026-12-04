"""Measure the joint support available for losslessly folding the shift bits into stable divider wires."""
from accum import *
import numpy as np,kickmix as km
from collections import Counter
windows=[(9550,10100),(10550,11570),(11567,11840),(12200,12500),(10550,14900)]
lines=scan.SRC.read_text().splitlines();wanted={a:sorted(set(range(43))-set(j for i in range(a,b) if i in ops for j in ops[i].qs)) for a,b in windows}
cut=sorted(wanted);chunks=[km.Circuit('\n'.join(lines[a:b])) for a,b in zip([0]+cut[:-1],cut)]
seen={a:np.zeros(1<<len(w),bool) for a,w in wanted.items()};N=3133452;B=32768
for l in range(0,N,B):
 x=np.arange(l+1,min(l+B,N)+1,dtype=np.uint64);sim=km.Simulator(len(x),seed=l+481)
 sim.write_across_shots([km.q(i) for i in range(22)], ((x[None,:]>>np.arange(22,dtype=np.uint64)[:,None])&1).astype(bool))
 for a,ch in zip(cut,chunks):
    sim.do(ch);bits=sim.read_across_shots([km.q(j) for j in wanted[a]])
    v=sum(p.astype(np.uint32)<<j for j,p in enumerate(bits));seen[a][v]=True
 if l==0 or l+B>=N: print(l,[(a,len(wanted[a]),int(v.sum())) for a,v in seen.items()],flush=True)
summary={a:dict(wires=wanted[a],support=list(map(int,np.flatnonzero(p)))) for a,p in seen.items()};(H/'idle_domain.json').write_text(json.dumps(summary))
