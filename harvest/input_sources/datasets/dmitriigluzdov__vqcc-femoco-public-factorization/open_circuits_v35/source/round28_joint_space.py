# SPDX-License-Identifier: Apache-2.0
"""General joint low/output annihilators, derived from frozen coefficients.

Unlike an extension of a fixed rank-one space, row replacements can leave
the old 358-feature space. Fixed-fanout closure solves all fifteen low
directions jointly. Namespace sampling affects search completeness only.
"""
import itertools,random
import round23_synthesis as R
import round23_parity as MP
import round25_synthesis as R25
import round27_synthesis as R27

def embed(g,r):return sum((r>>(35*i)&((1<<35)-1))<<(35*(m-1))for i,m in enumerate(g))

def context(coeff,masks):
 ctx=R27.context(coeff);zeros=[];nonzero=[];pools=[]
 for gi,((g,ns),group_masks)in enumerate(zip(ctx,masks)):
  rows=[sum(R.compress(coeff[(h<<4)|m])<<(35*i)for i,m in enumerate(g))for h in range(1,76)]
  zz=[1<<j for j in range(35*len(g))if not any(row>>j&1 for row in rows)];zp=R.basis(zz)
  zeros.extend(embed(g,r)for r in zz)
  selected=[];piv=dict(zp)
  for mask in group_masks:
   r=0
   for j in R.bits(int(mask,16)if isinstance(mask,str)else mask):r^=ns[j]
   rr=R.reduce(r,piv)
   if rr:piv[rr.bit_length()-1]=rr;selected.append(embed(g,r))
  nonzero.extend(selected);pools.append([embed(g,r)for r in ns if R.reduce(r,zp)])
 assert len(zeros)+len(nonzero)==169
 assert len(R.basis(zeros+nonzero))==169
 zero_masks=[0]*15
 for r in zeros:
  j=r.bit_length()-1;zero_masks[j//35]|=1<<(j%35)
 lowset={sum(1<<(m-1)for i,m in enumerate(g)if mask>>i&1)for g in R25.GROUPS for mask in range(1,1<<len(g))}
 lowset.update((1<<i)|(1<<j)for i,j in itertools.combinations(range(15),2))
 fullrows=[sum(R.compress(coeff[(h<<4)|m])<<(35*(m-1))for m in range(1,16))for h in range(1,76)]
 zp=R.basis(zeros);joint_pool=[r for r in R.null(fullrows,525)if R.reduce(r,zp)]
 return dict(zeros=zeros,zero_masks=zero_masks,nonzero=nonzero,pools=pools,joint_pool=joint_pool,lowset=sorted(lowset))

def columns(relations):
 return [[(i,(r>>(35*i))&((1<<35)-1))for i in range(15)if (r>>(35*i))&((1<<35)-1)]for r in relations]

def prepare(ctx,relations,weight=2):
 rels=[int(v,16)if isinstance(v,str)else v for v in relations]
 assert len(rels)==59 and len(R.basis(ctx['zeros']+rels))==169
 cols=columns(rels);lowset=set(ctx['lowset'])
 for w in range(3,weight+1):lowset.update(sum(1<<i for i in ids)for ids in itertools.combinations(range(15),w))
 lows=[]
 for a in sorted(lowset):
  cs=[]
  for i in R.bits(a):cs.extend(1<<j for j in R.bits(ctx['zero_masks'][i]))
  for row in cols:
   c=0
   for i,v in row:
    if a>>i&1:c^=v
   if c:cs.append(c)
  cs=list(R.basis(cs).values());ns=R.null(cs,35)
  if ns:lows.append((a,cs,ns))
 pp=R.candidates(lows,seed=0,extra=-1)
 fanouts={p[2]for p in pp}|{f for a,c,ns in lows for f in ns}
 features=[];pairs=[]
 for f in sorted(fanouts):
  normals=[1<<i for i in range(15)if f&ctx['zero_masks'][i]]
  normals.extend(sum(((f&v).bit_count()%2)<<i for i,v in row)for row in cols)
  aa=R.null(normals,15);selected=[(a,f,R.feature(a,f))for a in aa];features.extend(selected)
  for p,q in itertools.combinations(selected,2):pairs.append((p[0],q[0],f,p[2],q[2]))
 return features,pairs,dict(namespace_low_weight=weight,nonempty_low_directions=len(lows),fanout_directions=len(fanouts),pair_candidates=len(pairs))

def propose(ctx,relations,rng):
 rr=list(relations);i=rng.randrange(len(rr));pool=ctx['joint_pool']if rng.random()<.1 else rng.choice([p for p in ctx['pools']if p]);delta=rng.choice(pool)
 if rng.random()<.35:delta^=rng.choice(pool)
 if rng.random()<.7:rr[i]^=delta
 else:rr[i]=delta
 if rng.random()<.4:
  others=[j for j in range(len(rr))if j!=i]
  for j in rng.sample(others,rng.choice((1,1,2))):rr[j]^=delta
 if len(R.basis(ctx['zeros']+rr))!=169:return None
 return rr

def compile_plan(plan,coeff,choice,A,independent_truth):
 ctx=context(coeff,choice['base_masks']);rels=[int(v,16)for v in choice['physical_relations']]
 # Each saved relation must annihilate the unchanged high-row tensors.
 for h in range(1,76):
  row=sum(R.compress(coeff[(h<<4)|m])<<(35*(m-1))for m in range(1,16))
  assert all((row&r).bit_count()%2==0 for r in rels)
 features,pairs,details=prepare(ctx,rels,choice.get('joint_low_weight',2));fs=[v for a,f,v in features];fr=len(R.basis(fs));assert fr<=356
 result=None;tries=[]
 for attempt in range(4):
  result,stats=MP.select([(p[3],p[4])for p in pairs],fs,choice['seed']+attempt*1000000,allow_singles=fr%2,extract=True);tries.append(stats)
  if result is not None:break
 assert result is not None,tries
 selected=[]
 for pi,si in result:
  if pi is None:selected.append(features[si])
  else:
   a,b,f,x,y=pairs[pi];selected.extend(((a,f,x),(b,f,y)))
 high=R.solve(selected,coeff,prefix=True);products=R.products_from(selected,high,A);assert len(products)<=178
 new=A.Plan(plan.addresses,plan.batch,plan.brot,plan.low_bits,products,R.repair_pure(plan,products,A),[],plan.cache_masks,parity_scratch=0)
 assert independent_truth(new)==independent_truth(plan)
 return new,dict(algorithm='coded2_joint_space',feature_rank=fr,matroid=tries,products=len(products),valid_prefix_algebra='PASS',**details)
