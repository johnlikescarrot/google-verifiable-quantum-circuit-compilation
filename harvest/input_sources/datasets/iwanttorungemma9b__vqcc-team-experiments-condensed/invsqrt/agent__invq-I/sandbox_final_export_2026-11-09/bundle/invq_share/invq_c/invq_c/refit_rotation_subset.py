from pathlib import Path
import sys,time,json
import numpy as np
from scipy.optimize import linprog
B=Path('/home/user/work/bundle/sol_decomp/builder');V=Path('/home/user/quantum-competition/verifiers/invsqrt')
sys.path.insert(0,str(B));sys.path.insert(0,str(V))
import numeric_model as nm
import verify_submission_invsqrt as verifier
DROP=int(sys.argv[1]) if len(sys.argv)>1 else 15
start=time.time(); data=nm.load_data();d=data[0];N=3133452
xs=np.arange(1,N+1,dtype=np.uint64)
codes,fixed=nm.features(xs,*data[1:])
spec=verifier.ProblemSpecInvSqrt.for_n_p(10,shots_per_x=1)
target,tol=verifier.reference_values(spec,xs)
target_f=target.astype(np.float64)/2**64; tol_f=tol.astype(np.float64)/2**64
angles=np.array([float(v)/2 for v in d['arbitrary_rotation_half_turns']])
keep=[j for j in range(41) if j!=DROP]
def feat_block(ids):
    cb=codes[ids]
    return np.column_stack([((cb>>(40-j))&np.uint64(1)).astype(np.float64) for j in keep])
base=fixed.astype(np.float64)/8
for s in range(0,N,32768):
    t=min(N,s+32768);base[s:t]+=feat_block(slice(s,t))@angles[keep]
lift=target_f+np.rint(base-target_f)
err0=base-lift
margin0=tol_f-np.abs(err0)
print('baseline-with-drop min_margin',float(margin0.min()),'ratio',float((np.abs(err0)/tol_f).max()),'x',int(np.argmin(margin0))+1,flush=True)
scale=1e-12
active=set(np.argpartition(margin0,2000)[:2000].tolist())
theta0=angles[keep].copy()
for it in range(15):
    idx=np.array(sorted(active),dtype=np.int64); xa=feat_block(idx); e=err0[idx]/scale
    # |e + X*delta +? | + m <= tol; variables u=delta/scale and m in scale units.
    A1=np.column_stack((xa,np.ones(len(idx)))); A2=np.column_stack((-xa,np.ones(len(idx))))
    A=np.vstack((A1,A2)); rhs=np.r_[tol_f[idx]/scale-e,tol_f[idx]/scale+e]
    c=np.r_[np.zeros(len(keep)),-1.]
    bounds=[(-1e7,1e7)]*len(keep)+[(None,None)]
    res=linprog(c,A_ub=A,b_ub=rhs,bounds=bounds,method='highs')
    if not res.success: print('LP_FAIL',res.message,flush=True);break
    delta=res.x[:-1]*scale; theta=theta0+delta; pred_margin=res.x[-1]*scale
    # Full-domain separation oracle, batch to limit temporary memory.
    allm=np.empty(N,dtype=np.float64); worst=0; actual=np.inf; worst_ratio=0.0
    for s in range(0,N,32768):
        t=min(N,s+32768); ep=err0[s:t]+feat_block(slice(s,t))@delta
        mm=tol_f[s:t]-np.abs(ep); local=int(np.argmin(mm))
        if mm[local]<actual: actual=float(mm[local]);worst=s+local;worst_ratio=float(abs(ep[local])/tol_f[worst])
        allm[s:t]=mm
    print('iter',it,'constraints',len(idx),'pred_margin',pred_margin,'actual_margin',actual,'ratio',worst_ratio,'x',worst+1,'delta_max',float(np.max(np.abs(delta))),'sec',time.time()-start,flush=True)
    np.savez('/home/user/work/out/invq_c/rotation_subset_refit.npz',drop=DROP,keep=np.array(keep),angles_turns=theta,delta_turns=delta,margin=actual,active=idx)
    if actual>=pred_margin-1e-14: break
    worsts=np.argpartition(allm,1000)[:1000];active.update(worsts.tolist())
