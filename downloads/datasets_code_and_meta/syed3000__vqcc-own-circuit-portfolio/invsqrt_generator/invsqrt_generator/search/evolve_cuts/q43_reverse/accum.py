"""Cache XORs of physical signals from multiple times to replace an existing Toffoli."""
from bank import *
from collections import defaultdict
raw=scan.SRC.read_text().splitlines();ops={r:o for r,s in enumerate(raw,1) if (o:=scan.parse_line(s))}
scope={};st=[];birth={}
for i,o in ops.items():
 scope[i]=tuple(st)
 if o.name=='PUSH_CONDITION':st.append(i)
 if o.name=='POP_CONDITION':st.pop()
def trace(n,seed):
 states={};active={};z={};last={}
 def v(i,o,q,b,rec,act,full):
    if i<9372:return
    states[i]=tuple(q);active[i]=act
    if scope[i] not in last and o.cond is None:last[scope[i]]=act
 scan.run(n,seed,v);return states,active
def run(n,seed,limit):
 states,active=trace(n,seed);one=(1<<n)-1;allq=(1<<43)-1
 found=[];stats=defaultdict(int)
 for j,o in ops.items():
    if j<9500 or o.name not in ('CCX','CSWAP','CCZ') or j not in states or o.cond is not None:continue
    m=active[j];qj=states[j]
    if m.bit_count()<256:continue
    sc=scope[j];u,v,w=o.qs
    pairs=[(u,v,w),(u,w,v),(v,w,u)] if o.name=='CCZ' else [(u,v,w)]
    for a,bb,t in pairs:
        target=qj[a]&(qj[bb]^(qj[t] if o.name=='CSWAP' else 0))&m
        if not target:continue
        b=Basis();b.add(m,(j,-1))
        for k,q in enumerate(qj):b.add(q&m,(j,k))
        if b.sol(target) is not None:continue
        carriers={i for i,q in enumerate(qj) if i not in o.qs and q&m==0}
        traj={}
        for i in range(j-1,max(j-limit,9372),-1):
            if i not in ops:continue
            k=ops[i]
            if len(scope[i])<len(sc) or scope[i][:len(sc)]!=sc:break
            in_scope=scope[i]==sc
            if set(k.qs)&carriers:
                carriers-=set(k.qs)
            if not carriers and '--relax' not in sys.argv:break
            if i in states and (in_scope or '--relax' in sys.argv):
                qs=states[i]
                if k.name in ('HMR','CCX','CSWAP'):
                    # The span of the pre/post wire assignments is enlarged only by
                    # pre-transition target(s) when walking algebra backwards.
                    indexes=k.qs if k.name=='HMR' else k.qs[-2:] if k.name=='CSWAP' else [k.qs[-1]]
                    for x in indexes:b.add(qs[x]&m,(i,x))
                    sol=b.sol(target)
                    if sol is not None:
                        d=dict(row=j,start=i,scope=sc,local_flag=o.cond,gate=o.name,desired=[a,bb,t],captures=sol,distance=j-i,coverage=m.bit_count()/n)
                        found.append(d);print('found',j,i,o.name,len(sol),round(d['coverage'],4),flush=True);break
                carriers|={ix for ix,qs0 in enumerate(qs) if qs0&m==0}
            stats['max']=max(stats['max'],j-i)
 (H/('accum_relaxed.json' if '--relax' in sys.argv else 'accum_hits.json')).write_text(json.dumps(found,indent=1));print('total',len(found),stats,flush=True)
if __name__=='__main__':run(*map(int,sys.argv[1:4]))
