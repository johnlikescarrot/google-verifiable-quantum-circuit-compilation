# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Own complete small tensor derivation for(a*b,a*b^2), independent of public code."""
from pathlib import Path
import json,itertools

def mul(a,b):
 r=0
 while b:
  if b&1:r^=a
  b>>=1;a<<=1
  if a&8:a^=11
 return r

def basis(vectors):
 rows={}
 for v in vectors:
  while v:
   p=v.bit_length()-1
   if p in rows:v^=rows[p]
   else:rows[p]=v;break
 return rows

def reduce(v,rows):
 for p in sorted(rows,reverse=True):
  if v>>p&1:v^=rows[p]
 return v

def solve(v,vectors):
 rows={}
 for i,x in enumerate(vectors):
  coordinate=1<<i
  while x:
   p=x.bit_length()-1
   if p in rows:x^=rows[p][0];coordinate^=rows[p][1]
   else:rows[p]=(x,coordinate);break
 coordinate=0
 while v:
  p=v.bit_length()-1
  if p not in rows:return None
  v^=rows[p][0];coordinate^=rows[p][1]
 return coordinate

def main():
 slices=[0]*6
 for i,j in itertools.product(range(3),repeat=2):
  first=mul(1<<i,1<<j);second=mul(1<<i,mul(1<<j,1<<j));value=first|(second<<3)
  for bit in range(6):slices[bit]|=((value>>bit)&1)<<(3*i+j)
 W=basis(slices);assert len(W)==6
 rankones=[(a,b,sum(((a>>i)&1)*((b>>j)&1)<<(3*i+j) for i,j in itertools.product(range(3),repeat=2))) for a,b in itertools.product(range(1,8),repeat=2)]
 inW=[x for x in rankones if reduce(x[2],W)==0]
 representatives=sorted({reduce(v,W) for v in range(512)});assert len(representatives)==8
 attempts=[];found=None
 for v in representatives[1:]:
  E=basis(slices+[v]);members=[x for x in rankones if reduce(x[2],E)==0]
  selected=[];current={}
  for item in members:
   if reduce(item[2],current):selected.append(item);current=basis([x[2] for x in selected])
  attempts.append(dict(extension_representative=v,rankone_count=len(members),rankone_span_dimension=len(current)))
  if len(current)==7 and found is None:
   outs=[0]*7
   for bit,sl in enumerate(slices):
    coeff=solve(sl,[x[2] for x in selected]);assert coeff is not None
    for k in range(7):outs[k]|=((coeff>>k)&1)<<bit
   found=[(a,b,o) for (a,b,_),o in zip(selected,outs)]
 assert found and not inW
 checks=0
 for a,b in itertools.product(range(8),repeat=2):
  answer=0
  for left,right,out in found:
   if ((left&a).bit_count()&1) and ((right&b).bit_count()&1):answer^=out
  assert answer==(mul(a,b)|(mul(a,mul(b,b))<<3));checks+=1
 report=dict(copyright=Path(__file__).read_text().splitlines()[0][2:],classification='EXACT_RANK7_CORRELATED_GF8_BINARY_BILINEAR_TENSOR',field_polynomial=11,output='low3bits=a*b; high3bits=a*b^2',slice_rank=6,rankone_members_of_output_slice_space=len(inW),rank_lower_bound='Rank6 would require six rankone slices spanning exactly the6dim output slice space, but that space contains no nonzero rankone matrix.',extensions=attempts,tensor_terms=[dict(left=a,right=b,output=o) for a,b,o in found],exact_all_inputs_checked=checks,rank=7,non_applicability='Generic homogeneousquery coefficients P=p0+s*p1 andp1 are independent. After output Frobenius, that map remains the independent shared-scalar module; no automatic7T substitution.',scope='Separated binarybilinear map with square as a public linear map; no claim about fullGF12/GF24 lift or circuit deployment.')
 Path(__file__).with_suffix('.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
if __name__=='__main__':main()
