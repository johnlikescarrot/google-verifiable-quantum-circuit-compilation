"""Transport a six-input phase bank into the following in-place root arithmetic."""
import sys,json,itertools,math
from pathlib import Path
H=Path(__file__).resolve().parent;ROOT=H.parent.parent
sys.path.insert(0,str(H.parent));import scan
scan.SRC=H.parent/'phase_agent/invsqrt.kmx'
sys.path.insert(0,str(ROOT/'fusion3_reduced_anchor/kit_release/F16plus/src'))
import solve_f16_d6_helpers as helper
helper.WORK=ROOT/'fusion3_reduced_anchor/reproduced/F16plus'
D6=[10,26,27,35,40,41];Ts=helper.extract_d6_truths()
class Basis:
 def __init__(self):self.b={};self.src=[]
 def reduce(self,v):
    co=0
    while v and (p:=v.bit_length()) in self.b:
        y,c=self.b[p];v^=y;co^=c
    return v,co
 def add(self,v,tag):
    r,co=self.reduce(v)
    if r:
        self.b[r.bit_length()]=(r,co^(1<<len(self.src)));self.src.append(tag)
 def sol(self,v):
    r,co=self.reduce(v)
    if not r:return [s for i,s in enumerate(self.src) if co>>i&1]
def anf(t):
 for i in range(6):
    for j in range(64):
        if j>>i&1 and t>>(j^(1<<i))&1:t^=1<<j
 return [i for i in range(64) if t>>i&1]
def ext(t,l,one):
 out=0
 for m in anf(t):
    a=one
    for j in range(6):
        if m>>j&1:a&=l[j]
    out^=a
 return out
def explore(N,seed):
 b=Basis();times={};r105=0;prev=[];goals={};solutions={};coordinates=[]
 def visit(r,o,q,cl,recent,act,one):
    nonlocal prev
    if r<35850:return
    if r==35850:
        ds=[q[j] for j in D6];coordinates.extend([ext(1<<i,ds,one) for i in range(64)])
        for t in range(3):
            goals[t]=ext(Ts[t],ds,one)
        b.add(one,(r,'NEG'))
        for i,v in enumerate(q):
            b.add(v,(r,'Z',i))
            for j in range(i):b.add(v&q[j],(r,'CZ',i,j))
    if prev and act==one:
        for i in prev:
            b.add(q[i],(r,'Z',i))
            for j in range(43):
                if i!=j:b.add(q[i]&q[j],(r,'CZ',i,j))
        for i,g in goals.items():
            if i not in solutions:
                u=b.sol(g)
                if u is not None:
                    print('hit',i,r,len(u),flush=True);solutions[i]=u
        prev=[]
    if act==one:
        if o.name=='CCX':prev=[o.qs[2]]
        if o.name=='CSWAP':prev=list(o.qs[1:])
 scan.run(N,seed,visit);print('total rank',len(b.src),'solutions',list(solutions),flush=True)
 # Identify which D6 phase monomials are freely transportable or jointly encodable.
 relations=[]
 for i,col in enumerate(coordinates):
    sol=b.sol(col)
    if sol is not None:
        truth=1<<i;ph=[]
        for v in sol:
            if v[0]<0:truth^=1<<v[1]
            else:ph.append(v)
        relations.append([truth,ph])
    else:b.add(col,(-1,i))
 print('free D6 dimension',len(relations),'sizes',[(len(anf(tr)),len(p)) for tr,p in relations],flush=True)
 (H/'bank_relations.json').write_text(json.dumps(relations))
 return solutions
if __name__=='__main__':
 print('D6 phase truths',list(map(hex,Ts)),flush=True)
 sol=explore(int(sys.argv[1]),int(sys.argv[2]));(H/'bank_sol.json').write_text(json.dumps(sol))
