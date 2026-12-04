"""Find a compact XOR/AND seed-output circuit on the exact compiled chart care set."""
import sys,json,itertools,random
from pathlib import Path
import numpy as np
from compile_guard import HERE,C,W,L,CAM
sys.path.insert(0,str(HERE.parent));from bank import Basis
from operator import xor
from functools import reduce
TBL=np.load(CAM/'root11_64_chart.npz');v=np.repeat(np.arange(2048),2);t=np.tile([0,1],2048);cv=TBL['coefficients'][v];s=TBL['seed'][v];sw=s-((s&1)^t);neg=s<0
def getb(x,i):return (x>>i)&1
raw={40:neg,35:t,**{C[i]:getb(cv,i) for i in range(9,14)}}
tail=getb(v,6)^getb(v,8)^getb(v,10)^getb(cv,1)^getb(cv,4)^getb(cv,5)
for k in range(3,9):
 a=getb(cv,k);b=getb(cv,k+3)^(k==8);tail=np.where(a==b,tail,a)
raw[41]=tail
seen={};pub=list(raw)
for p in range(len(v)):
 k=tuple(int(raw[w][p]) for w in pub)
 if k in seen:assert seen[k]==int(sw[p])&63
 else:seen[k]=int(sw[p])&63
one=(1<<len(seen))-1
X={w:sum(k[j]<<l for l,k in enumerate(seen)) for j,w in enumerate(pub)}
Y={w:sum(((z>>(w-35))&1)<<l for l,z in enumerate(seen.values())) for w in range(36,40)}
def quadratic(Ta):
 B=Basis();B.add(one,())
 for k,vv in Ta.items():B.add(vv,(k,))
 for k,j in itertools.combinations(Ta,2):B.add(Ta[k]&Ta[j],(k,j))
 return B
def decompose(terms):
 affine=set();quad=set()
 for p in terms:
    if len(p)<2:affine^={tuple(p)}
    else:quad^={tuple(sorted(p))}
 pairs=[]
 while quad:
    a,b=min(quad)
    left={y if x==b else x for x,y in quad if x==b or y==b}
    right={y if x==a else x for x,y in quad if x==a or y==a}
    for x in left:
     for y in right:
      if x==y:affine^={(x,)}
      else:quad^={tuple(sorted((x,y)))}
    pairs.append([sorted(left),sorted(right)])
 return dict(affine=[list(x) for x in sorted(affine)],pairs=pairs)
def opts(tab,y,temp=42,lim=1000):
    core=quadratic(tab);sol=core.sol(y)
    if sol is not None: return [dict(h=[],q=decompose(sol))]
    n=len(tab);ids=list(tab);vec=list(tab.values());Fo=[0]
    for z in vec:Fo += [x^z for x in Fo]
    tr={};Ntrial=0
    def tryh(a,b):
       nonlocal Ntrial
       h=Fo[a]&Fo[b]
       if h in tr:return
       tr[h]=True;Ntrial+=1
       B=Basis()
       def nf(value):
          for rank,(row,_) in sorted(core.b.items(),reverse=True):
             if value>>(rank-1)&1:value ^= row
          return value
       target=nf(y)
       for k,z in enumerate(vec):
          rem=nf(h&z);B.add(rem,k)
       use=B.sol(target)
       if use is None:return
       residual=y
       for z in use:residual ^= h&vec[z]
       base=core.sol(residual);q=decompose(base+[(temp,ids[z]) for z in use]);hi=[[ids[k] for k in range(n) if a>>k&1],[ids[k] for k in range(n) if b>>k&1]]
       return dict(h=[hi],q=q)
    candidates=[]
    # Arithmetic and low-weight affine factors before random choices.
    ix=lambda s:sum(1<<ids.index(w) for w in s)
    high=[([C[9],C[12],C[11],35],[C[9],41]),([C[11],C[12]],[C[11],35]),([40],[41]),([40],[C[9]]),([40],[35])]
    for a,b in high:
       z=tryh(ix(a),ix(b))
       if z:candidates.append(z)
    small=[u for u in range(1,1<<n) if u.bit_count()<=2]
    for a,b in itertools.combinations(small,2):
       hit=tryh(a,b)
       if hit:candidates.append(hit)
    rng=random.Random(1)
    for j in range(lim):
       a,b=rng.sample(range(1,1<<n),2);hit=tryh(a,b)
       if hit:candidates.append(hit)
    return sorted(candidates,key=lambda x:len(x['q']['pairs']))
def run():
 tab=X.copy()
 for w in range(36,40):
    z=opts(tab,Y[w],lim=500)
    print(w,'solutions',len(z),'best',None if not z else (len(z[0]['q']['pairs']),z[0]),flush=True)
    tab[w]=Y[w]
if __name__=='__main__':run()
