"""Represent the residual q31 phase by free diagonal terms at canonical subsequent arithmetic boundaries."""
from accum import *
from cubic import compact
import numpy as np
N=196608;M={};sites={};store={};
# Always insert outside native classical conditions. Retain one evenly-spaced unconditional boundary per ~95 source rows.
last=0
for i,o in ops.items():
 if i>21486 and not scope[i] and not o.cond and i-last>=95:sites[i]=1;last=i
S=Basis();seen=set();solved=None;limit=5800

def visit(i,o,q,b,rec,mask,one):
 global solved
 if i in (20034,20061,20121,20171):M[i]=mask
 if i==20553:M['low']=(M[20034]|M[20061]|M[20121]|M[20171])&~b[193]
 if i==21481:
    mg=M['low']&mask;ix=np.flatnonzero(np.unpackbits(np.frombuffer(mg.to_bytes(N//8,'little'),np.uint8),bitorder='little'))
    ix=ix[np.linspace(0,len(ix)-1,16384).astype(int)];M['ix']=ix;M['all']=(1<<len(ix))-1
    M['tar']=compact(q[31]&(one^q[11]^q[13]),ix,N)
 if i not in sites or solved or len(S.src)>limit:return
 p=[compact(v,M['ix'],N) for v in q];vecs=[(M['all'],(-1,))]+[(x,(a,)) for a,x in enumerate(p)]+[(p[a]&p[b],(a,b)) for a,b in itertools.combinations(range(43),2)]
 for v,t in vecs:
    if v and v not in seen:seen.add(v);S.add(v,(i,t))
 sol=S.sol(M['tar']);
 if sol is not None:
    print('solution',i,len(sol),flush=True);solved=True;(H/'late_span_hit.json').write_text(json.dumps(sol))
 if len(sites)%40==0 or i>37500:print('span',i,len(S.src),flush=True)
scan.run(N,68038,visit);print('final rank',len(S.src),'hit',solved,flush=True)
