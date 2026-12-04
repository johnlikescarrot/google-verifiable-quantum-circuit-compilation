"""Synthesize the first interpolation updates directly on the incumbent's live wires."""
import json
from itertools import combinations
import random
import sys
import numpy as np
from window_basis import HERE,stream,chart,level,A,REG,table
from affine_products import solve


def truth(v):
    return int.from_bytes(np.packbits(v.astype(np.uint8),bitorder='little').tobytes(),'little')


def make_chart(prefix):
    at=next(chart(p.q) for i,o,p in stream() if i==3175)
    v=np.array([64*a+r for a in range(64) for r in range(1<<prefix)])
    addr=v>>6;rr=v&((1<<prefix)-1)
    one=(1<<len(v))-1
    get=lambda x:sum(((x>>int(k))&1)<<j for j,k in enumerate(v))
    wires={w:get(t) for w,t in at.items() if level(t)<=prefix and w not in [20,26,29,22,23,24,25]}
    end=A[addr]+table(0,prefix)[addr,rr]*(1-2*(rr>>(prefix-1)))
    w=prefix+3
    wires[29]=wires[REG[w-1]]
    for j in range(8):assert wires[REG[j]]==truth(A[addr]>>j&1)
    targets={q:truth(end>>j&1) for j,q in enumerate(REG[:w])}
    return wires,targets,one


def resolve(wires,want,one,budget,rng):
    qs=list(wires);vals=list(wires.values());n=len(qs)
    data=[(one,1<<43)]+[(w,1<<q)for q,w in wires.items()]
    m=solve(want,data)
    if m is not None:return [m,[]]
    if budget==0:return None
    # Canonical quotient by the linear functions available at this port.
    basis={}
    def red(x):
        for k,v in sorted(basis.items(),reverse=True):
            if x>>(k-1)&1:x^=v
        return x
    for v,_ in data:
        w=red(v)
        if w:basis[w.bit_length()]=w
    inter=[[red(x&y)for y in vals]for x in vals];goal=red(want)
    def from_select(t):return [j for j in range(n) if t>>j&1]
    def mask(ids):
        a=0;b=0
        for j in ids:a^=vals[j];b^=1<<qs[j]
        return a,b
    opts=[1<<j for j in range(n)]+[(1<<j)|(1<<k) for j,k in combinations(range(n),2)]
    if budget>=2:opts += [rng.getrandbits(n) for _ in range(35)]
    aff=[]
    for sel in opts:
        js=from_select(sel);co=mask(js)
        ys=[0]*n
        for j in js:ys=[a^b for a,b in zip(ys,inter[j])]
        cs=[(y,1<<u)for u,y in enumerate(ys)]
        coeff=solve(goal,cs)
        if coeff is not None:
            rhs=mask(from_select(coeff))
            linear=solve(want^(co[0]&rhs[0]),data)
            assert linear is not None
            return [linear,[(co[1],rhs[1])]]
        aff.append((co,ys))
    if budget<2:return None
    pairs=list(combinations(range(n),2))+[(rng.randrange(len(aff)),rng.randrange(len(aff))) for _ in range(360)]
    for ia,ib in pairs:
        a,av=aff[ia];b,bv=aff[ib]
        hit=solve(goal,[(y,1<<j) for j,y in enumerate(av+bv)])
        if hit is not None:
            c=mask(from_select(hit&((1<<n)-1)));d=mask(from_select(hit>>n))
            linear=solve(want^(a[0]&c[0])^(b[0]&d[0]),data)
            assert linear is not None
            return [linear,[(a[1],c[1]),(b[1],d[1])]]
    return None


def run(prefix):
    ws,targets,one=make_chart(prefix);rng=random.Random(69294)
    qs=list(targets);dynamic={0:(0,[])}
    for used in range(len(qs)):
        for tag,(prior,path) in list(dynamic.items()):
            if tag.bit_count()!=used:continue
            state={q:(targets[q] if q in qs and (tag>>qs.index(q))&1 else f) for q,f in ws.items()}
            for j,t in enumerate(qs):
                if tag>>j&1:continue
                nxt=tag|(1<<j);budget=min(2,dynamic.get(nxt,(2000,None))[0]-prior-1)
                if budget<0:continue
                eq=resolve({q:x for q,x in state.items() if q!=t},state[t]^targets[t],one,budget,rng)
                if eq is not None:dynamic[nxt]=(prior+len(eq[1]),path+[(t,eq)])
    best=dynamic.get((1<<len(qs))-1)
    r=dict(prefix_rows=prefix,word_width=len(qs),available_wires=list(ws),reachable_orders=len(dynamic),
           examined_root_domains=4096,cost_and_steps=best,parent='70fe5f79',full_rust=False)
    (HERE/f'row_prefix_merge_{prefix}.json').write_text(json.dumps(r,indent=1)+'\n')
    print('prefix',prefix,'width',len(qs),'attainable bit subsets',len(dynamic),'best',best,flush=True)


if __name__=='__main__':
    for p in map(int,sys.argv[1:]):run(p)
