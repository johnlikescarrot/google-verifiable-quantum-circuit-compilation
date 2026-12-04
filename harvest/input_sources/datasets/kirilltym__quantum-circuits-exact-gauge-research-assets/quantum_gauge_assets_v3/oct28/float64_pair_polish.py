"""Float64 exact pair polish after GPU exploration, evaluated on Kaggle CPU.
The sorted sign-boundary prefix sums avoid a quadratic angular grid.
"""
import os
os.environ.update(OMP_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1',MKL_NUM_THREADS='1')
import numpy as np,json,time,sys
from pathlib import Path
ROOT=Path(os.environ.get('QCC_RESEARCH_WORK','/kaggle/working/oct28'));sys.path[:0]=[str(Path(sys.argv[1])/'kickmix'),str(Path(sys.argv[1])/'verifiers')]
from dfthcsos import verify as chem
start=time.monotonic()
with np.load(ROOT/'baseline/dfthcsos/submission.npz',allow_pickle=False) as z:factor={k:np.array(z[k]) for k in z.files}
a=np.concatenate([factor['W'],factor['H2_I'][:,None]],1);O=np.load(ROOT/'polish_start.npy').astype(np.float64);u,_,v=np.linalg.svd(O);O=u@v;x=a@O
half=np.pi/2
def value(t):return float(np.square(np.abs(t).sum(1)).sum())
def best_pair(aa,bb):
 sa=np.where(aa!=0,np.sign(aa),np.sign(bb));sb=np.where(bb!=0,np.sign(bb),-np.sign(aa))
 knots=np.mod(np.arctan2(bb,aa),half);knots=np.where(knots>0,knots,half);order=np.argsort(knots);knots=knots[order];xz=sa*sb<0
 ds=[np.where(xz,-2*sa*aa,0),np.where(xz,-2*sa*bb,0),np.where(~xz,-2*sb*aa,0),np.where(~xz,-2*sb*bb,0)]
 cf=[np.r_[s.sum(),s.sum()+np.cumsum(d[order])] for s,d in zip([sa*aa,sa*bb,sb*aa,sb*bb],ds)]
 A,B,C,D=cf;lo=np.r_[0,knots];hi=np.r_[knots,half];cc=(A*A+D*D-B*B-C*C)/2;ss=A*B-C*D;stationary=np.arctan2(ss,cc)/2+half;stationary=np.where((stationary>=lo)&(stationary<=hi),stationary,lo)
 def obj(t):return (A*np.cos(t)+B*np.sin(t))**2+(D*np.cos(t)-C*np.sin(t))**2
 costs=np.r_[obj(lo),obj(hi),obj(stationary)];angles=np.r_[lo,hi,stationary];theta=angles[np.argmin(costs)];c,s=np.cos(theta),np.sin(theta);na=c*aa+s*bb;nb=-s*aa+c*bb
 old=np.abs(aa).sum()**2+np.abs(bb).sum()**2;new=np.abs(na).sum()**2+np.abs(nb).sum()**2
 return theta if new<old-max(1e-13,old*1e-14) else 0.
rng=np.random.default_rng(281028);pairs=[(i,j) for i in range(x.shape[2]) for j in range(i+1,x.shape[2])];trace=[]
for sweep in range(24):
 before=value(x);count=0
 for g in rng.permutation(len(x)):
  for ii in rng.permutation(len(pairs)):
   i,j=pairs[ii];theta=best_pair(x[g,:,i],x[g,:,j])
   if theta:
    c,s=np.cos(theta),np.sin(theta)
    for z in [x,O]:
     aa=z[g,:,i].copy();bb=z[g,:,j].copy();z[g,:,i]=c*aa+s*bb;z[g,:,j]=-s*aa+c*bb
    count+=1
 row=dict(sweep=sweep,objective=value(x),gain=before-value(x),accepted=count,seconds=time.monotonic()-start);trace.append(row);print(json.dumps(row),flush=True)
 np.save(ROOT/'polished_rotation.npy',O);(ROOT/'polish_history.json').write_text(json.dumps(trace))
 if before-value(x)<1e-9:break
import shutil
folder=ROOT/'polished_candidate';shutil.copytree(ROOT/'baseline',folder,dirs_exist_ok=True)
moved=a@O;assert np.max(np.abs(moved@moved.swapaxes(1,2)-a@a.swapaxes(1,2)))<1e-9
factor['W']=moved[:,:-1];factor['H2_I']=moved[:,-1];np.savez(folder/'dfthcsos/submission.npz',**factor)
rr=chem.verify(str(folder/'dfthcsos'),salt='oct28-independent');assert rr['status']=='PASS';(ROOT/'polished_chemistry.json').write_text(json.dumps(rr));print('POLISHED_FINAL',json.dumps(rr),flush=True)
