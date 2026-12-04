"""Find a native AND double use for synthetic carry phases, including partially overlapping late masks."""
from accum import *
from functools import reduce
from operator import xor
N=32768;rec=json.loads((H.parent/'carry_agent/virtual.json').read_text());st={}
rs={e['row']+(8 if e['row']>17747 else 0):e for e in rec if 9370<e['row']<27950}
def v(i,o,q,b,recent,m,one):
 if 9370<i<31000 and (o.name in ('CCX','CSWAP') or i in rs):st[i]=(q.copy(),m)
scan.run(N,33825,v);hits=[]
for i,r in rs.items():
 q,m=st[i];assert ops[i].qs[0:2]==(r['a'],r['b']) or list(ops[i].qs[0:2])==[r['a'],r['b']]
 l=reduce(xor,(q[k] for k in r['L']),(1<<N)-1 if r['constant'] else 0)
 U=[q[r['a']],q[r['b']],l]
 for j,(grow,hot) in st.items():
  if j<=i or j-i<r['stop']-r['row'] or j-i>3200:continue
  c=hot&m
  if c.bit_count()<N//32:continue
  form=Basis();form.add(c,-1)
  for k,v in enumerate(U):form.add(v&c,k)
  a,b,t=ops[j].qs;x=grow[a];y=grow[b]^(grow[t] if ops[j].name=='CSWAP' else 0)
  ps=[form.sol(z&c) for z in (x,y)]
  if any(v is None for v in ps):continue
  s=Basis();s.add(c,-1)
  for k,z in enumerate(grow):
   if k!=t:s.add(z&c,k)
  pre=[s.sol(q0&c) for q0 in U]
  s.add(grow[t]&c,t);post=[s.sol(q0&c) for q0 in U]
  hit=dict(src=i,dest=j,frac=c.bit_count()/N,cover=(c==m),factors=ps,pre=pre,post=post)
  print('candidate',hit,flush=True);hits.append(hit)
(H/'partial_carry.json').write_text(json.dumps(hits))
