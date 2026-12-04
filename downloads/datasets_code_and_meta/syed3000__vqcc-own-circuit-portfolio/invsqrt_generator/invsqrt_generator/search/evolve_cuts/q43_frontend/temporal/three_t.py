"""Look for a single three-T controlled-S repayment across two or more arithmetic charts."""
import itertools,json,sys
import helpers,s4
from s4 import HERE,PART,OPS,Span
from itertools import combinations
def attempt(cs,reg,g,target):
    A=Span();P=Span();S=[];Q=[];seen=set();aff=set();tagged={}
    def labels(v):return [j for j in range(v.bit_length()) if v>>j&1]
    def rel(v,tag):
        co=0;car=0;old=[]
        for j in labels(tag):
            q,l=S[j];car^=co&q;co^=q;old.append(l)
        assert co==v
        return car,old
    def add(v,l):
        if v in aff:return
        aff.add(v);u,t=A.reduce(v)
        if u:A.add(v,l);S.append((v,l))
        else:
            c,old=rel(v,t)
            if c:P.add(c,('REL',l,old))
    add(g,(cs[0],-1));P.add(g,('NEG',cs[0]))
    for at in cs:
        q=[v&g for v in reg[at]]
        active=[j for j,v in enumerate(q) if v]
        for j in active:
            v=q[j]
            if v not in seen:P.add(v,('Z',at,j));seen.add(v)
            add(v,(at,j))
        for a,b in combinations(active,2):
            v=q[a]&q[b]
            if v and v not in tagged:
                tagged[v]=(at,a,b);Q.append((v,(at,a,b)))
            if v and v not in seen:P.add(v,('CZ',at,a,b));seen.add(v)
        sol=P.labels_for(target)
        if sol is not None:return sol
        # Remove sampled systems close to saturation.
        if len(P.labels)>min(4100,3*g.bit_count()//4):break
    for v,l in Q:
        rem,tag=A.reduce(v)
        if rem:continue
        c,old=rel(v,tag)
        if not c:continue
        sol=P.labels_for(target^c)
        if sol is not None:return list(sol)+[('CSREL',l,old)]
    return None
def validate(s,terms,r,g,t):
 cs=[z for z in terms if z[0]=='CSREL'];z=[i for i in terms if i[0]!='CSREL']
 for _,l,old in cs:
    at,a,b=l;v=g&r[at][a]&r[at][b];co=0;car=0
    for at,j in old:
        q=g if j<0 else r[at][j]&g;car^=co&q;co^=q
    if co!=v:return False
    t^=car
 return s4.validate(s,z,r,g,t)
def go(extended):
    cuts=s4.points(550 if extended else 270);Q,G,T,C,flags=helpers.record(cuts,10240,51183)
    wins=[]
    for s,e,paid in PART:
        if Q[s]!=Q[e] or paid>5:continue
        path=helpers.before_sign(s,e);cc=[i for i in path if OPS[i].name=='CCX']
        if len(cc)!=paid:continue
        scopes=list(helpers.scopes(s,G[s],Q,C,flags))
        if not extended:scopes=scopes[:1]
        for sec,g in scopes:
            for keep in combinations(cc,paid-1):
                q,ars=helpers.helper_chart(Q[s],path,keep,g)
                if q is None:continue
                Q[-(s+1)]=q
                sol=attempt([s,-(s+1)]+cuts[s][1:],Q,g,T[s]&g)
                if sol is None:continue
                wins.append(dict(s=s,e=e,old=paid,keep=keep,scope=sec,forward=ars,terms=sol))
                print('candidate',s,keep,sec,len(sol),flush=True);break
    del Q,G,T,C
    if wins:
        Q,G,T,C,F=helpers.record(cuts,48250,1359);valid=[]
        for z in wins:
            s=z['s'];g=G[s];sec=z['scope']
            if sec is not None:g&=C[s][sec[0]] if sec[1] else ~C[s][sec[0]]
            q,_=helpers.helper_chart(Q[s],helpers.before_sign(s,z['e']),z['keep'],g)
            if q is None:continue
            Q[-(s+1)]=q
            if validate(s,z['terms'],Q,g,T[s]&g):valid.append(z)
        wins=valid
    print('validated',[(z['s'],z['keep'],z['scope']) for z in wins],flush=True)
    (HERE/('three_t_extended.json' if extended else 'three_t.json')).write_text(json.dumps(wins))
if __name__=='__main__':go('extended' in sys.argv)
