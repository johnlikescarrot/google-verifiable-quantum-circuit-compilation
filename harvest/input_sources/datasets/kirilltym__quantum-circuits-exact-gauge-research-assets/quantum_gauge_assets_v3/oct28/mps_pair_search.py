"""Exact pair minimization in O(B log B), parallel disjoint pairs on MPS.
Prior C-gauge: Kozykorpesh, mrmeows, Alex Chilton, Ahmed Ozer, Phuc Thai.
Our implementation replaces quadratic broadcast with sorted sign-flip prefix sums.
"""
import os
os.environ['OMP_NUM_THREADS']='1'
import torch,numpy as np,json,time,math,argparse
from pathlib import Path
torch.set_num_threads(1);assert torch.backends.mps.is_available();torch.manual_seed(261026)
ap=argparse.ArgumentParser();ap.add_argument('--batches',type=int,default=24);ap.add_argument('--trials',type=int,default=4);ap.add_argument('--sweeps',type=int,default=4);args=ap.parse_args();start=time.monotonic();root=Path(__file__).resolve().parent;dev='mps';p2=math.pi/2

def opt_pair(a,b): # arrays [...,rows]
 sa=torch.where(a!=0,a.sign(),b.sign());sb=torch.where(b!=0,b.sign(),-a.sign())
 knots=torch.remainder(torch.atan2(b,a),p2);knots=torch.where(knots>0,knots,torch.full_like(knots,p2));knots,order=knots.sort(-1)
 xzero=(sa*sb)<0
 da=torch.where(xzero,-2*sa*a,0.);db=torch.where(xzero,-2*sa*b,0.);dc=torch.where(~xzero,-2*sb*a,0.);dd=torch.where(~xzero,-2*sb*b,0.)
 coeff=[]
 for s,d in [(sa*a,da),(sa*b,db),(sb*a,dc),(sb*b,dd)]:
  init=s.sum(-1,keepdim=True);coeff.append(torch.cat([init,init+d.gather(-1,order).cumsum(-1)],-1))
 A,B,C,D=coeff;lo=torch.cat([torch.zeros_like(knots[...,:1]),knots],-1);hi=torch.cat([knots,torch.full_like(knots[...,:1],p2)],-1)
 cc=(A*A+D*D-B*B-C*C)/2;ss=A*B-C*D;stat=torch.atan2(ss,cc)/2+p2
 stat=torch.where((stat>=lo)&(stat<=hi),stat,lo)
 def objective(t):return (A*t.cos()+B*t.sin()).square()+(D*t.cos()-C*t.sin()).square()
 costs=torch.cat([objective(lo),objective(hi),objective(stat)],-1);angles=torch.cat([lo,hi,stat],-1)
 idx=costs.argmin(-1,keepdim=True);theta=angles.gather(-1,idx).squeeze(-1)
 # Guard float32 cancellation against false near-endpoint wins.
 old=a.abs().sum(-1).square()+b.abs().sum(-1).square();co=theta.cos()[...,None];si=theta.sin()[...,None]
 new=(a*co+b*si).abs().sum(-1).square()+(b*co-a*si).abs().sum(-1).square()
 return torch.where(new<old-1e-7,theta,torch.zeros_like(theta))

# Check exact prefix minimizer against dense angular grid, all on MPS.
a=torch.randn(32,61,device=dev);b=torch.randn_like(a);a[:,0]=0;b[:,1]=0;theta=opt_pair(a,b)
grid=torch.linspace(0,p2,2049,device=dev);dense=(a[:,:,None]*grid.cos()+b[:,:,None]*grid.sin()).abs().sum(1).square()+(b[:,:,None]*grid.cos()-a[:,:,None]*grid.sin()).abs().sum(1).square()
y=(a*theta.cos()[:,None]+b*theta.sin()[:,None]).abs().sum(1).square()+(b*theta.cos()[:,None]-a*theta.sin()[:,None]).abs().sum(1).square()
assert bool((y<=dense.min(-1).values+0.03).all().item());print('MPS_PREFIX_MINIMUM_TEST_PASS',flush=True)
with np.load(root/'baseline_factor.npz',allow_pickle=False) as z:
 w=torch.from_numpy(z['W'].copy()).to(dev,dtype=torch.float32);h=torch.from_numpy(z['H2_I'].copy()).to(dev,dtype=torch.float32)
base=torch.cat([w,h[:,None,:]],1);R,B,C=base.shape;assert C%2==0
order=list(range(C));rounds=[]
for i in range(C-1):
 rounds.append((torch.tensor(order[:C//2],device=dev),torch.tensor(list(reversed(order[C//2:])),device=dev)));order=[order[0],order[-1]]+order[1:-1]
def value(x):return x.abs().sum(-2).square().sum(-1)
def rotate(x,O,ai,bi,t):
 co=t.cos()[:,None,:];si=t.sin()[:,None,:]
 for z in [x,O]:
  a=z[:,:,ai].clone();b=z[:,:,bi].clone();z[:,:,ai]=a*co+b*si;z[:,:,bi]=-a*si+b*co
initial=value(base);bestO=torch.eye(C,device=dev).repeat(R,1,1)
if (root/'gauge_O.npy').exists():bestO=torch.from_numpy(np.load(root/'gauge_O.npy')).to(dev)
best=value(base@bestO);history=[]
for batch in range(args.batches):
 O=bestO[:,None,:,:].repeat(1,args.trials,1,1).reshape(R*args.trials,C,C).clone();x=(base[:,None,:,:]@O.reshape(R,args.trials,C,C)).reshape(R*args.trials,B,C).clone()
 if batch:
  ai,bi=rounds[batch%(C-1)];ang=(torch.rand(R,args.trials,C//2,device=dev)-.5)*p2
  ang[:,0,:]=0;ang*=torch.rand_like(ang)<(.1 if batch%3 else .4);rotate(x,O,ai,bi,ang.reshape(R*args.trials,C//2))
 for sweep in range(args.sweeps):
  for ai,bi in rounds:
   theta=opt_pair(x[:,:,ai].transpose(1,2),x[:,:,bi].transpose(1,2));rotate(x,O,ai,bi,theta)
 costs=value(base[:,None,:,:]@O.reshape(R,args.trials,C,C));idx=costs.argmin(1);cur=costs[torch.arange(R,device=dev),idx];candidate=O.reshape(R,args.trials,C,C)[torch.arange(R,device=dev),idx]
 improve=cur<best;bestO=torch.where(improve[:,None,None],candidate,bestO);best=torch.minimum(cur,best)
 row={'batch':batch,'objective_initial':initial.sum().item(),'objective_best':best.sum().item(),'gain':(initial-best).sum().item(),'seconds':time.monotonic()-start};history.append(row);print(json.dumps(row),flush=True)
 np.save(root/'gauge_O.npy',bestO.cpu().numpy());(root/'mps_gauge_report.json').write_text(json.dumps({'device':dev,'algorithm':'sorted sign-flip prefix exact pair minima; parallel perfect matchings; multistart','history':history,'verification':'search only; nearest orthogonal float64 projection and full native verification required'},indent=2))
