# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Full-domain phase37 fit for a physically checked final-carry policy.

This checks physical product invariants and integer phases; it is not a proof
of a native whole circuit, its measurement phases, or its ownership schedule.
"""
import argparse
import hashlib
import json
import time
from pathlib import Path
import numpy as np
from scipy.optimize import linprog
import precision_sensitivity as ps
import root12_half_product as hp
import half_final_carry_chem as fc

NOTICE='Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.'


def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--extra-k',type=int,choices=(0,1),default=1)
    ap.add_argument('--up-rows',default='');ap.add_argument('--extra-start',type=int,default=27);ap.add_argument('--k-overrides',default='{}');ap.add_argument('--free-global',action='store_true')
    ap.add_argument('--negative-upper-stop',action='store_true',help='Stop once the active-subset LP gives a strictly negative upper bound on full-domain margin')
    ap.add_argument('--seed-mode',choices=('floor',),default='floor');ap.add_argument('--rounds',type=int,default=30)
    ap.add_argument('--carry8-mask',type=int,choices=range(8),default=3);ap.add_argument('--carry9-mask',type=int,choices=range(8),default=0)
    ap.add_argument('--rank-report',type=Path,default=Path(__file__).parent/'search/chem_half_final64_rank.json')
    ap.add_argument('--out',type=Path,required=True);a=ap.parse_args();overrides={int(k):int(v) for k,v in json.loads(a.k_overrides).items()}
    assert 25<=a.extra_start<=36 and all(25<=j<=35 and 0<=k<=11 and (j<28 or k>=j-26) for j,k in overrides.items())
    up=tuple(int(j) for j in a.up_rows.split(',') if j);assert all(25<=j<=35 for j in up)
    free=34 if a.free_global else 33
    start=time.time();ranking=json.loads(a.rank_report.read_text())
    assert ranking['source_sha256']==hashlib.sha256(Path(fc.__file__).read_bytes()).hexdigest()
    policy=next(row for row in ranking['physical_checks'] if (row['carry8_mask'],row['carry9_mask'])==(a.carry8_mask,a.carry9_mask))
    assert policy['physical_invariants_pass']
    expected=next(row for row in ranking['ranked_valid_policies'] if (row['carry8_mask'],row['carry9_mask'])==(a.carry8_mask,a.carry9_mask))
    _,_,oracle=ps.ra.load_everything();n=ps.ra.MAX_X
    F=np.zeros((n,34),np.int8);fixed=np.zeros(n,np.int64);target=np.empty(n,np.uint64);tol=np.empty(n,np.uint64)
    word_hash=hashlib.sha256();product_hash=hashlib.sha256();mismatch=top=seedbad=seedparity=0
    for lo in range(0,n,65536):
        hi=min(lo+65536,n);x=np.arange(lo+1,hi+1,dtype=np.uint64)
        _,chart=oracle._model.phase_units(x,return_chart=True)
        v=np.asarray(chart['v'],np.int64);h=np.asarray(chart['h'],np.int64);D=np.asarray(chart['D'],np.int64);k=np.asarray(chart['flags'],np.int64)
        old_seed=np.asarray(chart['seed'],np.int64);seed=(old_seed+(a.seed_mode=='ceil'))//2
        product=fc.product_word(D,seed,h,a.carry8_mask,a.carry9_mask);u=((product+8192)&16383)-8192
        mismatch+=int(np.sum(u!=fc.balanced_u(D,seed,h,a.carry8_mask,a.carry9_mask)));top+=int(np.sum((((product>>14)^(product>>13))&1)!=1))
        seedbad+=int(np.sum((seed<-16)|(seed>=16)));seedparity+=int(np.sum((old_seed&1)!=(1^((D>>11)&1)^((D>>8)&1))))
        if (a.carry8_mask,a.carry9_mask)==(3,7):assert np.array_equal(u,hp.half_product_from_chart(chart,seed_mode=a.seed_mode))
        product_hash.update(u.astype('<i8').tobytes());word=ps.coarse_word(v,2*u,k,extra_k=a.extra_k,extra_start=a.extra_start,k_overrides=overrides,up_rows=up)
        word_hash.update(word.astype('<u8').tobytes());z=word&((1<<27)-1);p=((z>>k)|(z<<(27-k)))&((1<<27)-1);w=p>>1
        r=((w<<k)|(w>>(26-k)))&((1<<26)-1);corr=r&((1<<np.minimum(k,10))-1)
        for j in range(26):F[lo:hi,j]=(r>>j)&1
        for j in range(7):F[lo:hi,26+j]=(corr>>j)&1
        F[lo:hi,33]=1
        for j in (7,8,9):fixed[lo:hi]+=((corr>>j)&1)*(1<<(40+j))
        target[lo:hi],tol[lo:hi]=ps.ra.reference(x)
    assert product_hash.hexdigest()==expected['official_domain_Uprime_sha256']
    report=dict(notice=NOTICE,status='ROOT12_HALF_FINAL_CARRY_PHASE37_MODEL_ONLY',full_domain_inputs=n,extra_k=a.extra_k,extra_start=a.extra_start,k_overrides=overrides,up_rows=list(up),free_global=a.free_global,seed_mode=a.seed_mode,
        physical_closed_form_mismatches=mismatch,top_retirement_failures=top,seed_overflows=seedbad,seed_LSB_identity_failures=seedparity,
        half_U_sha256=product_hash.hexdigest(),integer_phase_word37_sha256=word_hash.hexdigest(),
        product_source_sha256=hashlib.sha256(Path(hp.__file__).read_bytes()).hexdigest(),native_whole_circuit_built=False,official_panels_run=0)
    report.update(fitter_source_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),earlier_rounding_mask=0,carry8_mask=a.carry8_mask,carry9_mask=a.carry9_mask,carry_model_source_sha256=hashlib.sha256(Path(fc.__file__).read_bytes()).hexdigest(),rank_report_sha256=hashlib.sha256(a.rank_report.read_bytes()).hexdigest(),normalized_physical_gate_receipt=policy)
    a.out.parent.mkdir(parents=True,exist_ok=True)
    a.out.with_name(a.out.stem+'_source.py').write_text(Path(__file__).read_text())
    if mismatch or top or seedbad or seedparity:
        report['status']='HALF_NUMERATOR_PHYSICAL_INVARIANT_FAILURE';a.out.write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report),flush=True);return
    old=list(map(int,oracle.ANGLES));baseline,e0raw,_=ps.ra.exact_screen(F,fixed,target,tol,old)
    unit=float(1<<27);e0=e0raw.astype(float)/unit;tt=tol.astype(float)/unit;del e0raw
    report['baseline']=baseline;print('INITIAL',json.dumps(report),flush=True)
    active=set(np.argpartition(tt-np.abs(e0),4000)[:4000].tolist());history=[]
    for iteration in range(a.rounds):
        idx=np.asarray(sorted(active));matrix=F[idx,:free].astype(float);ones=np.ones((len(idx),1))
        upper=np.vstack([np.hstack([matrix,ones]),np.hstack([-matrix,ones])]);bounds=np.r_[tt[idx]-e0[idx],tt[idx]+e0[idx]]
        objective=np.zeros(free+1);objective[-1]=-1
        solved=linprog(objective,A_ub=upper,b_ub=bounds,bounds=[(None,None)]*(free+1),method='highs');assert solved.status==0,solved.message
        adjust=solved.x[:-1];margin=float(solved.x[-1]);errors=e0.copy()
        for lo in range(0,n,100000):
            hi=min(n,lo+100000);errors[lo:hi]+=F[lo:hi,:free].astype(float)@adjust
        slack=tt-np.abs(errors);actual=float(slack.min());row=dict(iteration=iteration,active_inputs=len(idx),LP_margin_units37=margin,full_domain_margin_units37=actual)
        history.append(row);print('LP',json.dumps(row),flush=True)
        if actual>=margin-1e-7 or (a.negative_upper_stop and margin < -1e-7):break
        active.update(np.argpartition(slack,3000)[:3000].tolist())
    angles=[old[i]+int(round(adjust[i]*(1<<13))) for i in range(free)]+([] if a.free_global else [0])
    screen,_,phase=ps.ra.exact_screen(F,fixed,target,tol,angles);rotations=sum(bool(v%(1<<47)) for v in angles)
    report.update(status='EXACT_ALL_INPUT_HALF_FINAL_CARRY_PHASE37_MODEL_ONLY',refit=screen,new_angles_units50=angles,
        generic_rotations=rotations,rotation_charge=ps.ra.rotation_charge(screen['minimum_margin_units64'],rotations)[0] if screen['minimum_margin_units64']>0 else None,
        LP_converged=actual>=margin-1e-7,negative_active_subset_margin_upper_bound=margin if margin < -1e-7 else None,
        stopped_on_negative_upper_bound=bool(a.negative_upper_stop and margin < -1e-7),
        history=history,phase50_sha256=hashlib.sha256(phase.astype('<u8').tobytes()).hexdigest(),seconds=time.time()-start)
    a.out.write_text(json.dumps(report,indent=2)+'\n');print('RESULT',json.dumps({k:v for k,v in report.items() if k not in ['new_angles_units50','history']}),flush=True)


if __name__=='__main__':main()
