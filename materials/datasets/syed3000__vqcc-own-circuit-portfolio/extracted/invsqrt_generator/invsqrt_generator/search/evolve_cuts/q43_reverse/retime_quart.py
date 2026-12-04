"""Test earlier availability of phase-bank factors while the higher carry c7 still exists."""
from accum import *
N=65536;cuts=[19287,19405,19459,19504,19511,19525,19568,19595,19654,19807,20034,20061,20121,20171];S={}
def see(i,o,q,b,rec,m,one):
 if i in cuts:S[i]=(q.copy(),m)
scan.run(N,98316,see)
for rt in (20034,20061,20121,20171):
 p,m=S[rt];pins=([21,7,18,17] if rt in (20034,20171) else [21,17,7,18,16 if rt==20061 else 0,29]);print('rt',rt,'pins',pins)
 for i in [19459,19504,19511,19568,19595,19654,19807]:
    if i not in S:continue
    q,_=S[i];B=Basis();B.add(m,-1)
    for j,x in enumerate(q):B.add(x&m,j)
    co=[B.sol(p[j]&m) for j in pins]
    # Also test if unavailable factors depend on exactly one shared nonlinear bit.
    first=next((j for j,a in zip(pins,co) if a is None),None)
    if first is not None:B.add(p[first]&m,100)
    print(i,'found',[a is not None for a in co],'single new spans all',all(B.sol(p[j]&m) is not None for j in pins),'known',[a for a in co],flush=True)
