# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0.
# Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Fit128 native A/S rows against exact full-domain root11 phase errors.

The acceptance grid changes one coefficient per root while retaining a fixed
high-bit seed correction and fixed endpoint angles.  It checks every product
wrap and retired bit.  The A/S search is exhaustive within the recorded C
offset grid and slope-parity restriction, not a global circuit lower bound.
"""
import argparse
import hashlib
import json
import time
from pathlib import Path
import numpy as np
import precision_sensitivity as ps
import root11_tables as tb
from root11_product import product_word11_coefficient,balanced_u11,signed_u
from root11_divider import coarse_word11
from root11_extra_bit_phase import phase_word38

NOTICE='Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.'


def phase50(word,k,angles,bits):
    ring=bits-11;whole=ring+1
    z=word&((1<<whole)-1);p=((z>>k)|(z<<(whole-k)))&((1<<whole)-1)
    w=p>>1;r=((w<<k)|(w>>(ring-k)))&((1<<ring)-1);corr=r&((1<<np.minimum(k,10))-1)
    phase=np.full(len(word),angles[ring+7],np.int64)
    for j in range(ring):phase+=((r>>j)&1)*angles[j]
    for j in range(7):phase+=((corr>>j)&1)*angles[ring+j]
    for j in (7,8,9):phase+=((corr>>j)&1)*(1<<(40+j))
    return phase&((1<<50)-1)


def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--seed-table',type=Path,required=True)
    ap.add_argument('--angles',type=Path,required=True);ap.add_argument('--phase-bits',type=int,choices=(37,38),default=38)
    ap.add_argument('--late-k-delta',type=int,default=-1);ap.add_argument('--radius',type=int,default=3)
    ap.add_argument('--extra-k',type=int,choices=(0,1),default=0)
    ap.add_argument('--kernel',choices=('bounded','single'),default='bounded');ap.add_argument('--free-s-parity',action='store_true')
    ap.add_argument('--out',type=Path,required=True);a=ap.parse_args();start=time.time();_,_,o=ps.ra.load_everything()
    contract=json.loads(a.seed_table.read_text());angle_record=json.loads(a.angles.read_text());angles=np.asarray(angle_record['new_angles_units50'],np.int64)
    assert len(angles)==a.phase_bits-11+8
    mode=contract.get('seed_mode','rounded');delta_table=np.asarray(contract['correction_table'],np.int64)
    extra_bits=contract.get('coefficient_extra_bits',0)
    physical=product_word11_coefficient;closed_form=balanced_u11;seed_fn=lambda c:tb.seed_table(c,mode)
    if extra_bits:
        import root11_fine_coefficient as fine
        physical=lambda c,s,h:fine.product(c,s,h,extra_bits)
        closed_form=lambda c,s,h:fine.balanced(c,s,h,extra_bits)
        seed_fn=lambda c:fine.seed_values(c,extra_bits,mode)
    rb=contract['root_high_bits'];hb=contract['reflected_residual_high_bits'];roots=np.arange(2048,dtype=np.int64)
    Cbase=np.rint(2.0**(37+extra_bits)/(2*roots+4097).astype(float)**2).astype(np.int64);offsets=np.arange(-a.radius,a.radius+1,dtype=np.int64)
    Ctables=Cbase[None,:]+offsets[:,None];seeds=np.asarray([seed_fn(c) for c in Ctables])
    margins=np.full((2048,len(offsets)),np.inf);unit_margins=np.full((2048,len(offsets)),(1<<63)-1,np.int64)
    invalid_counts=np.zeros((2048,len(offsets)),np.int64)
    for lo in range(0,ps.ra.MAX_X,65536):
        hi=min(lo+65536,ps.ra.MAX_X);x=np.arange(lo+1,hi+1,dtype=np.int64)
        leading=np.searchsorted(1<<np.arange(22,dtype=np.int64),x,side='right')-1;k=(21-leading)//2;norm=x<<(2*k)
        q=np.sqrt(4*norm).astype(np.int64);assert np.all(q*q<=4*norm) and np.all(4*norm<(q+1)*(q+1))
        v=q-2048;h=(16*norm-(2*q+1)**2)//16;region=((v>>(11-rb))<<hb)|((h^(h>>10))>>(10-hb))
        target,tol=ps.ra.reference(x)
        for j in range(len(offsets)):
            C=Ctables[j,v];seed=seeds[j,v]+delta_table[region];word=physical(C,seed,h);u=signed_u(word)
            invalid=(seed<-16)|(seed>=16)|(u!=closed_form(C,seed,h))|(((((word>>15)^(word>>14))&1)!=1))
            phaseword=phase_word38(v,u,k,a.late_k_delta,a.extra_k) if a.phase_bits==38 else coarse_word11(v,u,k,late_k_delta=a.late_k_delta,extra_k=a.extra_k)
            phase=phase50(phaseword,k,angles,a.phase_bits)
            error=((phase.astype(np.uint64)<<np.uint64(14))-target).view(np.int64);margin=tol.astype(np.int64)-np.abs(error)
            np.minimum.at(unit_margins[:,j],v,margin);np.minimum.at(margins[:,j],v,margin/tol)
            np.add.at(invalid_counts[:,j],v,invalid.astype(np.int64))
        if lo%524288==0:print(json.dumps({'inputs':hi,'seconds':time.time()-start}),flush=True)
    margins[invalid_counts>0]=-np.inf;a.out.mkdir(parents=True,exist_ok=True)
    grid=a.out/'acceptance.npz';np.savez_compressed(grid,Cbase=Cbase,offsets=offsets,relative_margins=margins,minimum_margin_units64=unit_margins,physical_invalid_counts=invalid_counts)
    oldA=np.asarray(contract.get('A') or o._model.MODEL['A'],np.int64);oldS=np.asarray(contract.get('S') or o._model.MODEL['S'],np.int64)
    newA=oldA.copy();newS=oldS.copy();rows=[];r=np.arange(16,dtype=np.int64)
    for address in range(128):
        v=np.arange(address*16,address*16+16);best=None;tried=0
        for S in range(64<<extra_bits):
            if not a.free_s_parity and (S&1)!=(oldS[address]&1):continue
            if a.kernel=='single':f=(S*(15-2*r)+8)//16
            else:
                f=np.zeros(16,np.int64)
                for i in range(4):
                    shift=3-i;sign=(r>>i)&1;carry=(((S>>shift)&1)*(1-sign)+((S>>(shift-1))&1)*sign) if shift else (S&1)*(1-sign)
                    f+=(1-2*sign)*((S>>(shift+1))+carry)
            for Cfirst in Cbase[v[0]]+offsets:
                A=int(Cfirst-f[0]);C=A+f;idx=C-Cbase[v]+a.radius
                if not 0<=A<(8192<<extra_bits) or np.any((idx<0)|(idx>=len(offsets))):continue
                score=margins[v,idx];tried+=1
                if np.any(~np.isfinite(score)):continue
                key=(float(score.min()),float(score.mean()),-abs(A-int(oldA[address]))-abs(S-int(oldS[address])))
                if best is None or key>best[0]:best=(key,A,S,C.copy(),idx.copy())
        if best is None:
            rows.append({'address':address,'status':'NO_PHYSICALLY_VALID_ROW_WITHIN_GRID','tried':tried});continue
        key,A,S,C,idx=best;newA[address]=A;newS[address]=S
        rows.append({'address':address,'status':'FITTED_LOCAL_ROW','A':A,'S':S,'minimum_relative_margin':key[0],
            'minimum_margin_units64':int(unit_margins[v,idx].min()),'tried':tried,'A_change':A-int(oldA[address]),'S_change':S-int(oldS[address])})
    if extra_bits:
        root_values=np.arange(2048,dtype=np.int64);rr=root_values&15;ss=newS[root_values>>4];C=newA[root_values>>4].copy()
        if a.kernel=='single':C+=(ss*(15-2*rr)+8)//16
        else:
            for i in range(4):
                shift=3-i;sign=(rr>>i)&1
                carry=(((ss>>shift)&1)*(1-sign)+((ss>>(shift-1))&1)*sign) if shift else (ss&1)*(1-sign)
                C+=(1-2*sign)*((ss>>(shift+1))+carry)
    else:C=tb.coefficient_table(o._model.MODEL,a.kernel,A=newA,S=newS)
    seed=seed_fn(C)
    output=dict(contract);output.update(notice=NOTICE,status='ROOT11_NATIVE_AS_FIT_FIXED_ANGLE_MODEL_ONLY',C=C.tolist(),base_seed=seed.tolist(),
        A=newA.tolist(),S=newS.tolist(),kernel=a.kernel,seed_mode=mode,phase_bits=a.phase_bits,late_k_delta=a.late_k_delta,extra_k=a.extra_k,
        coefficient_origin='128 native A/S rows, exact four-row bounded or single-round interpolation',
        free_s_parity=a.free_s_parity,angle_file=str(a.angles),angle_sha256=hashlib.sha256(a.angles.read_bytes()).hexdigest(),
        grid_sha256=hashlib.sha256(grid.read_bytes()).hexdigest(),rows=rows,
        full_domain_inputs=ps.ra.MAX_X,unfitted_rows=sum(row['status']!='FITTED_LOCAL_ROW' for row in rows),
        rows_with_nonnegative_margin=sum(row.get('minimum_relative_margin',-1)>=0 for row in rows),
        minimum_fixed_angle_relative_margin=min(row.get('minimum_relative_margin',-1e30) for row in rows),
        native_circuit_built=False,official_panels_run=0,seconds=time.time()-start)
    (a.out/'seed_contract.json').write_text(json.dumps(output,indent=2)+'\n')
    print(json.dumps({k:output[k] for k in ['status','unfitted_rows','rows_with_nonnegative_margin','minimum_fixed_angle_relative_margin','seconds']}),flush=True)


if __name__=='__main__':main()
