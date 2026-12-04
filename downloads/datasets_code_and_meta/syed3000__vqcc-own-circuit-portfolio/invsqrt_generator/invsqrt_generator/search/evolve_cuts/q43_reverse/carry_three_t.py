"""Search independent three-T controlled-S phases, assisted by Boolean signals from different times."""
from accum import *
from operator import xor
from functools import reduce
from bisect import bisect_left
N=16384;one=(1<<N)-1
records=json.loads((H.parent/'carry_agent/virtual.json').read_text())
index={e['row']+(8 if e['row']>17747 else 0):e for e in records if 9400<e['row']<27800};sn={}
def vv(i,o,q,b,rec,m,full):
 if 9300<i<30200 and (i in index or o.name in ('CCX','CSWAP','HMR')):sn[i]=(q.copy(),m)
scan.run(N,97531,vv);keys=list(sn)
class Lift:
 def __init__(self):self.tab={}
 def red(self,p,h=0):
    while p and p.bit_length() in self.tab:
        g,k=self.tab[p.bit_length()];h^=k^(p&g);p^=g
    return p,h
 def add(self,p,Z):
    g,h=self.red(p)
    if g:self.tab[g.bit_length()]=(g,h)
    elif h:Z.add(h,None)
def test(i,e):
 q,m=sn[i];stop=i+e['stop']-e['row'];a,b=e['a'],e['b'];l=reduce(xor,(q[k] for k in e['L']),one if e['constant'] else 0)
 f=q[a]&q[b]&l&m
 Z=Basis();L=Lift();zseen=set();lseen=set();ct=0
 v=[reduce(xor,[s&m for k,s in enumerate([q[a],q[b],l]) if u>>k&1],0) for u in range(1,8)]
 candidate={(x&y):(i,a,b) for a,x in enumerate(v) for b,y in enumerate(v[:a]) if (x&y)}
 old=None
 for j in [i]+[j for j in keys[bisect_left(keys,stop+1):] if j-i<=1200 and m&~sn[j][1]==0]:
    cur=[x&m for x in sn[j][0]];changes=[k for k,x in enumerate(cur) if old is None or old[k]!=x]
    vals=[m]+[cur[k] for k in changes]
    for k in changes:
        for z in cur:vals.append(cur[k]&z)
    for x in vals:
        if x not in zseen:
            zseen.add(x);Z.add(x,None)
    for x in [m]+[cur[k] for k in changes]:
        if x not in lseen:
            lseen.add(x);L.add(x,Z)
    # Candidate controlled-S on any physical pair at an available later time as well.
    for k in changes:
        for h,z in enumerate(cur):
            if k!=h and cur[k]&z:candidate.setdefault(cur[k]&z,(j,k,h))
    if Z.sol(f) is not None:
        return dict(src=i,at=j,free=True)
    for g,st in candidate.items():
        r,h=L.red(g)
        if not r and Z.sol(f^h) is not None:
            return dict(src=i,at=j,pay=st)
    old=cur
    if len(Z.src)>2200:break
 return None
out=[]
for i,e in index.items():
 x=test(i,e);print('tested',i,x,flush=True)
 if x:out.append(x)
(H/'carry_three_t.json').write_text(json.dumps(out))
