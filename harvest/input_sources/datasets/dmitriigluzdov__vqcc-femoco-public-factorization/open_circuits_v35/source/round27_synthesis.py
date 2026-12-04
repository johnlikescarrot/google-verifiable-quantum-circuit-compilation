# SPDX-License-Identifier: Apache-2.0
"""Add independently derived annihilators to a known fully pairable own space."""
import round23_synthesis as R
import round25_synthesis as R25
_geometry_cache={}

def geometry(coeff,choice):
 key=(tuple(coeff),choice['seed'],tuple(tuple(x)for x in choice['layout']),tuple(choice.get('norms',(1,14))))
 if key in _geometry_cache:return _geometry_cache[key]
 lows,target,report=R25.prepare(coeff,choice['layout'],choice['seed'],norms=choice.get('norms',(1,14)))
 lookup={a:cs for a,cs,ns in lows};spaces=[]
 for g in R25.GROUPS:
  cols=[lookup[1<<(m-1)]for m in g]
  rels=[sum(c[j]<<(35*i)for i,c in enumerate(cols))for j in range(len(cols[0]))]
  rows=[sum(R.compress(coeff[(h<<4)|m]if(h<<4)|m<len(coeff)else 0)<<(35*i)for i,m in enumerate(g))for h in range(1,76)]
  spaces.append((g,rels,R.null(rows,35*len(g))))
 _geometry_cache[key]=spaces;return spaces

def prepare(coeff,base,edits=()):
 spaces=geometry(coeff,base);lows=[];report=[];total=0
 for gi,(g,rels,allrel)in enumerate(spaces):
  rels=list(rels)
  for group,mask in edits:
   if group!=gi:continue
   v=0
   for j in R.bits(int(mask,16)if isinstance(mask,str)else mask):v^=allrel[j]
   assert v and R.reduce(v,R.basis(rels));rels.append(v)
  dim=35*len(g)-len(rels);total+=dim;report.append(dict(group=g,relations=len(rels),target=dim))
  for local in range(1,1<<len(g)):
   a=sum(1<<(m-1)for i,m in enumerate(g)if local>>i&1);cs=[]
   for r in rels:
    c=0
    for i in R.bits(local):c^=r>>(35*i)&((1<<35)-1)
    cs.append(c)
   lows.append((a,cs,R.null(cs,35)))
 return lows,total,report

_multi_cache={}
def multi_context(coeff):
 key=tuple(coeff)
 if key in _multi_cache:return _multi_cache[key]
 result=[]
 for g in R25.GROUPS:
  n=len(g);rows=[sum(R.compress(coeff[(h<<4)|m]if(h<<4)|m<len(coeff)else 0)<<(35*i)for i,m in enumerate(g))for h in range(1,76)]
  zeros=[1<<j for j in range(35*n)if not any(row>>j&1 for row in rows)];zp=R.basis(zeros);pools={}
  if n==4:
   for norm in range(1,16):
    sub=R.null([norm],n);small=[]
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
     if R.reduce(emb,zp):available.append(emb)
    pools[norm]=available
  pools[0]=[r for r in R.null(rows,35*n)if R.reduce(r,zp)];result.append((g,zeros,pools))
 _multi_cache[key]=result;return result

def prepare_multi(coeff,layout,seed):
 import random,collections
 rng=random.Random(seed);lows=[];total=0;report=[]
 for (g,zeros,pools),counts in zip(multi_context(coeff),layout):
  rels=list(zeros);piv=R.basis(rels);used=collections.Counter()
  def add(norm,dense):
   available=pools[norm];v=0
   if not available:return False
   if dense:
    for r in available:
     if rng.getrandbits(1):v^=r
   else:v=rng.choice(available)
   rr=R.reduce(v,piv)
   if not rr:return False
   piv[rr.bit_length()-1]=rr;rels.append(v);used[norm]+=1;return True
  if len(g)==4:
   for stage,count in enumerate(counts):
    added=0;attempt=0
    while added<count:
     attempt+=1
     if attempt>3000:raise ValueError('multi-plane relations exhausted')
     norm=14 if stage==0 else rng.choice([j for j in range(1,16)if j!=14])if stage==1 else 0
     added+=add(norm,True)
  else:
   added=0;attempt=0
   while added<counts[0]:
    attempt+=1
    if attempt>3000:raise ValueError('last-block relations exhausted')
    added+=add(0,True)
  target=35*len(g)-len(rels);total+=target;report.append(dict(group=g,target=target,norm_counts=dict(used),layout=counts))
  for local in range(1,1<<len(g)):
   low=sum(1<<(m-1)for i,m in enumerate(g)if local>>i&1);cs=[]
   for r in rels:
    v=0
    for i in R.bits(local):v^=r>>(35*i)&((1<<35)-1)
    cs.append(v)
   lows.append((low,cs,R.null(cs,35)))
 return lows,total,report

