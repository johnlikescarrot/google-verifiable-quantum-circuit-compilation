from pathlib import Path
import sys,time,json
import numpy as np
B=Path('/home/user/work/bundle/sol_decomp/builder'); V=Path('/home/user/quantum-competition/verifiers/invsqrt')
sys.path.insert(0,str(B));sys.path.insert(0,str(V))
import numeric_model as nm
import verify_submission_invsqrt as verifier
start=time.time(); data=nm.load_data(); d=data[0]; n=3133452
xs=np.arange(1,n+1,dtype=np.uint64)
codes,fixed=nm.features(xs,*data[1:])
hi,lo=nm.angle_units(d['arbitrary_rotation_half_turns'])
spec=verifier.ProblemSpecInvSqrt.for_n_p(10,shots_per_x=1)
target,tol=verifier.reference_values(spec,xs)
out=[]
for j in map(int,sys.argv[1:]):
    h=hi.copy();l=lo.copy();h[j]=0;l[j]=0
    phase=nm.phases_from_features(codes,fixed,h,l)
    err=np.abs((phase-target).view(np.int64)); margin=tol.astype(np.int64)-err
    wi=int(np.argmax(err/tol.astype(np.float64))); mi=int(np.argmin(margin))
    row=dict(rotation_removed=j,rotation_half_turns=d['arbitrary_rotation_half_turns'][j],worst_ratio=float(err[wi]/tol[wi]),worst_x=wi+1,min_margin_units=int(margin[mi]),margin_x=mi+1,seconds=time.time()-start)
    out.append(row);print(json.dumps(row),flush=True)
Path('/home/user/work/out/invq_c/rotation_drop_screen.json').write_text(json.dumps(out,indent=2)+'\n')
