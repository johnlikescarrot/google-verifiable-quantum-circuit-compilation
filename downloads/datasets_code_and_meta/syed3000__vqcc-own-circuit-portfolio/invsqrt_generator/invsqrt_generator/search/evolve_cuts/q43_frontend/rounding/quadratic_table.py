"""Search supported rank-one address columns and assess retained-table row changes."""
from joint_table import *
from itertools import combinations
pairs=list(combinations(range(6),2))
def pack2(g):return sum((g>>i&g>>j&1)<<k for k,(i,j)in enumerate(pairs))
def fit(m):
    rows=[[(vec(i,a,s)|(pack2(i)<<27),a,s,mm) for a,s,mm in rr if mm>=m]for i,rr in enumerate(J)]
    b=nul([r[0][0] for r in rows if len(r)==1],42);x=[0]
    for t in b:x += [v^t for v in x]
    rank_one={0:(0,0)}
    for a,b in combinations(range(1,64),2):
        mask=sum((((a>>i&b>>j)^(a>>j&b>>i))&1)<<k for k,(i,j)in enumerate(pairs))
        rank_one[mask]=a,b
    s=[]
    for f in x[1:]:
        q=f>>27
        if not((f>>7)&((1<<20)-1)) or q not in rank_one:continue
        chosen=[[z for z in r if (z[0]&f).bit_count()%2==0]for r in rows]
        if any(not r for r in chosen):continue
        best=[max(r,key=lambda z:z[3]) for r in chosen]
        s.append(dict(mask=f,src=[j for j in range(27)if f>>j&1],products=rank_one[q],min_margin=min(z[3]for z in best),A=[z[1]for z in best],S=[z[2]for z in best]))
    print('margin',m,'rank-one dependency count',len(s),flush=True);return s
if __name__=='__main__':
    r={str(k):fit(k)for k in (1,10000000,18000000,25000000,28660648)};(P/'quadratic_compression.json').write_text(json.dumps(r,indent=1))
