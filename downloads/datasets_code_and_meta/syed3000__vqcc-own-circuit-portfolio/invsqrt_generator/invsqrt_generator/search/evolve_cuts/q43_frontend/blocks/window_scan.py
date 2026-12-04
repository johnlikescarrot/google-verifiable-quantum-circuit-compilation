"""Find reversible, phase-free frontend windows whose output adds fewer nonlinear coordinates."""
from itertools import combinations
from pathlib import Path
import sys,json
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
KIT=ROOT/'fusion3_reduced_anchor/kit_release/kit/pro5_src';sys.path[:0]=[str(KIT),str(KIT/'own'),str(ROOT/'fusion43_cuts')]
from free_phase_scan import parse_kmx,samples
from phase_windows import Packed
from transport import Span
BASE=ROOT/'fusion43_cuts/phase_agent/invsqrt.kmx';OPS=parse_kmx(BASE)
PAID=('CCX','CSWAP')
FREE=('CX','X','SWAP','Z','CZ','NEG')
def rank(cols):
    p=Span()
    for c in cols:p.add(c,0)
    return len(p.labels)
def windows(n=4096):
    xs=samples(n,75112);p=Packed(xs,23934);active=[];out=[]
    for i,o in enumerate(OPS):
        if (i>=5156 and i<21360) or o.cond is not None or p.g[-1]!=p.ones or o.name not in PAID+FREE:active=[]
        elif o.name in PAID:
            active.append((i,tuple(p.q)))
            p.step(o)
            for z,(start,qu) in enumerate(active[:-1]):
                count=len(active)-z
                if count>14:continue
                v=[p.ones]+list(qu);w=[p.ones]+list(p.q)
                d,e,join=rank(v),rank(w),rank(v+w)
                inf=max(join-d,join-e)
                if inf<count:
                    out.append(dict(start=start,end=i+1,paid=count,rank_in=d,rank_out=e,
                                    join=join,structural_min=inf,
                                    current=[r for r,_ in active[z:]]))
            continue
        p.step(o)
    return out
if __name__=='__main__':
    out=windows()
    print('windows',len(out), 'best',sorted(out,key=lambda x:x['paid']-x['structural_min'],reverse=True)[:4],flush=True)
    (HERE/'windows.json').write_text(json.dumps(out))
