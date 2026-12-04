"""Search exact affine and single-AND spill functions for narrower growing windows."""
from itertools import combinations
import json
from pathlib import Path
import random
import sys
import numpy as np

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'q43_frontend/e2_crossover'))
from peek import chart,stream,M,level
from row_fuse import A,table
from affine_products import solve

REG=[21,34,36,0,30,32,28,35]
STOPS=[3227,3284,3347,3416,3491]


def packed(values):
    return int.from_bytes(np.packbits(values.astype(np.uint8),bitorder='little').tobytes(),'little')


def one_and(fs,targ):
    ns=list(fs)
    cols=[(M,1<<43)]+[(fs[w],1<<w) for w in ns]
    affine=solve(targ,cols)
    if affine is not None:return dict(ands=0,affine=affine)
    base={}
    def reduced(t):
        for pos in sorted(base,reverse=True):
            if (t>>(pos-1))&1:t^=base[pos]
        return t
    for t,m in cols:
        t=reduced(t)
        if t:base[t.bit_length()]=t
    # Modulo all free affine functions, multiplication distributes over XOR.
    # Try low Hamming weight physical controls before random linear controls.
    target=reduced(targ)
    cross={i:[reduced(fs[i]&fs[j]) for j in ns] for i in ns}
    controls=[(i,) for i in ns]+list(combinations(ns,2))
    rng=random.Random(992043)
    controls+=list(combinations(ns,3))+[tuple(rng.sample(ns,min(len(ns),rng.randint(4,10)))) for _ in range(2000)]
    for group in controls:
        sig=[0]*len(ns);v=0;mask=0
        for i in group:
            v^=fs[i];mask^=1<<i
            sig=[a^b for a,b in zip(sig,cross[i])]
        r=solve(target,[(s,1<<j) for j,s in zip(ns,sig)])
        if r is None:continue
        b=0
        for j in ns:
            if r>>j&1:b^=fs[j]
        af=solve(targ^(v&b),cols)
        assert af is not None
        return dict(ands=1,affine=af,left=mask,right=r)
    return None


def run():
    rows={}
    vals=np.arange(4096);addr=vals>>6
    for j,o,p in stream():
        if j>max(STOPS):break
        if j not in STOPS:continue
        i=STOPS.index(j)
        sign=(vals>>i)&1
        delta=table(0,i+1)[addr,vals&((1<<(i+1))-1)]*(1-2*sign)
        total=A[addr]+delta
        orig=chart(p.q)
        for w in [i+2,i+3]:
            fs={qw:t for qw,t in orig.items() if qw not in [20,26,29,22,23,24,25] and level(t)<=i+1}
            for k,wire in enumerate(REG):
                fs[wire]=packed(((total if k<w else A[addr])>>k)&1)
            fs[29]=packed((A[addr]>>(w-1))&1)
            fs.pop(REG[w],None)
            aim=packed(((total>>w)^(A[addr]>>w))&1)
            hit=one_and(fs,aim)
            rows[f'{i}/{w}']=hit
            print('row',i,'window',w,hit,flush=True)
    (HERE/'window_basis.json').write_text(json.dumps(rows,indent=1)+'\n')


if __name__=='__main__':run()
