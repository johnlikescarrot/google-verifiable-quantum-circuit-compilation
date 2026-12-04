"""Attempt free cross-stage reconstruction of a leased quantum wire using unmodified live controls."""
from park import *
from cubic import compact
import numpy as np
N=65536;starts={20034:20037,20061:20469,20121:20126,20171:20469};ends=[];states={};active={};scope_act={}
def v(i,o,q,b,rec,m,one):
 if 20029<=i<=22500:
    states[i]=tuple(q);active[i]=m
    if not scope[i]:scope_act[i]=one
    elif o.cond is None:scope_act[i]=m
scan.run(N,56613,v);rows=list(states);hits=[]
for rt,after in starts.items():
 mask=active[rt];ix=np.flatnonzero(np.unpackbits(np.frombuffer(mask.to_bytes(N//8,'little'),np.uint8),bitorder='little'))
 if len(ix)>6144:ix=ix[np.linspace(0,len(ix)-1,6144).astype(int)]
 n=len(ix);full=(1<<n)-1
 cache={}
 def narrow(x):
    if x not in cache:cache[x]=compact(x,ix,N)
    return cache[x]
 q0=[narrow(x) for x in states[rt]]
 table=json.loads((H/f'space{rt}.json').read_text());candidates={s[0]:s[-1] for s in table}
 for k,initial in candidates.items():
    if any(k in ops[i].qs and active.get(i,0)&mask for i in rows if rt<i<after):continue
    end=next((i for i in rows if i>=after and k in ops[i].qs and active[i]&mask),max(rows)+1)
    if end<=after:continue
    rank=Basis();seen=set()
    for i in rows:
       if not after<=i<=end:continue
       if i not in scope_act:continue
       pm=narrow(scope_act[i]);qq=states[i]
       vals=[(j,narrow(x)&pm) for j,x in enumerate(qq) if j!=k]+[(-1,pm)]
       for j,x in vals:
          if x and x not in seen:rank.add(x,(i,j));seen.add(x)
       sol=rank.sol(q0[k]);
       if sol is not None:
          print('FREE LEASE',rt,k,after,i,end,len(sol),sol,flush=True);hits.append(dict(row=rt,wire=k,after=after,end=end,sol=sol));break
    else:print('no',rt,k,end,'linear rank',len(rank.src),flush=True)
(H/'lease_transport.json').write_text(json.dumps(hits,indent=1))
