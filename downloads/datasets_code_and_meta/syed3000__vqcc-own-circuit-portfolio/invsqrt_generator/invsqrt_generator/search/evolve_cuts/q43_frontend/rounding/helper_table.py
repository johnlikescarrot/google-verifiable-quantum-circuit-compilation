"""Refit original A/S to an overlapping native nonlinear helper chart with one paid generator omitted."""
from joint_table import *
from itertools import combinations
import sys
sys.path.insert(0,str(P.parents[1]))
from transport import Span
M=(1<<64)-1
primitive=[sum(((g>>j)&1)<<g for g in range(64)) for j in range(6)]
native=json.loads((P.parent/'loader_trace.json').read_text())['rows']
block=[(r['i'],int(r['truth'][0],16),int(r['truth'][1],16),int(r['truth'][2],16))for r in native if 1800<=r['i']<=3170 and r['gate']=='CCX' and r['truth'][2] is not None]
def check(sp,t,care):
    piv={}
    for j,x in enumerate(sp):
        z=x&care;mask=1<<j
        while z:
            k=z.bit_length()
            if k not in piv:piv[k]=(z,mask);break
            w,y=piv[k];z^=w;mask^=y
    zz=t&care;mask=0
    while zz:
        t0=piv.get(zz.bit_length())
        if t0 is None:return None
        v,m=t0;zz^=v;mask^=m
    q=0
    for j,p in enumerate(sp):
        if mask>>j&1:q^=p
    return q
def enum_fit(sp,rows,bit):
    care=sum((all((w>>bit&1)==(r[0]>>bit&1)for w in r))<<g for g,r in enumerate(rows))
    targ=sum((r[0]>>bit&1)<<g for g,r in enumerate(rows))
    single=check(sp,targ,care)
    if single is None:return []
    # Enumerate unconstrained directions of the helper chart restricted to the forced output rows.
    n=len(sp);planes=[sum(((w>>g)&1)<<j for j,w in enumerate(sp)) for g in range(64)if care>>g&1]
    basis=nul(planes,n);ks=[]
    for bi in basis:
        f=0
        for j,t in enumerate(sp):
            if bi>>j&1:f^=t
        if f:ks.append(f)
    vals=[single]
    for k in ks:vals.extend([z^k for z in vals])
    return list(set(vals))
def fit(omit,margin):
    initial=[M]+primitive;sp=initial[:];left=[];invalid=[]
    for i,a,b,c in block:
        if i==omit:continue
        if check(sp,a,M) is None or check(sp,b,M) is None:invalid.append(i)
        sp.append(c)
    rows=[[int(a)|(int(s)<<13) for a,s,m in rr if m>=margin]for rr in J]
    opts=[enum_fit(sp,rows,j) for j in range(20)]
    missing=[j for j,opt in enumerate(opts)if not opt]
    if missing:return dict(omitted=omit,missing=missing,src_missing=invalid)
    order=sorted(range(20),key=lambda j:len(opts[j]))
    def rec(steps,rows,pls):
        if not steps:return [r[0] for r in rows]
        j,*rest=steps
        for f in opts[j]:
            nxt=[[w for w in r if w>>j&1==f>>g&1]for g,r in enumerate(rows)]
            if all(nxt):
                answer=rec(rest,nxt,pls+[f])
                if answer:return answer
    answer=rec(order,rows,[]);return dict(omitted=omit,valid=bool(answer),src_missing=invalid,words=answer)
if __name__=='__main__':
    out={}
    for m in (1,10000000,28660648):
        v=[fit(omit,m)for omit in [-1]+[i for i,*_ in block]]
        print(m,'native chart baseline',v[0].get('missing'),'valid removal',[(r['omitted'],r['src_missing'])for r in v[1:]if r.get('valid')],flush=True)
        out[str(m)]=v
    (P/'helper_table.json').write_text(json.dumps(out,indent=1,default=int))
