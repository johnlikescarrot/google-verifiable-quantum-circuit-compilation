"""Retire a coefficient HMR coin and repay its true sign on later root-chart observables."""
import itertools, json, sys
from pathlib import Path
import numpy as np
import kickmix as km
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
KIT=ROOT/'fusion3_reduced_anchor/kit_release/kit/pro5_src'
sys.path[:0]=[str(KIT),str(KIT/'own'),str(ROOT/'fusion43_cuts')]
from phase_windows import Packed
from free_phase_scan import parse_kmx,samples,tagged_solution
from transport import Span
from loader_trace import addr
BASE=ROOT/'fusion43_cuts/phase_agent/invsqrt.kmx'
SRC=BASE.read_text().splitlines()
OPS=parse_kmx(BASE)
SITE=34516
FRESH=16000
assert OPS[SITE].line=='HMR q17 b1109'

def run(n,seed,search=False,terms=()):
    xs=samples(n,seed);sim=Packed(xs,seed)
    obs={}
    if terms:
        for row,i,j in terms:obs.setdefault(row,[]).append((i,j))
    span=Span();seen=set()
    address=addr(xs)
    group=[int.from_bytes(np.packbits(address==j,bitorder='little').tobytes(),'little') for j in range(64)]
    cache={0:0,sim.ones:(1<<64)-1}
    def truth(v):
        if v in cache:return cache[v]
        tt=0
        for j,m in enumerate(group):
            if not m:raise RuntimeError('missing group')
            x=v&m
            if x==m:tt|=1<<j
            elif x:
                cache[v]=None;return None
        cache[v]=tt;return tt
    for i,op in enumerate(OPS):
        guard=sim.g[-1]
        if i==SITE:
            assert guard==sim.ones
            value=sim.q[17]
        if i>SITE and (search or i in obs):
            q=sim.q
            if not search:
                for a,b in obs[i]:total^=sim.ones if a<0 else q[a]&q[b]
            elif guard==sim.ones and (OPS[i-1].name in ('HMR','CCX','CSWAP') or i==SITE+1):
                pure=[a for a in range(43) if truth(q[a]) not in (None,0)]
                for a,b in itertools.chain([(-1,-1)],((a,a) for a in pure),itertools.combinations(pure,2)):
                    tt=((1<<64)-1) if a<0 else truth(q[a])&truth(q[b])
                    if tt not in seen:
                        seen.add(tt);span.add(tt,(i,a,b))
                sol=span.labels_for(truth(value))
                if sol is not None:
                    print('found',len(sol),'span',len(span.labels),'rows',SITE+1,i,flush=True)
                    return sol
                if i>36900:break
        sim.step(op)
        if i==SITE:
            sim.c[1109]=0;total=0
    if search:
        print("no solution",len(span.labels),flush=True);return None
    return total==value

def build(terms):
    src=SRC.copy();assert all(OPS[i].line==src[i+1].strip() for i in (SITE,*[r for r,_,_ in terms]))
    src[SITE+1]=f'HMR q17 b{FRESH}\nBIT_STORE0 b1109'
    insert={}
    for row,a,b in terms:
        event='NEG'if a<0 else f'Z q{a}'if a==b else f'CZ q{a} q{b}'
        insert.setdefault(row,[]).append(f'{event} if b{FRESH}')
    for row,lines in insert.items():src[row+1]='\n'.join(lines+[src[row+1]])
    text='\n'.join(src)+'\n'
    (HERE/'invsqrt.kmx').write_text(text)
    km.Circuit(text).to_file(str(HERE/'invsqrt.kmb'),format='kmb')
if __name__=='__main__':
    s=run(8192,92134,True)
    if s:
        ok=run(58500,34021,terms=s) and run(44576,3209,terms=s)
        print('valid',ok)
        (HERE/'terms.json').write_text(json.dumps(dict(ok=ok,terms=s)))
        if ok:build(s)
