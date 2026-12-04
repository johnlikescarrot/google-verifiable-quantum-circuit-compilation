"""Compute the smallest native-helper groups whose joint replacement can lower output rank."""
from helper_table import *
from model import A,B
base=[M]+primitive;allfunc=base+[c for i,a,b,c in block]
pivot={}
for j,c in enumerate(allfunc):
    w=c;tag=1<<j
    while w:
        k=w.bit_length()
        if k not in pivot:pivot[k]=w,tag;break
        z,h=pivot[k];w^=z;tag^=h
assert len(pivot)==len(allfunc)
words=[int(a)|(int(s)<<13) for a,s in zip(A,B)]
coeff=[]
for j in range(20):
    w=sum((x>>j&1)<<g for g,x in enumerate(words));tag=0
    while w:
       z,h=pivot[w.bit_length()];w^=z;tag^=h
    coeff.append(tag>>7)
ker=nul(coeff,len(block));vs=[0]
for t in ker:vs.extend([z^t for z in vs])
groups=[[r[0]for j,r in enumerate(block)if e>>j&1]for e in vs[1:]]
groups.sort(key=lambda r:(len(r),r))
print('dimension',len(ker),'minimum paid generators which must change to drop one rank',len(groups[0]),'shortest',groups[:4],flush=True)
(P/'exchange_distance.json').write_text(json.dumps(dict(fixed_kernel_dim=len(ker),support_groups=groups),indent=1))
