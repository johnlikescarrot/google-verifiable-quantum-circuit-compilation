"""Optimize both CRT degree-two gauges and the representation used for the peeled top coefficient."""
from control_fit import *
from itertools import product
import json
def fixed_chart():
 care=[0x303,0x505]
 return {z:sum(((z&m).bit_count()%2)<<j for j,m in enumerate(care))for z in range(2048)}
def peel():
    r=route()[0];pts=[];target=0
    for k in range(11):
        for i in range(11-k):
            x=vector(1<<i,r);y=vector(1<<(i+k),r);at=len(pts)
            pts.append((k,x&1023,y&1023));target|=((x^y)>>10&1)<<at
    form=lambda f:sum(int(f(z))<<i for i,z in enumerate(pts))
    base=[form(lambda z,j=j:z[1]>>j&1)for j in range(10)]+[form(lambda z,j=j:z[2]>>j&1)for j in range(10)]
    out=[]
    for c in range(1024):
        mask=form(lambda z:c>>z[0]&1);span=Basis()
        for j,b in enumerate(base+[mask&w for w in base[10:]]):span.insert(b,1<<j)
        sol=span.express(target)
        if sol is not None:out.append(dict(selector=c,f=sol&1023,g=sol>>10&1023,h=sol>>20,external=fixed_chart()[c]))
    return out
def gf4():
 mul=lambda x:((x>>1)&1)|((((x>>1)^x)&1)<<1)
 trans=[lambda z:z^((z&1)<<1),lambda z:z^(z>>1),lambda z:z^(3*((z^(z>>1))&1))]
 mats=[(a,b)for a in (1,2,3)for b in (1,2,3)if a!=b];apply=lambda M,z:(M[0]if z&1 else 0)^(M[1]if z&2 else 0)
 out=[]
 for gates in product(range(3),repeat=3):
    t=[]
    for code in range(8):
        a,b=1,2
        for j,gate in enumerate(gates):
            if code>>j&1:a,b=trans[gate](a),trans[gate](b)
        t.append((a,b))
    for M in mats:
        valid=[];wanted=1
        for k in range(11):
            g=(wanted,mul(wanted));valid.append([j for j,mat in enumerate(t)if apply(M,mat[0])==g[0] and (k==10 or apply(M,mat[1])==g[1])]);wanted=mul(wanted)
        if not all(valid):continue
        # k3 through k7 are irrelevant to native selector constraints, so any completion works there.
        cc=[z[0]for z in valid];sv=[0,1,2,8,9,10]
        for v in product(*(valid[k]for k in sv)):
            for i,k in enumerate(sv):cc[k]=v[i]
            masks=[sum((cc[k]>>j&1)<<k for k in range(11))for j in range(3)]
            q=tuple(sorted(set(fixed_chart()[t]for t in masks)-{0}))
            out.append(dict(gates=gates,post=M,masks=masks,ext=q))
 return out
if __name__=='__main__':
 ex=fixed_chart();p=peel();g=gf4();res=[]
 for pr in p:
    for fl in g:
        a=set(fl['ext'])|{pr['external']};a.discard(0);dim=0 if not a else 1 if len(a)==1 else 2
        res.append((dim,sum(z.bit_count()for z in (pr['f'],pr['g'],pr['h'])),pr,fl))
 res.sort(key=lambda z:z[:2]);print('peel',len(p),'gf4',len(g),'best',res[:1],flush=True)
 (H/'selector_gauges.json').write_text(json.dumps(dict(best=res[:1],peel_available=sorted(set(x['external']for x in p)),GF4_available=sorted(set(tuple(x['ext']) for x in g))),indent=2))
