"""Find sector-specific earlier or later clean workspaces that can host the unchanged nonlinearity."""
from accum import *
import numpy as np
from cubic import compact
N=49152;S={};bank={};cur=0;prev=0
for i,o in ops.items():
 if not 17982<=i<=21900:continue
 if o.name in ('CCX','CCZ','HMR','CSWAP') or prev or (not scope[i] and i-cur>16):
    S[i]=None;cur=i
 prev=o.name in ('CCX','HMR','CSWAP')

def visit(i,o,q,b,rec,m,one):
 if i in S:
    sc=one if not scope[i] else m if o.cond is None else 0
    if sc:S[i]=(q.copy(),sc,dict(b))
 if i in (20034,20061,20121,20171):bank[i]=(q.copy(),m,dict(b))
scan.run(N,506517,visit)
for rt in [20034,20171]:
 p,m,cl=bank[rt];pins=[21,7,18,17]+([15,29,34] if rt==20171 else []);goals=[p[j] for j in pins];res=[];seen=set()
 for i,ent in S.items():
    if not ent or i==rt:continue
    q,g,b=ent;both=g&m
    if both.bit_count()<550:continue
    cand={both:None}
    for k in [159,170,156,157,158,197,198,199,200,359,360,361,362,363,364,365,366,367,368,369,977,979,980,981,982,983,984,985,986,13035,13040]:
       for bit,z in [(1,cl.get(k,0)),(0,~cl.get(k,0))]:
          sub=both&z
          if sub.bit_count()>550:cand.setdefault(sub,(k,bit))
    for z,lab in cand.items():
       # avoid repeating identical states from blocks with no basis change
       tg=(tuple(id(w) for w in q),z); 
       if tg in seen:continue
       seen.add(tg)
       B=Basis();B.add(z,-1);clean=[]
       for j,w in enumerate(q):
          sol=B.sol(w&z)
          if sol is not None:clean.append((j,sol))
          B.add(w&z,j)
       if not clean:continue
       rr=[B.sol(x&z) for x in goals]
       if any(u is None for u in rr):continue
       item=dict(row=i,source=rt,projection=lab,frac=z.bit_count()/m.bit_count(),full=z==m,forms=rr,clean=clean,scope=scope[i]);res.append(item)
       if len(res)<15:print('retime',str(item)[:480],flush=True)
 print('source',rt,'possible',len(res),flush=True);(H/f'split_retime{rt}.json').write_text(json.dumps(res))
