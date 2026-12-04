from pathlib import Path
import random, sys
root = Path(__file__).resolve().parents[2]
sys.path.insert(0,str(root/'fusion3_reduced_anchor/kit_release/kit/parent_q43/lineage_src'))
from kmscan import parse_line
kmx=root/'fusion3_reduced_anchor/reproduced/F16plus/results/invsqrt_f16_plus_v1.kmx'
lines=kmx.read_text().splitlines()
ops={i:p for i,s in enumerate(lines,1) if (p:=parse_line(s))}
def trace(N=8192,seed=12):
    rng=random.Random(seed)
    xs=[rng.randint(1 << (k:=rng.randrange(22)),min((1<<(k+1))-1,3133452)) for _ in range(N)]
    mask=(1<<N)-1
    q=[sum((x>>j&1)<<i for i,x in enumerate(xs)) for j in range(22)]+[0]*21
    b=[0]*15000
    writes={}
    stack=[]
    snaps={}
    z=[]
    for i,op in ops.items():
        name=op.name; qs=op.qs; cc=op.cond
        scope=stack[-1][2] if stack else mask
        act=scope if cc is None else scope&b[cc]
        if name in ('CCX','CSWAP','CCZ'):
            get=(*( (v,y) for v,y,_ in stack),) +(((cc,writes.get(cc,0)),) if cc is not None else ())
            snaps[i]=(list(q),act,scope,get)
            if name=='CCZ': z.append(i)
        if name=='PUSH_CONDITION':stack.append((cc,writes.get(cc,0),act))
        elif name=='POP_CONDITION':stack.pop()
        elif name=='X':q[qs[0]]^=act
        elif name=='CX':q[qs[1]]^=act&q[qs[0]]
        elif name=='CCX':q[qs[2]]^=act&q[qs[0]]&q[qs[1]]
        elif name in ('SWAP','CSWAP'):
            a,h=qs[-2:]; d=(q[a]^q[h])&act
            if name=='CSWAP': d&=q[qs[0]]
            q[a]^=d; q[h]^=d
        elif name=='HMR':
            a=qs[0];bb=op.bs[0];q[a]&=~act;b[bb]=(b[bb]&~act)|(rng.getrandbits(N)&act);writes[bb]=i
        elif name in ('BIT_INVERT','BIT_STORE1','BIT_STORE0'):
            bb=op.bs[0];writes[bb]=i
            if name=='BIT_INVERT': b[bb]^=act
            if name=='BIT_STORE0': b[bb]&=~act
            if name=='BIT_STORE1': b[bb]|=act
    return snaps,z
def solve(vals,x):
    d={}
    for i,v in enumerate(vals):
        c=1<<i
        while v and (t:=v.bit_length()) in d:
            u,m=d[t]; v^=u; c^=m
        if v:d[v.bit_length()]=(v,c)
    c=0
    while x:
        t=x.bit_length()
        if t not in d:return
        u,m=d[t]; x^=u;c^=m
    return c
def span(vals):
    s=[0]
    for v in vals:s += [a^v for a in s]
    return s
def simple():
    snaps,z=trace()
    for i in z:
        q,active,_,guard=snaps[i]
        basis=[q[k]&active for k in ops[i].qs]
        Z=span(basis+[active]);first=max((t for _,t in guard),default=0)
        for j,(p,act,scope,c) in snaps.items():
            if j<first or 8400<=j<=9500 or ops[j].name=='CCZ' or active&~act:continue
            u,v,t=ops[j].qs
            x=p[u]&active;y=(p[v]^(p[t] if ops[j].name=='CSWAP' else 0))&active
            if x not in Z or y not in Z:continue
            aa,bb=Z.index(x),Z.index(y)
            if aa&7==0 or bb&7==0 or aa&7==bb&7:continue
            for li,l in enumerate(basis):
                if l in span([active,x,y]):continue
                pp=p.copy()
                if ops[j].name=='CSWAP':pp[v]^=pp[t]
                start=solve([active]+[pp[k]&active if k!=t else 0 for k in range(43)],l)
                if start is not None:
                    print('FREE',i,j,aa,bb,li,hex(start),guard,flush=True);break
                start=solve([active]+[u&active for u in pp],l)
                if start is not None:
                    print('THREE-T',i,j,aa,bb,li,hex(start),guard,flush=True);break
if __name__=='__main__':simple()
