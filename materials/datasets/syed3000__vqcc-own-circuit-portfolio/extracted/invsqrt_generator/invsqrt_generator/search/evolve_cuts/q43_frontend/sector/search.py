"""Fix an expensive HMR outcome only when a known classical sector has a Clifford repayment."""
import itertools,json,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
KIT=ROOT/'fusion3_reduced_anchor/kit_release/kit/pro5_src';sys.path[:0]=[str(KIT),str(KIT/'own'),str(ROOT/'fusion43_cuts')]
from free_phase_scan import samples,parse_kmx
from phase_windows import Packed
from transport import Span
from itertools import combinations
BASE=ROOT/'fusion43_cuts/phase_agent/invsqrt.kmx';OPS=parse_kmx(BASE)
W=json.loads((ROOT/'fusion43_cuts/walsh.json').read_text())
IND=[i for i,o in enumerate(OPS) if o.name=='HMR']
REC={i:{tuple(k):float(v) for k,v in W['terms'] if i in k and max(k)==i and len(k)<=2} for i in range(len(IND))}
DESIRED={IND[i]:i for i,r in REC.items() if r and (IND[i]<5155 or IND[i]>21360)}
def cover(q,mask,target):
    span=Span()
    span.add(mask,(-1,-1));active=[i for i,t in enumerate(q) if t&mask]
    for i in active:span.add(q[i]&mask,(i,i))
    for i,j in combinations(active,2):span.add(q[i]&q[j]&mask,(i,j))
    return span.labels_for(target&mask)
def scan(n,seed,ev=None):
    xs=samples(n,seed);p=Packed(xs,seed);raw={};recent={};res=[];e={i['row']:i for i in ev or []}
    for row,o in enumerate(OPS):
        if o.name=='HMR':
            ci=o.bs[0];index=len(raw);raw[index]=None
            if row in DESIRED and (ev is None or row in e):
                old=p.q[o.qs[0]]
                live=list(p.q);live[o.qs[0]]=0
                g=p.g[-1] if o.cond==None else p.g[-1]&p.c.get(o.cond,0)
                if ev is not None:
                    cand=e[row];mask=g
                    if cand['flag']!=None:mask&=p.c[cand['flag']] if cand['fval'] else ~p.c[cand['flag']]
                    t=0
                    for a,b in cand['terms']:t^=(mask if a<0 else live[a]&live[b]&mask)
                    if (old&mask)==t:res.append(cand)
                else:
                    hist=REC[index];single=hist.get((index,),0);items=[(-1,None,1,single)]
                    # Recent classical controls, plus signals specifically coupled to this coin.
                    for b,prior in recent.items():
                        if prior<index-9 and (prior,index) not in hist and b not in (150,191,192,193,14001,14002,14003,14004):continue
                        if b not in p.c:continue
                        for flagval in (0,1):
                            # Walsh pair with classical-storage inputs is used only as a first sorting estimate.
                            bias=hist.get((prior,index),0)
                            items.append((prior,b,flagval,(single+(1-2*flagval)*bias)/2))
                    best=None;seen=set()
                    for prev,b,flagval,infl in sorted(items,key=lambda z:-abs(z[3])):
                        if not infl:continue
                        mask=g if b is None else g & (p.c.get(b,0) if flagval else ~p.c.get(b,0))
                        if mask.bit_count()<1024 or mask in seen:continue
                        seen.add(mask)
                        terms=cover(live,mask,old)
                        if terms is not None:
                            cand=dict(row=row,site=index,flag=b,fval=flagval,choice=int(infl>0),sample_coverage=mask.bit_count()/len(xs),expected_gain_estimate=abs(infl),terms=terms)
                            print('candidate',row,b,flagval,abs(infl),len(terms),flush=True)
                            res.append(cand);break
            recent[ci]=index
        if o.name in ('BIT_STORE0','BIT_INVERT','BIT_STORE1'):recent.pop(o.bs[0],None)
        p.step(o)
    return res
if __name__=='__main__':
    h=scan(8192,18081)
    h=scan(49152,84453,h) if h else []
    (HERE/'passed.json').write_text(json.dumps(h,indent=2));print('survivors',[(z['row'],z['flag'],z['expected_gain_estimate']) for z in h],flush=True)
