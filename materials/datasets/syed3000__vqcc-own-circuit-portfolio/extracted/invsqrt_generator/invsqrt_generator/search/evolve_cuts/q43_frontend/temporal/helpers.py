"""Retain a strict subset of the carry ANDs and synthesize the full desired sign at physical cuts."""
from itertools import combinations
from pathlib import Path
import sys,json
import s4
from s4 import HERE,OPS,PART,DEPTH
def before_sign(s,e):
    final=max([i for i in range(s,e) if OPS[i].name=='CCX']+[-1])
    if final<0:return []
    if any(OPS[i].name not in ('X','CX','CCX') or OPS[i].cond is not None for i in range(s+1,final+1)):return []
    return list(range(s+1,final+1))
def helper_chart(st,src,keep,guard):
    q=list(st);ops=[]
    for i in src:
        o=OPS[i];w=o.qs
        if o.name=='CCX':
            if i not in keep:continue
            if q[w[2]]&guard:return None,None
            q[w[2]]^=q[w[0]]&q[w[1]]&guard
        elif o.name=='CX':q[w[1]]^=q[w[0]]&guard
        elif o.name=='X':q[w[0]]^=guard
        ops.append(i)
    return q,ops
def scopes(s,g,Q,C,common):
    yield None,g
    for b in common[s]:
        val=C[s][b]
        for pos,bit in ((0,g&~val),(1,g&val)):
            if g.bit_count()//7<=bit.bit_count()<g.bit_count()*7//8:yield (b,pos),bit
def record(cuts,n,seed):
    import numpy as np
    from phase_windows import Packed
    from free_phase_scan import samples
    xs=samples(n,seed)
    # Include edge values across many independent transcripts.
    xs[:len(xs)//8]=np.resize(np.arange(1,513),len(xs)//8)
    p=Packed(xs,seed);rows={i for vv in cuts.values() for i in vv};reg={};g={};sg={};C={};end={e:s for s,e,c in PART};mx=max(rows);last={}
    candidate_flags={}
    for i,o in enumerate(OPS[:mx+1]):
        if i in rows:reg[i]=tuple(p.q)
        if i in cuts:
            g[i]=p.c[o.cond];sg[i]=p.sign
            opts=[(t,b) for b,t in last.items() if b!=o.cond and t>i-100 and 0<p.c.get(b,0)<p.ones]
            candidate_flags[i]=[b for _,b in sorted(opts,reverse=True)[:4]]
            C[i]={b:p.c[b] for b in candidate_flags[i]}
        if i in end:sg[end[i]]^=p.sign
        p.step(o)
        for b in o.bs:last[b]=i
    return reg,g,sg,C,candidate_flags
def run(quick=False):
    cuts=s4.points(260 if quick else 650)
    Q,G,T,C,flags=record(cuts,8192,66401);wins=[];attempts=0
    for s,e,paid in PART:
        if Q[s]!=Q[e] or paid>5:continue
        path=before_sign(s,e);cc=[i for i in path if OPS[i].name=='CCX']
        if len(cc)!=paid:continue
        bitmodels=list(scopes(s,G[s],Q,C,flags))
        if quick:bitmodels=bitmodels[:1]
        for sec,guard in bitmodels:
            for nk in ([max(0,paid-1)] if quick else range(0,paid)):
                hit=False
                for keep in combinations(cc,nk):
                    vec,applied=helper_chart(Q[s],path,keep,guard)
                    if vec is None:continue
                    tag=-(s+1);Q[tag]=vec
                    target=T[s]&guard
                    sol,at,n=s4.attempt(s,[s,tag]+cuts[s][1:],Q,guard,target,min(3200,guard.bit_count()*2//3))
                    attempts+=1
                    if sol is None:continue
                    row=dict(s=s,e=e,old=paid,keep=keep,scope=sec,forward=applied,terms=sol)
                    wins.append(row);print('candidate',s,keep,sec,at,len(sol),'S-rel',sum(z[0]=='REL' for z in sol),flush=True);hit=True;break
                if hit:break
    print('attempts',attempts,'preliminary',len(wins),flush=True)
    del Q,G,T,C
    if wins:
        Q,G,T,C,F=record(cuts,49152,332912);valid=[]
        for z in wins:
            s=z['s'];g=G[s];sec=z['scope']
            if sec is not None:g&=C[s][sec[0]] if sec[1] else ~C[s][sec[0]]
            q,_=helper_chart(Q[s],before_sign(s,z['e']),z['keep'],g)
            if q is None:continue
            Q[-(s+1)]=q
            if s4.validate(s,z['terms'],Q,g,T[s]&g):valid.append(z)
        wins=valid
    print('validated',[(z['s'],z['keep'],z['scope']) for z in wins],flush=True)
    (HERE/('helper_quick.json' if quick else 'helper_full.json')).write_text(json.dumps(wins))
if __name__=='__main__':run('quick' in sys.argv)
