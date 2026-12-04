"""Test expensive HMR-phase retirement only on an already-known classical subcase and a later canonical state."""
from debt_cubic import *
import numpy as np,subprocess
from bisect import bisect_left
N=98304;sites=[k for k,v in sorted(sites.items(),key=lambda kv:-kv[1]) if not scope[k] and v>=1 and k<28000];labels={};targ={};own={};states={};snapat=defaultdict(set)
anchors=sorted(i for i,o in ops.items() if not scope[i] and o.cond is None and o.name in ('CCX','HMR','CCZ'))
for i in sites:
 for gap in [1,85,240,550,1350,3600]:
    j=anchors[bisect_left(anchors,i+gap)];snapat[j].add(i)
def visit(i,o,q,b,rec,m,one):
 if i in sites:
    targ[i]=q[o.qs[0]];cc={};recent=sorted(rec,key=rec.get,reverse=True)[:13]
    for k in recent+[159,359,360,361,362,363,364,365,366,367,368,369,977,979,13035,13040]:
       v=b.get(k,0)
       if v and v!=one:cc.setdefault(v,k)
    labels[i]=cc
 for j in [i-1,i-2,i-3,i-4]:
    if j in targ and j not in own:own[j]=one&~b[ops[j].bs[0]]
 if i in snapat:states[i]=q.copy()
scan.run(N,692811,visit);proc=subprocess.Popen([str(H/'quad_only')],stdin=subprocess.PIPE,stdout=subprocess.PIPE);hits=[];nj=0
for j in sorted(states):
 for i in snapat[j]:
    t=targ[i];data=np.stack([toarr(x,N) for x in states[j]+[t]])
    cand={};orig=own[i]
    for y,c in labels[i].items():
       cand.setdefault(y&orig,(c,1));cand.setdefault(~y&orig,(c,0))
    for z,cond in cand.items():
       if z.bit_count()<3000 or z==orig:continue
       ix=np.flatnonzero(toarr(z,N));ix=ix[np.linspace(0,len(ix)-1,1152).astype(int)]
       inp=np.packbits(data[:,ix],axis=1,bitorder='little').tobytes();proc.stdin.write(inp);proc.stdin.flush();ans=proc.stdout.read(1);nj+=1
       if ans==b'1':
          L=Basis();L.add(z,());q=states[j]
          for a,qa in enumerate(q):
             L.add(qa&z,(a,));
             for b in range(a):L.add(qa&q[b]&z,(a,b))
          ss=L.sol(t&z)
          if ss is not None:
             print('split hit',i,j,cond,z.bit_count(),len(ss),flush=True);hits.append(dict(site=i,at=j,guard=cond,n=z.bit_count(),terms=ss))
proc.stdin.close();proc.wait();(H/'split_debt.json').write_text(json.dumps(hits));print('jobs',nj,'hits',len(hits),flush=True)
