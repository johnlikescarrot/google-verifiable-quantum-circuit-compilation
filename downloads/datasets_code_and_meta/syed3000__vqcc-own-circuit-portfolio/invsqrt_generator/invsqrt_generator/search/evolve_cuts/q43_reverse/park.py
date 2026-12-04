"""Charge separate phase-erasure and reconstruction identities for unchanged parked wires."""
from accum import *
import bisect
def qrnk(terms):
 mat=[0]*43
 for term in terms:
    if len(term)==2:
        a,b=term;mat[a]^=1<<b;mat[b]^=1<<a
 d=Basis()
 for v in mat:d.add(v,None)
 return len(d.src)//2
def fit(q,h,one):
 qu=[i for i in range(43) if i!=h]
 b=Basis();b.add(one,())
 for i in qu:b.add(q[i],(i,))
 for a,j in itertools.combinations(qu,2):b.add(q[a]&q[j],(a,j))
 s=b.sol(q[h]);return s
def main():
 # Include inversion points before and after each substantial native carry row.
 points=sorted(set([9372,9505,9730,9900,10100,10200,10300,10430,10550,10600,10700,10800,10955,11100,11235,11350,11565,11633,11780,11870,11920,12010,12100,12270,12350,12500,12670,12790,12999,13099,13370,13490,13752,13899,14131,14200,14498,14600,14973,15000,15399,15450,15650,15728,17150,18500,20020,20180,20465,20500,21360,25500,26100,26550,27000,27500,27800]))
 N=12288;snap={}
 def visit(i,o,q,b,rec,m,one):
    if i in points:snap[i]=q.copy()
 scan.run(N,77616,visit); points=sorted(snap);one=(1<<N)-1
 touch={q:[i for i,o in ops.items() if q in o.qs] for q in range(43)}
 def idle(a,b,wire):
    s=touch[wire];j=bisect.bisect_left(s,a);return j==len(s) or s[j]>=b
 pairs=[];want=defaultdict(set)
 for ix,a in enumerate(points):
    for b in points[ix+1:]:
        if b-a<250:continue
        if b-a>5000:break
        for k in range(43):
            if not idle(a,b,k) or not snap[a][k]:continue
            pairs.append((a,b,k));want[a].add(k);want[b].add(k)
 hits={}
 for a,ks in want.items():
    local={}
    for j in sorted(ks):
        sol=fit(snap[a],j,one)
        if sol is not None:local[j]=(qrnk(sol),sol)
    hits[a]=local
    print('anchor',a,[(j,ls[0]) for j,ls in local.items()],flush=True)
 out=[dict(a=a,b=b,q=k,enter=hits[a][k],exit=hits[b][k]) for a,b,k in pairs if k in hits[a] and k in hits[b]]
 out.sort(key=lambda x:(-((x['b']-x['a'])/(x['exit'][0]+.5)),x['a']))
 (H/'park_hits.json').write_text(json.dumps(out));print('best',[(r['a'],r['b'],r['q'],r['enter'][0],r['exit'][0]) for r in out[:25]],flush=True)
if __name__=='__main__':main()
