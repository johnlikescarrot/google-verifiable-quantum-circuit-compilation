"""A carry pebble game with future choices conditioned on the observed HMR."""
import functools
def game(n,w):
    policy={}
    @functools.lru_cache(None)
    def cost(t,L,D):
        opts=[]
        if t==n and not L and not D:return 0.
        if t<n and (t==0 or t in L):
            if t+1==n or len(L)<w:
                nextL=tuple(sorted((*L,t+1))) if t+1<n else L
                opts.append((cost(t+1,nextL,D),('compute',t+1)))
        for j in L:
            if j>=t or any(b==j for b,k in D):continue
            l=tuple(k for k in L if k!=j)
            i=max([0]+[k for k in l if k<j])
            if i+1==j: opts.append((cost(t,l,D),('erase',j)))
            else:
                d=tuple(sorted((*D,(i,j))))
                opts.append((.5*(cost(t,l,D)+cost(t,l,d)),('defer',j)))
        for b in {b for b,k in D}:
            if b not in L and b!=0:continue
            maxk=max(k for bb,k in D if bb==b)
            req=maxk-1-b
            if req>w-len(L):continue
            newD=tuple((bb,k) for bb,k in D if bb!=b)
            opts.append((req+cost(t,L,newD),('pay',b)))
        out,action=min(opts,default=(1000.,None))
        policy[t,L,D]=action
        return out
    return cost,policy
if __name__=='__main__':
 for n in range(7,14):
    cost,policy=game(n,5)
    print(n,cost(0,(),()),len(policy),flush=True)
