"""Temporal Clifford phase synthesis over Z/4Z on fixed sampled inputs.
Lift parity dependencies rather than committing to a single S representation.
"""
import sys,numpy as np,json
sys.path.insert(0,'tools/vqcc-tools-main/scripts');import qhdl_bitsim as b
ops,head,xq,nq=b.load('inv.kmx');start=28294;anchor=28357;end=int(sys.argv[1]) if len(sys.argv)>1 else 29000
rng=np.random.default_rng(860);rows=np.unique(np.r_[np.arange(1,2049),rng.integers(1,b.MAX_X+1,4096)]);stride=((len(rows)+63)//64)*64;asint=lambda x:int.from_bytes(x.tobytes(),'little')
loc={start:list(range(nq))}
for i in range(start+1,end+1):
 o=ops[i-1]
 if o.code in (b.C_CCX,b.C_CX):loc[i]=[o.q[-1]]
 elif o.code in (b.C_X,b.C_HMR,b.C_R):loc[i]=[o.q[0]]
 elif o.code in (b.C_SWAP,b.C_CSWAP):loc[i]=list(o.q[-2:])
V={};T=0
for k,seed in enumerate([7,101,12345]):
 s=b.BitSim(ops,rows=rows,num_qubits=nq,x_qubits=xq,outcome=seed).run(stop=anchor);a=s._bit(2190).copy();assert s.act is None
 x,y,z=[s.q[j]&a for j in (18,24,22)];T|=asint((x&y)^(x&z)^(y&z))<<(k*stride);mask=asint(a)
 D={(start,-1,-1):mask}
 def snap(i,s):
  if s.act is not None or not np.array_equal(s._bit(2190),a):return
  q=[asint(v&a) for v in s.q]
  for j in loc[i]:
   D[i,j,-1]=q[j]
   for l in range(nq):
    if l!=j:D[i,min(j,l),max(j,l)]=q[j]&q[l]
 s=b.BitSim(ops,rows=rows,num_qubits=nq,x_qubits=xq,outcome=seed);s.run(stop=end+1,snaps=sorted(loc),on_snap=snap)
 if k==0:V=D
 else:V={q:v|(D[q]<<(k*stride)) for q,v in V.items() if q in D}
 print('seed',seed,'columns',len(V),flush=True)
# Columns: S (binary wire), Z/CZ (even). Add parity pivots and even residuals.
odd={};even={};names=[]
def sub(a,b):
 l,h,c,d=a;L,H,C,D=b
 return l^L,h^H^((~l)&L),c^C,d^D^((~c)&C)
def add_even(h,c,d):
 while h:
  k=h.bit_length()-1
  if k not in even:even[k]=(h,c,d);return
  v,l,m=even[k];h^=v;d^=m^(c&l);c^=l
for name,v in V.items():
 if name[2]!=-1:continue
 j=len(names);names.append(name);a=(v,0,1<<j,0)
 while a[0]:
  k=a[0].bit_length()-1
  if k not in odd:odd[k]=a;break
  a=sub(a,odd[k])
 if a[0]==0:add_even(a[1],a[2],a[3])
 # Twice any S column gives a Z correction.
 add_even(v,0,1<<j)
print('odd rank',len(odd),'lifted even rank',len(even),flush=True)
for name,v in V.items():
 if name[2]==-1:continue
 j=len(names);names.append(name);add_even(v,1<<j,0)
print('even rank',len(even),flush=True)
# Reduce target modulo the existing Clifford module, then test one 3T controlled-S column.
def residue(l,h):
 while l:
  k=l.bit_length()-1
  if k not in odd:return None
  L,H,_,_=odd[k];h^=H^((~l)&L);l^=L
 out=0
 while h:
  k=h.bit_length()-1
  if k not in even:out|=1<<k;h^=1<<k
  else:h^=even[k][0]
 return out
R=residue(T,0);print('target residue',None if R is None else R.bit_count(),flush=True)
match=[];done=0;parity=0
for name,v in V.items():
 if name[2]==-1:continue
 done+=1
 r=residue(v,0)
 if r is not None:
  parity+=1
  if r==R:match.append(name)
 if done%5000==0:print('tested',done,'parity-feasible',parity,'matches',len(match),flush=True)
print('matches',match[:20],flush=True)
json.dump({'rows':len(rows),'end':end,'odd_rank':len(odd),'even_rank':len(even),'tested':done,'parity_feasible':parity,'matches':match},open('t_three.json','w'))
if match:
 name=match[0];v=V[name];a=(T^v,(~T)&v,0,0)
 while a[0]:
  k=a[0].bit_length()-1
  if k not in odd:break
  a=sub(a,odd[k])
 l,h,c,d=a
 if not l:
  while h:
   k=h.bit_length()-1
   if k not in even:break
   vv,C,D=even[k];h^=vv;d^=D^((~c)&C);c^=C
 assert not l and not h
 d^=c;hit=[]
 for j,n in enumerate(names):
  u=((c>>j)&1)+2*((d>>j)&1)
  if u:hit.append([*n,u])
 lo=v;hi=0
 for i,j,k,u in hit:
  v=V[i,j,k]
  if k!=-1:
   if u&1:hi^=v
  else:
   if u&1:hi^=lo&v;lo^=v
   if u&2:hi^=v
 assert lo==T and hi==0
 json.dump({'product':name,'corrections':hit},open('t_three_candidate.json','w'));print('candidate gates',len(hit),flush=True)
