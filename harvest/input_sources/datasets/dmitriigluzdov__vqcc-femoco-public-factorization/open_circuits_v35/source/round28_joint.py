# SPDX-License-Identifier: Apache-2.0
"""Joint relation extensions and common-fanout closure from own polynomials."""
import itertools,random
import round23_synthesis as R
import round23_parity as MP
import round25_synthesis as R25
import round27_synthesis as R27

def context(coeff,base,extra=0):
 lows,target,report=R25.prepare(coeff,base['layout'],base['seed'],base.get('norms',(14,15)))
 fs=[R.feature(a,f)for a,c,ns in lows for f in ns]
 original,coord=MP.coordinates(fs);assert len(original)==358
 pairs=R.candidates(lows,seed=base['seed'],extra=-1)
 fanouts={p[2]for p in pairs}|{f for a,c,ns in lows for f in ns}
 complete=True;max_null=0
 if extra<0:
  for (_,ca,_),(_,cb,_)in itertools.combinations(lows,2):
   ns=R.null(ca+cb,35);max_null=max(max_null,len(ns))
   if len(ns)>14:complete=False;continue
   values=[0]
   for v in ns:values += [x^v for x in values]
   fanouts.update(values[1:])
 elif extra:
  rng=random.Random(base['seed']+280000)
  for _ in range(extra):
   a,ca,na=rng.choice(lows);b,cb,nb=rng.choice(lows);ns=R.null(ca+cb,35);f=0
   for v in ns:
    if rng.getrandbits(1):f^=v
   if f:fanouts.add(f)
 groups=[]
 for f in sorted(fanouts):
  aa=list(R.basis(a for a,c,ns in lows if not any((f&r).bit_count()%2 for r in c)).values())
  if aa:groups.append((f,aa,[coord(R.feature(a,f))for a in aa]))
 relpools=[]
 for g,rels,allrel in R27.geometry(coeff,base):
  piv=R.basis(rels);pool=[]
  for r in allrel:
   rr=R.reduce(r,piv)
   if not rr:continue
   piv[rr.bit_length()-1]=rr
   physical=0
   for i,m in enumerate(g):physical|=(r>>(35*i)&((1<<35)-1))<<(35*(m-1))
   pool.append(sum(((v&physical).bit_count()%2)<<j for j,v in enumerate(original)))
  relpools.append(pool)
 rows=[]
 for h in range(1,76):
  value=sum(R.compress(coeff[(h<<4)|m])<<(35*(m-1))for m in range(1,16))
  rows.append(coord(value))
 jointnull=R.null(rows,358)
 return dict(groups=groups,relpools=relpools,jointnull=jointnull,original=original,base=base,fanouts=len(fanouts),pair_fanouts_complete=complete if extra<0 else False,max_pair_fanout_nullity=max_null)

def prepare(ctx,relations):
 rels=[int(v,16)if isinstance(v,str)else v for v in relations]
 assert len(R.basis(rels))==len(rels)
 features=[];pairs=[]
 for f,aa,xx in ctx['groups']:
  constraints=[sum(((x&r).bit_count()%2)<<i for i,x in enumerate(xx))for r in rels]
  local=R.null(constraints,len(aa));selected=[]
  for mask in local:
   a=0;x=0
   for i in R.bits(mask):a^=aa[i];x^=xx[i]
   # Coordinate vectors certify membership in the original 358-space.
   selected.append((a,f,R.feature(a,f)));features.append(selected[-1])
  for p,q in itertools.combinations(selected,2):pairs.append((p[0],q[0],f,p[2],q[2]))
 return features,pairs

def propose(ctx,seed):
 rng=random.Random(seed);pools=[p for p in ctx['relpools']if p];rels=[]
 for _ in range(2):
  if rng.random()<.1:
   pool=ctx['jointnull'];r=rng.choice(pool)
   if rng.random()<.5:r^=rng.choice(pool)
  else:
   count=rng.choice((1,2,2,2,3));selected=rng.sample(pools,min(count,len(pools)));r=0
   for pool in selected:
    r^=rng.choice(pool)
    if rng.random()<.3:r^=rng.choice(pool)
  if not R.reduce(r,R.basis(rels)):return None
  rels.append(r)
 return rels

