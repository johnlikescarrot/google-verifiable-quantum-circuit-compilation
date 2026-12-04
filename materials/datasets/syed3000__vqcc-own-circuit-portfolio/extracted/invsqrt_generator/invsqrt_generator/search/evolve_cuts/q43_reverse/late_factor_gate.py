"""Check all quadratic factorizations of the late-sector quartic at other paid arithmetic gates."""
from accum import *
from functools import reduce
from operator import xor
N=32768;st={};marks=(20034,20061,20121,20171)
def see(i,o,q,b,rec,m,one):
    if not 16000<i<21900:return
    if i in marks or o.name in ('CCX','CSWAP'):st[i]=(q.copy(),m)
scan.run(N,588134,see);one=(1<<N)-1;hits=[]
for rt in marks:
    q0,m=st[rt];X=[q0[k] for k in ([21,7,18,17] if rt in (20034,20171) else [21,17,7,18])]
    V=[reduce(xor,(X[k] for k in range(4) if (a>>k)&1),0) for a in range(16)]
    for i,(q,g) in st.items():
        if 20020<i<20180:continue
        c=m&g
        if c.bit_count()<N/56:continue
        j,k,t=ops[i].qs;act=q[j]&(q[k]^(q[t] if ops[i].name=='CSWAP' else 0))
        b=Basis();b.add(c,-1)
        for ix,z in enumerate(q):b.add(z&c,ix)
        d=[]
        for a in range(1,16):
            for bb in range(1,a):
                s=b.sol((act^(V[a]&V[bb]))&c)
                if s is not None:d.append([a,bb,s])
        if d:
            hit=dict(rt=rt,row=i,frac=c.bit_count()/N,factor=d,forms=[b.sol(z&c) for z in X]);print(hit,flush=True);hits.append(hit)
(H/'late_factor_gate.json').write_text(json.dumps(hits))
