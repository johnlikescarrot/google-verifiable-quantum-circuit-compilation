#!/usr/bin/env python3
import re, json, hashlib
from collections import Counter
P='/home/user/work/out/research/inv12_norm_sample.kmx'
X=list(range(840,846));Y=list(range(846,852));O=list(range(861,871))
def xor(a,b):return a^b
def mul(a,b):
 out=set()
 for u in a:
  for v in b:
   z=u|v
   if z in out:out.remove(z)
   else:out.add(z)
 return out
def rank(rows,n):
 rows=rows[:];p=0
 for c in range(n):
  z=next((i for i in range(p,len(rows)) if rows[i]>>c&1),None)
  if z is None:continue
  rows[p],rows[z]=rows[z],rows[p]
  for i in range(len(rows)):
   if i!=p and rows[i]>>c&1:rows[i]^=rows[p]
  p+=1
 return p
raw=open(P,'rb').read(); lines=raw.decode().splitlines(); qs=set();ops=[]
for line in lines:
 f=line.split()
 if f and f[0] in {'CX','CCX'}:
  a=[int(z[1:]) for z in f[1:] if re.fullmatch(r'q\d+',z)]; qs.update(a);ops.append((f[0],a))
assert sum(g=='CCX' for g,_ in ops)==15
inputs=X+Y; ix={q:i for i,q in enumerate(sorted(qs))}; f={q:{1<<ix[q]} for q in qs};bad=[]; products=[];used=set()
for g,a in ops:
 if g=='CX':f[a[1]]^=f[a[0]]
 else:
  l,r,t=a; A=f[l];B=f[r]
  a_side=all(m.bit_count()==1 and (m.bit_length()-1)<6 for m in A)
  b_side=all(m.bit_count()==1 and (m.bit_length()-1)>=6 for m in B)
  if not (a_side and b_side):bad.append((l,r,t,A,B))
  f[t]^=mul(A,B)
for q in inputs:assert f[q]=={1<<ix[q]},(q,f[q])
forms=[]
for q in O:
 d=f[q]^{1<<ix[q]}
 assert all(m.bit_count()==2 for m in d)
 assert all(((sum((m>>ix[q]&1) for q in X))==1 and (sum((m>>ix[q]&1) for q in Y))==1 and m.bit_count()==2) for m in d)
 coeff=0
 for m in d:
  aa=next(q for q in X if m>>ix[q]&1);bb=next(q for q in Y if m>>ix[q]&1)
  coeff|=1<<(X.index(aa)*6+Y.index(bb))
 forms.append(coeff)
print('source_sha256',hashlib.sha256(raw).hexdigest())
print('all inputs preserved',True,'cross-only bilinear controls',not bad,'bad_control_pairs',len(bad))
print('output wires',O,'output function span rank',rank(forms,36))
for n in range(1,11): print('prefix output span',n,rank(forms[:n],36))
print('per-output product terms',[v.bit_count() for v in forms])
print('nonlinear targets',sorted(set(a[2] for g,a in ops if g=='CCX')))
# Verify the intended output-space is six dimensions and compare to GF(64) multiply.
print('input-half sizes',len(X),len(Y),'Toffolis',sum(g=='CCX' for g,_ in ops))
# save exact coefficient tensor
json.dump({'source_sha256':hashlib.sha256(raw).hexdigest(),'x':X,'y':Y,'outputs':O,'bilinear_output_coefficients':[f'{z:09x}' for z in forms],'output_span_rank':rank(forms,36),'toffoli_count':15,'cross_only':not bad},open('/home/user/work/out/research/inv12_norm_tensor.json','w'),indent=2)
