#!/usr/bin/env python3
"""Bias-free full-domain max-min refits with each baseline rotation deleted."""
from pathlib import Path
from fractions import Fraction
from decimal import Decimal
import json, time, sys
import numpy as np
from scipy.optimize import linprog

HERE=Path(__file__).resolve().parent; sys.path.insert(0,str(HERE))
import numeric_model as nm
MAX_X=3_133_452; SCALE=1e12; DEN=1<<64

def bits(codes,drop=None):
    js=[j for j in range(41) if j!=drop]
    f=np.empty((len(codes),len(js)),dtype=np.float64)
    for z,j in enumerate(js): f[:,z]=((codes>>np.uint64(40-j))&np.uint64(1)).astype(np.float64)
    return f,js

def scaled(v): return v.astype(np.float64)*(SCALE/DEN)
def err(a,b): return (a.astype(np.uint64)-b.astype(np.uint64)).view(np.int64)

def solve(indices,resid,tol,codes,drop):
    f,js=bits(codes[indices],drop); r=scaled(resid[indices]); t=scaled(tol[indices]); n=len(indices); k=len(js)
    A=np.empty((2*n,k+1),np.float64); b=np.empty(2*n,np.float64)
    A[:n,:k]=.5*f; A[:n,k]=1; b[:n]=t-r
    A[n:,:k]=-.5*f; A[n:,k]=1; b[n:]=t+r
    c=np.zeros(k+1); c[k]=-1
    return linprog(c,A_ub=A,b_ub=b,bounds=[(-1e7,1e7)]*k+[(0,1e6)],method='highs',
       options={'primal_feasibility_tolerance':1e-9,'dual_feasibility_tolerance':1e-9,'ipm_optimality_tolerance':1e-10,'presolve':True}),js

def full_check(resid,tol,codes,js,delta,m):
    maxv=-1e99; maxi=0; tops=[]
    for s in range(0,len(codes),100000):
        e=min(s+100000,len(codes)); f,_=bits(codes[s:e],None)
        # Sparse 40-feature update, in baseline feature order.
        f=f[:,js]
        r=scaled(resid[s:e]); t=scaled(tol[s:e]); v=np.abs(r+.5*(f@delta))-(t-m)
        j=int(np.argmax(v))
        if float(v[j])>maxv: maxv=float(v[j]); maxi=s+j
        k=min(12,len(v)); ids=np.argpartition(v,-k)[-k:]
        tops.extend((s+int(i),float(v[i])) for i in ids)
    tops.sort(key=lambda q:-q[1])
    return maxv,maxi,tops

def main():
    st=time.time(); d,K,R,Y,H,sign,flags=nm.load_data(HERE/'model_data.json')
    xs=np.arange(1,MAX_X+1,dtype=np.uint64); codes,fixed=nm.features(xs,K,R,Y,H,sign,flags)
    target=np.load(HERE/'target_u64.npy',mmap_mode='r');tol=np.load(HERE/'tol_u64.npy',mmap_mode='r')
    base=[Fraction(v) for v in d['arbitrary_rotation_half_turns']]
    near=np.flatnonzero(tol.astype(np.int64)-np.abs(err(nm.phases_from_features(codes,fixed,*nm.angle_units(base)),target))<184_467_441)
    out=[]
    for drop in range(41):
        starts=base.copy();starts[drop]=Fraction(0)
        ah,al=nm.angle_units(starts); p=nm.phases_from_features(codes,fixed,ah,al); residual=err(p,target)
        indices=near.copy();passes=0;ok=False
        while passes<12:
            passes+=1; sol,js=solve(indices,residual,tol,codes,drop)
            if not sol.success: break
            delta=sol.x[:-1]/SCALE; m=sol.x[-1]
            maxv,maxidx,tops=full_check(residual,tol,codes,js,delta,m)
            if maxv<=1e-6:ok=True;break
            present=set(indices.tolist()); add=[i for i,v in tops[:20] if i not in present]
            if maxidx not in present:add.append(maxidx)
            if not add:break
            indices=np.unique(np.concatenate([indices,np.asarray(add,dtype=np.int64)]))
        rec={'deleted_rotation_index':drop,'feature_bit':40-drop,'passes':passes,'constraints':int(len(indices)),
             'lp_success':bool(sol.success),'full_check_ok':ok,'lp_margin_pico':float(m) if sol.success else None,
             'maxviol_pico':float(maxv) if sol.success else None}
        if ok:
            aa=starts.copy()
            for j,v in zip(js,delta):aa[j]+=Fraction(Decimal(f'{float(v):.16g}'))
            qh,ql=nm.angle_units(aa); phase=nm.phases_from_features(codes,fixed,qh,ql); er=err(phase,target)
            mg=tol.astype(np.int64)-np.abs(er)
            rec.update({'angles':[str(v) for v in aa],'exact_min_margin_q64':int(mg.min()),'exact_margin_turns':float(mg.min()/DEN),
              'exact_min_x':int(mg.argmin()+1),'worst_ratio':float(np.max(np.abs(er).astype(np.float64)/tol.astype(np.float64))),
              'worst_x':int(np.argmax(np.abs(er).astype(np.float64)/tol.astype(np.float64))+1)})
        out.append(rec)
        print(f'{drop+1}/41 featurebit={40-drop} ok={ok} margin={rec.get("exact_min_margin_q64")} passes={passes} t={time.time()-st:.1f}s',flush=True)
    out.sort(key=lambda q:q.get('exact_min_margin_q64',-1),reverse=True)
    doc={'evidence':'partial-check: each fit removes one arbitrary rotation; cutting-plane constraints checked over every x, final phases recomputed exactly in q64 units','input_count':MAX_X,'rotation_count':41,'results':out,'seconds':time.time()-st}
    (HERE/'screen_rotation_deletions.json').write_text(json.dumps(doc,indent=2)+'\n')
    print(json.dumps({'best':out[:5],'seconds':doc['seconds']},indent=2))
if __name__=='__main__': main()
