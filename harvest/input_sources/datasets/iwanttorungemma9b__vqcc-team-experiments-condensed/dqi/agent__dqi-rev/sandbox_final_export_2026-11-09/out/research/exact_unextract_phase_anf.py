"""Exact ANF degree of one reverse HMR value over the prior product outputs.

Represent all 2^24 assignments to the S64/S65 product-output bits as packed
uint64 truth tables. Hold all other local interface wires and intermediate HMR
outcomes fixed. Simulate the classical value part of the streamed subcircuit,
then apply the Boolean Möbius transform to recover the exact ANF.
"""
from __future__ import annotations
import json,lzma,re,random
from pathlib import Path
import numpy as np
SRC=Path('/home/user/work/bundle/dqi_sections/unextract.kmx.xz')
START,STOP=492793,517870
TARGET=780
N=1<<24; NW=N//64
QRE=re.compile(r'\bq(\d+)\b');BRE=re.compile(r'\bb(\d+)\b')
ops=[];stack=[];used=set();unknown=[]
with lzma.open(SRC,'rt') as f:
 for n,line in enumerate(f,1):
  if n<=START:continue
  if n>=STOP:break
  p=line.split();op=p[0] if p else '';qs=[int(x) for x in QRE.findall(line)];bs=[int(x) for x in BRE.findall(line)]
  if op=='PUSH_CONDITION':
   if bs:stack.append(bs[-1]);used.add(bs[-1])
   continue
  if op=='POP_CONDITION':
   if stack:stack.pop()
   continue
  if op in ('CX','CCX','SWAP','CSWAP','HMR','R','X'):
   cond=tuple(stack);used.update(cond)
   if op=='HMR':
    if not qs or not bs:unknown.append((n,line.rstrip()))
    else:used.add(bs[-1]);ops.append((op,qs[0],bs[-1],cond))
   elif op in ('R','X'):ops.append((op,qs[0],cond))
   else:ops.append((op,*qs,cond))
  elif op not in ('CZ','CCZ','Z','INFO_TAG',''):
   unknown.append((n,line.rstrip()))
assert not unknown,unknown[:10]
assert not stack

def variable(i):
 if i<6:
  word=sum(1<<p for p in range(64) if (p>>i)&1)
  return np.full(NW,np.uint64(word),dtype=np.uint64)
 chunk=1<<(i-6)
 pattern=np.concatenate((np.zeros(chunk,dtype=np.uint64),np.full(chunk,np.uint64(0xffffffffffffffff),dtype=np.uint64)))
 return np.tile(pattern,NW//len(pattern))
ONES=np.full(NW,np.uint64(0xffffffffffffffff),dtype=np.uint64)
rng=random.Random(0xD0A5E)
q={}
for qi in {z for op in ops for z in op[1:] if isinstance(z,int) and 0<=z<892}:
 q[qi]=rng.randrange(2)
for i,qi in enumerate(range(768,792)):q[qi]=variable(i)
measurement_outcomes=[rng.randrange(2) for op in ops if op[0]=='HMR']
bits={};mi=0

def truth_xor(dst,src):
 if isinstance(src,int):
  if src:
   if isinstance(dst,int):return dst^1
   np.bitwise_xor(dst,ONES,out=dst)
  return dst
 if isinstance(dst,int):
  out=src.copy()
  if dst:np.bitwise_xor(out,ONES,out=out)
  return out
 np.bitwise_xor(dst,src,out=dst);return dst

def truth_and(a,b):
 if isinstance(a,int):return 0 if a==0 else b
 if isinstance(b,int):return 0 if b==0 else a
 return np.bitwise_and(a,b)

for op in ops:
 kind=op[0]
 if kind=='HMR':
  _,a,bit,cond=op
  bits[bit]=measurement_outcomes[mi];mi+=1
  q[a]=0
 elif kind=='R':
  _,a,cond=op
  if all(bits.get(b,0) for b in cond):q[a]=0
 elif kind=='X':
  _,a,cond=op
  if all(bits.get(b,0) for b in cond):q[a]=truth_xor(q[a],1)
 elif kind=='CX':
  _,a,b,cond=op
  if all(bits.get(z,0) for z in cond):q[b]=truth_xor(q[b],q[a])
 elif kind=='CCX':
  _,a,b,t,cond=op
  if all(bits.get(z,0) for z in cond):q[t]=truth_xor(q[t],truth_and(q[a],q[b]))
 elif kind=='SWAP':
  _,a,b,cond=op
  if all(bits.get(z,0) for z in cond):q[a],q[b]=q[b],q[a]
 elif kind=='CSWAP':
  _,c,a,b,cond=op
  if all(bits.get(z,0) for z in cond):
   cv=q[c]
   if isinstance(cv,int):
    if cv:q[a],q[b]=q[b],q[a]
   else:
    av,bv=q[a],q[b]
    diff=truth_xor(av,bv)
    if isinstance(diff,int):
     if diff:np.bitwise_xor(cv,ONES,out=cv)
     diff=cv
    else:np.bitwise_and(diff,cv,out=diff)
    q[a]=truth_xor(av,diff);q[b]=truth_xor(bv,diff)

value=q[TARGET]
if isinstance(value,int):
 truth=np.full(NW,np.uint64(0xffffffffffffffff if value else 0),dtype=np.uint64)
else:truth=value
coeff=np.unpackbits(truth.view(np.uint8),bitorder='little')
# Möbius transform from truth-table values to ANF coefficients.
coeff=coeff.reshape((2,)*24)
for i in range(24):
 axis=23-i
 lo=[slice(None)]*24;hi=[slice(None)]*24
 lo[axis]=0;hi[axis]=1
 coeff[tuple(hi)] ^= coeff[tuple(lo)]
coeff=coeff.reshape(-1)
# Inspect nonzero coefficients in chunks; popcount by byte lookup keeps memory bounded.
pop8=np.array([int(i).bit_count() for i in range(256)],dtype=np.uint8)
maxdeg=-1;nonzero=0;degree_counts={}
CHUNK=1<<20
for start in range(0,N,CHUNK):
 vals=coeff[start:start+CHUNK]
 idx=np.flatnonzero(vals).astype(np.uint32)+start
 nonzero+=len(idx)
 if len(idx):
  w=(pop8[idx&255]+pop8[(idx>>8)&255]+pop8[(idx>>16)&255]).astype(np.uint8)
  # The highest byte is only 8 bits here because n=24.
  w+=pop8[(idx>>24)&255]
  maxdeg=max(maxdeg,int(w.max()))
  bc=np.bincount(w,minlength=25)
  for d,c in enumerate(bc):degree_counts[d]=degree_counts.get(d,0)+int(c)
assert mi==len(measurement_outcomes)
result={'range':[START,STOP],'simulated_ops':len(ops),'target_hmr_qubit':TARGET,'product_output_variables':list(range(768,792)),'other_local_wires_fixed_seed':'0xD0A5E','intermediate_hmr_outcomes_fixed_seed':'0xD0A5E','exact_anf_max_degree':maxdeg,'nonzero_anf_coefficients':nonzero,'degree_counts':{str(k):v for k,v in sorted(degree_counts.items()) if v},'scope':'exact function of the 24 product-output bits at the subcircuit interface, for fixed other local wires and fixed HMR branch outcomes; not a reachable-state proof'}
out=Path(__file__).with_name('exact_unextract_phase_anf.json')
out.write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))
