"""Attach the old-target product to one additional data lane and test where its disturbance is erased."""
from drop import *
N=16384;one=(1<<N)-1;S={}
def f(i,o,q,b,r,m,one):
 if i==17762:S.update(q=q.copy(),b=b.copy(),g=m,hot=m&b[8003])
scan.run(N,66331,f);q=S['q'];b=S['b'];m=S['hot'];g=S['g'];rt=17762;p=q[21]&q[30];q[7]^=p&g
for k in range(43):
 if k in (21,30,7):continue
 old=q.copy();new=q.copy();new[k]^=p&m;bc=b.copy();bn=b.copy();r1=random.Random(8193);r2=random.Random(8193);ss=[one]+[g for _ in scope[rt]];sn=ss.copy();ll=rt+1;dif=0;debt=0
 for r in range(rt+1,20510):
    if ops[r].name!='HMR':continue
    old,bc,ps=suffix(old,bc,one,ll,r,r1,ss);new,bn,pn=suffix(new,bn,one,ll,r,r2,sn);ll=r+1;debt^=ps^pn;dif=reduce_or([x^y for x,y in zip(old,new)])&m
    if not dif:
        print('retarget',k,'rejoin',r,'phase_size',((debt^(p&(q[7]^p)))&m).bit_count(),flush=True);break
