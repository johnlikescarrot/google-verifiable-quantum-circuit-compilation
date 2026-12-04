"""Screen phase debts on their zeroflag trajectory using all free quadratics accrued at multiple later times."""
from retire2 import sites
from accum import *
from bisect import bisect_right
from functools import reduce
N=8192; cap=1700; extent=1000
chosen=sorted((i for i,g in sites.items() if 9400<i<28000 and g>=1.0 and not scope[i]),key=lambda i:-sites[i])
sn={}; target={}; masks={};queued=[]
def see(i,o,q,c,recent,m,one):
    if i in chosen:
        target[i]=q[o.qs[0]]; queued.append(i)
    for j in queued[:]:
        if i>j:
            masks[j]=~c[ops[j].bs[0]]&one
            queued.remove(j)
    if 9400<i<29000 and not scope[i] and o.cond is None and o.name in ('HMR','CCX','CSWAP','CCZ','CX','X','SWAP'):
        sn[i]=tuple(q)
scan.run(N,886831,see);rows=sorted(sn);out=[]
for i in chosen:
    m=masks[i];t=target[i]&m;B=Basis();B.add(m,(i+1,())); old=[-1]*43; seen=set();nadded=0
    for r in rows[bisect_right(rows,i):]:
        if r-i>extent:break
        q=[x&m for x in sn[r]]; pairs=[]
        for j,x in enumerate(q):
            if x==old[j]:continue
            pairs.append((x,(j,)))
            for k in range(43):
                if k!=j:pairs.append((q[k]&x,tuple(sorted((j,k)))))
        old=q
        for p,co in pairs:
            if p not in seen:
                seen.add(p);B.add(p,(r,co))
        sol=B.sol(t)
        if sol is not None:
            out.append(dict(row=i,at=r,g=sites[i],terms=sol,rank=len(B.src)));print('hit',i,r,sites[i],len(sol),len(B.src),flush=True);break
        if len(B.src)>cap:break
    print('tested',i,r,len(B.src),flush=True)
(H/'temporal_erase.json').write_text(json.dumps(out))
