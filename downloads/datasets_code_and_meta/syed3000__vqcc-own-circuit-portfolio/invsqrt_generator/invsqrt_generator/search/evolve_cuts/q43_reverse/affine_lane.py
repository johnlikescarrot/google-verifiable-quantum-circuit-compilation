"""Look for a carry-storage direction that can move through native CNOT gates during a workspace peak."""
from accum import *
import json
N=16384;one=(1<<N)-1
pairs=[e for e in json.loads((H/'data_pairs.json').read_text()) if 9372<e['i']<16000 or 25500<e['i']<27900]
ix=set(j for e in pairs for j in (e['i'],e['j']));sn={};ms={}
def see(i,o,q,b,rec,m,oo):
 if not 9370<i<28000:return
 ms[i]=m
 if i in ix:sn[i]=q.copy()
scan.run(N,664589,see)
def orth(cols):
 K=Basis();null=[]
 for j,x in enumerate(cols):
    s=K.sol(x)
    if s is None:K.add(x,j)
    else:null.append(sum(1<<k for k in s)^(1<<j))
 return null
def dot(x,y):return (x&y).bit_count()&1
def combine(xs,co):
 v=0
 while co:
    b=co&-co;v^=xs[b.bit_length()-1];co^=b
 return v
def state_rel(q,m):
 # include constant in index 43; it cannot vary, and its coefficient is ignored in testing the displacement.
 return [x&((1<<43)-1) for x in orth([x&m for x in q]+[m])]
hits=[]
for e in pairs:
 i,j=e['i'],e['j']
 if i+4>=j or j not in sn:continue
 active=ms[i]&ms[j];Nact=active.bit_count()
 if Nact<N//16:continue
 rstart=state_rel(sn[i],ms[i]);rstop=state_rel(sn[j],active)
 if not rstop:continue
 for clean in (True,False):
  # The cautious mode forbids disturbing HMR inputs. The other mode permits recording their induced measurement signs.
  M=[1<<z for z in range(43)];K=Basis()
  def forbid(x):K.add(x,0)
  for l in range(i,j):
    if l not in ms:continue
    o=ops[l];g=ms[l]&ms[i]
    if not g:continue
    gate=o.name;w=o.qs
    if gate=='CX':
       a,t=w
       if g==ms[i]:M[t]^=M[a]
       else:forbid(M[a])
    elif gate=='SWAP':
       a,b=w
       if g==ms[i]:M[a],M[b]=M[b],M[a]
       else:forbid(M[a]^M[b])
    elif gate=='CCX':
       a,b,t=w;forbid(M[a]);forbid(M[b])
    elif gate=='CSWAP':
       a,b,t=w;forbid(M[a]);forbid(M[t]^M[b])
    elif gate=='CCZ':
       for a in w:forbid(M[a])
    elif gate=='HMR':
       a=w[0]
       if clean or g!=ms[i]:forbid(M[a])
       else:M[a]=0
    elif gate=='Z_POW':forbid(M[w[0]])
    if len(K.src)==43:break
  # RREF nullspace of the equations in K.
  eq=[v for v,u in K.b.values()]
  V=orth([sum(dot(1<<k,p)<<l for l,p in enumerate(eq)) for k in range(43)])
  rs=[(r,combine(M,r)) for r in rstop]
  d=next(((d0,u,r) for d0 in V for u in [0] for r,rv in rs if dot(d0,rv)),None)
  if d is None:
      d=next(((d0^d1,u,r) for d0 in V for d1 in V for u in [0] for r,rv in rs if dot(d0^d1,rv)),None)
  if d:
      hit=dict(i=i,j=j,clean=clean,d=d,live_dim=len(V),r0=len(rstart),r1=len(rstop));hits.append(hit);print('new lane',hit,flush=True);break
(H/'affine_lane.json').write_text(json.dumps(hits))
print('checked',len(pairs),'real',len(hits),flush=True)
