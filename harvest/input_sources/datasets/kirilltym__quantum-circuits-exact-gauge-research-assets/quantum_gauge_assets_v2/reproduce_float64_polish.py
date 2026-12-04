"""Kaggle CPU: high-precision polish of the MPS orthogonal gauge.

The exact sign-interval pair objective is evaluated in float64. No Hamiltonian
error, angle word, native verifier, shot count or development salt is changed.
"""
import os
os.environ.update(OMP_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1',MKL_NUM_THREADS='1')
from pathlib import Path
import hashlib,io,json,shutil,sys,time,zipfile
import numpy as np

INPUT=Path('/kaggle/input');WORK=Path('/kaggle/working')
COMP=next(p.parents[2] for p in INPUT.rglob('verify_submission_invsqrt.py'))
sys.path[:0]=[str(COMP/'kickmix'),str(COMP/'verifiers')]
from dfthcsos.verify import verify
SOURCE=next(p for p in INPUT.rglob('submission.zip') if '5-word-qrom' in str(p))
ASSET=next(p.parent for p in INPUT.rglob('orthogonal_gauge.npy') if (p.parent/'asset_manifest.json').is_file())
OUT=Path('/tmp/hour-gauge-polish/dfthcsos');OUT.mkdir(parents=True,exist_ok=True)
with zipfile.ZipFile(SOURCE) as z:
    raw=z.read('dfthcsos/submission.npz')
    assert hashlib.sha256(raw).hexdigest()=='a5eabd76c2b2869e39511a53130cd909034dec6f26fa3db61354a9d12ffe6413'
    for name in z.namelist():
        if name.startswith('dfthcsos/angle_k_'):(OUT/Path(name).name).write_bytes(z.read(name))
with np.load(io.BytesIO(raw),allow_pickle=False) as z:factors={k:np.array(z[k]) for k in z.files}
base=np.concatenate([factors['W'],factors['H2_I'][:,None,:]],1)
rotation=np.load(ASSET/'mps_initial_gauge.npy')
initial_rotation=rotation.copy();x=base@rotation
half_pi=np.pi/2

def objective(a):return float(np.square(np.abs(a).sum(axis=1)).sum())

def pair_minimum(a,b):
    sign_a=np.where(a!=0,np.sign(a),np.sign(b));sign_b=np.where(b!=0,np.sign(b),-np.sign(a))
    knots=np.remainder(np.arctan2(b,a),half_pi)
    knots=np.where(knots>0,knots,half_pi);order=knots.argsort(axis=-1);knots=np.take_along_axis(knots,order,-1)
    first=(sign_a*sign_b)<0
    changes=[np.where(first,-2*sign_a*a,0),np.where(first,-2*sign_a*b,0),np.where(~first,-2*sign_b*a,0),np.where(~first,-2*sign_b*b,0)]
    coefficients=[]
    for initial,delta in zip([sign_a*a,sign_a*b,sign_b*a,sign_b*b],changes):
        start=initial.sum(axis=-1,keepdims=True)
        coefficients.append(np.concatenate([start,start+np.cumsum(np.take_along_axis(delta,order,-1),axis=-1)],-1))
    A,B,C,D=coefficients
    lower=np.concatenate([np.zeros_like(knots[...,:1]),knots],-1)
    upper=np.concatenate([knots,np.full_like(knots[...,:1],half_pi)],-1)
    stationary=np.arctan2(A*B-C*D,(A*A+D*D-B*B-C*C)/2)/2+half_pi
    stationary=np.where((stationary>=lower)&(stationary<=upper),stationary,lower)
    def loss(theta):return (A*np.cos(theta)+B*np.sin(theta))**2+(D*np.cos(theta)-C*np.sin(theta))**2
    losses=np.concatenate([loss(lower),loss(upper),loss(stationary)],-1)
    angles=np.concatenate([lower,upper,stationary],-1)
    best=np.argmin(losses,axis=-1)[...,None]
    theta=np.take_along_axis(angles,best,-1)[...,0]
    cosine=np.cos(theta)[...,None];sine=np.sin(theta)[...,None]
    old=np.abs(a).sum(-1)**2+np.abs(b).sum(-1)**2
    new=np.abs(a*cosine+b*sine).sum(-1)**2+np.abs(b*cosine-a*sine).sum(-1)**2
    return np.where(new<old-1e-13,theta,0)

R,B,C=x.shape;ordering=list(range(C));rounds=[]
for _ in range(C-1):
    rounds.append((np.array(ordering[:C//2]),np.array(list(reversed(ordering[C//2:])))))
    ordering=[ordering[0],ordering[-1]]+ordering[1:-1]
start=time.monotonic();history=[];before=objective(x)
for sweep in range(24):
    for left,right in rounds:
        theta=pair_minimum(x[:,:,left].swapaxes(1,2),x[:,:,right].swapaxes(1,2))
        cosine=np.cos(theta)[:,None,:];sine=np.sin(theta)[:,None,:]
        for array in [x,rotation]:
            a=array[:,:,left].copy();b=array[:,:,right].copy()
            array[:,:,left]=a*cosine+b*sine;array[:,:,right]=b*cosine-a*sine
    x=base@rotation
    row=dict(sweep=sweep,objective=objective(x),gain=before-objective(x),seconds=time.monotonic()-start)
    history.append(row);print('PAIR64_SWEEP',json.dumps(row),flush=True)
assert np.max(np.abs(rotation.swapaxes(1,2)@rotation-np.eye(C)))<1e-11
assert np.max(np.abs(x@x.swapaxes(1,2)-base@base.swapaxes(1,2)))<1e-10
new=dict(factors,W=x[:,:-1,:],H2_I=x[:,-1,:]);new['offset_W']=new['H2_I']-new['W'].sum(1)
np.savez(OUT/'submission.npz',**new)
report=verify(OUT)
report.update(factor_sha256=hashlib.sha256((OUT/'submission.npz').read_bytes()).hexdigest(),objective_before=before,objective_after=objective(x),history=history)
np.save(WORK/'hour_orthogonal_gauge.npy',rotation)
shutil.copyfile(OUT/'submission.npz',WORK/'hour_verified_factor.npz')
(WORK/'hour_pair64_report.json').write_text(json.dumps(report,indent=2))
print('PAIR64_FINAL',json.dumps(report),flush=True)
