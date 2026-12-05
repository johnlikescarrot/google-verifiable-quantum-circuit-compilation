#!/usr/bin/env python3
import re,json,hashlib
from collections import Counter
P='/home/user/work/out/research/inv24_products_sample.kmx'
X=list(range(24,48));S=list(range(861,873));Z=list(range(840,861))+[877,878,879]
inputs=X+S
# ANF simulator; all touched wires begin as independent bits.
def mul(a,b):
 o=set()
 for x in a:
  for y in b:
   m=x|y
   if m in o:o.remove(m)
   else:o.add(m)
 return o
raw=open(P,'rb').read();lines=raw.decode().splitlines();qs=set();ops=[]
for l in lines:
 f=l.split()
 if f and f[0] in {'CX','CCX'}:
  a=[int(x[1:]) for x in f[1:] if re.fullmatch(r'q\d+',x)];qs.update(a);ops.append((f[0],a,l.strip()))
assert len(ops)==11630 and sum(g=='CCX' for g,_,_ in ops)==70
assert qs==set(inputs+Z),(sorted(qs-set(inputs+Z)),sorted(set(inputs+Z)-qs))
ix={q:i for i,q in enumerate(sorted(qs))};anf={q:{1<<ix[q]} for q in qs};max_control_deg=1;control_support=True;bad=[];target_reused=set();ccx_targets=set();ccx_controls=set()
# Forward symbolic proof and record the linear forms at every Toffoli.
ccx=[]
for g,a,line in ops:
 if g=='CX':anf[a[1]]^=anf[a[0]]
 else:
  l,r,t=a;L,R=anf[l],anf[r];dl=max(m.bit_count() for m in L);dr=max(m.bit_count() for m in R);max_control_deg=max(max_control_deg,dl,dr)
  allowed=set(inputs)
  okL=all(m.bit_count()==1 and next((q for q in qs if 1<<ix[q]==m),None) in allowed for m in L)
  okR=all(m.bit_count()==1 and next((q for q in qs if 1<<ix[q]==m),None) in allowed for m in R)
  cross=(all(next(q for q in inputs if q in X and m>>ix[q]&1) is not None for m in []) if False else True)
  if not(okL and okR):bad.append((line,dl,dr))
  # products can have each factor spanning a register only; verify each pair crosses X and S
  def support(form):return {q for q in inputs if any(m>>ix[q]&1 for m in form)}
  sl,sr=support(L),support(R)
  if not ((sl<=set(X) and sr<=set(S)) or (sl<=set(S) and sr<=set(X))):control_support=False
  ccx.append((L.copy(),R.copy(),t,line));ccx_controls.update((l,r));ccx_targets.add(t)
  anf[t]^=mul(L,R)
for q in inputs:assert anf[q]=={1<<ix[q]},('input changed',q)
for q in Z:
 d=anf[q]^{1<<ix[q]}
 assert all(m.bit_count() in (1,2) for m in d),('non-bilinear output',q,Counter(m.bit_count() for m in d))
 for m in d:
  if m.bit_count()==1: continue
  sx=sum(1 for a in X if m>>ix[a]&1);ss=sum(1 for a in S if m>>ix[a]&1)
  assert sx==ss==1,('not cross',q,m,[v for v in qs if m>>ix[v]&1])
# Derive rank-one terms using the reverse CNOT influence map for the output register.
M={q:(1<<Z.index(q) if q in Z else 0) for q in qs};terms=[];j=len(ccx)-1
for g,a,line in reversed(ops):
 if g=='CX':M[a[0]]^=M[a[1]]
 elif g=='CCX':
  L,R,t,desc=ccx[j];j-=1;w=M[t]
  assert w and w < (1<<24),('product target has no output influence',desc,w)
  # encode linear forms in source register coordinates.
  def mask(form,reg):return sum(1<<i for i,q in enumerate(reg) if any(m>>ix[q]&1 for m in form))
  lx,ls=mask(L,X),mask(L,S);rx,rs=mask(R,X),mask(R,S)
  if not lx: lx,ls,rx,rs=rx,rs,lx,ls
  assert lx and rs and not ls and not rx
  terms.append((lx,rs,w,desc))
assert j==-1
# Combine duplicate products (linear factors commute; outputs xor).
combined={}
for a,b,w,_ in terms:
 key=tuple(sorted((a,b)))
 combined[key]=combined.get(key,0)^w
assert all(w for w in combined.values())
print('sha256',hashlib.sha256(raw).hexdigest())
print('qubits',len(qs),'input/output interface',len(X),len(S),len(Z))
print('inputs preserved',True,'bilinear cross map',True,'all controls linear',not bad,'control-cross-only',control_support)
print('CCX',len(ccx),'unique product pairs',len(combined),'max control degree',max_control_deg,'targets reused as controls',sorted(ccx_targets&ccx_controls))
print('output control decomposition rank',len(combined))
result={'source_sha256':hashlib.sha256(raw).hexdigest(),'x':X,'s':S,'z':Z,'inputs_preserved':True,'bilinear_cross_only':True,'toffoli_count':70,'rank_one_terms':len(combined),'terms':[{'x':a,'s':b,'z':w} for (a,b),w in sorted(combined.items())]}
open('/home/user/work/out/research/inv24_products_tensor.json','w').write(json.dumps(result,indent=2)+'\n')
