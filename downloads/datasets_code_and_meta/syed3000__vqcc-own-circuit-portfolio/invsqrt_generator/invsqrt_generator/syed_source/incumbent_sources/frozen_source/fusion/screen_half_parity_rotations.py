# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0.
# Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Bounded extra-parity-rotation architecture screen for the half numerator.

At an abstract simultaneous-register endpoint, parity can be formed and
erased with CNOTs. The actual native endpoint streams its reflections, so a
zero-ancilla insertion seam is not established here. This script uses that
favorable cost assumption and checks the numerical phase; it does not emit
a circuit or claim a native proof.
"""
from pathlib import Path
import argparse
import hashlib
import itertools
import json
import time
import numpy as np
from scipy.optimize import linprog
import precision_sensitivity as ps
import root12_half_rounding as hr

NOTICE='Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.'


def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--out',type=Path,required=True)
    ap.add_argument('--rounds',type=int,default=16);a=ap.parse_args();started=time.monotonic()
    _,_,o=ps.ra.load_everything();N=ps.ra.MAX_X
    F=np.empty((N,33),np.int8);fixed=np.zeros(N,np.int64);target=np.empty(N,np.uint64);tol=np.empty(N,np.uint64)
    routed=np.empty(N,np.uint32);digest=hashlib.sha256();physical_bad=0
    for lo in range(0,N,65536):
        hi=min(lo+65536,N);x=np.arange(lo+1,hi+1,dtype=np.uint64);_,ch=o._model.phase_units(x,return_chart=True)
        D=np.asarray(ch['D'],np.int64);s=np.asarray(ch['seed'],np.int64)//2;h=np.asarray(ch['h'],np.int64)
        v=np.asarray(ch['v'],np.int64);k=np.asarray(ch['flags'],np.int64)
        word=hr.product_word(D,s,h,0,True);u=((word+8192)&16383)-8192
        physical_bad+=int(np.sum(u!=hr.balanced_u(D,s,h,0,True)))
        physical_bad+=int(np.sum((((word>>14)^(word>>13))&1)!=1))
        word=ps.coarse_word(v,2*u,k,extra_k=1,extra_start=27)
        z=word&((1<<27)-1);p=((z>>k)|(z<<(27-k)))&((1<<27)-1);w=p>>1
        r=((w<<k)|(w>>(26-k)))&((1<<26)-1);routed[lo:hi]=r;digest.update(r.astype('<u4').tobytes())
        for j in range(26):F[lo:hi,j]=(r>>j)&1
        for j in range(7):F[lo:hi,26+j]=((r>>j)&1)*(k>j)
        for j in (7,8,9):fixed[lo:hi]+=((r>>j)&1)*(k>j)*(1<<(40+j))
        target[lo:hi],tol[lo:hi]=ps.ra.reference(x)
    assert physical_bad==0
    old=np.asarray(o.ANGLES[:33],np.int64);base=fixed.copy()
    for j in range(33):base+=F[:,j].astype(np.int64)*old[j]
    base&=(1<<50)-1;e0raw=((base.astype(np.uint64)<<np.uint64(14))-target).view(np.int64)
    e0=e0raw.astype(float)/(1<<27);tt=tol.astype(float)/(1<<27)
    initial=np.argpartition(tt-np.abs(e0),4000)[:4000];records=[];passed=[];cache={}
    a.out.parent.mkdir(parents=True,exist_ok=True)

    def feature(mask):
        if mask not in cache:cache[mask]=(np.bitwise_count(routed&np.uint32(mask))&1).astype(np.int8)
        return cache[mask]

    def fit(masks):
        extra=[feature(mask) for mask in masks];active=set(map(int,initial));hist=[];actual=None;angles=None
        for iteration in range(a.rounds):
            idx=np.asarray(sorted(active));matrix=np.column_stack([F[idx].astype(float)]+[x[idx].astype(float) for x in extra])
            ones=np.ones((len(idx),1));A=np.vstack([np.hstack([matrix,ones]),np.hstack([-matrix,ones])])
            b=np.r_[tt[idx]-e0[idx],tt[idx]+e0[idx]];c=np.zeros(matrix.shape[1]+1);c[-1]=-1
            sol=linprog(c,A_ub=A,b_ub=b,bounds=[(None,None)]*len(c),method='highs')
            assert sol.status==0,sol.message
            adjust=sol.x[:-1];margin=float(sol.x[-1]);hist.append(dict(iteration=iteration,active_inputs=len(idx),LP_margin_units37=margin))
            if margin<0:
                return dict(masks=list(masks),status='ACTIVE_SUBSET_LP_NEGATIVE',LP_upper_margin_units37=margin,history=hist)
            error=e0.copy()
            for lo in range(0,N,100000):
                hi=min(lo+100000,N);error[lo:hi]+=F[lo:hi].astype(float)@adjust[:33]
                for j,values in enumerate(extra):error[lo:hi]+=values[lo:hi]*adjust[33+j]
            slack=tt-np.abs(error);actual=float(slack.min());hist[-1]['full_margin_units37']=actual
            if actual>=margin-1e-7:break
            active.update(map(int,np.argpartition(slack,3000)[:3000]))
        values=np.r_[old,np.zeros(len(masks),np.int64)]+np.rint(adjust*(1<<13)).astype(np.int64)
        phase=fixed.copy()
        for j in range(33):phase+=F[:,j].astype(np.int64)*values[j]
        for j,x in enumerate(extra):phase+=x.astype(np.int64)*values[33+j]
        phase&=(1<<50)-1;error=((phase.astype(np.uint64)<<np.uint64(14))-target).view(np.int64)
        margins=tol.astype(np.int64)-np.abs(error);minimum=int(margins.min());rotations=sum(bool(int(v)%(1<<47)) for v in values)
        charge=ps.ra.rotation_charge(minimum,rotations)[0] if minimum>0 else None
        cost=46*(1456.5703125-7+0.25+charge) if charge is not None else None
        return dict(masks=list(masks),status='FULL_DOMAIN_INTEGER_PHASE_SCREEN',history=hist,
                    failures=int(np.sum(margins<0)),minimum_margin_units64=minimum,minimum_margin_x=int(np.argmin(margins))+1,
                    new_angles_units50=list(map(int,values)),generic_rotations=rotations,rotation_charge=charge,
                    conditional_cost_with_same_native_finishing=cost,
                    conditional_saving_over_bank=79392.63819435214-cost if cost is not None else None,
                    phase50_sha256=hashlib.sha256(phase.astype('<u8').tobytes()).hexdigest())

    masks=sorted(set([m for m in range(1,64) if m.bit_count()>1]+[(1<<i)|(1<<j) for i in range(6) for j in range(6,26)]))
    for i,mask in enumerate(masks):
        row=fit([mask]);records.append(row)
        if row.get('failures')==0:passed.append(row)
        if i%12==0 or row.get('failures')==0:print(json.dumps(dict(index=i,mask=mask,status=row['status'],margin=row.get('minimum_margin_units64',row.get('LP_upper_margin_units37')),seconds=time.monotonic()-started)),flush=True)
        cache.pop(mask,None)
        if row.get('conditional_saving_over_bank',-1) is not None and row.get('conditional_saving_over_bank',-1)>=880:break
    if not passed:
        ordered=sorted(records,key=lambda r:r.get('LP_upper_margin_units37',r.get('minimum_margin_units64',-1e20)/(1<<27)),reverse=True)[:8]
        for left,right in itertools.combinations(ordered,2):
            row=fit([left['masks'][0],right['masks'][0]]);records.append(row)
            if row.get('failures')==0:passed.append(row)
            print(json.dumps(dict(pair=row['masks'],status=row['status'],margin=row.get('minimum_margin_units64',row.get('LP_upper_margin_units37')))),flush=True)
            if row.get('conditional_saving_over_bank',-1) is not None and row.get('conditional_saving_over_bank',-1)>=880:break
    report=dict(notice=NOTICE,status='BOUNDED_PARITY_ROTATION_ARCHITECTURE_SCREEN',full_domain_inputs=N,
                routed_endpoint_sha256=digest.hexdigest(),physical_bad=physical_bad,records=records,passes=passed,
                native_circuit_built=False,native_all_branch_proof=False,official_panels_run=0,
                parity_cost_is_optimistic=True,native_simultaneous_parity_seam_proved=False,
                source_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),seconds=time.monotonic()-started)
    a.out.write_text(json.dumps(report,indent=2)+'\n')
    print('RESULT',json.dumps(dict(tested=len(records),passed=len(passed),seconds=report['seconds'])),flush=True)


if __name__=='__main__':main()
