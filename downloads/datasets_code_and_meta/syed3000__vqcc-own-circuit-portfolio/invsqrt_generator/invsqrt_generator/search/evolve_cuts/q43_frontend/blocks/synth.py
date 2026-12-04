"""Exact two-product decomposition over the 64-row reachable root chart."""
import json
from operator import xor
from functools import reduce
from target import HERE,Span
M=(1<<64)-1
def search(r):
    chart=[int(t,16) for t,v in r['chart']];wires=[v for t,v in r['chart']]
    t=int(r['truth'],16);basis=Span();basis.add(M,(-1,))
    for j,x in enumerate(chart):basis.add(x,(j,))
    piv=sorted(basis.piv.items(),reverse=True)
    def rem(v):
        for i,(v0,_) in piv:
            if v>>(i-1)&1:v^=v0
        return v
    s=[0]
    for c in chart:s+=[v^c for v in s]
    want=rem(t)
    pool={0:(0,0)}
    for a in range(1,len(s)):
        for b in range(a+1,len(s)):
            if b<a^b:pool.setdefault(rem(s[a]&s[b]),(a,b))
    def wire(m):return reduce(xor,(v for j,v in enumerate(wires) if m>>j&1),0)
    for p1,(a,b) in pool.items():
        if want^p1 not in pool:continue
        c,d=pool[want^p1];pairs=[(j,k) for j,k in ((a,b),(c,d)) if j and k];lin=t
        for j,k in pairs:lin^=s[j]&s[k]
        sol=basis.labels_for(lin);fix=reduce(xor,(wires[z[0]] for z in sol if z[0]>=0),0)
        return dict(rows=r['rows'],target=r['wire'],terms=[[wire(j),wire(k)] for j,k in pairs],constant=((-1,) in sol),linear=fix)
if __name__=='__main__':
    out=[]
    for r in json.loads((HERE/'targets.json').read_text()):
        v=search(r);print(r['rows'],v,flush=True)
        if v and len(v['terms'])<len(r['rows']):out.append(v)
    (HERE/'lowered.json').write_text(json.dumps(out,indent=2))
