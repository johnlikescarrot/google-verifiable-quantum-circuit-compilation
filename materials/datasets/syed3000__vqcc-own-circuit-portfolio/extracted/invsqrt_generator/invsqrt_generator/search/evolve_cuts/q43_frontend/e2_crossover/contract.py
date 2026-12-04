"""Price fused upper-column corrections in three adjacent native inverse coefficient rows."""
from second import *
from functools import reduce
from operator import xor
from itertools import combinations
SITES={3:(29173,29232,29238,29240,29241,29246,29307),2:(29306,29361,29367,29369,29370,29375,29434),1:(29433,29484,29490,29492,29493,29498,29554)}
def table_at(start,end):
    qs={};ins={}
    for j,o,p in stream():
        if start<=j<=end:
            qs[j]={q:t for q,t in chart(p.q).items() if q!=31};ins[j]=o
        if j==end:break
    return qs,ins

def attempt(group):
    start=SITES[group[0]][0];end=SITES[group[-1]][-1]
    q,ops=table_at(start,end);M0=q[start][27];M1=q[end][27]
    assert all(ops[SITES[i][1]].name=='CCX' for i in group)
    T=M0^M1;stages=[]
    for j,fs in q.items():
        fs={w:t for w,t in fs.items()if w!=27}
        if ops[j].name not in ('X','CX','CCX','HMR','PUSH_CONDITION') or (stages and fs==stages[-1][1]):continue
        stages.append((j,fs))
    free={M:('X',start)}
    for j,fs in stages:
        for w,t in fs.items():free.setdefault(t,(j,w))
    L=C(free);target=L.rest(T);rows={};rems={}
    for j,fs in stages:
        for (a,u),(b,v) in combinations(fs.items(),2):
            if u&v not in rows:rows[u&v]=(j,a,b)
    for f,desc in rows.items():rems.setdefault(L.rest(f),(f,desc))
    print('group',group,'charts',len(stages),'rank',len(L.g),'and classes',len(rems),'one',rems.get(target),flush=True)
    sol=None
    if target==0:sol=[]
    elif target in rems:sol=[rems[target]]
    else:
        for u,y in rems.items():
            if u^target in rems:
                sol=[y,rems[u^target]];break
    if sol:
        print('   products',[(x[1])for x in sol],flush=True)
    # Arbitrary affine product at one point. Trial first factor among physical
    # wires, two- and three-wire parities, match second factor by GF(2).
    if sol is None or len(sol)>1:
        stages1=[];prior=()
        for j,f in stages:
            t=tuple(C([M]+list(f.values())).g);key=tuple(sorted((x.bit_length(),x)for x in map(L.rest,t)))
            if not stages1 or stages1[-1][1]!=t:stages1.append((j,t,f))
        for j,gs,fs in stages1:
            gs=gs[1:];bs=[L.rest(a&b)for a,b in combinations(gs,2)]
            dat={};k=0
            for i in range(len(gs)):
                for h in range(i+1,len(gs)):dat[i,h]=dat[h,i]=bs[k];k+=1
            for nsum in (1,2):
                for ids in combinations(range(len(gs)),nsum):
                    aq=reduce(xor,[gs[i]for i in ids],0)
                    z=[reduce(xor,[dat[i,i2]for i in ids if i!=i2],0)for i2 in range(len(gs))]
                    bas=C(z);bits=bas.reduce(target)
                    if bits is None:continue
                    choose={zz:gs[k]for k,zz in enumerate(z)}
                    bq=reduce(xor,[choose[t]for k,t in enumerate(bas.g)if bits>>k&1],0)
                    assert L.rest(aq&bq)==target
                    print('   ONE affine pair',j,ids,flush=True)
                    fmap={f:w for w,f in fs.items()}
                    dat2=dict(row=j,first=[fmap[gs[i]]for i in ids],second=[fmap[choose[t]]for k,t in enumerate(bas.g)if bits>>k&1])
                    sol=[(aq&bq,dat2)];break
                else:continue
                break
            if sol and len(sol)==1:break
    if sol is not None and len(sol)<len(group):
        m=L.reduce(T^reduce(xor,[a for a,b in sol],0));assert m is not None
        return dict(group=group,product=[d for f,d in sol],free=[free[t]for i,t in enumerate(L.g)if m>>i&1])
if __name__=='__main__':
    data=[]
    for g in ([3,2,1],[3,2],[2,1]):
        data.append(attempt(g));(HERE/'contract_search.json').write_text(json.dumps(data,indent=1)+'\n')
