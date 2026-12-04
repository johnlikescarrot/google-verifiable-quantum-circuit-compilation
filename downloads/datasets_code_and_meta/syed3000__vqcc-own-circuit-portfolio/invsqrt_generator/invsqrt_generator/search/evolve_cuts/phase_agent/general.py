from search import *
import time,json,os
from itertools import combinations
class Basis:
    def __init__(self): self.d={};self.src=[]
    def add(self,v,k):
        c=0;d=self.d
        while v and (t:=v.bit_length()) in d:
            u,b=d[t];v^=u;c^=b
        if v:
            d[v.bit_length()]=(v,c^(1<<len(self.src)));self.src.append(k);return True
        return False
    def sol(self,v):
        c=0;d=self.d
        while v and (t:=v.bit_length()) in d:
            u,b=d[t];v^=u;c^=b
        if not v:return [k for i,k in enumerate(self.src) if c>>i&1]
def gatevec(op,p):
    u,v,t=op.qs
    if op.name=='CSWAP':return p[u]&(p[v]^p[t]),t,v
    return p[u]&p[v],t,None
def general(N=8192,seed=77,dist=220):
    start=time.monotonic()
    snaps,z=trace(N,seed)
    for i in z:
        q,cm,_,guard=snaps[i];first=max((t for _,t in guard),default=0)
        a,b,c=ops[i].qs;goal=q[a]&q[b]&q[c]&cm
        qb=[v&cm for v in q]
        core=Basis();core.add(cm,('neg',i))
        for j,x in enumerate(qb):core.add(x,('z',i,j))
        for j,k in combinations(range(43),2):core.add(qb[j]&qb[k],('cz',i,j,k))
        base=core.sol(goal)
        if base is not None:
            print('HIT base',i,len(base),flush=True)
        cand=[j for j,(_,act,_,g) in snaps.items() if j!=i and j>=first and abs(j-i)<=dist and ops[j].name!='CCZ' and not(8400<=j<=9500) and cm&~act==0]
        cand.sort(key=lambda j:abs(j-i))
        costs=[]
        sol=None
        for j in cand:
            p=snaps[j][0];pay,t,other=gatevec(ops[j],p);pay&=cm
            for k in range(43):
                if k==t:continue
                d=p[k] if k!=other else p[k]^p[t]
                core.add(pay&d,('cross',j,k))
            sol=core.sol(goal)
            if sol is not None:break
            costs.append((pay&p[t],('threeT',j)))
        if sol is None:
            for v,k in costs:
                sol=core.sol(goal^v)
                if sol is not None:
                    sol.append(k);break
        if sol is not None:
            key=f'{i}-{seed}'
            out=Path(__file__).resolve().parent/f'general_{key}.json'
            out.write_text(json.dumps(sol))
            print('HIT general',i,len(sol),'times',sorted({p[1] for p in sol}), 'secs',round(time.monotonic()-start,2),flush=True)
if __name__=='__main__':general(*map(int,sys.argv[1:]))
