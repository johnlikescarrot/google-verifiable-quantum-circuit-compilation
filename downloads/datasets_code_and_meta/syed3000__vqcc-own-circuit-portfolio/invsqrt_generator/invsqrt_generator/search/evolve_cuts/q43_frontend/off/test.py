"""Propagate single-gate deletions simultaneously, with identical classical HMR transcripts."""
from pathlib import Path
from fractions import Fraction
import sys,random,json
import numpy as np
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2];KIT=ROOT/'fusion3_reduced_anchor/kit_release/kit/pro5_src'
sys.path[:0]=[str(KIT),str(KIT/'own')]
from free_phase_scan import parse_kmx,samples
BASE=ROOT/'fusion43_cuts/phase_agent/invsqrt.kmx';OPS=parse_kmx(BASE)
PAID=('CCX','CCZ','CSWAP')
def prepare(n,seed,prior=None):
 rng=random.Random(seed)
 small=(1<<n)-1;bits={};stack=[small];gates=[];flags={};last={};changed={};inputs=samples(2*n,seed)[-n:]
 # Draw across the whole legal interval half the time.
 nr=np.random.default_rng(seed+17);inputs[:n//2]=nr.integers(1,3133453,size=n//2)
 corners=np.unique(np.clip(np.concatenate([np.arange(1,513),*[((1<<j)+np.arange(-12,13)) for j in range(1,22)]]),1,3133452))
 inputs[:n//3]=np.resize(corners,n//3)
 for i,o in enumerate(OPS):
  op=o.name;g=stack[-1] if o.cond is None else stack[-1]&bits.get(o.cond,0)
  if op in PAID and ((i<5156) or i>21360) and (prior is None or i in prior):
   pool={}; alltags=[k for k,d in last.items() if d>i-160]
   alltags+=list({b for j in range(i,min(i+200,len(OPS))) if (b:=OPS[j].cond) is not None and b in last})
   alltags += [150,191,192,193,14001,14002,14003,14004]
   for b in alltags:
    if b in bits and 0<bits[b]<small:pool[b]=bits[b]
   flags[i]=pool
  if op=='PUSH_CONDITION':stack.append(g)
  elif op=='POP_CONDITION':stack.pop()
  elif op=='HMR':
   b=o.bs[0];m=g&rng.getrandbits(n);bits[b]=(bits.get(b,0)&~g)|m;last[b]=i
   gates.append((i,op,o.qs,g,m));continue
  elif op.startswith('BIT_'):
   b=o.bs[0];v=bits.get(b,0);bits[b]=v^g if op=='BIT_INVERT' else v|g if op=='BIT_STORE1' else v&~g;last[b]=i
  elif op in ('X','CX','CCX','CSWAP','SWAP','NEG','Z','CZ','CCZ','Z_POW'):
   if g:
    angle=(o.exp*4) if op=='Z_POW' else 0
    fine=angle if not angle or angle.denominator==1 else None
    gates.append((i,op,o.qs,g,None if fine==None else int(fine)%8))
 return inputs,small,gates,flags

def propagate(inputs,small,gates,sites,split=False):
 n=len(inputs);tile=sum(1<<(j*n) for j in range(len(sites)+1));all1=small*tile
 q=[int.from_bytes(np.packbits((inputs>>j)&1,bitorder='little').tobytes(),'little')*tile if j<22 else 0 for j in range(43)]
 pos={i:j+1 for j,i in enumerate(sites)}
 lo=mid=hi=fine_err=0
 def difference(v):return v^((v&small)*tile)
 for i,kind,w,g,val in gates:
  g=g*tile
  if i in pos:g&=~(small<<(n*pos[i]))
  if kind=='X':q[w[0]]^=g
  elif kind=='CX':q[w[1]]^=g&q[w[0]]
  elif kind=='CCX':q[w[2]]^=g&q[w[0]]&q[w[1]]
  elif kind in ('SWAP','CSWAP'):
   j,k=w[-2:];delta=(q[j]^q[k])&g
   if kind=='CSWAP':delta&=q[w[0]]
   q[j]^=delta;q[k]^=delta
  elif kind=='HMR':
   j=w[0];hi^=(val*tile)&q[j];q[j]&=~g
  else:
   v=g
   for j in w:v&=q[j]
   if kind in ('Z','CZ','CCZ','NEG'):hi^=v
   elif val is None:fine_err|=difference(v)
   else:
    for j in range(3):
     if val>>j&1:
      if j==0:carry=lo&v;lo^=v;hi^=mid&carry;mid^=carry
      elif j==1:hi^=mid&v;mid^=v
      else:hi^=v
 data=fine_err|difference(lo)|difference(mid)
 for v in q:data|=difference(v)
 phase=difference(hi)
 if split:return {i:((data>>(n*j))&small,(phase>>(n*j))&small)for i,j in pos.items()}
 err=data|phase
 return {i:(err>>(n*j))&small for i,j in pos.items()}

def run(n,seed,prior=None):
 inputs,small,gates,flags=prepare(n,seed,prior=prior);res={}; sites=list(flags)
 for start in range(0,len(sites),64):
  subset=sites[start:start+64];errs=propagate(inputs,small,gates,subset)
  for i,err in errs.items():
   g=next(G for ii,_,_,G,_ in gates if ii==i) if any(ii==i for ii,*_ in gates) else 0
   if not g:continue
   if prior is not None:opts=prior[i]
   else:opts=[(None,1)]+[(b,f) for b in flags[i] for f in (0,1)]
   found=[]
   for b,f in opts:
    if b is not None and b not in flags[i]:continue
    mask=g&(small if b is None else flags[i][b] if f else ~flags[i][b])
    if mask.bit_count()<max(28,n//40) or err&mask:continue
    found.append((b,f))
   if found:res[i]=found
 print(n,'gates',len(sites),'eligible deletions',len(res),flush=True);return res
if __name__=='__main__':
 out=run(512,37291)
 if out:out=run(4096,82281,out)
 if out:out=run(16384,71221,out)
 print(out,flush=True);(HERE/'survivors.json').write_text(json.dumps(out))
