# SPDX-License-Identifier: Apache-2.0
"""Coherent changes of low/output basis; only frozen own coefficients enter.

The bases are generated from a seed, never from study circuits. Products are
mapped back before the independent polynomial and native circuit checks.
"""
import random
import round23_synthesis as R
import round23_parity as MP
import round25_synthesis as R25

def transform_bases(seed, mode, coeff=None):
 rng=random.Random(seed ^ 0x28C0DE)
 low=[1<<i for i in range(15)];out=[1<<i for i in range(35)]
 low_groups=[[m-1 for m in (1,2,4,8)],[m-1 for m in range(1,16) if m not in (1,2,4,8)]]
 out_groups=[[7*w+b for w in range(5) for b in range(5)],[7*w+b for w in range(5) for b in (5,6)]]
 if coeff is not None:
  support=[0]*35
  for m in range(1,16):
   active=0
   for h in range(1,76):active|=R.compress(coeff[(h<<4)|m])
   for j in R.bits(active):support[j]|=1<<(m-1)
  out_groups=[[j for j in range(35)if support[j]==s]for s in sorted(set(support))]
  out_groups=[g for g in out_groups if len(g)>1]
 def shear(basis,groups,count):
  for _ in range(count):
   g=rng.choice(groups);i,j=rng.sample(g,2);basis[i]^=basis[j]
 if mode in ('output','both','word','local_output','local_word'):
  if mode in ('word','local_word'):
   for _ in range(1 if mode=='local_word' else 32):
    i,j=rng.sample(range(5),2)
    for b in range(7):out[7*i+b]^=out[7*j+b]
  else:shear(out,out_groups,2 if mode=='local_output' else 160)
 if mode in ('low','both','sparse_low'):
  shear(low,low_groups,2 if mode=='sparse_low' else 40)
 assert len(R.basis(low))==15 and len(R.basis(out))==35
 return low,out

def map_mask(mask,basis):
 value=0
 for i in R.bits(mask):value^=basis[i]
 return value

def transform_coeff(coeff,low_basis,out_basis):
 _,lc=MP.coordinates(low_basis);_,oc=MP.coordinates(out_basis)
 low_coords=[lc(1<<i) for i in range(15)]
 transformed=[0]*len(coeff)
 for h in range(1,76):
  for m in range(1,16):
   index=(h<<4)|m
   if index>=len(coeff):continue
   value=oc(R.compress(coeff[index]))
   for j in R.bits(low_coords[m-1]):transformed[(h<<4)|j+1]^=R.expand(value)
 return transformed

def prepare(coeff,choice):
 lb,ob=transform_bases(choice.get('transform_seed',choice['seed']),choice['transform_mode'],coeff)
 cc=transform_coeff(coeff,lb,ob)
 lows,target,report=R25.prepare(cc,choice['layout'],choice['seed'],choice.get('norms',(14,15)))
 return lows,target,report,cc,lb,ob

def compile_plan(plan,coeff,choice,A,independent_truth):
 lows,target,report,cc,lb,ob=prepare(coeff,choice)
 features=[(a,f,R.feature(a,f)) for a,c,ns in lows for f in ns]
 rank=len(R.basis(x[2]for x in features))
 pairs=R.candidates(lows,seed=choice['seed'],extra=-1)
 result=None;tries=[]
 for attempt in range(4):
  result,stats=MP.select([(p[3],p[4])for p in pairs],[p[2]for p in features],choice['seed']+1000000*attempt,allow_singles=rank%2,extract=True)
  tries.append(stats)
  if result is not None:break
 assert result is not None,tries
 selected=[]
 for pi,si in result:
  if pi is None:selected.append(features[si])
  else:
   a,b,f,x,y=pairs[pi];selected.extend(((a,f,x),(b,f,y)))
 physical=[]
 for a,f,x in selected:
  aa=map_mask(a,lb);ff=map_mask(f,ob);physical.append((aa,ff,R.feature(aa,ff)))
 # The last high row is constrained on physical low addresses 0..3,
 # so perform its completion after mapping back to physical coordinates.
 high=R.solve(physical,coeff,prefix=True)
 products=R.products_from(physical,high,A)
 assert len(products)<=choice['max_products'],len(products)
 new=A.Plan(plan.addresses,plan.batch,plan.brot,plan.low_bits,products,R.repair_pure(plan,products,A),[],plan.cache_masks,parity_scratch=0)
 assert independent_truth(new)==independent_truth(plan)
 return new,dict(algorithm='coded2_transform',feature_rank=rank,groups=report,matroid=tries,products=len(products),valid_prefix_algebra='PASS',transform_mode=choice['transform_mode'],transform_seed=choice.get('transform_seed',choice['seed']))
