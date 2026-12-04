"""Recover each conditional last-bank phase under scalar HMR transcripts."""
from pathlib import Path
import json,random,sys
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
KIT=ROOT/'fusion3_reduced_anchor/kit_release/kit/pro5_src'
sys.path[:0]=[str(KIT),str(KIT/'own')]
from free_phase_scan import parse_kmx,samples
from phase_windows import Packed
from loader_trace import addr,anf
import numpy as np
BASE=ROOT/'fusion43_cuts/phase_agent/invsqrt.kmx';OPS=parse_kmx(BASE)
R=(10,26,27,35,40,41);M=(1<<64)-1
class Scalar:
    def __init__(self,seed,ones):self.rng=random.Random(seed);self.ones=ones;self.zero=False
    def getrandbits(self,n):return 0 if self.zero or not self.rng.getrandbits(1) else self.ones
def inputs(seed):
    vals=samples(12000,seed);a=addr(vals)
    rng=np.random.default_rng(seed+811);return np.array([vals[rng.choice(np.flatnonzero(a==j))] for j in range(64)])
def test(xs,seed,start,end,flagset):
    p=Packed(xs,seed);p.rng=Scalar(seed,p.ones);npaid=0
    for i,o in enumerate(OPS[:end]):
        guard=p.g[-1] if o.cond==None else p.g[-1]&p.c.get(o.cond,0)
        if i==start:
            vi=p.q.copy();old=p.sign;p.rng.zero=True
            cl=sum(bool(p.c.get(f,0))<<j for j,f in enumerate(flagset))
        if i>=start and guard and o.name in ('CCX','CCZ','CSWAP'):npaid+=1
        p.step(o)
    pi=p.sign^old;change=[j for j,(x,y) in enumerate(zip(vi,p.q)) if x!=y]
    a=[sum((vi[r]>>j&1)<<k for k,r in enumerate(R)) for j in range(64)]
    if len(set(a))<64:return None
    def perm(v):return sum((v>>j&1)<<a[j] for j in range(64))
    return dict(cl=cl,paid=npaid,change=change,init={j:hex(perm(vi[j])) for j in (0,17,18,28,30,31,32,39)},fin={j:hex(perm(p.q[j])) for j in change},sign=hex(perm(pi)))
def main(N):
    flags=[150,191,192,193,14001,14002,14003,14004]
    out={}
    for seed in range(N):
        res=test(inputs(seed%6+80),265*seed+11,34530,35831,flags)
        if res is None:continue
        c=res['cl'];key=(c,res['paid'])
        # Only q0/17/18/39 are presumed zero. Check address-conditioned higher caches separately.
        if key not in out:out[key]=res
        elif res['sign']!=out[key]['sign']:
            out[key].setdefault('extra_sign',[]).append(res['sign'])
    (HERE/'probe.json').write_text(json.dumps(list(out.values()),indent=1))
    print('cases',len(out),'multis',len([z for z in out.values() if z.get('extra_sign')]),flush=True)
    for k,z in sorted(out.items()):
        if z['paid']:print(k, z['change'],z['sign'],{i:v for i,v in z['init'].items() if v!='0x0'},flush=True)
if __name__=='__main__':main(int(sys.argv[1]))
