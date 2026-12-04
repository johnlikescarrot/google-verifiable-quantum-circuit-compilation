import sys,json,itertools,collections,time
from pathlib import Path
sys.dont_write_bytecode=True
import kickmix as km
sys.modules['circ']=km
root=Path('bundle/dqi_lean_v3/lean_v3_source/parent/parent/parent/parent/packet/blocks/dqi/carry-q26-892/source/playbook/kit/decoder').resolve();sys.path[:0]=[str(root),str(root.parent)]
from exp.arithmetic.field import tensor,_solve_output_vectors,inverse_columns,apply
f=km.GF2Field(12);LOW=(1<<893)-1
standard=[m for m,v in tensor(12)]
def solve(rows,n):
 basis={}
 for a,b in rows:
  while a:
   p=a.bit_length()-1
   if p in basis:a^=basis[p][0];b^=basis[p][1]
   else:basis[p]=(a,b);break
  if not a and b:raise ValueError('inconsistent')
 out=[0]*n
 for p,(a,b)in sorted(basis.items()):
  for j in range(p):
   if a>>j&1:b^=out[j]
  out[p]=b
 return out,len(basis)
def span(forms):
 basis={}
 for j,x in enumerate(forms):
  tag=1<<j
  while x:
   p=x.bit_length()-1
   if p in basis:x^=basis[p][0];tag^=basis[p][1]
   else:basis[p]=(x,tag);break
 return basis
def express(x,basis):
 out=0
 while x:
  p=x.bit_length()-1
  if p not in basis:raise ValueError('not in span')
  y,t=basis[p];x^=y;out^=t
 return out
def scale(forms,c):
 return [sum([])for _ in []]if False else [__import__('functools').reduce(int.__xor__,(x for j,x in enumerate(forms)if f.mul(1<<j,c)>>i&1),0)for i in range(12)]
def add(a,b):return[x^y for x,y in zip(a,b)]
def want(a,b):return f.mul(a&4095,b&4095)|((f.mul(a&4095,b>>12)^f.mul(a>>12,b&4095))<<12)
def parse(s):
 p=s.split();return p[0],[int(v[1:])for v in p[1:]if v.startswith('q')]
def analyze(data):
 lines=data.splitlines();q=[1<<(i+1)for i in range(892)];terms=[];cliff=[]
 for s in lines:
  op,ix=parse(s)
  if op=='INFO_TAG':continue
  if op=='CCX':
   a,b=q[ix[0]],q[ix[1]]
   if (a|b)&~LOW:raise ValueError('nonlinear controls')
   q[ix[2]]^=1<<(893+len(terms));terms.append((a,b))
  elif op=='CX':q[ix[1]]^=q[ix[0]];cliff.append((op,ix))
  elif op=='SWAP':q[ix[0]],q[ix[1]]=q[ix[1]],q[ix[0]];cliff.append((op,ix))
  elif op=='X':q[ix[0]]^=1;cliff.append((op,ix))
  else:raise ValueError(op)
 assert len(terms)==126
 # Pull every nonlinear contribution back through the final Clifford frame.
 for op,ix in reversed(cliff):
  if op=='CX':q[ix[1]]^=q[ix[0]]
  elif op=='SWAP':q[ix[0]],q[ix[1]]=q[ix[1]],q[ix[0]]
  elif op=='X':q[ix[0]]^=1
 for i,x in enumerate(q):assert x&LOW==1<<(i+1)
 outs=[sum(((v>>(893+j))&1)<<i for i,v in enumerate(q))for j in range(126)]
 field=[]
 for j in range(3):
  a,arank=solve([(m,terms[j*42+i][0])for i,m in enumerate(standard)],12)
  b,brank=solve([(m,terms[j*42+i][1])for i,m in enumerate(standard)],12)
  assert arank==brank==12
  field.append([a,b])
 for orientations in itertools.product(range(2),repeat=3):
  oriented=[v[::-1]if o else v for o,v in zip(orientations,field)]
  for order in itertools.permutations(range(3)):
   zero,one,two=[oriented[i]for i in order]
   A0,B0=zero;A1,B1=add(one[0],A0),add(one[1],B0)
   if not ((add(A0,scale(A1,2))==two[0] and add(B0,scale(B1,2))==two[1]) or (A1==two[0] and B1==two[1])):continue
   A=A0+A1;B=B0+B1;sa=span(A);sb=span(B)
   if len(sa)!=24 or len(sb)!=24:continue
   avar=set(i for i in range(892)if any(x>>(i+1)&1 for x in A));bvar=set(i for i in range(892)if any(x>>(i+1)&1 for x in B))
   if len(avar)!=24 or len(bvar)!=24 or avar&bvar:continue
   source=avar|bvar;source_mask=sum(1<<i for i in source)
   if any(x&source_mask for x in outs):continue
   try:canonical=[(express(a,sa),express(b,sb),v)for(a,b),v in zip(terms,outs)]
   except ValueError:continue
   target=[]
   for i in range(24):
    for j in range(24):
     v=0
     for a,b,w in canonical:
      if(a>>i)&(b>>j)&1:v^=w
     target.append((want(1<<i,1<<j),v))
   try:columns,rank=solve(target,24)
   except ValueError:continue
   if rank!=24:continue
   for x,v in target:assert apply(columns,x)==v
   return dict(A=A,B=B,sourceA=sorted(avar),sourceB=sorted(bvar),output_columns=columns,orientations=orientations,order=order,proof_basis_pairs=576,original_T=126,new_T=99,clifford_count=len(cliff))
 raise ValueError('no dual12 interface')
