"""Search phase-erasable affine carry witnesses across several native inverse rows."""
from contract import *
from root_chart import kernel
def free_future(start):
    S=C([M]);prev=set()
    for j,o,p in stream():
        if j<start or len(p.g)!=1:continue
        if j>=35833:break
        if o.name not in ('X','CX','CCX','HMR'):continue
        ss=set(chart(p.q).values())
        for t in ss-prev:
            S.add(t)
            for v in ss:S.add(t&v)
        prev=ss
    return S
def common(L,S):
    c={};out=[]
    for i,x in enumerate(L.g):
        r=S.rest(x);m=x
        while r:
            k=r.bit_length()-1
            if k not in c:c[k]=r,m;break
            t,w=c[k];r^=t;m^=w
        if not r:out.append(m)
    return out
def ez_one(gs,whole,L,target,width=2):
    g=C(gs).g;ext=C(whole).g;m=len(ext)
    tab=[[L.rest(x&y)for y in ext]for x in g]
    for nsum in range(1,width+1):
        for ids in combinations(range(len(g)),nsum):
            if len(ids)==1:mask=tab[ids[0]]
            else:mask=[reduce(xor,items,0)for items in zip(*(tab[i]for i in ids))]
            S=C(mask);v=S.reduce(target)
            if v is None:continue
            vals={a:b for a,b in zip(mask,ext)}
            u=reduce(xor,[g[i]for i in ids],0)
            t=reduce(xor,[vals[a]for n,a in enumerate(S.g)if v>>n&1],0)
            assert L.rest(u&t)==target
            return u,t
def seek(group):
    start=SITES[group[0]][0];end=SITES[group[-1]][-1]
    qs,ops=table_at(start,end);T=qs[start][27]^qs[end][27]
    for f in qs.values():f.pop(27,None)
    L=C([M]+[t for f in qs.values()for t in f.values()]);r=L.rest(T)
    F=free_future(end);P=C([M]);prior=();seen={};mx=0
    for j,f in qs.items():
        for v in f.values():P.add(v)
        e=common(P,F);ws=C([M]+list(f.values()));z=C(ws.g+e);d=len(z.g)-len(ws.g)
        mx=max(mx,d);key=tuple(ws.g),tuple(z.g)
        if d<=0 or key in seen:continue
        seen[key]=j
        v=ez_one(ws.g,z.g,L,r,2)
        if v:return dict(row=j,free_snapshot=d,rank=len(L.g),first=hex(v[0]),second=hex(v[1]))
    return dict(rows=len(seen),max_extra_phase_safe_witness_rank=mx,found=False)
if __name__=='__main__':
    out={}
    for g in ([3,2,1],[3,2],[2,1]):
        s=seek(g);print(g,s if not s.get('first') else s['row'],flush=True);out[str(g)]=s;(HERE/'contract_witness.json').write_text(json.dumps(out,indent=1)+'\n')
