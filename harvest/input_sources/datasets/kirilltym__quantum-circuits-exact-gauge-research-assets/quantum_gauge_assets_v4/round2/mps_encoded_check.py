"""MPS packed basis trajectories of the actual published J5 loaders.
All valid addresses; zero/arbitrary XOR targets; two measurement streams.
The complete unchanged native verifier is separate.
"""
import os
os.environ['OMP_NUM_THREADS']='1'
import torch,numpy as np,json,re,time
from pathlib import Path
from collections import Counter
torch.set_num_threads(1);assert torch.backends.mps.is_available();t=time.monotonic();dev='mps';root=Path(__file__).resolve().parent;MASK=(1<<63)-1
with np.load(root/'source_factor.npz') as z:words=torch.from_numpy(z['angle_words'].copy()).to(dev,dtype=torch.int64)&255
A,columns=words.shape;N=A*8;W=(N+62)//63
ids=torch.arange(W*63,device=dev,dtype=torch.int64).reshape(W,63);addr=ids%A;cases=ids//A;weights=torch.ones(63,device=dev,dtype=torch.int64)<<torch.arange(63,device=dev,dtype=torch.int64)
def pack(bits):return (bits*weights).sum(-1)
sel=torch.stack([pack((addr>>j)&1) for j in range(11)])
raw=torch.stack([((addr*113+cases*9176+j*713)&127) for j in range(5)])
target=(raw&63)|((raw&64)*3)
target=torch.where((cases%4)[None]==0,0,target)
target=torch.where((cases%4)[None]==1,255,target)
assert bool((((target>>7)&1)==((target>>6)&1)).all().item())
target_bits=torch.stack([pack((target[j]>>b)&1) for j in range(5) for b in range(8)])
stream=pack((cases>>2)&1);lanes=torch.arange(W,device=dev,dtype=torch.int64)
FULL=torch.full((W,),MASK,device=dev,dtype=torch.int64)
payload=json.loads((root/'angle_kmxs.json').read_text());records=[]
for k in range(15):
 text=payload['angle_k_'+str(k)];lines=text.splitlines();q=torch.zeros((128,W),device=dev,dtype=torch.int64);q[:11]=sel;q[11:51]=target_bits;bits={};phase=torch.zeros(W,device=dev,dtype=torch.int64);ordinal=0;ops=[]
 for line in lines:
  a=line.split()
  if not a or a[0] in ['APPEND_TO_REGISTER','REGISTER','INFO_TAG']:continue
  op=a[0];qs=[int(x[1:]) for x in a[1:] if re.fullmatch(r'q\d+',x)];cond=a[a.index('if')+1:] if 'if' in a else [];ops.append((op,qs,cond,a))
 i=0
 while i<len(ops):
  op,qs,cond,a=ops[i]
  active=FULL if not cond else FULL.clone()
  for b in cond:active&=bits[b]
  if op=='CX' and not cond:
   control=qs[0];targets=[qs[1]];i+=1
   while i<len(ops) and ops[i][0]=='CX' and not ops[i][2] and ops[i][1][0]==control:
    targets.append(ops[i][1][1]);i+=1
   targets=[v for v,n in Counter(targets).items() if n%2]
   if targets:
    tt=torch.tensor(targets,device=dev);q[tt]^=q[control][None,:]
   continue
  if op=='R':
   assert not (q[qs[0]]&active).any().item(),(k,'reset of dirty qubit',qs[0])
   q[qs[0]]&=~active
  elif op=='X':q[qs[0]]^=active
  elif op=='CX':q[qs[1]]^=q[qs[0]]&active
  elif op=='CCX':q[qs[2]]^=q[qs[0]]&q[qs[1]]&active
  elif op=='HMR':
   ordinal+=1;draw=lanes*6364136223846793005+((ordinal*1442695040888963407)&MASK);draw^=draw>>17;draw^=draw<<23;draw^=draw>>13;draw&=MASK;draw&=stream
   b=next(x for x in a[1:] if re.fullmatch(r'b\d+',x));bits[b]=draw;phase^=q[qs[0]]&draw;q[qs[0]]=0
  elif op=='CZ':phase^=q[qs[0]]&q[qs[1]]&active
  else:raise ValueError((op,a))
  i+=1
 delta=words[:,k*5:k*5+5]^(words[:,(k-1)*5:k*5] if k else torch.zeros_like(words[:,:5]))
 expected=target^delta[addr.reshape(-1)].reshape(W,63,5).permute(2,0,1)
 expected_bits=torch.stack([pack((expected[j]>>b)&1) for j in range(5) for b in range(8)])
 assert torch.equal(q[:11],sel),(k,'address')
 assert torch.equal(q[11:51],expected_bits),(k,'XOR output')
 assert not q[51:].any().item(),(k,'scratch')
 assert not phase.any().item(),(k,'phase')
 records.append({'batch':k,'status':'PASS','addresses':A,'cases_per_address':8});print('PASS',k,flush=True)
torch.mps.synchronize();report={'device':'mps','status':'PASS','scope':'Actual Heliosli V12 encoded-word gate streams; all1220 addresses, four sign-copy target patterns and two HMR streams. Restricted encoded domain bit7==bit6; NOT arbitrary dirty-target XOR certification. Full native official verification is separate.','basis_trajectories':N*15,'batches':records,'seconds':time.monotonic()-t};(root/'mps_encoded_qrom_check.json').write_text(json.dumps(report,indent=2));print(json.dumps(report),flush=True)
