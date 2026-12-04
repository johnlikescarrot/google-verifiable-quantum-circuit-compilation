"""Search free temporal recovery of a dropped arithmetic lane conditioned on its actual subsequent uses."""
from park import *
from cubic import compact
import numpy as np
N=98304;S={};states={};active={};scm={};ks=(31,33,35,28);rts=(20034,20061,20121,20171)
def see(i,o,q,b,rec,m,one):
 if i in rts:S[i]=m
 if 20470<=i<=21487:
    states[i]=q.copy();active[i]=m
    if not scope[i]:scm[i]=one
    elif o.cond is None:scm[i]=m
    if i in (20526,20553,20597,21481):S[i]=b.copy()
scan.run(N,118754,see);end={31:21476,33:21466,35:21456,28:21446}
HITS=[]
for rt in rts:
 for k in ks:
    first,flag=(20553,193) if k!=28 else (20526,195)
    for f2 in (None,(190,0),(190,1),(195,0),(195,1)):
       m=S[rt]&~S[first][flag]
       if f2:
          kk,bb=f2;f=S[20597][kk];m&=f if bb else ~f
       n=m.bit_count()
       if n<1250:continue
       ix=np.flatnonzero(np.unpackbits(np.frombuffer(m.to_bytes(N//8,'little'),np.uint8),bitorder='little'))
       if n>4192:ix=ix[np.linspace(0,n-1,4192).astype(int)]
       fc={};lens=len(ix);one=(1<<lens)-1
       def tr(x):
          if x not in fc:fc[x]=compact(x,ix,N)
          return fc[x]
       target=tr(states[end[k]][k]);B=Basis();seen=set();sol=None
       for i,q in states.items():
          if i<first or i>end[k] or i not in scm:continue
          a=tr(scm[i]);
          for j,y in [(-1,a)]+[(j,tr(y)&a) for j,y in enumerate(q) if j!=k]:
             if y not in seen:B.add(y,(i,j));seen.add(y)
          sol=B.sol(target)
          if sol is not None:break
       if sol is not None:
          print('bridge',rt,k,f2,len(sol),sol,flush=True);HITS.append(dict(rt=rt,k=k,f2=f2,sol=sol))
       else:print('no',rt,k,f2,len(B.src),n,flush=True)
(H/'bridge_hits.json').write_text(json.dumps(HITS,indent=1))
