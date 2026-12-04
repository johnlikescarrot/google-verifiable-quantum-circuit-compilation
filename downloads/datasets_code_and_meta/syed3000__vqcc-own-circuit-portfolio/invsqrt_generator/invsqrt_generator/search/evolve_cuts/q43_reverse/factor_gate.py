"""Match native nonlinear products against arbitrary independent affine factors of a quartic phase."""
from accum import *
from functools import reduce
from operator import xor
import math
from early_quarts_small import factors
N=65536; st={};marks=(16990,17106,20034,20061,20121,20171);idxs=[16990,17106];ends={16990:17040,17106:17149};fb={16990:13035,17106:13040}
def see(i,o,q,b,rec,m,one):
    if not 12000<i<22000:return
    if i in idxs:st[i]=(q.copy(),b.copy(),m)
    elif o.name in ('CCX','CSWAP'):st[i]=(q.copy(),{},m)
scan.run(N,641872,see);one=(1<<N)-1
hits=[]
for rt in idxs:
 q0,cl,mm=st[rt]
 for y in (0,1):
    X0=factors(rt,ends[rt],fb[rt],y)
    X=[reduce(xor,(one if j<0 else q0[j] for j in k),0) for k in X0]
    m=mm&(cl[fb[rt]] if y else ~cl[fb[rt]])
    for i,(q,_,g) in st.items():
        if abs(i-rt)>8000 or (rt<=i<=ends[rt]):continue
        c=m&g
        if c.bit_count()<N//38:continue
        q1,q2,tt=ops[i].qs;u=q[q1];v=q[q2]^(q[tt] if ops[i].name=='CSWAP' else 0)
        bb=Basis();bb.add(c,-1)
        for k,x in enumerate(X[:4]):bb.add(x&c,k)
        ab=[bb.sol(z&c) for z in (u,v)];offset=Basis();offset.add(c,-1)
        for k,z in enumerate(q):offset.add(z&c,k)
        forms=[offset.sol(x&c) for x in X]
        pair=None
        # Linear terms may be native state components, even when each individual factor is offset.
        for a in range(1,16):
            x=reduce(xor,(X[k] for k in range(4) if a>>k&1),0)
            for b in range(1,a):
                z=reduce(xor,(X[k] for k in range(4) if b>>k&1),0)
                off=offset.sol(((x&z)^(u&v))&c)
                if off is not None:
                    pair=(a,b,off);break
            if pair:break
        if pair:
            it=dict(rt=rt,flag=y,i=i,m=c.bit_count()/N,ab=ab,pair=pair,forms=forms)
            hits.append(it);print(it,flush=True)
(H/'factor_gate.json').write_text(json.dumps(hits))
