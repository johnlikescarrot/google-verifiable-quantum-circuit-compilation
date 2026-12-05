# SPDX-License-Identifier: Apache-2.0
"""General grouped nullspace compiler for the three own circuit families."""
import round23_synthesis as R
import round23_parity as MP

def context(coeff,groups):
 result=[]
 for g in groups:
  rows=[sum(R.compress(coeff[(h<<4)|m]if(h<<4)|m<len(coeff)else 0)<<(35*i)for i,m in enumerate(g))for h in range(1,76)]
  result.append((g,R.null(rows,35*len(g))))
 return result

def prepare(coeff,choice,ctx=None):
 lows=[];report=[];target=0
 for (g,ns),masks in zip(context(coeff,choice['groups'])if ctx is None else ctx,choice['relation_masks']):
  rels=[]
  for mask in masks:
   v=0
   for j in R.bits(int(mask,16)if isinstance(mask,str)else mask):v^=ns[j]
   rels.append(v)
  assert len(R.basis(rels))==len(rels)
  dim=35*len(g)-len(rels);target+=dim;report.append(dict(group=g,features=dim,relations=len(rels)))
  for local in range(1,1<<len(g)):
   low=sum(1<<(m-1)for i,m in enumerate(g)if local>>i&1);cs=[]
   for r in rels:
    v=0
    for i in R.bits(local):v^=r>>(35*i)&((1<<35)-1)
    cs.append(v)
   lows.append((low,cs,R.null(cs,35)))
 return lows,target,report

def compile_plan(plan,coeff,choice,A,independent_truth):
 lows,target,report=prepare(coeff,choice)
 features=[(a,f,R.feature(a,f))for a,c,ns in lows for f in ns];fs=[v for a,f,v in features]
 assert len(R.basis(fs))==target
 pairs=R.candidates(lows,seed=choice['seed'],extra=-1);result=None;tries=[]
 for attempt in range(5):
  result,stats=MP.select([(p[3],p[4])for p in pairs],fs,choice['seed']+attempt*1000000,allow_singles=target%2,extract=True);tries.append(stats)
  if result is not None:break
 assert result is not None,tries
 selected=[]
 for pi,si in result:
  if pi is None:selected.append(features[si])
  else:
   a,b,f,x,y=pairs[pi];selected.extend(((a,f,x),(b,f,y)))
 high=R.solve(selected,coeff,prefix=True);products=R.products_from(selected,high,A)
 assert len(products)<=choice['max_products'],len(products)
 new=A.Plan(plan.addresses,plan.batch,plan.brot,plan.low_bits,products,R.repair_pure(plan,products,A),[],plan.cache_masks,parity_scratch=0)
 assert independent_truth(new)==independent_truth(plan)
 return new,dict(algorithm='round29_space',feature_rank=target,groups=report,matroid=tries,products=len(products),valid_prefix_algebra='PASS')
