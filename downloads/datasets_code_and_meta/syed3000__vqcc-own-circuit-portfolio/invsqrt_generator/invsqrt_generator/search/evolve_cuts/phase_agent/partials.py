from search import *
import sys,itertools
def search(N=16384,seed=51):
    snaps,z=trace(N,seed)
    for i in z:
        q,active,scope,guard=snaps[i]
        for j,(p,act,_,g) in snaps.items():
            if i==j or abs(i-j)>4000 or ops[j].name=='CCZ' or 8400<=j<=9500:continue
            both=active&act
            if both==active or both.bit_count()<140 or (active&~act).bit_count()<100:continue
            a=max((t for _,t in guard),default=0)
            if j<a:continue
            if any(t>i for _,t in g):
                # Source cubics must be recoverable at J on OTHER branch
                pass
            src=[q[k]&both for k in ops[i].qs]; Z=span(src+[both])
            u,v,t=ops[j].qs; x=p[u]&both;y=(p[v]^(p[t] if ops[j].name=='CSWAP' else 0))&both
            if x not in Z or y not in Z: continue
            aa,bb=Z.index(x),Z.index(y)
            if aa&7==0 or bb&7==0 or aa&7==bb&7:continue
            pp=p.copy()
            if ops[j].name=='CSWAP':pp[v]^=pp[t]
            for li,l in enumerate(src):
                if l in span([both,x,y]):continue
                sol=solve([both]+[pp[k]&both if k!=t else 0 for k in range(43)],l)
                price=0
                if sol is None:sol=solve([both]+[b&both for b in pp],l);price=3
                if sol is None:continue
                print('PARTIAL',i,j,aa,bb,li,hex(sol),price,guard,g,round(both.bit_count()/N,3), flush=True);break
if __name__=='__main__':search(*map(int,sys.argv[1:]))
