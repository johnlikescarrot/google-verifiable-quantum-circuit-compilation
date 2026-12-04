"""Transport the refactored b367 product across native Clifford logic."""
from drop import *
rt=17149;re=17305;N=65536;S={}
def vis(i,o,q,b,recent,m,one):
 if i in (rt,re):S[i]=(q.copy(),b.copy(),m)
scan.run(N,604437,vis);q,cl,g=S[rt];oo=ops[rt];a,b,t=oo.qs
q[t]^=q[a]&q[b]&g
f=q[30]&(q[17]^q[7]^q[8])&g
nq=q.copy();nq[16]^=f;orig,_,sp=suffix(q,cl,(1<<N)-1,rt+1,re-1,random.Random(924),[(1<<N)-1,g]);live,_,sl=suffix(nq,cl,(1<<N)-1,rt+1,re-1,random.Random(924),[(1<<N)-1,g]);assert all(((x^y)&g)==0 for x,y in zip(orig,S[re][0]));
print('differences',[(j,'f' if (x^y)&g==f else 'partial') for j,(x,y) in enumerate(zip(orig,live)) if (x^y)&g])
for lab,m in [('all',g)]+[(str(k)+'='+str(z),g&(v if z else ~v)) for k,v in cl.items() if k in (13040,13043) for z in (0,1) if (g&(v if z else ~v)).bit_count()>512]:
 B=Basis();B.add(m,-1)
 for j,u in enumerate(live):B.add(u&m,j)
 p=ops[re].qs;actual=live[p[0]]&live[p[1]]
 Lf=Basis();Lf.add(m,())
 for j,x in enumerate(live):
  Lf.add(x&m,(j,))
  for k in range(j):Lf.add(x&live[k]&m,(j,k))
 for j,x in enumerate(live):Lf.add(f&x&m,('f',j))
 Lf.add(f&m,('f',));ss=Lf.sol((sp^sl)&m)
 print(lab,'controls',[B.sol(orig[x]&m) for x in p],'F',B.sol((f^actual)&m),'phase repr',ss)
