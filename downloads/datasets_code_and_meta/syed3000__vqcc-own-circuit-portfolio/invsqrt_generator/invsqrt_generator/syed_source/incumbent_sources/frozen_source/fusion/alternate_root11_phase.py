# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0.
# Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Alternate exact integer correction choices with a full-domain phase LP.

All choices obey seed/product invariants on their whole input regions.  This
is an arithmetic-model search and does not certify a compiled circuit.
"""
import argparse
import hashlib
import json
import time
from pathlib import Path
import numpy as np
from scipy.optimize import linprog
import precision_sensitivity as ps
from root11_product import product_word11_coefficient,balanced_u11,signed_u
from root11_divider import coarse_word11

NOTICE='Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.'


def features(word,k):
    z=word&((1<<27)-1);p=((z>>k)|(z<<(27-k)))&((1<<27)-1)
    w=p>>1;r=((w<<k)|(w>>(26-k)))&((1<<26)-1);corr=r&((1<<np.minimum(k,10))-1)
    F=np.zeros((len(k),34),np.int8);fixed=np.zeros(len(k),np.int64)
    for j in range(26):F[:,j]=(r>>j)&1
    for j in range(7):F[:,26+j]=(corr>>j)&1
    F[:,33]=1
    for j in (7,8,9):fixed+=((corr>>j)&1)*(1<<(40+j))
    return F,fixed


def refit(F,fixed,target,tol,base_angles,relative=True):
    n=len(target);base,e0raw,_=ps.ra.exact_screen(F,fixed,target,tol,base_angles)
    e0=e0raw.astype(float)/(1<<27);tt=tol.astype(float)/(1<<27)
    active=set(np.argpartition((tt-np.abs(e0))/tt,4000)[:4000].tolist());history=[]
    for iteration in range(30):
        idx=np.asarray(sorted(active),np.int64);matrix=F[idx,:33].astype(float)
        slackcol=tt[idx,None] if relative else np.ones((len(idx),1))
        upper=np.vstack([np.hstack([matrix,slackcol]),np.hstack([-matrix,slackcol])]);bounds=np.r_[tt[idx]-e0[idx],tt[idx]+e0[idx]]
        objective=np.zeros(34);objective[-1]=-1
        result=linprog(objective,A_ub=upper,b_ub=bounds,bounds=[(None,None)]*34,method='highs')
        assert result.status==0,result.message
        delta=result.x[:-1];margin=result.x[-1];errors=e0.copy()
        for lo in range(0,n,100000):
            hi=min(lo+100000,n);errors[lo:hi]+=F[lo:hi,:33].astype(float)@delta
        slack=tt-np.abs(errors)
        if relative:slack/=tt
        actual=float(slack.min());history.append({'iteration':iteration,'active_inputs':len(idx),'LP_margin':float(margin),'full_domain_margin':actual,'relative_margin':relative})
        if actual>=margin-1e-7:break
        active.update(np.argpartition(slack,3000)[:3000].tolist())
    angles=[base_angles[i]+int(round(delta[i]*(1<<13))) for i in range(33)]+[0]
    screen,_,phase=ps.ra.exact_screen(F,fixed,target,tol,angles)
    return angles,screen,phase,history


def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--seed-table',type=Path,required=True)
    ap.add_argument('--initial-angles',type=Path);ap.add_argument('--extra-k',type=int,default=0)
    ap.add_argument('--late-k-delta',type=int,default=-1);ap.add_argument('--iterations',type=int,default=8)
    ap.add_argument('--out',type=Path,required=True);a=ap.parse_args();start=time.time();n=ps.ra.MAX_X
    _,_,oracle=ps.ra.load_everything();original=list(map(int,oracle.ANGLES));angles=original
    if a.initial_angles:angles=json.loads(a.initial_angles.read_text())['new_angles_units50']
    contract=json.loads(a.seed_table.read_text());C=np.asarray(contract['C'],np.int64);seed=np.asarray(contract['base_seed'],np.int64)
    rb=contract['root_high_bits'];hb=contract['reflected_residual_high_bits'];cells=1<<(rb+hb)
    table=np.asarray(contract['correction_table'],np.int64);words=np.empty((7,n),np.int64)
    valid_cells=np.ones((7,cells),bool);region=np.empty(n,np.int64);ks=np.empty(n,np.int64)
    target=np.empty(n,np.uint64);tol=np.empty(n,np.uint64)
    for lo in range(0,n,65536):
        hi=min(lo+65536,n);x=np.arange(lo+1,hi+1,dtype=np.int64)
        leading=np.searchsorted(1<<np.arange(22,dtype=np.int64),x,side='right')-1;k=(21-leading)//2;norm=x<<(2*k)
        q=np.sqrt(4*norm).astype(np.int64);assert np.all(q*q<=4*norm) and np.all(4*norm<(q+1)*(q+1))
        v=q-2048;h=(16*norm-(2*q+1)**2)//16;reg=((v>>(11-rb))<<hb)|((h^(h>>10))>>(10-hb))
        region[lo:hi]=reg;ks[lo:hi]=k;target[lo:hi],tol[lo:hi]=ps.ra.reference(x)
        for delta in range(7):
            ss=seed[v]+delta;product=product_word11_coefficient(C[v],ss,h);u=signed_u(product)
            valid=(ss>=-16)&(ss<16)&(u==balanced_u11(C[v],ss,h))&(((((product>>15)^(product>>14))&1)==1))
            valid_cells[delta,np.unique(reg[~valid])]=False
            words[delta,lo:hi]=coarse_word11(v,u,k,extra_k=a.extra_k,late_k_delta=a.late_k_delta)
    counts=np.bincount(region,minlength=cells);care=counts>0;a.out.mkdir(parents=True,exist_ok=True)
    print(json.dumps({'event':'cached','inputs':n,'care_cells':int(care.sum()),'seconds':time.time()-start}),flush=True)
    history=[];seen=set()
    for iteration in range(a.iterations):
        scores=np.full((7,cells),np.inf)
        for delta in range(7):
            phase=ps.fitted_phase(words[delta],ks,angles)
            error=((phase.astype(np.uint64)<<np.uint64(14))-target).view(np.int64)
            margin=1-np.abs(error)/tol
            np.minimum.at(scores[delta],region,margin)
        scores[~valid_cells]=-np.inf;choice=np.argmax(scores,axis=0);choice[~care]=0
        changes=int(np.sum(choice!=table));table=choice
        signature=tuple(table.tolist())
        if signature in seen:
            print(json.dumps({'event':'repeated_table','iteration':iteration,'changes':changes}),flush=True);break
        seen.add(signature)
        word=words[table[region],np.arange(n)];F,fixed=features(word,ks)
        angles,screen,phase,lp=refit(F,fixed,target,tol,original,relative=True)
        if screen['minimum_margin_units64']>0:
            angles,screen,phase,lp=refit(F,fixed,target,tol,original,relative=False)
        record={'iteration':iteration,'table_changes':changes,'refit':screen,'phase50_sha256':hashlib.sha256(phase.astype('<u8').tobytes()).hexdigest(),
            'new_angles_units50':angles,'LP_history':lp,'seconds':time.time()-start}
        history.append(record)
        output=dict(contract);output.update(notice=NOTICE,status='EXACT_ALTERNATING_ROOT11_PHASE_MODEL_ONLY',correction_table=table.tolist(),
            new_angles_units50=angles,refit=screen,phase50_sha256=record['phase50_sha256'],
            extra_k=a.extra_k,late_k_delta=a.late_k_delta,whole_native_circuit_built=False,
            physical_invariants_pass_all_cells=True,official_panels_run=0,
            refit_rotation_charge=ps.ra.rotation_charge(screen['minimum_margin_units64'],33)[0] if screen['minimum_margin_units64']>0 else None,
            history=history,seconds=time.time()-start)
        (a.out/'model.json').write_text(json.dumps(output,indent=2)+'\n')
        print(json.dumps({k:v for k,v in record.items() if k not in ('new_angles_units50','LP_history')}),flush=True)
        if screen['minimum_margin_units64']>0:break


if __name__=='__main__':main()
