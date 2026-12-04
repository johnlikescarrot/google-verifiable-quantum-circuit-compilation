"""Packed all-input computational-basis trajectories, including HMR phase feed-forward.
This is a GPU comparison of two circuits, not the official quantum verifier.
"""
import os
os.environ['OMP_NUM_THREADS']='1';os.environ['VECLIB_MAXIMUM_THREADS']='1'
import torch,time,json,re
from pathlib import Path
torch.set_num_threads(1);assert torch.backends.mps.is_available()
N=3133452;MASK=(1<<63)-1;W=(N+62)//63;t0=time.monotonic()
xs=torch.arange(1,W*63+1,device='mps',dtype=torch.int64).reshape(W,63)
weights=torch.ones(63,device='mps',dtype=torch.int64)<<torch.arange(63,device='mps',dtype=torch.int64)
inputs=torch.stack([((((xs>>j)&1)*weights).sum(dim=1)) for j in range(22)])
lanes=torch.arange(W,device='mps',dtype=torch.int64)
def simulate(path,stream,observe=None):
 lines=Path(path).read_text().splitlines();maxq=max(int(q) for l in lines if not l.startswith('INFO_TAG') for q in re.findall(r'\bq(\d+)\b',l))
 q=torch.zeros((maxq+1,W),device='mps',dtype=torch.int64);q[:22]=inputs
 bits={};active=torch.full((W,),MASK,device='mps',dtype=torch.int64);stack=[];parity=torch.zeros_like(active);rotations=[];ordinal=0
 def pred(ts):
  out=torch.full_like(active,MASK)
  for tok in ts:
   if tok in ['if','and','&']:continue
   neg=tok.startswith('!');name=tok[1:] if neg else tok
   value=bits.get(name,0)
   out&=(value^MASK) if neg else value
  return out
 for line_number,line in enumerate(lines):
  a=line.split()
  if not a:continue
  op=a[0]
  if op in ['APPEND_TO_REGISTER','REGISTER','INFO_TAG']:continue
  if op=='PUSH_CONDITION':stack.append(active);active=active&pred(a[1:]);continue
  if op=='POP_CONDITION':active=stack.pop();continue
  act=active&pred(a[a.index('if')+1:]) if 'if' in a else active
  ids=[int(s[1:]) for s in a[1:] if re.fullmatch(r'q\d+',s)]
  if observe is not None:observe(line_number,line,op,ids,q,act)
  if op in ['BIT_STORE0','BIT_STORE1','BIT_INVERT']:
   for name in a[1:a.index('if') if 'if' in a else len(a)]:
    old=bits.get(name,0)
    bits[name]=old&(~act) if op=='BIT_STORE0' else (old|act if op=='BIT_STORE1' else old^act)
  elif op=='R':q[ids[0]]&=~act
  elif op=='HMR':
   ordinal+=1
   if stream==0:draw=torch.zeros_like(active)
   else:
    draw=lanes*6364136223846793005+((ordinal*1442695040888963407+stream*9176)&MASK)
    draw^=draw>>17;draw^=draw<<23;draw^=draw>>13;draw&=MASK
   name=next(s for s in a[1:] if re.fullmatch(r'b\d+',s));bits[name]=(bits.get(name,0)&(~act))|(draw&act)
   parity^=q[ids[0]]&draw&act;q[ids[0]]&=~act
  elif op=='X':q[ids[0]]^=act
  elif op=='CX':q[ids[1]]^=q[ids[0]]&act
  elif op=='CCX':q[ids[2]]^=q[ids[0]]&q[ids[1]]&act
  elif op in ['CSWAP','SWAP']:
   if op=='CSWAP':c,a,b=ids;mask=q[c]&act
   else:a,b=ids;mask=act
   swap=(q[a]^q[b])&mask;q[a]^=swap;q[b]^=swap
  elif op in ['Z','CZ','CCZ','NEG']:
   term=act.clone()
   for j in ids:term&=q[j]
   parity^=term
  elif op=='Z_POW':rotations.append((a[2],q[ids[0]].clone()&act))
  else:raise ValueError(line)
 assert not stack
 assert torch.equal(q[:22],inputs),'input not restored'
 assert not q[22:].any().item(),'dirty scratch'
 return parity,rotations

from fractions import Fraction
def phase_units(parity,rotations):
 out=torch.zeros((W,63),device='mps',dtype=torch.int64)
 bit=torch.arange(63,device='mps',dtype=torch.int64)
 out+=((parity[:,None]>>bit)&1)*(-9223372036854775808)
 for weight,values in rotations:
  amount=int(Fraction(weight)*(1<<63))&((1<<64)-1)
  if amount>=(1<<63):amount-=1<<64
  out+=((values[:,None]>>bit)&1)*amount
 return out
