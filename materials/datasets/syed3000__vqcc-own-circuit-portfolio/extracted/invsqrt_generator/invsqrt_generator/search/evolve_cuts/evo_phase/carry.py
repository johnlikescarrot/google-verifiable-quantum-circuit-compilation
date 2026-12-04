"""Share a high-word selector and synthesize sparse anchor predicates as affine products."""
from patches import *
from itertools import combinations
from functools import lru_cache
def gfsolve(vec,target):
    d={}
    for i,u in enumerate(vec):
        m=1<<i
        while u and u.bit_length() in d:
            a,b=d[u.bit_length()];u^=a;m^=b
        if u:d[u.bit_length()]=(u,m)
    m=0
    while target and target.bit_length() in d:
        a,b=d[target.bit_length()];target^=a;m^=b
    return None if target else m
def frame(v,m1,m2):
    # Produce two independent linear forms on two in-place pivot wires.
    a=(m1&-m1).bit_length()-1;pre=[G.gate('CX',v[k],v[a]) for k in range(8) if k!=a and m1>>k&1]
    mm=m2^(m1^(1<<a) if m2>>a&1 else 0)
    others=mm&~(1<<a);b=(others&-others).bit_length()-1
    assert b>=0
    pre += [G.gate('CX',v[k],v[b]) for k in range(8) if k!=b and mm>>k&1]
    return pre,v[a],v[b]
def predicate(active,want,v,out,sp):
    X=[(1<<len(active))-1]+[sum(((a>>k)&1)<<i for i,a in enumerate(active)) for k in range(8)]
    tg=sum(int(b)<<i for i,b in enumerate(want))
    def linear(mask):
        return ([G.gate('X',out)] if mask&1 else [])+[G.gate('CX',v[k],out) for k in range(8) if mask>>(k+1)&1]
    s=gfsolve(X,tg)
    if s is not None:return linear(s)
    for a in range(1,256):
        z=0
        for k in range(8):
            if a>>k&1:z^=X[k+1]
        s=gfsolve(X+[z&u for u in X[1:]],tg)
        if s is not None:
            P,u,w=frame(v,a,s>>9)
            return linear(s&511)+P+[G.gate('CCX',u,w,out)]+P[::-1]
    # Cubic corner cases and higher quadratic ranks; all terms are exactly fitted on reachable anchors.
    terms=G.boolean(active,want);groups=defaultdict(list);res=[]
    for t in terms:
        if len(t)==2:groups[t[0]].append(t[1])
        else:res+=G.mcx([v[i] for i in t],out,sp)
    for i,J in groups.items():
        P,u,w=frame(v,1<<i,sum(1<<j for j in J));res+=P+[G.gate('CCX',u,w,out)]+P[::-1]
    return res
def compressed(J,w,v,target,sp):
    # Static high-key grouping shares its comparator across many consecutive words.
    hi=[17,16,15,14,13,12,11,10,9];lo=[i for i in range(18) if i not in hi];groups=defaultdict(list);out=[]
    for word,active,want in J['carry_patch']:
        key=sum(((word>>k)&1)<<j for j,k in enumerate(hi))
        groups[key].append((word,active,want))
    flag,low,p,*rest=sp
    for key,rows in sorted(groups.items()):
        pre=G.match([w[k] for k in hi],key,flag,sp[1:]);out+=pre
        for word,active,want in rows:
            key2=sum(((word>>k)&1)<<j for j,k in enumerate(lo))
            test=G.match([w[k] for k in lo],key2,low,[p,*rest])
            pred=predicate(active,want,v,p,rest)
            full=rest[0]
            # One rent-free degree-reduction after amortizing both selectors.
            out+=test+pred+[G.gate('CCX',flag,low,full),G.gate('CCX',full,p,target),G.gate('CCX',flag,low,full)]+pred[::-1]+test[::-1]
        out+=pre[::-1]
    return out
def build():
    J=json.loads((BASE/'model_nw.json').read_text())
    G.transpositions=permutations;G.carry_patch=compressed
    F,U,L=G.build(J);dest=HERE/'carry';dest.mkdir(exist_ok=True)
    for name,ops in [('forward',F),('inverse',U)]:
        (dest/(name+'.kmx')).write_text('\n'.join(ops)+'\n');c=G.section(ops);L[name]=dict(ops=len(c),toffoli_like=c.operation_statistics().num_toffoli_like)
    (dest/'loader_layout.json').write_text(json.dumps(L,indent=2));print(L['forward'],L['inverse'])
if __name__=='__main__':build()
