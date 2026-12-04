from pathlib import Path
import sys,random
from itertools import combinations
import numpy as np
H=Path(__file__).resolve().parent;R=H.parents[2];sys.path.insert(0,str(R/'fusion43_cuts/q43_pair'))
from shared import scan,Basis
oplines=scan.SRC.read_text().splitlines()
XDATA=[[42,2,4,6,8,39,12,14,35,41,10],[1,3,5,36,11,37,38,15,40,26,27]]
def sample():
  xs=[]
  for k in range(11):
    lo=1<<(20-2*k);hi=min(3133452,(4*lo)-1)
    rr=np.random.default_rng(k+22);xs.extend(np.r_[lo,hi,np.resize(np.arange(max(lo,2*lo-4),min(hi+1,2*lo+5)),10),rr.integers(lo,hi+1,244)])
  return np.array(xs,np.int64)
def snap():
    sys.path.insert(0,str(R/'fusion3_reduced_anchor/kit_release/kit/pro5_src'));sys.path.insert(0,str(R/'fusion3_reduced_anchor/kit_release/kit/pro5_src/own'))
    from phase_windows import Packed
    from free_phase_scan import parse_kmx
    xs=sample();k=np.repeat(np.arange(11),256);xx=xs<<(2*k);stm=Packed(xs,91822)
    ops=parse_kmx(scan.SRC);rows={};opidx=0
    for no,ln in enumerate(oplines,1):
        o=scan.parse_line(ln)
        if o is None:continue
        if no in [268,284,609,655,37374,37394,37396,37531,37538]:
            rows[no]=tuple(stm.q)
        stm.step(ops[opidx]);opidx+=1
    return xs,k,xx,rows
def phys(q, xs,k,xx):
    pat=lambda b:int.from_bytes(np.packbits(b,bitorder='little').tobytes(),'little')
    chart=[(j,pat(xx>>j&1))for j in range(22)]
    K=[pat(k==j)for j in range(11)];m=(1<<len(k))-1
    cards=[];s=Basis();s.insert(m,1<<43)
    for wire,v in enumerate(q):
        t=0
        for i,case in enumerate(K):
            p=v&case
            if p==case:t|=1<<i
            elif p:break
        else:cards.append((wire,t))
        s.insert(v,1<<wire)
    return cards,[(j,s.express(t))for j,t in chart if s.express(t) is not None]
if __name__=='__main__':
    xs,k,xx,rows=snap()
    for row,q in rows.items():
        cards,out=phys(q,xs,k,xx)
        print(row,'pure k',[(w,hex(z))for w,z in cards if z],'clean',[w for w,z in cards if not z],'n',[(bit,hex(mask))for bit,mask in out],flush=True)
