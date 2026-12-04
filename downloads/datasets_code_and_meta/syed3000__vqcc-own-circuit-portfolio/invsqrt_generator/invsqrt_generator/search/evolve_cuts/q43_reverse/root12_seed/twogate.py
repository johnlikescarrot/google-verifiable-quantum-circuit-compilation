"""Test two-AND recovery possibilities for the final triangular class bit with retained carries."""
from retained import *
from seedfit12 import V,R
import random,time

def find():
 s=Search();F=s.F;keep=[10,20,28,31,33,37,38,13,39,40,41,19,26,34]
 idx=np.unique((D>>8)*8+(R&7),return_index=True)[1]
 def compress(y):
    return int.from_bytes(np.packbits(np.unpackbits(np.frombuffer(y.to_bytes(512,'little'),np.uint8),bitorder='little')[idx],bitorder='little'),'little')
 target=compress(s.out[39]);one=(1<<len(idx))-1
 k={j:compress(s.sig[j])for j in keep};b=Basis();b.add(one,())
 for j,z in k.items():b.add(z,j)
 k={j:k[j]for j in b.src if j!=()};xs=[0];tags=list(k)
 for y in k.values():xs += [x^y for x in xs]
 print('dimensions',len(idx),len(k),'forms',len(xs),flush=True)
 b=basis(k,one);seq=sorted(b.b.items(),reverse=True)
 def nf(y):
    for bb,(z,c)in seq:
        if (y>>(bb-1))&1:y^=z
    return y
 yt=nf(target)
 # Precompute quotient columns for all cubic monomials. A*B*j reduces to a XOR of these columns.
 xc={};n=len(tags)
 for i,j,h in itertools.combinations_with_replacement(range(n),3):
    key=tuple(sorted((i,j,h)))
    xc[key]=nf(xs[1<<i]&xs[1<<j]&xs[1<<h])
 subsets={a:[j for j in range(n)if a>>j&1]for a in range(1<<n)}
 def search_pair(u,v):
    aa,bb=subsets[u],subsets[v]
    residual=[]
    for j in range(n):
        z=0
        for p in aa:
            for q in bb:z^=xc[tuple(sorted((p,q,j)))]
        residual.append(z)
    B=Basis()
    for j,z in enumerate(residual):B.add(z,j)
    choice=B.sol(yt)
    if choice is None:return
    hh=xs[u]&xs[v];m=sum(1<<j for j in choice)
    C=Basis()
    for v1 in [one,*k.values(),hh]:C.add(v1,())
    # enumerate all alternative choices produced by nullspace, with weight-1 seeds first.
    zz=Basis();null=[]
    for j,z in enumerate(residual):
        red,co=zz.reduce(z);label=1<<j
        if red:zz.add(z,label)
        else:
            for kk,btag in enumerate(zz.src):
                if co>>kk&1:label^=btag
            null.append(label)
    cand=[m]
    for v1 in null:cand += [c^v1 for c in cand]
    for qidx in cand:
        q=xs[qidx];y=target^(hh&q)
        # (a+h)(a+q+h or q), the free second gate leaves the quadratic a*q up to affine.
        B=Basis();B.add(one,('one',));
        for j,k0 in enumerate(tags):B.add(k[k0],('lin',k0))
        B.add(hh,('hh',))
        for j,k0 in enumerate(tags):B.add(k[k0]&q,('quad',k0))
        x=B.sol(y)
        if x is not None:return dict(u=[tags[j]for j in aa],v=[tags[j]for j in bb],q=[tags[j]for j in subsets[qidx]],terms=x)
 opts=sorted(range(1,len(xs)),key=lambda a:(a.bit_count(),a))
 for br in (2,3):
    take=[a for a in opts if a.bit_count()<=br]
    print('trying',br,len(take)*(len(take)-1)//2,flush=True)
    for u0,u in enumerate(take):
        for v in take[:u0]:
            r=search_pair(u,v)
            if r:print('found',r,flush=True);return r
    print('no',br,flush=True)
if __name__=='__main__':find()