def lift_relations(original,relations):
 """Lift dual coordinates on the 358-feature space to physical tensors."""
 piv={}
 for i,v in enumerate(original):
  combo=1<<i
  while v:
   j=v.bit_length()-1
   if j not in piv:piv[j]=(v,combo);break
   x,c=piv[j];v^=x;combo^=c
  assert v
 result=[]
 for r in relations:
  value=0
  for j,(v,c)in sorted(piv.items()):
   if ((r&c).bit_count()^(value&v).bit_count())&1:value|=1<<j
  assert all((x&value).bit_count()%2==((r>>i)&1)for i,x in enumerate(original))
  result.append(value)
 return result

def prepare_expanded(ctx,coeff,relations,weight=2):
 """Derive common-fanout spaces after imposing the joint relations.

Low directions include all original block directions and low-weight cross
block combinations. Fanout closure then includes their full linear span.
"""
 rels=[int(v,16)if isinstance(v,str)else v for v in relations]
 physical=lift_relations(ctx['original'],rels)
 for g,rr,unused in R27.geometry(coeff,ctx['base']):
  for r in rr:
   physical.append(sum((r>>(35*i)&((1<<35)-1))<<(35*(m-1))for i,m in enumerate(g)))
 lowset={sum(1<<(m-1)for i,m in enumerate(g)if mask>>i&1)for g in R25.GROUPS for mask in range(1,1<<len(g))}
 for n in range(1,weight+1):
  lowset.update(sum(1<<j for j in indices)for indices in itertools.combinations(range(15),n))
 lows=[]
 for a in sorted(lowset):
  cs=[]
  for r in physical:
   c=0
   for j in R.bits(a):c^=(r>>(35*j))&((1<<35)-1)
   if c:cs.append(c)
  cs=list(R.basis(cs).values());ns=R.null(cs,35)
  if ns:lows.append((a,cs,ns))
 candidates=R.candidates(lows,seed=ctx['base']['seed'],extra=-1)
 fanouts={p[2]for p in candidates}|{f for a,c,ns in lows for f in ns}|{f for f,aa,xx in ctx['groups']}
 oldgroups={f:(aa,xx)for f,aa,xx in ctx['groups']}
 features=[];pairs=[]
 for f in sorted(fanouts):
  aa=[a for a,c,ns in lows if not any((f&r).bit_count()%2 for r in c)]
  if f in oldgroups:
   oldaa,xx=oldgroups[f]
   constraints=[sum(((x&r).bit_count()%2)<<i for i,x in enumerate(xx))for r in rels]
   for mask in R.null(constraints,len(oldaa)):
    a=0
    for i in R.bits(mask):a^=oldaa[i]
    aa.append(a)
  aa=list(R.basis(aa).values())
  selected=[(a,f,R.feature(a,f))for a in aa];features.extend(selected)
  for p,q in itertools.combinations(selected,2):pairs.append((p[0],q[0],f,p[2],q[2]))
 return features,pairs,dict(low_direction_weight=weight,low_directions=len(lowset),nonempty_low_directions=len(lows),fanout_directions=len(fanouts),pair_candidates=len(pairs))

def compile_plan(plan,coeff,choice,A,independent_truth):
 ctx=context(coeff,choice['base'],choice.get('fanout_extra',0));detail={}
 if choice.get('joint_low_weight'):
  features,pairs,detail=prepare_expanded(ctx,coeff,choice['joint_relations'],choice['joint_low_weight'])
 else:features,pairs=prepare(ctx,choice['joint_relations'])
 fs=[p[2]for p in features]
 rank=len(R.basis(fs));maximum=choice.get('max_products',178);assert rank<=2*maximum
 result=None;tries=[]
 for attempt in range(4):
  result,stats=MP.select([(p[3],p[4])for p in pairs],fs,choice['seed']+attempt*1000000,allow_singles=rank%2,extract=True);tries.append(stats)
  if result is not None:break
 assert result is not None,tries
 selected=[]
 for pi,si in result:
  if pi is None:selected.append(features[si])
  else:
   a,b,f,x,y=pairs[pi];selected.extend(((a,f,x),(b,f,y)))
 high=R.solve(selected,coeff,prefix=True);products=R.products_from(selected,high,A);assert len(products)<=maximum
 new=A.Plan(plan.addresses,plan.batch,plan.brot,plan.low_bits,products,R.repair_pure(plan,products,A),[],plan.cache_masks,parity_scratch=0)
 assert independent_truth(new)==independent_truth(plan)
 return new,dict(algorithm='coded2_joint',feature_rank=rank,matroid=tries,products=len(products),fanout_directions=ctx['fanouts'],valid_prefix_algebra='PASS',expansion=detail)
