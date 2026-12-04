"""Recover actual root-digit AND truth functions and test restricted-chart resynthesis."""
from crt_route import *
from itertools import combinations
from functools import reduce
from operator import xor
import json
def kernel(rows,n):
    p={}
    for v in rows:
        while v:
            i=v.bit_length()-1
            if i not in p:p[i]=v;break
            v^=p[i]
    out=[]
    for j in range(n):
        if j in p:continue
        x=1<<j
        for t,r in sorted(p.items()):
            if (x&r).bit_count()&1:x|=1<<t
        out.append(x)
    return out
class C:
    def __init__(self,gens=()):
        self.p={};self.g=[]
        for x in gens:self.add(x)
    def reduce(self,t):
        c=0
        while t:
            i=t.bit_length()-1
            if i not in self.p:return None
            x,z=self.p[i];t^=x;c^=z
        return c
    def rest(self,t):
        for i,(x,g)in sorted(self.p.items(),reverse=True):
            if t>>i&1:t^=x
        return t
    def add(self,v):
        c=1<<len(self.g);t=v
        while t:
            i=t.bit_length()-1
            if i not in self.p:self.p[i]=t,c;self.g.append(v);return True
            x,g=self.p[i];c^=g;t^=x
        return False
def derive(count):
    r=2*count+2;xx=np.arange(1<<(r-2),1<<r);m=(1<<len(xx))-1
    init=[int.from_bytes(np.packbits(xx>>j&1,bitorder='little').tobytes(),'little')for j in range(r)]
    status=[0]*(22-r)+init+[0]*21
    start=679;end=[705,735,778,834,903,985][count-1]
    modes=[];cost=[]
    for i in range(start,end):
        op=scan.parse_line(oplines[i-1]);t=op.name;w=op.qs
        if op.cond is not None or t not in ('X','CX','CCX','HMR'):continue
        if t=='X':status[w[0]]^=m
        if t=='CX':status[w[1]]^=status[w[0]]
        if t=='CCX':
            a,b,c=w;term=status[a]&status[b];modes.append((i,status[a],status[b],term));status[c]^=term
        if t=='HMR':status[w[0]]=0
    assert not any(status[22:])
    base=C([m]+init);native=C(base.g+[z[3]for z in modes]);target=C(base.g+status)
    assert all(native.reduce(z) is not None for z in target.g)
    axes=kernel([native.reduce(o) for o in target.g],len(native.g));result=[]
    if len(axes)<=8:
        forms=[0]
        for t in axes:forms += [v^t for v in forms]
        for f in forms[1:]:
            ww=[];rep=None
            for j,x in enumerate(native.g):
                if f>>j&1:
                    if rep is None:rep=x
                    else:ww.append(rep^x)
                else:ww.append(x)
            result.append((f,C(ww)))
    return base,native,target,modes,result,status
def close(base,w,ops,limit=17):
    now=C(base.g);steps=[]
    while len(now.g)<len(w.g):
        d=len(now.g)
        for i,a,b,p in ops:
            if w.reduce(p) is not None and now.reduce(a) is not None and now.reduce(b) is not None and now.add(p):
                steps.append((i,a,b,p))
        if len(now.g)>d:continue
        if d>limit:break
        src=now.g[:];tab=[[w.rest(a&b) for b in src]for a in src];arr=[0]*d;a=0;found=False
        for idx in range(1,1<<(d-1)):
            bit=(idx&-idx).bit_length();a^=src[bit];pivot={}
            for j,b in enumerate(src):
                arr[j]^=tab[bit][j];u=arr[j]
                while u:
                    key=u.bit_length()
                    if key not in pivot:pivot[key]=u,b;break
                    q,t=pivot[key];u^=q;b^=t
                if not u and now.add(a&b):steps.append((-1,a,b,a&b));found=True
            if found:break
        if not found:break
    return len(now.g),steps
if __name__=='__main__':
    result=[]
    for n in (1,2,3,4,5,6):
        b,nt,t,ops,spaces,out=derive(n);print('digits',n,'gates',len(ops),'ranks',len(b.g),len(nt.g),len(t.g),'spaces for cut',len(spaces),flush=True)
        if n<=3:
            z=[(s,close(b,w,ops,13)[0],len(w.g))for s,w in spaces];print('closure',z,flush=True)
        else:z=[]
        result.append(dict(digits=n,paid=len(ops),input_rank=len(b.g),native_rank=len(nt.g),required_output_rank=len(t.g),closure=z))
    (H/'root_chart.json').write_text(json.dumps(result,indent=1))
