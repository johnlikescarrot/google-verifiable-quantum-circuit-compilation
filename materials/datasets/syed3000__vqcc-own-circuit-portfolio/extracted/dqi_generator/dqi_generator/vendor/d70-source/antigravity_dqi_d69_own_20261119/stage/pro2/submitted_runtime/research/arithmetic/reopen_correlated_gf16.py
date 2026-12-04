# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Own exact rank12 derivation for the GF16 correlatedproduct pair."""
from pathlib import Path
import json,itertools,random
import reopen_correlated_gf8 as G

def mul(a,b):
 r=0
 while b:
  if b&1:r^=a
  b>>=1;a<<=1
  if a&16:a^=19
 return r

def matrixrank(v):return len(G.basis([(v>>(4*i))&15 for i in range(4)]))

def main():
 slices=[0]*8
 for i,j in itertools.product(range(4),repeat=2):
  out=mul(1<<i,1<<j)|(mul(1<<i,mul(1<<j,1<<j))<<4)
  for bit in range(8):slices[bit]|=((out>>bit)&1)<<(4*i+j)
 W=G.basis(slices);assert len(W)==8
 values=[0]
 for sl in W.values():values +=[v^sl for v in values]
 hist={}
 for v in values[1:]:r=matrixrank(v);hist[r]=hist.get(r,0)+1
 assert min(hist)==3
 ones={}
 for a,b in itertools.product(range(1,16),repeat=2):
  v=sum(((a>>i)&1)*((b>>j)&1)<<(4*i+j) for i,j in itertools.product(range(4),repeat=2));coset=G.reduce(v,W)
  assert coset and coset not in ones;ones[coset]=(a,b,v)
 rng=random.Random(1);selected=None
 for trial in range(10000):
  Q=G.basis(rng.sample(list(ones),4))
  if len(Q)!=4:continue
  span=[0]
  for v in Q.values():span +=[x^v for x in span]
  members=[ones[v] for v in span if v in ones];basis=[];current={}
  for item in members:
   if G.reduce(item[2],current):basis.append(item);current=G.basis([x[2] for x in basis])
  if len(basis)==12 and all(G.reduce(s,current)==0 for s in slices):selected=basis;break
 assert selected
 weights=[0]*12
 for bit,s in enumerate(slices):
  coeff=G.solve(s,[x[2] for x in selected]);assert coeff is not None
  for j in range(12):weights[j]|=((coeff>>j)&1)<<bit
 terms=[(a,b,w) for (a,b,_),w in zip(selected,weights)]
 for a,b in itertools.product(range(16),repeat=2):
  out=0
  for l,r,w in terms:
   if (l&a).bit_count()&1 and (r&b).bit_count()&1:out^=w
  assert out==mul(a,b)|(mul(a,mul(b,b))<<4)
 report=dict(copyright=Path(__file__).read_text().splitlines()[0][2:],classification='EXACT_RANK12_GF16_CORRELATED_PAIR',field_polynomial=19,output='low4=ab;high4=ab^2',rank=12,output_slice_dimension=8,nonzero_slice_matrix_rank_histogram=hist,rankone_cosets=225,search_trials=trial+1,terms=terms,exact_input_checks=256,lower_bound='Aminimalrterm decomposition hasrindependent rankonegenerators. Thequotientby8dimoutputslices hasdimensionr-8. Sliceminrank3 forcesrankoneimagesdistinctnonzero. Thusr<=11 wouldallowatmost2^(r-8)-1<=7rankonegenerators, contradictingr>=8.',limitations=['Binaryseparatedbilinearrankonly; no fullGF24or decoderclaim inthisreceipt.'])
 Path(__file__).with_suffix('.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
if __name__=='__main__':main()
