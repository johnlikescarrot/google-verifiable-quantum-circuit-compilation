"""Screen two-time Clifford forms for the remaining old-target phase."""
from accum import *
N=65536;S={};points=(16990,17040,17106,17149,17305)
def f(i,o,q,cl,recent,m,one):
 if i in points:S[i]=(q.copy(),cl.copy(),m)
scan.run(N,523781,f)
for a,l,b in [(16990,17040,13041),(17106,17149,13040)]:
 q,c,m=S[a];q2,c2,g=S[17305];ql,cl,gg=S[l];m&=cl[b];u=q2[7]
 for cnd,mm in [('base',m)]+[(f'{k}={bit}',m&(v if bit else ~v)) for k,v in cl.items() for bit in (0,1) if (m&(v if bit else ~v)).bit_count()>=N//27 and k>155]:
    B=Basis();B.add(mm,(-1,-1))
    for j,x in enumerate(q2):
        if j!=7:B.add(x&mm,(17305,j))
    for j,x in enumerate(q):
        if j!=16:B.add(x&mm,(a,j))
    s=B.sol(u&mm)
    if s is not None:print(a,cnd,mm.bit_count()/N,s,flush=True)
