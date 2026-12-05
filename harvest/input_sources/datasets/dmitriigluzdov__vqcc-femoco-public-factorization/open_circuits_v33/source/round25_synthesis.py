# SPDX-License-Identifier: Apache-2.0
"""Independent coded-2 relation spaces, using only our frozen coefficients."""
import random
import round23_synthesis as R
GROUPS=((1,3,5,9),(2,6,7,10),(4,11,12,13),(8,14,15))
def prepare(coeff,layout,seed,norms=(1,14),groups=GROUPS):
 rng=random.Random(seed);lows=[];report=[];total=0
 for g,counts in zip(groups,layout):
  n=len(g);rows=[sum(R.compress(coeff[(h<<4)|m] if (h<<4)|m<len(coeff) else 0)<<(35*i) for i,m in enumerate(g)) for h in range(1,76)]
  zeros=[1<<j for j in range(35*n) if not any(row>>j&1 for row in rows)];rels=list(zeros);piv=R.basis(rels)
  subs=[R.null([norm],n) for norm in norms]+[[1<<i for i in range(n)]] if n>=4 else [[1<<i for i in range(n)]]
  for sub,count in zip(subs,counts):
   small=[]
   for row in rows:
    rr=0
    for j,b in enumerate(sub):
     out=0
     for i in R.bits(b):out^=row>>(35*i)&((1<<35)-1)
     rr|=out<<(35*j)
    small.append(rr)
   available=[]
   for r in R.null(small,35*len(sub)):
    emb=0
    for j,b in enumerate(sub):
     out=r>>(35*j)&((1<<35)-1)
     for i in R.bits(b):emb^=out<<(35*i)
    if R.reduce(emb,piv):available.append(emb)
   added=0;attempt=0
   while added<count:
    attempt+=1
    if attempt>3000:raise ValueError('layout relations exhausted')
    x=rng.choice(available) if seed else available[(attempt-1)%len(available)]
    v=R.reduce(x,piv)
    if v:piv[v.bit_length()-1]=v;rels.append(x);added+=1
  total+=35*n-len(rels);report.append(dict(group=g,zeros=len(zeros),layout=counts,target=35*n-len(rels)))
  for local in range(1,1<<n):
   low=sum(1<<(m-1) for i,m in enumerate(g) if local>>i&1);cs=[]
   for r in rels:
    out=0
    for i in R.bits(local):out^=r>>(35*i)&((1<<35)-1)
    cs.append(out)
   lows.append((low,cs,R.null(cs,35)))
 return lows,total,report
