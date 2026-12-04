"""Recover the exact phase after leasing an extra output of the real paid target CCX."""
from drop import *
N=65536;one=(1<<N)-1;S={};rt=17762
def f(i,o,q,b,r,m,one):
 if i==rt:S.update(q=q.copy(),b=b.copy(),g=m,hot=m&b[8003])
scan.run(N,17937,f);m=S['hot'];g=S['g'];src=S['q'];prev=src.copy();p=src[21]&src[30];F=p&src[7];prev[7]^=p&g
out=[]
for k,e in [(19,17827),(26,17800),(34,17871)]:
 old=prev.copy();new=prev.copy();new[k]^=p&m;bc=S['b'].copy();bn=bc.copy();r1=random.Random(32529);r2=random.Random(32529);ss=[one]+[g for _ in scope[rt]];sn=ss.copy();debt=F;R={rt:(src,m)};bsig={};eout=[]
 for r in range(rt+1,e+501):
    o=ops[r];t=o.name
    if t not in ('PUSH_CONDITION','POP_CONDITION'):
        R[r]=(tuple(new),sn[-1]&m)
    if t=='HMR':
        target=o.qs[0];act=sn[-1]&(bn.get(o.cond,0) if o.cond is not None else one);key=o.bs[0];d=(old[target]^new[target])&act&m
    old,bc,ps=suffix(old,bc,one,r,r,r1,ss);new,bn,pn=suffix(new,bn,one,r,r,r2,sn);debt^=ps^pn
    if t=='HMR' and d:
        bval=bn[key]&m;bsig[(r,key)]=(d,bval);debt^=d&bval
 R[e+501]=(tuple(new),sn[-1]&m)
 for (r0,bkey),(df,bb) in bsig.items():
    X=Basis();nz=set();sol=None
    for r,(q,act) in R.items():
        if r<=r0:continue
        act &= bb
        for a,v in enumerate(q):
            v&=act
            for b in range(-1,a):
                x=v if b<0 else v&q[b]
                if x in nz:continue
                nz.add(x);X.add(x,(r,[a] if b<0 else [a,b]))
        sol=X.sol(df&bb)
        if sol is not None:break
    eout.append(dict(at=r0,mask=bkey,terms=sol));print(k,'measurement',r0,bkey,'fit',None if sol is None else len(sol),flush=True)
 if any(t['terms'] is None for t in eout):continue
 X=Basis();seen=set();X.add(m,(rt,[]));s=None
 for r,(q,act) in R.items():
    for a,v in enumerate(q):
        v&=act
        for b in range(-1,a):
            x=v if b<0 else v&q[b]
            if x in seen:continue
            seen.add(x);X.add(x,(r,[a] if b<0 else [a,b]))
    s=X.sol(debt&m)
    if s is not None:break
 print(k,'deterministic',None if s is None else len(s),'rank',len(X.src),flush=True)
 if s is not None:out.append(dict(wire=k,end=e,terms=s,extra=eout))
(H/'retarget_s_extend.json').write_text(json.dumps(out))