def extensions(coeff,base,edits=(),weight=2):
 import itertools
 for gi,(g,rels,allrel)in enumerate(geometry(coeff,base)):
  rels=list(rels)
  for group,mask in edits:
   if group==gi:
    v=0
    for j in R.bits(int(mask,16)if isinstance(mask,str)else mask):v^=allrel[j]
    rels.append(v)
  piv=R.basis(rels);available=[]
  for j,r in enumerate(allrel):
   v=R.reduce(r,piv)
   if v:piv[v.bit_length()-1]=v;available.append(1<<j)
  for n in range(1,weight+1):
   for indices in itertools.combinations(available,n):yield [gi,hex(sum(indices))]

def context(coeff):
 result=[]
 for g in R25.GROUPS:
  rows=[sum(R.compress(coeff[(h<<4)|m]if(h<<4)|m<len(coeff)else 0)<<(35*i)for i,m in enumerate(g))for h in range(1,76)]
  ns=R.null(rows,35*len(g));result.append((g,ns))
 return result

def to_masks(coeff,base,edits=()):
 from round23_parity import coordinates
 result=[];fixed=[]
 for gi,(g,rels,ns)in enumerate(geometry(coeff,base)):
  original,coord=coordinates(ns);assert original==ns
  result.append([hex(coord(r))for r in rels]);fixed.append(sum(r.bit_count()==1 for r in rels))
 for gi,mask in edits:result[gi].append(mask)
 return result,fixed

def prepare_space(coeff,masks,ctx=None):
 lows=[];total=0;report=[]
 for (g,ns),group_masks in zip(context(coeff)if ctx is None else ctx,masks):
  rels=[]
  for mask in group_masks:
   v=0
   for j in R.bits(int(mask,16)if isinstance(mask,str)else mask):v^=ns[j]
   rels.append(v)
  assert len(R.basis(rels))==len(rels)
  total+=35*len(g)-len(rels);report.append(dict(group=g,relations=len(rels),target=35*len(g)-len(rels)))
  for local in range(1,1<<len(g)):
   a=sum(1<<(m-1)for i,m in enumerate(g)if local>>i&1);cs=[]
   for r in rels:
    c=0
    for i in R.bits(local):c^=r>>(35*i)&((1<<35)-1)
    cs.append(c)
   lows.append((a,cs,R.null(cs,35)))
 return lows,total,report

def prepare_permuted(coeff,layout,seed,norms=(14,15),pivot_seed=1,dense_general=False):
 import random
 rng=random.Random(seed);prng=random.Random(pivot_seed);perm=list(range(35))
 if pivot_seed:prng.shuffle(perm)
 def nsp(rows,n):
  mapped=[sum(1<<(35*i+j)for i in range(n//35)for j,old in enumerate(perm)if row>>(35*i+old)&1)for row in rows]
  return [sum(1<<(35*i+old)for i in range(n//35)for j,old in enumerate(perm)if r>>(35*i+j)&1)for r in R.null(mapped,n)]
 lows=[];report=[];total=0
 for g,counts in zip(R25.GROUPS,layout):
  n=len(g);rows=[sum(R.compress(coeff[(h<<4)|m]if(h<<4)|m<len(coeff)else 0)<<(35*i)for i,m in enumerate(g))for h in range(1,76)]
  zeros=[1<<j for j in range(35*n)if not any(row>>j&1 for row in rows)];rels=list(zeros);piv=R.basis(rels)
  subs=[R.null([norm],n)for norm in norms]+[[1<<i for i in range(n)]]if n>=4 else[[1<<i for i in range(n)]]
  for stage,(sub,count)in enumerate(zip(subs,counts)):
   small=[]
   for row in rows:
    rr=0
    for j,b in enumerate(sub):
     out=0
     for i in R.bits(b):out^=row>>(35*i)&((1<<35)-1)
     rr|=out<<(35*j)
    small.append(rr)
   available=[]
   for r in nsp(small,35*len(sub)):
    emb=0
    for j,b in enumerate(sub):
     out=r>>(35*j)&((1<<35)-1)
     for i in R.bits(b):emb^=out<<(35*i)
    if R.reduce(emb,piv):available.append(emb)
   added=0;attempt=0
   while added<count:
    attempt+=1
    if attempt>3000:raise ValueError('layout relations exhausted')
    if dense_general and n>=4 and stage==2:
     x=0
     for r in available:
      if rng.getrandbits(1):x^=r
    else:x=rng.choice(available)
    v=R.reduce(x,piv)
    if v:piv[v.bit_length()-1]=v;rels.append(x);added+=1
  total+=35*n-len(rels);report.append(dict(group=g,zeros=len(zeros),layout=counts,target=35*n-len(rels)))
  for local in range(1,1<<n):
   low=sum(1<<(m-1)for i,m in enumerate(g)if local>>i&1);cs=[]
   for r in rels:
    out=0
    for i in R.bits(local):out^=r>>(35*i)&((1<<35)-1)
    cs.append(out)
   lows.append((low,cs,R.null(cs,35)))
 return lows,total,report
