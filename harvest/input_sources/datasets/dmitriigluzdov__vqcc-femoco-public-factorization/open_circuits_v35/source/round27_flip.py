# SPDX-License-Identifier: Apache-2.0
"""Deterministic tensor flips/plus transitions on our own mixed products."""
import random,collections
import round23_synthesis as R

def initial(plan):
 return[(l,h,p.fanout)for p in plan.products for l,h in((p.left1,p.right1),(p.left2,p.right2))if l and h]

def normalize(terms,axis=2):
 grouped=collections.defaultdict(list);result=[]
 a,b=[j for j in range(3)if j!=axis]
 for t in terms:grouped[t[axis]].append((t[a],t[b]))
 for fixed,items in sorted(grouped.items()):
  cols={}
  for left,right in items:
   for j in R.bits(right):cols[j]=cols.get(j,0)^left
  piv={};left=[];right=[]
  for h,col in sorted(cols.items()):
   x=col;combo=0
   while x:
    j=x.bit_length()-1
    if j not in piv:
     index=len(left);left.append(x);right.append(0);piv[j]=(x,1<<index);combo^=1<<index;break
    row,c=piv[j];x^=row;combo^=c
   for i in R.bits(combo):right[i]^=1<<h
  for l,h in zip(left,right):
   t=[0,0,0];t[axis]=fixed;t[a]=l;t[b]=h;result.append(tuple(t))
 return result

def walk(initial_terms,seed,steps,checkpoint=None,normalization='all'):
 rng=random.Random(seed);terms=list(initial_terms);buckets=[];n=len(terms);bestn=n;stats=collections.Counter()
 def rebuild():
  nonlocal buckets
  buckets=[collections.defaultdict(set)for unused in range(3)]
  for i,t in enumerate(terms):
   if t:
    for a in range(3):buckets[a][t[a]].add(i)
 def put(i,t):
  nonlocal n
  old=terms[i]
  if old:
   n-=1
   for a in range(3):
    bucket=buckets[a][old[a]];bucket.remove(i)
    if not bucket:del buckets[a][old[a]]
  terms[i]=tuple(t)if t and all(t)else None
  if terms[i]:
   n+=1
   for a in range(3):buckets[a][terms[i][a]].add(i)
 def merge(queue):
  while queue:
   i=queue.pop();t=terms[i]
   if t is None:continue
   for a in range(3):
    b,c=[j for j in range(3)if j!=a];other=(buckets[b][t[b]]&buckets[c][t[c]])-{i}
    if other:
     j=min(other);v=list(t);v[a]^=terms[j][a];put(j,None);put(i,v);queue.append(i);stats['merges']+=1;break
 rebuild()
 for step in range(1,steps+1):
  if step%50000==0:
   active=[i for i,t in enumerate(terms)if t];i,j=rng.sample(active,2);t,s=terms[i],terms[j];axes=[0,1,2];rng.shuffle(axes);a,b,c=axes
   u=list(t);v=list(s);z=list(s);u[a]^=s[a];v[b]=t[b];v[c]^=t[c];z[b]^=t[b]
   put(i,u);put(j,v);h=len(terms);terms.append(None);put(h,z);merge([i,j,h]);stats['plus']+=1
  else:
   axis=rng.choice((0,0,2,2,1));i=rng.randrange(len(terms));t=terms[i]
   if t:
    candidates=buckets[axis][t[axis]]
    if len(candidates)>=2:
     j=rng.choice(sorted(candidates))
     if j!=i:
      s=terms[j];a,b=[d for d in range(3)if d!=axis]
      if rng.getrandbits(1):a,b=b,a
      u=list(t);v=list(s);u[b]^=s[b];v[a]^=t[a];put(i,u);put(j,v);merge([i,j]);stats['flips']+=1
  bestn=min(bestn,n)
  if step%10000==0:
   if normalization:
    terms=[t for t in terms if t]
    axes=[(step//10000+j)%3 for j in range(3)]if normalization=='all'else[2]
    for axis in axes:terms=normalize(terms,axis)
    n=len(terms);bestn=min(bestn,n);rebuild()
   active=[t for t in terms if t]
   if checkpoint and checkpoint(step,active,dict(rank1=n,best_rank1=bestn,**stats)):return active,step,dict(stats)
   if n>len(initial_terms)+6:terms=list(initial_terms);n=len(terms);rebuild();stats['restarts']+=1
  if step%4096==0:terms=[t for t in terms if t];rebuild()
 return[t for t in terms if t],steps,dict(stats)

def compile_terms(terms,coeff,A,seed,limit=178,try_pair=True):
 grouped=collections.defaultdict(list)
 for l,h,f in terms:grouped[f].append((l,h))
 products=[]
 for f,items in sorted(grouped.items()):
  columns=[0]*76
  for l,h in items:
   for j in R.bits(h):columns[j-1]^=l
  factors=A.rank_decomposition(columns)
  for i in range(0,len(factors),2):
   l1,h1=factors[i];l2,h2=factors[i+1]if i+1<len(factors)else(0,0);products.append(A.Product(l1,h1,l2,h2,f))
 terms=normalize(terms);features=[R.feature(l>>1,R.compress(f))for l,h,f in terms];rank=len(R.basis(features));stats=dict(rank1=len(terms),feature_rank=rank,raw_products=len(products))
 if len(products)<=limit:return products,stats|dict(method='same_fanout_rank')
 if not try_pair or(rank+1)//2>limit:return None,stats
 import round23_parity as MP
 rels=R.null(features,525);low_set={l>>1 for l,h,f in terms}
 for g in((1,3,5,9),(2,6,7,10),(4,11,12,13),(8,14,15)):
  for local in range(1,1<<len(g)):low_set.add(sum(1<<(m-1)for i,m in enumerate(g)if local>>i&1))
 lows=[]
 for low in sorted(low_set):
  cs=[]
  for r in rels:
   c=0
   for i in R.bits(low):c^=r>>(35*i)&((1<<35)-1)
   cs.append(c)
  ns=R.null(cs,35)
  if ns:lows.append((low,cs,ns))
 pairs=R.candidates(lows,seed=seed,extra=-1);fs=[(a,f,R.feature(a,f))for a,c,ns in lows for f in ns]
 selected,parity=MP.select([(p[3],p[4])for p in pairs],[v for a,f,v in fs],seed,allow_singles=rank%2,extract=True);stats['matroid']=parity
 if selected is None:return None,stats
 selected_features=[]
 for pi,si in selected:
  if pi is None:selected_features.append(fs[si])
  else:
   a,b,f,x,y=pairs[pi];selected_features.extend(((a,f,x),(b,f,y)))
 high=R.solve(selected_features,coeff,prefix=True);products=R.products_from(selected_features,high,A)
 if len(products)>limit:return None,stats
 return products,stats|dict(method='feature_repair')
