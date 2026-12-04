"""Combine long-range free single-wire phases with joint quadratic phases from recent ripple steps."""
from global_erase import *
R=[i for i in todo if sites[i]>=1.0];S={};windows=[]
for i in R:windows.append((i+1,i+3800))
def grab(row,o,q,b,rec,m,one):
 if not scope[row] and o.cond is None and o.name in ('CCX','CSWAP','HMR','CX','SWAP','X') and any(a<=row<=z for a,z in windows):S[row]=tuple(q)
scan.run(N,451279,grab);rows=list(S);out=[]
from bisect import bisect_right
for i in sorted(R,key=lambda r:-sites[r]):
 ts=tar[i];m=masks[i];B=Basis();B.add(m,(i+1,()))
 for x,co in items:
    if co[0]<=i:break
    B.add(x&m,(co[0],(co[1],)))
 rank=len(B.src);seen=set();old=[-1]*43
 for j in rows[bisect_right(rows,i):]:
    if j-i>3500:break
    q=[x&m for x in S[j]]
    for a,x in enumerate(q):
        if x==old[a]:continue
        for b in range(43):
            if a==b:continue
            v=x&q[b]
            if v in seen:continue
            seen.add(v);B.add(v,(j,(a,b)))
    old=q
    sol=B.sol(ts&m)
    if sol is not None:
        h=dict(i=i,at=j,price=sites[i],length=len(sol),terms=sol);out.append(h);print('HYBRID HIT',i,j,sites[i],len(sol),flush=True);break
    if len(B.src)>3150:break
 print('hybrid test',i,rank,len(B.src),j,flush=True)
(H/'hybrid_erase.json').write_text(json.dumps(out))
