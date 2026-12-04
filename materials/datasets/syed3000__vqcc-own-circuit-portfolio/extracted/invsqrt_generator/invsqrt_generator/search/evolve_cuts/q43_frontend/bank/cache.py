"""Find longitudinally idle clean wires and free quadratic cache copies in an earlier live chart."""
from functools import reduce
from operator import xor
from pathlib import Path
from itertools import combinations
import json,sys
import numpy as np
from probe import HERE, ROOT, OPS, R
from phase_windows import Packed
from free_phase_scan import samples
from loader_trace import anf
sys.path.insert(0,str(ROOT/'fusion43_cuts'))
from transport import Span
M=(1<<64)-1
LINEAR=[sum(1<<i for i in range(64) if i>>j&1) for j in range(6)]
LINEAR_SPAN=[reduce(xor,(v for j,v in enumerate(LINEAR) if (a>>j)&1),0) for a in range(64)]
QUADS=[(a,b,LINEAR_SPAN[a]&LINEAR_SPAN[b]) for a in range(1,64) for b in range(a+1,64) if b<a^b]
def run(n,seed,first=27000,last=34530,scope=(None,0)):
    xs=samples(n,seed)
    p=Packed(xs,seed)
    for i in range(last):p.step(OPS[i])
    raw=[p.q[r] for r in R];groups=[]
    for a in range(64):groups.append(reduce(lambda x,y:x&y,[v if a>>j&1 else ~v for j,v in enumerate(raw)],p.ones))
    if not all(groups):raise ValueError('raw chart incomplete')
    reps=[(t&-t).bit_length()-1 for t in groups];rawgroups=groups;cache={};scaches={}
    def extract(v):
        if v in cache:return cache[v]
        u=v&g;tab=0
        for j,r in enumerate(reps):
            if v>>r&1:tab|=1<<j;u^=groups[j]
        cache[v]=u,tab;return u,tab
    end=35831
    touch={j:max([i for i,o in enumerate(OPS[:end]) if j in o.qs]+[-1]) for j in range(43)}
    p=Packed(xs,seed);res={};seen=set();peak=0
    for i,o in enumerate(OPS[:last+1]):
        if i>=first and (i==first or OPS[i-1].name in ('CCX','HMR','POP_CONDITION')) and (scope[0]=='stack' or p.g[-1]==p.ones):
            spare=[w for w in range(43) if p.q[w]==0 and touch[w]<i]
            if spare:
                flag,pol=scope
                g=p.g[-1] if flag=='stack' else p.ones if flag==None else (p.c.get(flag,0) if pol else (p.ones ^ p.c.get(flag,0)))
                if g not in scaches:
                    gg=[r&g for r in rawgroups]
                    scaches[g]=(gg,[(t&-t).bit_length()-1 for t in gg],{})
                groups,reps,cache=scaches[g]
                if min(reps)<0:p.step(o);continue
                # Find physical XORs which are pure functions of the six-bit D6.
                piv={};chart=Span()
                for j,v in enumerate(p.q):
                    u,t=extract(v);mask=1<<j
                    while u and u.bit_length() in piv:
                        x,y,z=piv[u.bit_length()];u^=x;t^=y;mask^=z
                    if u:piv[u.bit_length()]=u,t,mask
                    elif t:chart.add(t,('q',mask))
                for j,vv in enumerate(LINEAR):chart.add(vv,('raw',1<<j))
                chart.add(M,('raw',64))
                dim=len(chart.labels);peak=max(dim,peak)
                if dim>=8:
                    # Reduce only the degree>=3 ANF terms. Any kernel vector is a
                    # full quadratic, including rank-four and rank-six forms.
                    hi={};low=Span();nonlin=sum(1<<k for k in range(64) if k.bit_count()>=3)
                    for x,(label,tag) in chart.piv.items():
                        tags=[chart.labels[k] for k in range(len(chart.labels)) if tag>>k&1]
                        rep=reduce(xor,(m for ss,m in tags if ss=='q'),0)
                        aff=reduce(xor,(m for ss,m in tags if ss=='raw'),0)
                        u=anf(label)&nonlin;v=label
                        while u and u.bit_length() in hi:
                            xx,yy,zz,aa=hi[u.bit_length()];u^=xx;v^=yy;rep^=zz;aff^=aa
                        if u:hi[u.bit_length()]=u,v,rep,aff
                        elif any((anf(v)>>k)&1 for k in range(64) if k.bit_count()==2):
                            # Quotient freely available destination affine terms.
                            an=anf(v);lbit=sum(((an>>(1<<j))&1)<<j for j in range(6)) | ((an&1)<<6)
                            qtruth=v^(LINEAR_SPAN[lbit&63])^(M if lbit&64 else 0)
                            if qtruth not in res:res[qtruth]=dict(scope=scope,tt=hex(qtruth),row=i,free=spare,copy=[j for j in range(43) if rep>>j&1],dest_affine=aff^lbit)
        p.step(o)
    print('found',len(res),'peak',peak,flush=True)
    return list(res.values())
if __name__=='__main__':
    out=[]
    for scope in [('stack',0),(None,0)]+[(f,b) for f in (150,191,192,193,14001,14002) for b in (0,1)]:
        out+=run(12288,83291,first=30000,scope=scope)
    (HERE/'cache.json').write_text(json.dumps(out,indent=1))
    for r in out[:15]:print(r)
