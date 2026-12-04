"""Recover address-and-residual charts directly at inverse native Q43 cut points."""
import sys,json
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'normalization'))
from ports import *
from itertools import combinations
from root_chart import C
sys.path[:0]=[str(R/'fusion3_reduced_anchor/kit_release/kit/pro5_src'),str(R/'fusion3_reduced_anchor/kit_release/kit/pro5_src/own')]
from free_phase_scan import parse_kmx
from phase_windows import Packed
M=(1<<4096)-1
v0=np.arange(4096,dtype=np.int64)
V=[int.from_bytes(np.packbits(v0>>i&1,bitorder='little').tobytes(),'little')for i in range(12)]
def stream():
    # Four complete root domains with independent low remainders; compressed table checks use identical samples along each residual slice.
    x=[]
    q=v0+4096
    for s in range(4):
        k=1 if s%2==0 else 2;den=16*(1<<(2*k));lo=(q*q+den-1)//den;hi=((q+1)**2-1)//den
        rng=np.random.default_rng(6325+s);xs=rng.integers(lo,hi+1);x.extend(xs)
    x=np.array(x,np.int64);p=Packed(x,8891);ops=parse_kmx(scan.SRC);oi=0
    for j,line in enumerate(oplines,1):
        o=scan.parse_line(line)
        if o is None:continue
        yield j,o,p
        p.step(ops[oi]);oi+=1
def chart(q):
    fields={}
    for w,bit in enumerate(q):
        v=bit&M
        if all((bit>>(4096*i)&M)==v for i in range(1,4)) and v not in (0,M):fields[w]=v
    return fields
def level(v):
    # Count how many of the lowest six root bits this table actually needs.
    for d in range(7):
        n=1<<d;tm=(1<<n)-1;ok=True
        for a in range(64):
            row=v>>(64*a)&((1<<64)-1);unit=row&tm
            if row!=sum(unit<<i for i in range(0,64,n)):ok=False;break
        if ok:return d
    return 6
def peek():
    out=[];last=None
    for j,o,p in stream():
        if j<28300 or j>33500:continue
        if o.name not in ('CCX','HMR'):continue
        fs=chart(p.q);s=C([M]+list(fs.values()));seen=sum(1<<i for i,t in enumerate(V)if s.reduce(t)is not None)
        key=(seen,len(s.g))
        if key!=last:
            qz=C(s.g+[a&b for a,b in combinations(s.g[1:],2)]);known=sum(1<<i for i,t in enumerate(V)if qz.reduce(t)is not None)
            out.append(dict(row=j,linear=hex(seen),quadratic=hex(known),rank=len(s.g),qr=len(qz.g),wires={j:level(t)for j,t in fs.items()}));last=key
    (HERE/'native_tail.json').write_text(json.dumps(out,indent=1)+'\n')
    for item in out:
        if item['quadratic']!='0x3f' and item['row']%4<2:print(item['row'],item['linear'],item['quadratic'],item['rank'],item['qr'])
if __name__=='__main__':peek()
