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
def extract(data,expected=182):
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
 assert len(terms)==expected
 # Pull every nonlinear contribution back through the final Clifford frame.
 for op,ix in reversed(cliff):
  if op=='CX':q[ix[1]]^=q[ix[0]]
  elif op=='SWAP':q[ix[0]],q[ix[1]]=q[ix[1]],q[ix[0]]
  elif op=='X':q[ix[0]]^=1
 for i,x in enumerate(q):assert x&LOW==1<<(i+1)
 outs=[sum(((v>>(893+j))&1)<<i for i,v in enumerate(q))for j in range(expected)]
 return terms,outs,cliff
