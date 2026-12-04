"""Fit paired affine replacements at inverse-correlated frontend gates using exact phase tolerance."""
from affine_care import *
from collections import defaultdict
def candidate_pairs():
    n=256;xs,sm,prog,ff=prepare(n,dim:=97403);ops={r:(t,w,g)for r,t,w,g,_ in prog};rows=[r for r in ff if OPS[r].name in ('CCX','CSWAP') and r in ops]
    groups=defaultdict(list);same=defaultdict(list)
    for i in range(0,len(rows),48):
        rs=rows[i:i+48];qq={};sg=raw(xs,sm,prog,[[r]for r in rs],toggle=True,probes=qq,data_only=True)
        for r,s in zip(rs,sg):
            t,w,g=ops[r];_,f=generate_cols(t,w,qq[r],sm)
            if g==sm:same[f].append(r)
            if s!=__import__('hashlib').blake2b(bytes(43*n//8),digest_size=12).hexdigest():groups[s].append(r)
    pairs=set()
    for group in list(groups.values())+list(same.values()):
        for a,b in combinations(group,2):
            if (a<5156 and b>21360) or (b-a<150 and a>21360):pairs.add((a,b))
    return sorted(pairs)
def fit(n,seed,pairs):
    xs,sm,prog,_=prepare(n,seed,prior={});op={r:(t,w,g)for r,t,w,g,_ in prog};res=[];window=max(4,min(32,(1<<16)//n))
    for start in range(0,len(pairs),window):
        pool=pairs[start:start+window];qq={};failed=raw(xs,sm,prog,pool,toggle=True,probes=qq,per_shot=True)
        for (a,b),bad in zip(pool,failed):
            if a not in qq or b not in qq:continue
            ta,wa,ga=op[a];tb,wb,gb=op[b]
            if ga!=gb:continue
            ca,fa=generate_cols(ta,wa,qq[a],sm);cb,fb=generate_cols(tb,wb,qq[b],sm);bad&=ga
            span=Span()
            for tag,z in ca:span.add((z&ga)|((z&bad)<<n),(0,tag))
            for tag,z in cb:span.add(z&ga,(1,tag))
            goal=((fa^fb)&ga)|((fa&bad)<<n);sol=span.labels_for(goal)
            if sol is not None:
                pa=[tag for side,tag in sol if side==0];pb=[tag for side,tag in sol if side==1]
                res.append(dict(rows=[a,b],terms=[pa,pb],care=bad.bit_count(),active=ga.bit_count()))
    print('paired fits',len(pairs),len(res),flush=True);return res
def check(n,seed,records):
    xs,sm,prog,_=prepare(n,seed,prior={});out=[];window=max(4,min(32,(1<<16)//n))
    for start in range(0,len(records),window):
        group=records[start:start+window];frames=defaultdict(list)
        for j,z in enumerate(group,1):
            for r,terms in zip(z['rows'],z['terms']):frames[r].append((j,terms))
        valid=raw(xs,sm,prog,[z['rows']for z in group],per_shot=True,affine=frames)
        out.extend(z for z,err in zip(group,valid)if not err)
    print('physical',n,len(records),len(out),flush=True);return out
if __name__=='__main__':
    pairs=candidate_pairs();print('pairs for joint care',len(pairs),flush=True);r=fit(1536,17772,pairs)
    if r:r=check(3072,39158,r)
    if r:r=check(24576,88295,r)
    (HERE/'paired_affine_care.json').write_text(json.dumps(r,indent=1))
