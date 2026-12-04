"""Simplify nonzero conditional carry erasures on the path which pins the original HMR flag to zero."""
from retire2 import sites
from accum import *
import numpy as np,subprocess
from bisect import bisect_left
from functools import reduce
from operator import xor

def gather(N,seed):
    # Filter after simulating by the recorded HMR outcome, preserving its entire implicit guarded route.
    nsites={i for i,c in sites.items() if c>=1.0 and i<28000 and not scope[i]}
    anchors=sorted(i for i,o in ops.items() if not scope[i] and o.name in ('CCX','HMR','CCZ') and o.cond is None)
    bytime=defaultdict(list)
    for i in nsites:
        for gap in (1,40,120,300,750,1700,3600,7000):
            ix=bisect_left(anchors,i+gap)
            if ix<len(anchors):bytime[anchors[ix]].append(i)
    targ={};masks={};snap={}
    def see(i,o,q,b,rec,m,one):
        if i in nsites:targ[i]=q[o.qs[0]]
        if i in bytime:
            snap[i]=q.copy()
            for j in bytime[i]:
                if j not in masks: raise AssertionError(j)
        if i-1 in nsites: masks[i-1]=one & ~b[ops[i-1].bs[0]]
        # PUSH and POP are not delivered, obtain the value on the first gate in a conditional block.
        for j in [i-2,i-3,i-4]:
            if j in targ and j not in masks:masks[j]=one & ~b[ops[j].bs[0]]
    scan.run(N,seed,see)
    return targ,masks,snap,bytime

def toarr(val,sz):return np.unpackbits(np.frombuffer(val.to_bytes(sz//8,'little'),dtype=np.uint8),bitorder='little')
def main(N):
    targ,masks,snap,bytime=gather(N,177615)
    for i,js in sorted(bytime.items()):
        for j in js:
            ix=np.flatnonzero(toarr(masks[j],N))[:1792]
            # Use distributed positions throughout the collection instead of over-weighting leading x<1024.
            all_ix=np.flatnonzero(toarr(masks[j],N)); ix=all_ix[np.linspace(0,len(all_ix)-1,1792).astype(int)]
            sample=[toarr(x,N)[ix] for x in snap[i]+[targ[j]]]; inp=np.packbits(np.stack(sample),axis=1,bitorder='little').tobytes()
            pr=subprocess.run([str(H/'debt_cubic')],input=inp,stdout=subprocess.PIPE,check=True)
            if pr.stdout:
                print('hit',j,i,sites[j],pr.stdout.decode().strip(),flush=True)
                entry=dict(site=j,at=i,gain=sites[j],cubics=json.loads(pr.stdout),N=N)
                with (H/'debt_hits.jsonl').open('a') as f:f.write(json.dumps(entry)+'\n')
if __name__=='__main__':main(int(sys.argv[1]))
