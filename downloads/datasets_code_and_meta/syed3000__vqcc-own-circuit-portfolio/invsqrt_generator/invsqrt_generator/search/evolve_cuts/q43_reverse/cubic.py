"""Joint reachable-care phase synthesis at the quartic compute/phase/uncompute sandwiches."""
from accum import *
import numpy as np
from collections import Counter
anchors=[20034,20061,20121,20171,17000]
def compact(x,ix,N):
 arr=np.unpackbits(np.frombuffer(x.to_bytes(N//8,'little'),np.uint8),bitorder='little')[ix]
 return int.from_bytes(np.packbits(arr,bitorder='little'),'little')
def seek(N):
 def visit(r,o,q,b,rec,m,one):
    if r not in anchors:return
    # Determine terminal linear t contribution and pair from precise circuit spelling.
    if r not in (20034,20061,20121,20171):return
    ix=np.flatnonzero(np.unpackbits(np.frombuffer(m.to_bytes(N//8,'little'),np.uint8),bitorder='little'))
    ix=ix[:8192];n=len(ix);full=(1<<n)-1
    q=[compact(x,ix,N) for x in q];a,b,t=o.qs;c,d=ops[r+1].qs[1:]
    # Bring the entire sandwich back to entry using the original CCZ data.
    target=(q[t]^(q[a]&q[b]))&q[c]&q[d]
    if r in (20061,20121):target^=(q[a]&q[b]&q[29])
    if r==20171:target^=(q[a]&q[b]&(q[15]^q[29]^q[34]))
    base=Basis();base.add(full,())
    for j in range(43):
        base.add(q[j],(j,))
        for k in range(j):base.add(q[j]&q[k],(j,k))
    tco,_=base.reduce(target);dct={}
    for j,k,p in itertools.combinations(range(43),3):
        val=q[j]&q[k]&q[p];rem,_=base.reduce(val)
        if not rem:continue
        if rem==tco or rem^tco in dct:
            sol=[(j,k,p)]+([dct[tco^rem]] if rem!=tco else [])
            v=target
            for a1,b1,c1 in sol:v^=q[a1]&q[b1]&q[c1]
            qq=base.sol(v); print('CUBIC HIT',r,sol,qq,flush=True)
            (H/f'cubes{r}.json').write_text(json.dumps(dict(cubic=sol,quadratic=qq)));return
        dct[rem]=(j,k,p)
    print('tested',r,n,'quadrank',len(base.src),'cubes',len(dct),flush=True)
 scan.run(N,185818,visit)
if __name__=='__main__':seek(int(sys.argv[1]))
