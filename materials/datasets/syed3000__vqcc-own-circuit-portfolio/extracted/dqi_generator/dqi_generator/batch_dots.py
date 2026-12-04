"""Independent grouped GF(8) dot tensor from the cubic extension over GF(4)."""
from itertools import combinations,product
from functools import cache


def field(a,b,mod):
    k=mod.bit_length()-1;r=0
    while b:
        if b&1:r^=a
        b>>=1;a<<=1
        if a>>k:a ^= mod
    return r


def basis(rows):
    p={}
    for x,d in rows:
        while x:
            k=x.bit_length()-1
            if k not in p:
                p[k]=x,d
                break
            y,e=p[k];x^=y;d^=e
    return p


def reduce(x,p):
    d=0
    for k in sorted(p,reverse=True):
        if x>>k&1:
            y,e=p[k];x^=y;d^=e
    return x,d


def apply(terms,x,y):
    o=0
    for l,r,w in terms:
        if (l&x).bit_count()%2 and (r&y).bit_count()%2:o^=w
    return o


def outer(x,y,deg,mod):
    m=(1<<deg)-1
    return sum(field((x>>(deg*i))&m,(y>>(deg*j))&m,mod)<<(deg*(2*i+j)) for i,j in product(range(2),repeat=2))


@cache
def outer4():
    slices=[]
    for k in range(8):
        slices.append(sum(((outer(1<<i,1<<j,2,7)>>k)&1)<<(4*i+j) for i,j in product(range(4),repeat=2)))
    b=basis((x,0) for x in slices)
    assert len(b)==8
    cos={}
    for u,v in product(range(1,16),repeat=2):
        m=sum(v<<(4*i) for i in range(4) if u>>i&1)
        cos.setdefault(reduce(m,b)[0],[]).append((m,u,v))
    ks=sorted(x for x in cos if x)
    print('outer4 quotients',len(ks),flush=True)
    # Left/right GL_2(F4) are transitive on nonzero binary dual forms.
    # Their product fixes the outer-product slice space and takes any term
    # to the first rank-one matrix. Thus a minimizer has this quotient.
    a=reduce(1,b)[0]
    for c,e in combinations([x for x in ks if x!=a],2):
        if e==a^c:continue
        span=(0,a,c,a^c,e,a^e,c^e,a^c^e)
        ts=[row for w in span for row in cos.get(w,())]
        if len(ts)<10:continue
        p=basis((row[0],1<<i) for i,row in enumerate(ts))
        v=[reduce(x,p) for x in slices]
        if any(x for x,_ in v):continue
        out=[sum(((d>>i)&1)<<k for k,(x,d) in enumerate(v)) for i in range(len(ts))]
        terms=[(r[1],r[2],w) for r,w in zip(ts,out) if w]
        assert len(terms)<=11
        assert all(apply(terms,x,y)==outer(x,y,2,7) for x,y in product(range(16),repeat=2))
        return terms
    return None


def join23():
    # Evaluate binary degree-two polynomials at zero, one, infinity,
    # and the irreducible degree-two place z^2+z+1.
    weights=[]
    for mask in (1, 7, 4, 5, 6):
        weights.append([mask << (3*j) for j in range(2)])
    def image(poly):
        a0,a1,a2,a3,a4=[(poly>>j)&1 for j in range(5)]
        return a0 | ((poly.bit_count()&1)<<1) | (a4<<2) | ((a0^a2^a3)<<3) | ((a1^a2^a4)<<4)
    inverse={image(x):x for x in range(32)}
    assert len(inverse)==32
    def red(p):
        while p.bit_length()>3:p ^= 11<<(p.bit_length()-4)
        return p
    def outbit(j,k):return red(inverse[1<<j])<<(3*k)
    t=[(weights[j][i],weights[j][k],outbit(j,2*i+k)) for j in range(3) for i,k in product(range(2),repeat=2)]
    def binary(mask):
        v=0
        for i in range(2):
            for j in range(2):
                if mask>>(2*i+j)&1:v ^= weights[3+j][i]
        return v
    for l,r,o in outer4():
        w=0
        for k in range(4):
            for j in range(2):
                if o>>(2*k+j)&1:w^=outbit(3+j,k)
        t.append((binary(l),binary(r),w))
    assert len(t)==23 and all(apply(t,x,y)==outer(x,y,3,11) for x,y in product(range(64),repeat=2))
    return t


if __name__=='__main__':
    from pathlib import Path
    entries=join23()
    (Path(__file__).resolve().parent/'dot23-start.txt').write_text(''.join(f'{l} {r} {w}\n' for l,r,w in entries))
    print(f'{len(entries)} products passed all 4096 input pairs')
