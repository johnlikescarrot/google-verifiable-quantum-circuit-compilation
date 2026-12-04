"""Evaluate the carry relationship between the first dirty target and the later native paid product."""
from drop import *
rt=17040;re=17305;N=65536;S={}
def vis(i,o,q,b,recent,m,one):
 if i in (rt,re):S[i]=(q.copy(),b.copy(),m)
scan.run(N,604437,vis);q,cl,g=S[rt];oo=ops[rt];a,b,t=oo.qs;f=q[a]&q[b]&g
nq=q.copy();nq[t]^=f;orig,_,sp=suffix(nq,cl,(1<<N)-1,rt+1,re-1,random.Random(924),[(1<<N)-1,g]);live,_,sl=suffix(q,cl,(1<<N)-1,rt+1,re-1,random.Random(924),[(1<<N)-1,g]);assert all(((x^y)&g)==0 for x,y in zip(orig,S[re][0]));sys.stdout.flush()
print('live differences',[(j,'f' if (x^y)&g==f else 'partial') for j,(x,y) in enumerate(zip(orig,live)) if (x^y)&g],flush=True)
for lab,m in [('all',g)]+[(str(k)+'='+str(z),g&(v if z else ~v)) for k,v in cl.items() if k in (159,170,359,360,361,13035,13041,13042,8003,8008) for z in (0,1) if (g&(v if z else ~v)).bit_count()>512]:
 B=Basis();B.add(m,-1)
 for j,u in enumerate(live):B.add(u&m,j)
 p=ops[re].qs;actual=live[p[0]]&live[p[1]]
 Lf=Basis();Lf.add(m,());
 for j,x in enumerate(live):
  Lf.add(x&m,(j,));
  for k in range(j):Lf.add(x&live[k]&m,(j,k))
 for j,x in enumerate(live):Lf.add(f&x&m,('f',j))
 Lf.add(f&m,('f',));ss=Lf.sol((sp^sl)&m)
 print(lab,'controls',[B.sol(orig[x]&m) for x in p],'F',B.sol((f^actual)&m),'phase repr',None if ss is None else [len(ss),ss[:18]],flush=True)
