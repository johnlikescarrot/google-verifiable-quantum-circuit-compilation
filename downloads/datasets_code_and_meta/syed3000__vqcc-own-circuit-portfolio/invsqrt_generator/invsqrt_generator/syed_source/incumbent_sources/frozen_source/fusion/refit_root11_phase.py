# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0.
# Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Exact all-official-input phase-angle fit for a declared root11 integer model.

The arithmetic and accuracy model is explicit.  A physical circuit, phase debt,
width schedule and byte rebuild remain separate gates.
"""
import argparse
import hashlib
import json
import time
from pathlib import Path
import numpy as np
from scipy.optimize import linprog
import precision_sensitivity as ps
import root11_tables as tb
from root11_product import product_word11_coefficient,balanced_u11,signed_u
from root11_divider import coarse_word11

NOTICE='Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.'


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--table',choices=('existing','nearest','independent'),default='existing')
    ap.add_argument('--table-file',type=Path)
    ap.add_argument('--seed-correction-file',type=Path)
    ap.add_argument('--seed-mode',choices=('rounded','template'),default='rounded')
    ap.add_argument('--kernel',choices=('bounded','single'),default='bounded')
    ap.add_argument('--correction',choices=('none','quartile','octile','quadratic'),default='quartile')
    ap.add_argument('--extra-k',type=int,choices=(0,1),default=0)
    ap.add_argument('--late-k-delta',type=int,default=0)
    ap.add_argument('--out',type=Path,required=True)
    ap.add_argument('--rounds',type=int,default=35)
    ap.add_argument('--free-global',action='store_true')
    a=ap.parse_args();start=time.time();_,_,oracle=ps.ra.load_everything();n=ps.ra.MAX_X
    roots=np.arange(2048,dtype=np.int64)
    if a.table=='existing':C=tb.coefficient_table(oracle._model.MODEL,a.kernel)
    elif a.table=='nearest':C=np.rint(2.0**37/(2*roots+4097).astype(float)**2).astype(np.int64)
    else:
        record=json.loads(a.table_file.read_text());C=np.asarray(record['independent_root_fit']['C'],np.int64)
    seed=tb.seed_table(C,a.seed_mode) if a.table!='independent' else np.asarray(record['independent_root_fit']['seed'],np.int64)
    sc=None
    if a.seed_correction_file:
        sc=json.loads(a.seed_correction_file.read_text());C=np.asarray(sc['C'],np.int64);seed=np.asarray(sc['base_seed'],np.int64)
        sc_table=np.asarray(sc['correction_table'],np.int64)
    assert C.shape==seed.shape==(2048,)
    F=np.zeros((n,34),np.int8);fixed=np.zeros(n,np.int64);target=np.empty(n,np.uint64);tol=np.empty(n,np.uint64)
    old=list(map(int,oracle.ANGLES));keys=np.empty(n,np.uint64);u_hash=hashlib.sha256();top_failures=0;wrap_mismatches=0;correction_overflows=0;seed_overflows=0
    for lo in range(0,n,65536):
        hi=min(lo+65536,n);x=np.arange(lo+1,hi+1,dtype=np.int64)
        leading=np.searchsorted(1<<np.arange(22,dtype=np.int64),x,side='right')-1;k=(21-leading)//2;norm=x<<(2*k)
        q=np.sqrt(4*norm).astype(np.int64);assert np.all(q*q<=4*norm) and np.all(4*norm<(q+1)*(q+1))
        v=q-2048;d=2*q+1;h=(16*norm-d*d)//16
        current_seed=seed[v]
        if sc is not None:
            rb=sc['root_high_bits'];hb=sc['reflected_residual_high_bits']
            region=((v>>(11-rb))<<hb)|((h^(h>>10))>>(10-hb));current_seed=current_seed+sc_table[region]
        seed_overflows+=int(np.sum((current_seed<-16)|(current_seed>=16)))
        product=product_word11_coefficient(C[v],current_seed,h);u=signed_u(product);closed=balanced_u11(C[v],current_seed,h)
        wrap_mismatches+=int(np.sum(u!=closed));top_failures+=int(np.sum((((product>>15)^(product>>14))&1)!=1))
        u=u+tb.correction(u,a.correction);correction_overflows+=int(np.sum((u<-16384)|(u>=16384)))
        u_hash.update(u.astype('<i8').tobytes());word=coarse_word11(v,u,k,extra_k=a.extra_k,late_k_delta=a.late_k_delta)
        z=word&((1<<27)-1);p=((z>>k)|(z<<(27-k)))&((1<<27)-1)
        w=p>>1;r=((w<<k)|(w>>(26-k)))&((1<<26)-1);corr=r&((1<<np.minimum(k,10))-1)
        for j in range(26):F[lo:hi,j]=(r>>j)&1
        for j in range(7):F[lo:hi,26+j]=(corr>>j)&1
        F[lo:hi,33]=1
        for j in (7,8,9):fixed[lo:hi]+=((corr>>j)&1)*(1<<(40+j))
        keys[lo:hi]=r.astype(np.uint64)|(corr.astype(np.uint64)<<np.uint64(26))
        target[lo:hi],tol[lo:hi]=ps.ra.reference(x)
    base,e0raw,_=ps.ra.exact_screen(F,fixed,target,tol,old)
    report={'notice':NOTICE,'status':'ROOT11_INTEGER_MODEL_PHASE_FIT_ONLY','full_domain_inputs':n,
        'parameters':{'table':a.table,'table_file':str(a.table_file) if a.table_file else None,'kernel':a.kernel,
            'correction':a.correction,'extra_k':a.extra_k,'late_k_delta':a.late_k_delta,'seed_mode':sc.get('seed_mode','rounded') if sc else a.seed_mode,'seed_correction_file':str(a.seed_correction_file) if a.seed_correction_file else None},'C':C.tolist(),'seed':seed.tolist(),
        'seed_correction_sha256':hashlib.sha256(a.seed_correction_file.read_bytes()).hexdigest() if a.seed_correction_file else None,
        'five_bit_seed_overflows':seed_overflows,
        'physical_product_closed_formula_mismatches':wrap_mismatches,'physical_product_top_retirement_failures':top_failures,
        'corrected_product_signed15_overflows':correction_overflows,'corrected_U_sha256':u_hash.hexdigest(),
        'frozen_angles':base,'free_global':a.free_global,'native_whole_circuit_built':False,'official_panels_run':0}
    a.out.parent.mkdir(parents=True,exist_ok=True)
    print('INITIAL',json.dumps({k:v for k,v in report.items() if k not in ('C','seed')}),flush=True)
    if wrap_mismatches or top_failures or correction_overflows or seed_overflows:
        report['status']='FAILED_ROOT11_PRODUCT_INVARIANT_MODEL';a.out.write_text(json.dumps(report,indent=2)+'\n');return
    order=np.argsort(keys,kind='stable');same=keys[order[1:]]==keys[order[:-1]]
    l=order[:-1][same];r=order[1:][same];bad=np.abs((target[r]-target[l]).view(np.int64))>tol[r]+tol[l]
    report['incompatible_identical_feature_pairs']=int(np.sum(bad))
    if np.any(bad):
        i=int(np.flatnonzero(bad)[0]);report['collision_x_pair']=[int(l[i])+1,int(r[i])+1]
        report['status']='FAILED_ROOT11_IDENTICAL_PHASE_FEATURES';a.out.write_text(json.dumps(report,indent=2)+'\n');return
    unit=float(1<<27);e0=e0raw.astype(float)/unit;tt=tol.astype(float)/unit
    nfree=34 if a.free_global else 33
    active=set(np.argpartition(tt-np.abs(e0),4000)[:4000].tolist());history=[]
    for iteration in range(a.rounds):
        idx=np.asarray(sorted(active),np.int64);matrix=F[idx,:nfree].astype(float);ones=np.ones((len(idx),1))
        upper=np.vstack([np.hstack([matrix,ones]),np.hstack([-matrix,ones])]);bounds=np.r_[tt[idx]-e0[idx],tt[idx]+e0[idx]]
        objective=np.zeros(nfree+1);objective[-1]=-1
        solved=linprog(objective,A_ub=upper,b_ub=bounds,bounds=[(None,None)]*(nfree+1),method='highs')
        assert solved.status==0,solved.message
        delta=solved.x[:-1];margin=solved.x[-1];errors=e0.copy()
        for lo in range(0,n,100000):
            hi=min(lo+100000,n);errors[lo:hi]+=F[lo:hi,:nfree].astype(float)@delta
        slack=tt-np.abs(errors);actual=float(slack.min())
        row={'iteration':iteration,'active_inputs':len(idx),'LP_margin_units37':float(margin),'full_domain_margin_units37':actual,'seconds':time.time()-start}
        history.append(row);print('LP',json.dumps(row),flush=True)
        if actual>=margin-1e-7:break
        active.update(np.argpartition(slack,3000)[:3000].tolist())
    new=[old[i]+int(round(delta[i]*(1<<13))) for i in range(nfree)]+([] if a.free_global else [0])
    screen,_,phase=ps.ra.exact_screen(F,fixed,target,tol,new);rotations=sum(bool(x%(1<<47)) for x in new)
    report.update(status='EXACT_ROOT11_ALL_INPUT_PHASE_MODEL_ONLY',new_angles_units50=new,
        refit=screen,history=history,LP_converged=bool(actual>=margin-1e-7),generic_rotations=rotations,
        phase50_sha256=hashlib.sha256(phase.astype('<u8').tobytes()).hexdigest(),
        refit_rotation_charge=ps.ra.rotation_charge(screen['minimum_margin_units64'],rotations)[0] if screen['minimum_margin_units64']>0 else None,
        seconds=time.time()-start)
    a.out.write_text(json.dumps(report,indent=2)+'\n')
    print('RESULT',json.dumps({k:v for k,v in report.items() if k not in ('C','seed','new_angles_units50','history')}),flush=True)


if __name__=='__main__':main()
