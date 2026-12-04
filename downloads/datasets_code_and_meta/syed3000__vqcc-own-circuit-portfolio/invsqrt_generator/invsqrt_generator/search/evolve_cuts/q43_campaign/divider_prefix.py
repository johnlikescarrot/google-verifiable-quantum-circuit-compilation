"""Price a direct first quotient digit and remainder for the tuned 12-bit divider."""
import json
from itertools import combinations
import sys
import numpy as np

from coarse_feed import HERE, inputs


def cases(m):
    # Collect every legal port on the native input. The signed m-bit prefix
    # includes all nonzero information in the first m dividend feeds.
    used=np.zeros((4096,1<<m),bool)
    for first in range(1,3133453,32768):
        x=np.arange(first,min(3133453,first+32768))
        v,h,k,c,s,u=inputs(x)
        used[v,(2*u>>(15-m))&((1<<m)-1)]=True
    v,b=np.nonzero(used)
    pp=(b^(1<<(m-1)))-(1<<(m-1))
    d=8193+2*v
    numerator=(4096<<m)+pp
    quotient=numerator//(2*d)
    factor=2*quotient+1
    r=numerator-factor*d
    assert np.all((-d<=r)&(r<d))
    # Independent native row recurrence, including signed highest feed.
    native=4096-d; signs=[]
    for j in range(m):
        sign=(native<0).astype(int);signs.append(sign)
        bit=(b>>(m-1-j))&1
        if not j:bit=-bit
        native=2*native+(2*sign-1)*d+bit
        native=2*(((native//2+8192)&16383)-8192)+(native&1)
    assert np.array_equal(r,native)
    return v,b,(native//2)&16383,signs,quotient


def pack(x):
    return int.from_bytes(np.packbits(x.astype(np.uint8),bitorder='little').tobytes(),'little')


def care_system(ids, target):
    piv={}
    def step(x,t):
        while x and x.bit_length() in piv:
            y,tag=piv[x.bit_length()];x^=y;t^=tag
        if x:piv[x.bit_length()]=x,t
    def solve(x):
        t=0
        while x:
            if x.bit_length() not in piv:return None
            z,tag=piv[x.bit_length()]
            x^=z;t^=tag
        return t
    out=[]
    for i,(name,value) in enumerate(ids):
        step(value,1<<i)
        if i+1==len(ids):
            for y in target:out.append(solve(y))
    return out


def expr_rank(terms):
    names=list(dict.fromkeys(w for t in terms for w in t))
    inds={w:i for i,w in enumerate(names)}
    sym=[0]*len(names)
    for pair in terms:
        if len(pair)==2:
            a,b=map(inds.get,pair)
            sym[a]^=1<<b;sym[b]^=1<<a
    piv={}
    for x in sym:
        while x and x.bit_length() in piv:x^=piv[x.bit_length()]
        if x:piv[x.bit_length()]=x
    return len(piv)//2


def fit_bits(m):
    v,p,u,sg,quot=cases(m)
    raw={}
    for nm,x,n in [('v',v,12),('p',p,m),('u',u,14),('a',quot,m-1)]:
        for j in range(n):
            raw[f'{nm}{j}']=((x>>j)&1).astype(np.uint8)
    for j,s in enumerate(sg):
        raw[f's{j}']=s.astype(np.uint8)
    n=len(v)
    rng=np.random.default_rng(129573+m)
    # Fit on two panels, then check emitted equations on every reachable pair.
    ix=np.unique(rng.integers(n,size=4096))
    full={s:pack(vv) for s,vv in raw.items()}
    reduced={s:pack(vv[ix]) for s,vv in raw.items()}
    C=(1<<n)-1;small=(1<<len(ix))-1
    def find(names,out):
        names=list(dict.fromkeys(names))
        planes=[()]+[(w,) for w in names]+list(combinations(names,2))
        def unpack(terms,bank,one):
            z=one
            for w in terms:z&=bank[w]
            return z
        result=care_system([(ps,unpack(ps,reduced,small)) for ps in planes],[reduced[out]])[0]
        if result is None:return None
        terms=[t for j,t in enumerate(planes) if result>>j&1]
        word=0
        for t in terms:word^=unpack(t,full,C)
        if word!=full[out]:return None
        return dict(ands=expr_rank(terms),terms=terms)
    previous=[];detail=[]
    # Price newly needed signs first, then every physical remainder bit. All
    # high coefficient bits are virtual until the corresponding sign is built.
    for j in range(3,m):
        out=f's{j}'
        hits=[]
        for vb in (6,8,10,12):
            ns=[f'v{i}' for i in range(12-vb,12)]+[f'p{i}' for i in range(m)]+previous
            fit=find(ns,out)
            if fit is not None:hits.append(fit)
        best=min(hits,key=lambda a:a['ands']) if hits else None
        detail.append(dict(output=out,fit=best))
        previous.append(out)
    for i in range(14):
        out=f'u{i}'
        hits=[]
        for radius in (3,6,12):
            names=[f'v{j}' for j in range(max(0,i-radius),min(12,i+2))]
            names += [f'p{j}' for j in range(m)]+previous
            names += [f'u{j}' for j in range(max(0,i-radius),i)]
            fit=find(names,out)
            if fit is not None:hits.append(fit)
        detail.append(dict(output=out,fit=min(hits,key=lambda a:a['ands']) if hits else None))
    info=dict(consumed_prefix=m,native_prefix_cases=n,range_of_odd_multipliers=sorted(set(map(int,2*quot+1))),
              numerical_remainder_failures=0,rows_with_direct_quadratic=sum(r['fit'] is not None for r in detail),
              unpriced=[r['output'] for r in detail if r['fit'] is None],
              priced_forward_and_sum=sum(r['fit']['ands'] for r in detail if r['fit']),
              rows=detail, complete_circuit=False)
    (HERE/f'divider_prefix_{m}.json').write_text(json.dumps(info,indent=1)+'\n')
    print({k:t for k,t in info.items() if k!='rows'},flush=True)
    return info


if __name__=='__main__':
    for m in map(int,sys.argv[1:]):fit_bits(m)
