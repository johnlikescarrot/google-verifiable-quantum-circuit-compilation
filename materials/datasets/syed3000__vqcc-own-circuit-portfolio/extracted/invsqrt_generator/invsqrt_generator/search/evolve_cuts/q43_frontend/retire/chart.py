"""Find free address information hidden in arbitrary XORs of physical qubits."""
from itertools import combinations
import json
from retire_table import HERE, SITE, OPS, BASE, SRC, Packed, samples, addr, np, Span, km

def solve():
    xs=samples(8192,532)
    s=Packed(xs,850)
    addresses=addr(xs)
    groups=[int.from_bytes(np.packbits(addresses==j,bitorder='little').tobytes(),'little') for j in range(64)]
    rep=[(g&-g).bit_length()-1 for g in groups];assert min(rep)>=0
    def extract(v):
        if v in cache:return cache[v]
        t=0;v0=v
        for j,r in enumerate(rep):
            if v0>>r&1:
                t|=1<<j;v0^=groups[j]
        cache[v]=v0,t;return v0,t
    cache={};syn=Span();rec={};all1=(1<<64)-1;points=[]
    for i,o in enumerate(OPS):
        if i==SITE:
            mixed,target=extract(s.q[17]);assert not mixed
        if i>SITE and s.g[-1]==s.ones and OPS[i-1].name in ('HMR','CCX','CSWAP','POP_CONDITION'):
            basis={};pure=Span();wires=[]
            for j,v in enumerate(s.q):
                residual,tab=extract(v);mask=1<<j
                while residual:
                    bit=residual.bit_length()-1
                    if bit not in basis:
                        basis[bit]=residual,tab,mask;break
                    x,t,m=basis[bit];residual^=x;tab^=t;mask^=m
                if not residual and tab and pure.labels_for(tab) is None:
                    pure.add(tab,mask);wires.append((tab,mask))
            key=tuple(x for x,m in wires)
            if key not in rec and wires:
                rec[key]=(i,wires)
                points.append((i,wires))
                opts=[(all1,0)]+wires
                for z,(x,a) in enumerate(opts):
                    for y,b in opts[:z+1]:
                        syn.add(x&y,(i,a,b))
            sol=syn.labels_for(target)
            if sol is not None:print('free',i,len(sol),len(syn.labels));return sol,None
        s.step(o)
        if i==SITE:s.c[1109]=0
    print('full affine kernel',len(syn.labels),'charts',len(rec),flush=True)
    for i,wires in points:
        # Exact physical tested triple before broad shifted-basis search.
        for a,b,c in combinations(wires,3):
            x,y,z=a[0],b[0],c[0]
            terms=syn.labels_for(target^(x&y&z))
            if terms is not None:
                print('triple',i,len(terms));return terms,(i,a[1],b[1],c[1])
    return None,None
def action(mask,q,one):
    t=0
    if mask==0:return one
    while mask:
        b=mask&-mask;t^=q[b.bit_length()-1];mask^=b
    return t
def test(sol,triple):
    xs=samples(50122,65801);s=Packed(xs,4301);want=None;got=0
    by={}
    for row,a,b in sol:by.setdefault(row,[]).append((a,b))
    if triple:
        row,*items=triple;by.setdefault(row,[]).append(items)
    for i,o in enumerate(OPS):
        if i==SITE:want=s.q[17]
        for masks in by.get(i,[]):
            ss=s.ones
            for mask in masks:ss&=action(mask,s.q,s.ones)
            got^=ss
        s.step(o)
        if i==SITE:s.c[1109]=0
    return got==want
if __name__=='__main__':
    sol,triple=solve()
    if sol is not None:
        ok=test(sol,triple);print('valid',ok)
        (HERE/'chart.json').write_text(json.dumps(dict(ok=ok,terms=sol,triple=triple)))
