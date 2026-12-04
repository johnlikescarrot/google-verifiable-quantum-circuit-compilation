"""Find and price complete HMR erasures for an explicit inverse-square-root straight-line program."""
from root_inverse_early import *
from functools import cmp_to_key
def parse_trace(line):
    def val(z):return sum(int(s)<<(64*j) for j,s in enumerate(z.split(',')))
    gates=[]
    for word in line.split()[2:]:
        a,b=map(val,word.split(':'));gates.append((-1,a,b,a&b))
    return gates
def qbasis(s):
    n=len(s);vs=[(x,[j])for j,x in enumerate(s)]
    vs.extend((x&y,[j,k])for j,x in enumerate(s[1:],1)for k,y in enumerate(s[1:j],1))
    b=Basis()
    for j,(v,lab)in enumerate(vs):b.insert(v,1<<j)
    return b,[lab for v,lab in vs]
def rem(b,t):
    orig=sorted(b.data.items(),reverse=True)
    for k,(x,m)in orig:
        if t>>(k-1)&1:t^=x
    return t
def phases(base,W,do_cubic=True):
    s=C(base);allsteps=[]
    while len(s.g)<len(W.g):
        qs,labels=qbasis(s.g);inv={};step=False
        for v in W.g:
            fw=v;t=rem(qs,v)
            while t and t.bit_length() in inv:u,x=inv[t.bit_length()];t^=u;fw^=x
            if t:inv[t.bit_length()]=t,fw
            elif s.add(fw):
                expr=qs.express(fw);allsteps.append(dict(signal=fw,phase=[r for j,r in enumerate(labels)if expr>>j&1],triple=None));step=True;break
        if step:continue
        if not do_cubic:break
        # Complete remaining possible residues in W (independent modulo Q), indexing a representative for repair.
        pool={0:0}
        for t,fw in inv.values():
            pool.update({t^r:fw^v for r,v in list(pool.items())})
        candidates=[(1<<j,v)for j,v in enumerate(s.g[1:],1)]
        candidates+=[((1<<j)|(1<<k),s.g[j]^s.g[k])for j in range(1,len(s.g))for k in range(1,j)]
        cols=[(k,z)for k,z in candidates]
        # memoized quotient remainders make repeated products cheap on small six/eight-bit care maps.
        cache={}
        def residue(t):
            if t not in cache:cache[t]=rem(qs,t)
            return cache[t]
        hit=None
        for ia,(ca,a)in enumerate(cols):
            if hit:break
            for ib,(cb,b)in enumerate(cols[:ia]):
                if hit:break
                t=a&b
                for cc,c in cols[:ib]:
                    z=t&c;r=residue(z)
                    if r and r in pool:hit=pool[r],z,[ca,cb,cc];break
        if not hit:break
        fw,cub,trip=hit;expr=qs.express(fw^cub);s.add(fw);allsteps.append(dict(signal=fw,phase=[r for j,r in enumerate(labels)if expr>>j&1],triple=trip))
    return s,allsteps

if __name__=='__main__':
    base,nt,target,ops,space,out=derive(3);s=C([base.g[0]]+out)
    trace=next(x for x in (H/'inverse3_search.log').read_text().splitlines() if x.startswith('SOLUTION'))
    G=parse_trace(trace);W=C(s.g+[g[3]for g in G]);assert len(G)==7
    assert all(W.reduce(w) is not None for w in base.g)
    closed,steps=phases(base.g,W);print('W size',len(W.g),'closure',len(closed.g),'HMR',len(steps),'cubics',sum(z['triple']is not None for z in steps),flush=True)
    (H/'inverse3_erasure.json').write_text(json.dumps(dict(gates=G,W=len(W.g),d=len(closed.g),steps=steps),indent=1))
