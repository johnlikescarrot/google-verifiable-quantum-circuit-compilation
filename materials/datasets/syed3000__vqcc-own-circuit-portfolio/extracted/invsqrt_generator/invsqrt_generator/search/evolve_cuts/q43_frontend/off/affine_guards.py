"""Gate a reachable affine alternative by an existing classical cleanup outcome."""
from affine_care import *
def test(n,seed,prior=None):
    xs,sm,prog,ff=prepare(n,seed,prior=prior);ops={r:(o,w,g)for r,o,w,g,_ in prog}
    rows=list(prior) if prior is not None else [r for r in ff if r in ops and OPS[r].name in ('CCX','CSWAP')]
    window=max(4,min(32,(1<<16)//n));out={}
    for lo in range(0,len(rows),window):
        group=rows[lo:lo+window];snap={};fullcare=raw(xs,sm,prog,[[r]for r in group],per_shot=True,toggle=True,probes=snap)
        for r,bad in zip(group,fullcare):
            if r not in ops or r not in snap:continue
            op,w,g=ops[r];pool=ff[r];cs,want=generate_cols(op,w,snap[r],sm)
            if prior is None:opts=[(b,k,None)for b in pool for k in (0,1)]
            else:opts=prior[r]
            sollist=[]
            for b,k,old in opts:
                if b not in pool:continue
                guard=g&(pool[b]if k else ~pool[b]);need=bad&guard
                if guard.bit_count()<max(64,n//64):continue
                if old is None:
                    space=Span()
                    for key,c in cs:space.add(c&need,key)
                    sol=space.labels_for(want&need)
                else:
                    m=dict(cs);delta=want^reduce(xor,(m[tuple(t)]for t in old),0);sol=None if delta&need else old
                if sol is not None:sollist.append((b,k,sol))
            if sollist:out[r]=sollist
    print('affine guards',n,len(rows),'sites left',len(out),'rules',sum(map(len,out.values())),flush=True);return out
if __name__=='__main__':
    r=test(1536,59222)
    if r:r=test(6144,288361,r)
    if r:r=test(32768,298369,r)
    (HERE/'affine_guards.json').write_text(json.dumps(r,indent=1))
