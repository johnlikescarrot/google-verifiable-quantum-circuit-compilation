"""Greedy XOR decision list with both branch directions tested."""
from tailfit import P, negative, T, pk, Basis, itertools, one
U=pk(negative);target=T;NAMES=list(P)
from functools import reduce
from operator import xor
def aff(m):
 B=Basis();B.add(m,'1')
 for name,y in P.items():B.add(y&m,name)
 return B.sol(target&m)
xs=[]
for sz in (1,2,3):
 for vv in itertools.combinations(NAMES,sz):
    p=reduce(xor,(P[k] for k in vv),0);xs.extend([(p,tuple(vv)),(one^p,('1',*vv))])
def calc(mask,lev,limit):
 sol=aff(mask)
 if sol is not None:return ('leaf',sol)
 if lev==0:return
 found=[]
 for m,v in xs:
    side=m&mask;z=mask^side;n=z.bit_count()
    if n==0 or not side:continue
    if n<16:continue
    if z.bit_count()<24 and lev>2:continue
    ss=aff(z)
    if ss is not None:found.append((n,len(v),v,ss,side))
 found.sort(key=lambda x:(-x[0],x[1]))
 for n,_,v,ss,side in found[:limit]:
    child=calc(side,lev-1,limit)
    if child is not None:return (v,ss,child)
for lim in (1,3):
 sol=calc(U,5,lim);print(lim,sol,flush=True)
 if sol:break
