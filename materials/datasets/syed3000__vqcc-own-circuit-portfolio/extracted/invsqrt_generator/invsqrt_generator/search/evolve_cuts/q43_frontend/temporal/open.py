"""Include causally available earlier charts and quantum data visible only in later conditional branches."""
from itertools import combinations
import json,sys,numpy as np
import s4,helpers,three_t
from s4 import HERE,OPS,PART,DEPTH
from phase_windows import Packed
from free_phase_scan import samples
FLAGS={}
def cuts(span,budget):
 plan={}
 for s,e,c in PART:
    guard=OPS[s].cond
    write=max([0]+[i for i in range(s) if guard in OPS[i].bs])
    left=write+1
    # Saving the chosen guard outside the ambient scope is straightforward at a top-level cut.
    while left<s and DEPTH[left]:left+=1
    FLAGS[s]=left
    def relevant(i):
       k=OPS[i-1].name
       return (k in ('CCX','CSWAP','HMR','PUSH_CONDITION','POP_CONDITION') or OPS[i].name in ('CCX','CSWAP'))
    before=[i for i in range(left,s) if relevant(i)]
    after=[i for i in range(e+1,min(len(OPS),e+span)) if relevant(i)]
    # Prioritize all paid and HMR events over extra intra-frame no-op cuts.
    plan[s]=list(dict.fromkeys([s]+before+[e]+after[:budget]))
 return plan
def record(C,n,seed):
 xs=samples(n,seed);xs[:len(xs)//8]=np.resize(np.arange(1,513),len(xs)//8)
 p=Packed(xs,seed);rows={i for v in C.values() for i in v};st={};actual={};g={};f={};ends={e:s for s,e,c in PART};maxrow=max(rows)
 for i,o in enumerate(OPS[:maxrow+1]):
    if i in rows:
      st[i]=tuple(v&p.g[-1] for v in p.q);actual[i]=tuple(p.q)
    if i in C:g[i]=p.c[o.cond];f[i]=p.sign
    if i in ends:f[ends[i]]^=p.sign
    p.step(o)
 return st,actual,g,f
def run():
 plan=cuts(1000,95);st,base,G,T=record(plan,15360,73503);out=[]
 for s,e,paid in PART:
    p=helpers.before_sign(s,e);cc=[i for i in p if OPS[i].name=='CCX']
    if base[s]!=base[e]:continue
    configurations=[()] if len(cc)!=paid else list(combinations(cc,paid-1))
    for keep in configurations:
        st[-(s+1)],used=helpers.helper_chart(base[s],p,keep,G[s])
        if st[-(s+1)] is None:continue
        sol=three_t.attempt([s,-(s+1)]+plan[s][1:],st,G[s],T[s])
        if sol is not None:
            out.append(dict(s=s,e=e,keep=keep,old=paid,source_guard_at=FLAGS[s],terms=sol,forward=used))
            print('candidate',s,e,keep,len(sol),flush=True)
            break
 del st,base,G,T
 if out:
    st,base,G,T=record(plan,44600,811029);valid=[]
    for z in out:
        s=z['s'];st[-(s+1)],_=helpers.helper_chart(base[s],helpers.before_sign(s,z['e']),z['keep'],G[s])
        if st[-(s+1)] is not None and three_t.validate(s,z['terms'],st,G[s],T[s]):valid.append(z)
    out=valid
 (HERE/'open.json').write_text(json.dumps(out))
 print('validated',[(v['s'],v['keep']) for v in out],flush=True)
if __name__=='__main__':run()
