"""Search the old-target residual of the later masked cubic for a separate, already-paid product."""
from accum import *
N=49152;S={};Z={};marks={}
def see(i,o,q,b,rec,m,one):
 if i in (20034,20061,20121,20171):marks[i]=m
 if i in (20394,20427):Z[i]=(q.copy(),m)
 if 17982<=i and o.name in ('CCX','CSWAP'):S[i]=(q.copy(),m)
scan.run(N,550237,see)
for rt,j in [(20061,20394),(20171,20427)]:
 p,m=Z[j];mm=m&marks[rt];tar=[p[k] for k in [17,0,36]];V=[tar[0],tar[1],tar[0]^tar[1],tar[2],tar[0]^tar[2],tar[1]^tar[2],tar[0]^tar[1]^tar[2]];n=0
 for i,(q,act) in S.items():
    g=act&mm
    if g.bit_count()<150:continue
    a,bb,t=ops[i].qs;left=q[a];right=q[bb]^(q[t] if ops[i].name=='CSWAP' else 0)
    l=[k for k,v in enumerate(V) if (v^left)&g in (0,g)];r=[k for k,v in enumerate(V) if (v^right)&g in (0,g)]
    if not l or not r or l[0]==r[0]:continue
    sp=Basis();sp.add(g,-1)
    for k,x in enumerate(q):
       if k!=t:sp.add(x&g,k)
    other=next(z for z in range(3) if (1<<z) not in (l[0]+1,r[0]+1,(l[0]+1)^(r[0]+1)))
    s=sp.sol(tar[other]&g);sp.add(q[t]&g,t);ss=sp.sol(tar[other]&g);print(rt,i,'sub',round(g.bit_count()/mm.bit_count(),3),'match',l,r,'third',s,ss,flush=True);n+=1
 print('subtotal',rt,n,flush=True)
