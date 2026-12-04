# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0.
# Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Bounded full-domain phase fit for a root11 divider with one extra output bit.

The row36 recurrence uses38-bit turn units and a27-bit routed endpoint ring.
There is no native endpoint, complete circuit, or resource qualification here.
"""
from pathlib import Path
import argparse
import hashlib
import json
import time
import numpy as np
from scipy.optimize import linprog
import precision_sensitivity as ps
from root11_product import product_word11_coefficient,balanced_u11,signed_u


def phase_word38(v,U,k,late_k_delta=0,extra_k=0):
    d=4097+2*v;product=U&32767;r=2048-d
    phase=np.full(len(v),-((1<<38)-(1<<30)),dtype=np.int64)
    for j in range(9,37):
        sign=(r<0).astype(np.int64);phase-=sign<<(38-j)
        if j<=23:
            bit=(product>>(23-j))&1
            if j==9:bit=-bit
            raw=2*r+(2*sign-1)*d+bit
        elif j==24:raw=2*r+(2*sign-1)*d
        else:
            base_cut=min(10,max(0,j-26)+extra_k) if extra_k and j>=27 else (j-26 if j>=28 else 0)
            cut=max(0,min(10,base_cut+late_k_delta));V=d//2
            A=((((V>>(cut+1))+((V>>cut)&1))<<(cut+1))-(V&1)) if cut else V
            u=(r-1)//2;raw=2*(2*u+sign+(2*sign-1)*A)+1
        nextu=((raw//2+4096)&8191)-4096;r=2*nextu+(raw&1)
    phase-=(r<0).astype(np.int64)*2;p=(phase-1)&((1<<38)-1)
    return ((p<<k)+(p>>(28-k)))&((1<<38)-1)


def exact_screen(F,fixed,target,tol,angles):
    phase=fixed.copy()
    for i,angle in enumerate(angles):
        if angle:phase+=F[:,i].astype(np.int64)*np.int64(angle%(1<<50))
    phase&=(1<<50)-1
    error=((phase.astype(np.uint64)<<np.uint64(14))-target).view(np.int64)
    margin=tol.astype(np.int64)-np.abs(error);worst=int(np.argmin(margin))
    report=dict(failures=int(np.sum(margin<0)),minimum_margin_units64=int(margin[worst]),
                minimum_margin_x=worst+1,worst_error_over_tolerance=float(np.max(np.abs(error)/tol)))
    return report,error,phase


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--seed-table',type=Path,required=True)
    ap.add_argument('--late-k-delta',type=int,default=0);ap.add_argument('--rounds',type=int,default=24)
    ap.add_argument('--extra-k',type=int,choices=(0,1),default=0)
    ap.add_argument('--out',type=Path,required=True);a=ap.parse_args();began=time.monotonic()
    record=json.loads(a.seed_table.read_text());C=np.asarray(record['C'],np.int64);seed=np.asarray(record['base_seed'],np.int64)
    extra_bits=record.get('coefficient_extra_bits',0)
    physical=product_word11_coefficient;closed_form=balanced_u11;fine_source_sha256=None
    if extra_bits:
        import root11_fine_coefficient as fine
        physical=lambda c,s,h:fine.product(c,s,h,extra_bits)
        closed_form=lambda c,s,h:fine.balanced(c,s,h,extra_bits)
        fine_source_sha256=hashlib.sha256(Path(fine.__file__).read_bytes()).hexdigest()
    delta=np.asarray(record['correction_table'],np.int64);rb=record['root_high_bits'];hb=record['reflected_residual_high_bits']
    n=ps.ra.MAX_X;F=np.zeros((n,35),np.int8);fixed=np.zeros(n,np.int64);target=np.empty(n,np.uint64);tol=np.empty(n,np.uint64)
    mismatches=0;high_failures=0;seed_overflows=0;word_hash=hashlib.sha256()
    for lo in range(0,n,65536):
        hi=min(n,lo+65536);x=np.arange(lo+1,hi+1,dtype=np.int64)
        leading=np.searchsorted(1<<np.arange(22,dtype=np.int64),x,side='right')-1;k=(21-leading)//2;norm=x<<(2*k)
        q=np.sqrt(4*norm).astype(np.int64);assert np.all(q*q<=4*norm) and np.all((q+1)*(q+1)>4*norm)
        v=q-2048;d=2*q+1;h=(16*norm-d*d)//16
        region=((v>>(11-rb))<<hb)|((h^(h>>10))>>(10-hb));s=seed[v]+delta[region]
        product=physical(C[v],s,h);u=signed_u(product)
        mismatches+=int(np.sum(u!=closed_form(C[v],s,h)))
        high_failures+=int(np.sum((((product>>15)^(product>>14))&1)!=1));seed_overflows+=int(np.sum((s<-16)|(s>=16)))
        word=phase_word38(v,u,k,a.late_k_delta,a.extra_k);word_hash.update(word.astype('<u8').tobytes())
        z=word&((1<<28)-1);p=((z>>k)|(z<<(28-k)))&((1<<28)-1);w=p>>1
        r=((w<<k)|(w>>(27-k)))&((1<<27)-1);corr=r&((1<<np.minimum(k,10))-1)
        for j in range(27):F[lo:hi,j]=(r>>j)&1
        for j in range(7):F[lo:hi,27+j]=(corr>>j)&1
        F[lo:hi,34]=1
        for j in (7,8,9):fixed[lo:hi]+=((corr>>j)&1)*(1<<(40+j))
        target[lo:hi],tol[lo:hi]=ps.ra.reference(x)
    assert mismatches==high_failures==seed_overflows==0,(mismatches,high_failures,seed_overflows)
    old=[1<<(13+j) for j in range(27)]+[1<<(40+j) for j in range(7)]+[0]
    baseline,e0raw,_=exact_screen(F,fixed,target,tol,old)
    unit=float(1<<27);e0=e0raw.astype(float)/unit;tt=tol.astype(float)/unit;del e0raw
    report=dict(status='EXTRA_QUOTIENT_BIT_MODEL_PHASE_FIT_ONLY',seed_table=str(a.seed_table.resolve()),
        seed_table_sha256=hashlib.sha256(a.seed_table.read_bytes()).hexdigest(),late_k_delta=a.late_k_delta,extra_k=a.extra_k,
        input_domain=n,phase_word_units=38,phase_ring_bits=27,variable_angle_sites=34,
        baseline=baseline,integer_phase_word38_sha256=word_hash.hexdigest(),physical_product_mismatches=0,
        product_top_retirement_failures=0,seed_five_bit_overflows=0,native_endpoint_built=False,
        native_whole_circuit_built=False,official_salt_panels_run=0,
        coefficient_extra_bits=extra_bits,fine_product_source_sha256=fine_source_sha256,
        source_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest())
    print('INITIAL',json.dumps(report),flush=True)
    active=set(np.argpartition(tt-np.abs(e0),4000)[:4000].tolist());history=[]
    for iteration in range(a.rounds):
        idx=np.asarray(sorted(active),np.int64);matrix=F[idx,:34].astype(float);ones=np.ones((len(idx),1))
        upper=np.vstack([np.hstack([matrix,ones]),np.hstack([-matrix,ones])]);bounds=np.r_[tt[idx]-e0[idx],tt[idx]+e0[idx]]
        objective=np.zeros(35);objective[-1]=-1
        solved=linprog(objective,A_ub=upper,b_ub=bounds,bounds=[(None,None)]*35,method='highs')
        assert solved.status==0,solved.message
        adjust=solved.x[:-1];margin=float(solved.x[-1]);error=e0.copy()
        for lo in range(0,n,100000):
            hi=min(n,lo+100000);error[lo:hi]+=F[lo:hi,:34].astype(float)@adjust
        slack=tt-np.abs(error);actual=float(slack.min())
        row=dict(iteration=iteration,active_inputs=len(idx),LP_margin_units37=margin,
                 full_domain_margin_units37=actual,seconds=time.monotonic()-began)
        history.append(row);print('LP',json.dumps(row),flush=True)
        if actual>=margin-1e-7:break
        active.update(np.argpartition(slack,3000)[:3000].tolist())
    angles=[old[i]+int(round(adjust[i]*(1<<13))) for i in range(34)]+[0]
    screen,_,phase=exact_screen(F,fixed,target,tol,angles)
    rotations=sum(bool(value%(1<<47)) for value in angles)
    report.update(status='EXACT_FULL_DOMAIN_EXTRA_BIT_PHASE_MODEL_ONLY',refit=screen,
        new_angles_units50=angles,LP_converged=actual>=margin-1e-7,history=history,
        phase50_sha256=hashlib.sha256(phase.astype('<u8').tobytes()).hexdigest(),generic_rotations=rotations,
        refit_rotation_charge=ps.ra.rotation_charge(screen['minimum_margin_units64'],rotations)[0] if screen['minimum_margin_units64']>0 else None,
        seconds=time.monotonic()-began)
    a.out.parent.mkdir(parents=True,exist_ok=True);a.out.write_text(json.dumps(report,indent=2)+'\n')
    print('RESULT',json.dumps({k:v for k,v in report.items() if k not in ('history','new_angles_units50')}),flush=True)


if __name__=='__main__':main()
