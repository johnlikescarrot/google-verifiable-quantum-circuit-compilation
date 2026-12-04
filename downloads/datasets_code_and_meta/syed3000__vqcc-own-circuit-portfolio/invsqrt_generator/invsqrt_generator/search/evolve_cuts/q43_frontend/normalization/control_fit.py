"""Recover legal-domain don't-care completion for cyclic/modular/control gates."""
from crt_route import *
import json
def allowed_codes():
 l,g=route();C=np.arange(1<<len(g),dtype=np.int64);base=np.zeros((11,len(C)),np.int64)
 for i in range(11):base[i]=vector(1<<i,l)
 for j,(op,a,b,t) in enumerate(g):
    active=(C>>j&1).astype(bool)
    if op=='CSWAP':
        t=((base>>a)^(base>>b))&1;t[:,~active]=0;base^=t*((1<<a)|(1<<b))
    else:
        if op=='ADD':u=np.bitwise_count((base&a).astype(np.uint64)).astype(np.int64)&1
        else:u=base>>a&1
        u[:,~active]=0;base^=u<<b
 options=[]
 for k in range(11):
    matched=np.all(base[:11-k]==np.array([vector(1<<(k+p),l)for p in range(11-k)])[:,None],axis=0)
    options.append(list(map(int,C[matched])))
 print('valid subwords per exponent',list(map(len,options)),flush=True)
 return options
def solve(options):
 x,k,n,s=snap();card=phys(s[37396],x,k,n)[0];vals=[2047]+[t for w,t in card if t];g=route()[1]
 def dual(tt):return [m for m in range(1,2048)if all((z&m).bit_count()%2==0 for z in tt)]
 checks=dual(vals);b=Basis();eq=[]
 for z in checks:
    if b.express(z) is None:b.insert(z,1);eq.append(z)
 print('checks',[hex(v) for v in eq],flush=True)
 # Pivot on high-cardinality words. The others typically fix their aggregate check syndromes uniquely.
 comb=[(0,[])]
 for k,opts in enumerate(options):
    oo={};same=[(e>>k)&1 for e in eq]
    if not any(same):
      c=opts[0];comb=[(z,l+[c])for z,l in comb];continue
    for z,ls in comb:
      for v in opts:
        y=z
        for i,b in enumerate(same):
            if b:y^=v<<(16*i)
        if k==10 and y:continue
        if y not in oo:oo[y]=ls+[v]
    comb=list(oo.items());print(k,len(comb),flush=True)
    if not comb:break
 if comb and comb[0][0]==0:
    cc=comb[0][1];masks=[sum((cc[k]>>j&1)<<k for k in range(11))for j in range(16)]
    return masks
if __name__=='__main__':
 options=allowed_codes();q=solve(options);print('masks',q);(H/'control_fit.json').write_text(json.dumps(dict(n_options=list(map(len,options)),masks=q),indent=2))
