"""Identify later live nonlinear products that can repay a dirty-target offset using only affine transport."""
from accum import *
N=32768;srcs=[16990,17106,20034,20061,20121,20171];S={};cand=[]
def v(i,o,q,b,rec,m,one):
 if i in srcs:
    a,c,t=o.qs;S[i]=(q[a]&q[c],m)
 if o.name not in ('CCX','CSWAP'):return
 a,c,t=o.qs;paid=q[a]&(q[c]^(q[t] if o.name=='CSWAP' else 0))
 for j,(f,hot) in S.items():
    if j>=i or i-j>12000:continue
    g=m&hot
    if g.bit_count()<360:continue
    B=Basis();B.add(g,-1)
    for k,x in enumerate(q):B.add(x&g,k)
    p=B.sol((paid^f)&g)
    if p is not None:
       cand.append(dict(source=j,dest=i,frac=g.bit_count()/N,terms=p));print('hit',cand[-1],flush=True)
scan.run(N,37472,v);(H/'payment.json').write_text(json.dumps(cand,indent=1))
