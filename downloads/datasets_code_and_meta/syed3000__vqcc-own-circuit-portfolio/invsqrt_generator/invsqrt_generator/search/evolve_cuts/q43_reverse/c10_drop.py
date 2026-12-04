"""Track whether the high carry contributes a genuine output after phase-bank retiming, plus its remaining phase degree."""
from drop import *
from functools import reduce
rng_seed=77711;N=65536;survey={};I=[19511,19568,19569,19570,19571,20034,20061,20121,20171,20462,20463,20464,20523,20550]
def v(i,o,q,b,c,act,one):
 if i in I:survey[i]=(q.copy(),b.copy(),act)
scan.run(N,79222,v);one=(1<<N)-1
for rt in (20121,20061):
 q,cl,act=survey[19568];g=survey[rt][2];a,b,t=ops[19568].qs;orig=q.copy();orig[t]^=g&q[a]&q[b];
 # The hit active subset has b361=1. Scope at 19568 is b361; emulate from immediately after computing its product.
 c7=survey[19511][0][36];stk=[one,act];ed=20461
 for tag,field in [('zero',0),('c7',c7)]:
    var=q.copy();var[t]=(var[t]&~g)|(field&g)
    ref,_,aa=suffix(orig,cl,one,19569,ed,random.Random(rng_seed),stk.copy());obs,_,bb=suffix(var,cl,one,19569,ed,random.Random(rng_seed),stk.copy());delta=(aa^bb)&g
    dif=[(j,(x^y)&g) for j,(x,y) in enumerate(zip(ref,obs)) if (x^y)&g];print('sector',rt,tag,'data diffs',[(j,round(d.bit_count()/g.bit_count(),3)) for j,d in dif],'columns',flush=True)
    B=Basis();B.add(g,());
    for j,x in enumerate(q):
       B.add(x&g,(j,));
       for k in range(j):B.add(x&q[k]&g,(j,k))
    prod=(q[a]&q[b])&g;lin=Basis();lin.add(g,(-1,));
    for j,x in enumerate(q):lin.add(x&g,(j,))
    C=Basis();C.add(g,())
    for j,x in enumerate(q):C.add(x&g,(j,));
    for j,x in enumerate(q):
       for k in range(j):C.add(x&q[k]&g,(j,k))
    for j,x in enumerate(q):C.add(prod&x&g,('p',j))
    ss=C.sol(delta);print('quad',len(B.sol(delta)) if B.sol(delta) is not None else None,'plus one cubic',ss,'diff expressions',[lin.sol(d) for j,d in dif],flush=True)
