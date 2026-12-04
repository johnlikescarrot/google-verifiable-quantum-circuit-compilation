# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0.
# Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Root full-domain phase fitting for modified divider arithmetic.

First checks whether identical phase features require incompatible outputs.
Then maximizes the absolute phase margin with a cutting-plane LP, quantizes
angles to units50, and checks every input exactly. This is an arithmetic-model
accuracy proof only; circuit/all-measurement-branch proof is a separate gate.
"""
import argparse
import hashlib
import json
import time
from pathlib import Path
import numpy as np
from scipy.optimize import linprog
import precision_sensitivity as ps

NOTICE='Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.'


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--extra-k',type=int,default=1)
    ap.add_argument('--extra-start',type=int,default=25)
    ap.add_argument('--round-product',type=int,default=0)
    ap.add_argument('--last-row',type=int,default=35)
    ap.add_argument('--k-overrides',default='{}',help='JSON object mapping row numbers to absolute omitted-bit counts')
    ap.add_argument('--product-k-rows',default='{}',help='JSON mapping consuming-product row to omitted low positions')
    ap.add_argument('--product-rounding',default='nearest',choices=('nearest','floor','exact_nearest','oldcarry'))
    ap.add_argument('--coefficient-table',type=Path)
    ap.add_argument('--coefficient-mode',type=int,default=1)
    ap.add_argument('--up-rows',default='25,26')
    ap.add_argument('--out',type=Path,required=True)
    ap.add_argument('--free-global',action='store_true')
    ap.add_argument('--rounds',type=int,default=35)
    a=ap.parse_args();started=time.time();n=ps.ra.MAX_X;up=tuple(map(int,a.up_rows.split(','))) if a.up_rows else ()
    overrides={int(k):int(v) for k,v in json.loads(a.k_overrides).items()}
    product_rows={int(k):int(v) for k,v in json.loads(a.product_k_rows).items()}
    coefficient=None;coefficient_D=None
    if a.coefficient_table:
        coefficient=json.loads(a.coefficient_table.read_text())
        coefficient_D=np.asarray(coefficient['modes'][a.coefficient_mode]['D'],np.int64)
        assert coefficient_D.shape==(4096,)
    _,_,oracle=ps.ra.load_everything();old=list(map(int,oracle.ANGLES))
    F=np.empty((n,34),np.int8);fixed=np.empty(n,np.int64);target=np.empty(n,np.uint64);tol=np.empty(n,np.uint64)
    keys=np.empty(n,np.uint64)
    for lo in range(0,n,65536):
        hi=min(lo+65536,n);xs=np.arange(lo+1,hi+1,dtype=np.uint64)
        _,chart=oracle._model.phase_units(xs,return_chart=True)
        v=np.asarray(chart['v'],np.int64);u=np.asarray(chart['U'],np.int64);k=np.asarray(chart['flags'],np.int64)
        if coefficient_D is not None:
            from coefficient_precision import product_for_coefficient
            newD=coefficient_D[v]
            u,valid,seed=product_for_coefficient(v,np.asarray(chart['h'],np.int64),newD)
            assert np.all(valid),'Changed coefficient violates native product retirement'
            chart['D']=newD;chart['seed']=seed
        word=ps.coarse_word(v,u,k,extra_k=a.extra_k,extra_start=a.extra_start,k_overrides=overrides,
                            up_rows=up,round_product=a.round_product,last_row=a.last_row,
                            product_k_rows=product_rows,product_rounding=a.product_rounding,
                            D=chart['D'],seed=chart['seed'],h=chart['h'])
        z=word&((1<<27)-1);p=((z>>k)|(z<<(27-k)))&((1<<27)-1)
        w=p>>1;r=((w<<k)|(w>>(26-k)))&((1<<26)-1)
        for j in range(26):F[lo:hi,j]=(r>>j)&1
        corr=(r&((1<<np.minimum(k,10))-1))
        for j in range(7):F[lo:hi,26+j]=(corr>>j)&1
        F[lo:hi,33]=1;fixed[lo:hi]=0
        for j in (7,8,9):fixed[lo:hi]+=((corr>>j)&1)*(1<<(40+j))
        keys[lo:hi]=r.astype(np.uint64)|(corr.astype(np.uint64)<<np.uint64(26))
        target[lo:hi],tol[lo:hi]=ps.ra.reference(xs)
    base,e0raw,_=ps.ra.exact_screen(F,fixed,target,tol,old)
    print('BASE',json.dumps(base),'seconds',time.time()-started,flush=True)
    order=np.argsort(keys,kind='stable');same=keys[order[1:]]==keys[order[:-1]]
    left=order[:-1][same];right=order[1:][same]
    # Equality of all generic and fixed phase features forces equal phases.
    delta=(target[right]-target[left]).view(np.int64)
    incompatible=np.abs(delta)>tol[left]+tol[right]
    collision=None
    if incompatible.any():
        j=int(np.flatnonzero(incompatible)[0]);l=int(left[j]);r=int(right[j])
        collision={'x1':l+1,'x2':r+1,'feature_key':int(keys[l]),
                   'target_difference_units64':int(delta[j]),'sum_tolerances_units64':int(tol[l]+tol[r]),
                   'exact_generic_and_fixed_features_equal':bool(np.array_equal(F[l],F[r]) and fixed[l]==fixed[r])}
    report={'notice':NOTICE,'case':{'extra_k':a.extra_k,'extra_start':a.extra_start,'k_overrides':overrides,
            'round_product':a.round_product,'last_row':a.last_row,'up_rows':list(up),
            'product_k_rows':product_rows,'product_rounding':a.product_rounding},'full_domain_inputs':n,
            'frozen_angles':base,'duplicate_feature_pairs':len(left),'incompatible_identical_feature_pairs':int(incompatible.sum()),
            'collision_certificate':collision,'free_global':a.free_global,'official_panels_run':0}
    if a.coefficient_table:
        report['coefficient_contract']={'source_file':str(a.coefficient_table),'source_sha256':hashlib.sha256(a.coefficient_table.read_bytes()).hexdigest(),
            'mode':a.coefficient_mode,'kernel':coefficient['kernel'],'rounding_bias':coefficient['rounding_bias'],
            'D_sha256':hashlib.sha256(coefficient_D.astype('<i8').tobytes()).hexdigest()}
    a.out.parent.mkdir(parents=True,exist_ok=True)
    if collision is not None:
        report.update(status='IMPOSSIBLE_ACCURACY_FOR_THIS_FEATURE_MAP',seconds=time.time()-started)
        a.out.write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report),flush=True);return
    free=list(range(34 if a.free_global else 33));unit=float(1<<27)
    e0=e0raw.astype(float)/unit;tt=tol.astype(float)/unit
    slack=tt-np.abs(e0)
    active=set(np.argpartition(slack,4000)[:4000].tolist());history=[]
    for iteration in range(a.rounds):
        idx=np.asarray(sorted(active),dtype=np.int64);matrix=F[idx][:,free].astype(float);ones=np.ones((len(idx),1))
        upper=np.vstack([np.hstack([matrix,ones]),np.hstack([-matrix,ones])])
        bounds=np.r_[tt[idx]-e0[idx],tt[idx]+e0[idx]];objective=np.zeros(len(free)+1);objective[-1]=-1
        solved=linprog(objective,A_ub=upper,b_ub=bounds,bounds=[(None,None)]*(len(free)+1),method='highs')
        assert solved.status==0,solved.message
        delta=solved.x[:-1];margin=solved.x[-1]
        errors=e0.copy()
        for lo in range(0,n,100000):
            hi=min(lo+100000,n);errors[lo:hi]+=F[lo:hi][:,free].astype(float)@delta
        slack=tt-np.abs(errors);actual=float(slack.min())
        row={'iteration':iteration,'active_inputs':len(idx),'LP_margin_units37':float(margin),
             'full_domain_margin_units37':actual,'seconds':time.time()-started}
        history.append(row);print('LP',json.dumps(row),flush=True)
        report.update(status='PARTIAL_LP_MODEL_SCREEN',history=history)
        a.out.write_text(json.dumps(report,indent=2)+'\n')
        if actual>=margin-1e-7:break
        active.update(np.argpartition(slack,3000)[:3000].tolist())
    new=list(old)
    if not a.free_global:new[33]=0
    for j,i in enumerate(free):new[i]=old[i]+int(round(delta[j]*(1<<13)))
    screen,_,phase=ps.ra.exact_screen(F,fixed,target,tol,new)
    rotations=sum(bool(x%(1<<47)) for x in new)
    charge=ps.ra.rotation_charge(screen['minimum_margin_units64'],rotations)[0] if screen['minimum_margin_units64']>0 else None
    report.update(status='EXACT_FULL_DOMAIN_REFIT_ACCURACY_MODEL_ONLY',old_angles_units50=old,new_angles_units50=new,
      delta_units50=[x-y for x,y in zip(new,old)],sites=list(oracle.SITES),refit=screen,generic_rotations=rotations,
      refit_rotation_charge=charge,phase50_sha256=hashlib.sha256(phase.astype('<u8').tobytes()).hexdigest(),
      LP_converged=bool(actual>=margin-1e-7),seconds=time.time()-started)
    a.out.write_text(json.dumps(report,indent=2)+'\n')
    print('RESULT',json.dumps({k:v for k,v in report.items() if k not in ('history','old_angles_units50','new_angles_units50','delta_units50','sites')}),flush=True)


if __name__=='__main__':main()
