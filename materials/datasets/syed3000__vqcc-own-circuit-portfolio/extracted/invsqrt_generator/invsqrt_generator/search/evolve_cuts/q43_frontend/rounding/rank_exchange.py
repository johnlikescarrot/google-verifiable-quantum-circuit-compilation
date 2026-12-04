"""Find two-to-one nonlinear chart exchanges, including refitted native-table choices."""
from helper_table import *
from time import monotonic
def inc(pivot,r):
    while r:
        j=r.bit_length()-1
        if j not in pivot:
            new=pivot.copy();new[j]=r;return new
        r^=pivot[j]
    return pivot
def regauge(skip,m):
    funcs=[M]+primitive+[c for i,a,b,c in block if i not in skip]
    fp={}
    for f in funcs:fp=inc(fp,f)
    rank=len(fp);width=len(funcs)
    opts=[[int(a)|(int(s)<<13)for a,s,h in rr if h>=m]for rr in J]
    if not all(opts):return None
    chart=[sum((f>>g&1)<<j for j,f in enumerate(funcs))for g in range(64)]
    order=sorted(range(64),key=lambda g:len(opts[g]))
    init={}
    for g in order:
        if len(opts[g])>1:break
        init=inc(init,chart[g]|(opts[g][0]<<width))
    lim=rank+1
    if len(init)>lim:return None
    rem=[g for g in order if len(opts[g])>1]
    visited=0
    def search(pool,piv,orig):
        nonlocal visited
        visited+=1
        if not pool:return orig
        nextpool=[]
        for g,words in pool:
            choices=[]
            for w in words:
                candidate=inc(piv,chart[g]|(w<<width))
                if len(candidate)<=lim:choices.append((w,candidate))
            if not choices:return None
            if len(choices)==1:
                w,pp=choices[0];orig=orig|{g:w}
                if pp is not piv:return search([(k,zt)for k,zt in pool if k!=g],pp,orig)
            else:nextpool.append((g,choices))
        if not nextpool:return orig
        g,choices=min(nextpool,key=lambda z:len(z[1]))
        for w,pp in choices:
            answer=search([(k,zt)for k,zt in pool if k!=g],pp,orig|{g:w})
            if answer is not None:return answer
        return None
    res=search([(g,opts[g])for g in rem],init,{g:opts[g][0]for g in order if len(opts[g])==1})
    if res is None:return None
    return dict(skip=list(skip),words=[res[g]for g in range(64)],rank=rank,visited=visited)
if __name__=='__main__':
    out={}
    for m in (28660648,10000000,1):
        solved=[]
        for skip in combinations([i for i,*_ in block],2):
            r=regauge(skip,m)
            if r is not None:solved.append(r)
        print('phase margin',m,'rank exchanges',[(r['skip'],r['visited'])for r in solved],flush=True);out[str(m)]=solved
    (P/'rank_exchange.json').write_text(json.dumps(out,indent=1,default=int))
