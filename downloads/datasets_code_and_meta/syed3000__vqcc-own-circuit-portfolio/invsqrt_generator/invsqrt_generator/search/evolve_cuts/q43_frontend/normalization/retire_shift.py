"""Price early exponent erasures inside the CRT transmission of the original input."""
from inverse_route import *
from root_chart import C
from itertools import permutations
from math import comb
FLAGS={0:0x7c0,17:0x780,18:0x7e0,19:0x7f8,22:0x1fe,23:0x3fc,24:0x7f0,25:0x700}
def cases():
    out=[]
    for k in range(11):
        d=20-2*k
        lo=[0]+[1<<j for j in range(d)]+[(1<<i)|(1<<j)for i in range(d)for j in range(i)]
        for lead in (1,2,3):
            out.extend(((lead<<d)+v,k)for v in lo if (lead<<d)+v<=3133452)
    return np.array(out,np.int64).T
def pack(b):return int.from_bytes(np.packbits(b.astype(np.uint8),bitorder='little').tobytes(),'little')
def qspan(flags,D,C0=None):
    s=C0 or C()
    vals=flags+[v for lane in D for v in lane]
    for j,v in enumerate(vals):
        s.add(v)
        for b in vals[:j]:s.add(v&b)
    return s
def inputs():
    x,k=cases();M=(1<<len(x))-1
    ks=[pack(k==j)for j in range(11)]
    lift=lambda b:reduce(xor,(s for j,s in enumerate(ks)if b>>j&1),0)
    n=x<<(2*k);N=[[pack(n>>(2*j+i)&1)for j in range(11)] for i in range(2)]
    r0=matrix_rows();D=[[reduce(xor,(N[i][b]for b in range(11)if row>>b&1),0) for row in r0]for i in range(2)]
    for i in range(2):D[i][10]=pack(x>>(20+i)&1)
    return lift,D
def octet(order):
    acts=[]
    for pos,b in enumerate(order):
        prev=sum(1<<bit for bit in order[:pos]);pair=[]
        for lo in range(8):
            if lo>>b&1:continue
            tt=0
            for k in range(11):
                fl=set()
                for i in range(8):
                    o=(i+k)%8;m=(i&~prev)|(o&prev)
                    if (m&~(1<<b))==lo:fl.add((o^i)>>b&1)
                assert len(fl)==1
                tt|=fl.pop()<<k
            pair.append(('swap',lo,lo^(1<<b),tt))
        acts.append(pair)
    return acts
def prep(gauge,D):
    D=[list(z)for z in D];a,b=gauge['post'];rows=[(a&1)|((b&1)<<1),((a>>1)&1)|(b&2)]
    for q in D:
        for typ,i,j in reversed(linear(rows)):
            if typ=='SWAP':q[8+i],q[8+j]=q[8+j],q[8+i]
            else:q[8+j]^=q[8+i]
    return D
def step(D,op,lift):
    l,typ,a,b,m=op;q=D[l];t=lift(m)
    if typ=='swap':
        d=(q[a]^q[b])&t;q[a]^=d;q[b]^=d
    else:q[b]^=q[a]&t

def schedule(order,gauge,chart):
    costly=lambda o:chart.reduce(o[-1])is None
    octs=list(reversed(octet(order)))
    # Bring every use of the erased direction as early as dependencies allow.
    req=max((j for j,s in enumerate(octs)if any(costly(q)for q in s)),default=-1)
    seq=[]
    for j,s in enumerate(octs):
        z=[(l,*r)for l in range(2)for r in s];seq+=sorted(z,key=lambda r:not costly(r))
    gf=[('add',8*(1)+(g==1),8+(g==0),m)for g,m in zip(gauge['gates'],gauge['masks'])]
    # shaper conventions: g==0 maps coordinates 8->9. 
    fg=[(l,*op) for op in gf[::-1] for l in range(2)]
    idx=max((i for i,o in enumerate(fg)if costly(o)),default=-1)+1
    jdx=max((i for i,o in enumerate(seq)if costly(o)),default=-1)+1
    return fg[:idx]+seq[:jdx],seq[jdx:]+fg[idx:]
def scan_all():
    lift,D0=inputs();_,_,_,gauge=json.loads((H/'selector_gauges.json').read_text())['best'][0];records=[]
    for w,m in FLAGS.items():
        chart=C([2047,1]+[f for j,f in FLAGS.items()if j!=w]);fs=[lift(z)for z in chart.g]
        for order in permutations(range(3)):
            D=prep(gauge,D0);pre,post=schedule(order,gauge,chart)
            for op in pre:step(D,op,lift)
            cap=qspan(fs,D)
            for op in post:
                step(D,op,lift);cap=qspan(fs,D,cap)
            ids=[f for f in [m,1<<10,0x7fc,0x7f8]if cap.reduce(lift(f))is not None]
            records.append(dict(w=w,order=order,stages=len(post),rank=len(cap.g),hits=ids))
    (H/'retire_shift.json').write_text(json.dumps(records,indent=1)+'\n')
    print('tested balanced paths',len(records),'window stages range',min(r['stages']for r in records),max(r['stages']for r in records))
    for a in records:
        if a['hits']:print(a)
if __name__=='__main__':scan_all()
