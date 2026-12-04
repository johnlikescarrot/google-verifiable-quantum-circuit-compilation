"""Screen all affine quadratic factors of carry phases modulo joint source and destination linear forms."""
from accum import *
from functools import reduce
from operator import xor
N=12288;one=(1<<N)-1
recs=json.loads((H.parent/'carry_agent/virtual.json').read_text())
R={k['row']+(8 if k['row']>17747 else 0):k for k in recs if 9300<k['row']<27920}
for i,o in ops.items():
 if 9300<i<21416 and o.name=='CCZ':
    a,b,t=o.qs;R[i]=dict(a=a,b=b,L=[t],constant=0,row=i,stop=i)
R[17762]=dict(a=21,b=30,L=[7],constant=0,row=17762,stop=17762)
st={}
def see(i,o,q,b,recent,g,one):
 if 9250<i<30600 and (i in R or o.name in ('CCX','CSWAP')):
    st[i]=(q.copy(),(g&b.get(8003,0)) if i==17762 else g)
scan.run(N,436615,see);hits=[]
for i,r in R.items():
 q,m=st[i]
 if m.bit_count()<N//36:continue
 C=reduce(xor,(q[k] for k in r['L']),one if r['constant'] else 0);U=[q[r['a']],q[r['b']],C]
 fr=[reduce(xor,[s for k,s in enumerate(U) if v>>k&1],0) for v in range(8)]
 for j,(p,hot) in st.items():
    if not i<j<i+3000 or j<=i+r['stop']-r['row'] or ops[j].name not in ('CCX','CSWAP'):continue
    mm=hot&m
    if mm.bit_count()<N//35:continue
    t=ops[j].qs[-1];arb=Basis();arb.add(mm,(-1,-1))
    for k,v in enumerate(p):
        if k!=t:arb.add(v&mm,(j,k))
    s=[arb.sol(v&mm) for v in fr]
    arb.add(p[t]&mm,(j,t))
    for k,x in enumerate(q):arb.add(x&mm,(i,k))
    u,v,_=ops[j].qs;paid=p[u]&(p[v]^(p[t] if ops[j].name=='CSWAP' else 0))
    for a in range(1,8):
     for b in range(1,a):
      # The third factor can be any independent combination, adjusting Clifford lower-degree residue.
      f=next((k for k in range(1,8) if k not in (a,b,a^b) and s[k] is not None),None)
      if f is None:continue
      off=arb.sol(((fr[a]&fr[b])^paid)&mm)
      if off is not None:
        it=dict(i=i,j=j,m=mm.bit_count()/N,whole=m==mm,a=a,b=b,f=f,offset=off,dest=s[f]);hits.append(it);print(it,flush=True)
        break
     else:continue
     break
(H/'two_time_cubic.json').write_text(json.dumps(hits))
