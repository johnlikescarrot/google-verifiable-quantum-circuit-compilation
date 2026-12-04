# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Repeated-q terminal padding and a native conditional common-factor shear.

Own component only; no complete repeated-place extractor or decoder.
"""
from pathlib import Path
import json
import random
import sys
import time
import numpy as np

ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT/'research/algorithm'),str(ROOT/'research/space')]
import hybrid_key_fused_aligned18 as H
from endpoint_allocation_counter import CountingBuilder
from two_endpoint_reference import ALG,F,q_constant
from tower_inverse import apply_inplace_linear
from quantum_reciprocal import xor_linear,bit_matrix
import rolling_tail as Tail
S=H.Synthesis
A=S.Arithmetic
km=H.km
NOTICE=Path(__file__).read_text().splitlines()[0][2:]


def trim(p):
    p=p[:]
    while p and not p[-1]:p.pop()
    return p
def product(a,b):return trim(ALG.product(a,b)) if a and b else []
def add(a,b):return trim(ALG.add(a,b))
def q(index):return [q_constant(index),1,1]
def derivative(p):return trim([p[k] if k&1 else 0 for k in range(1,len(p))])
def divrem(a,b):
    a=trim(a);b=trim(b);out=[0]*max(0,len(a)-len(b)+1)
    while a and len(a)>=len(b):
        offset=len(a)-len(b);v=F.mul(a[-1],F.invert(b[-1]));out[offset]=v
        for j,c in enumerate(b):a[offset+j]^=F.mul(v,c)
        a=trim(a)
    return trim(out),a
def gcd(a,b):
    while b:a,b=b,divrem(a,b)[1]
    return [F.mul(x,F.invert(a[-1])) for x in a]
def residue(p,index):
    rem=divrem(p,q(index))[1]+[0,0]
    # The physical GF24 node is alpha=theta+2*index.
    return (rem[0]^F.mul(2*index,rem[1]))|(rem[1]<<12)
def head_coefficients(value,index):
    return [(value&4095)^F.mul(2*index,value>>12),value>>12]
def scale(p,c):return [F.mul(x,c) for x in p]


def terminal_shape(slot):
    assert 0<=slot<=33
    result=[0,1] if slot%2==0 else [1]
    for later in range(slot+2,34,2):result=product(result,q(later))
    return result


def padding(weight,fresh):
    result=[0,1] if weight%2==0 else [1]
    for index in range(weight,34-int(weight%2==0),2):
        place=index if fresh else index//2
        result=product(result,q(place))
    return result


def algebra_audit():
    rng=random.Random(2026111392)
    pads=[]
    for weight in range(36):
        old,new=padding(weight,False),padding(weight,True)
        assert len(old)-1==len(new)-1==35-weight
        assert gcd(old,derivative(old))==[1]
        assert gcd(new,derivative(new))==[1]
        pads.append(dict(weight=weight,degree=35-weight,
                         old_padding_overlaps_last_active_place=bool(weight%2 and weight<35),
                         fresh_padding_squarefree=True))
    U=[1]
    for i in range(35):U=product(U,q(i//2))
    cases=rejected=old_bad=selected=reverse_checks=0
    for weight in range(36):
        for trial in range(4):
            roots=rng.sample(range(1,4096),weight)
            D=[1]
            for root in roots:D=product(D,[root,1])
            N=[]
            for root in roots:
                cofactor,rem=divrem(D,[root,1]);assert not rem
                value=F.mul(F.mul(rng.randrange(1,4096),root),ALG.evaluate_polynomial(U,root))
                N=add(N,scale(cofactor,value))
            nn,dd=N[:],D[:];heads=[];bad=False
            for i in range(weight):
                oldN=nn[:];nr=residue(nn,i//2);dr=residue(dd,i//2)
                if not nr:bad=True;rejected+=1;break
                P=head_coefficients(A.mul24(dr,A.inverse24(nr)),i//2);heads.append(P)
                nn,rem=divrem(add(dd,product(P,nn)),q(i//2));assert not rem
                dd=oldN
            if bad:continue
            assert not nn and len(dd)==1 and dd[0]
            heads += [[0,0] for _ in range(35-weight)]
            if weight==35:
                childN=[1];childD=heads[34][:]
            elif weight%2:
                childN=[1];childD=[]
            else:
                childN=[];childD=[0,1]
            for i in range(33,-1,-1):
                P=heads[i];r=34-i
                source_zero=residue(childD,i//2)==0
                flag=bool(i and source_zero)
                if flag:
                    assert i>=weight and not any(P) and not childD
                    assert trim(childN)==trim(scale(terminal_shape(i),childN[-1]))
                    selected+=1
                if i<weight:assert not source_zero,(weight,i)
                effective=q(i) if flag else q(i//2)
                parent=add(product(P,childD),product(effective,childN))
                # Undo exactly the public-shape shear before the old return.
                restored=parent[:]
                if flag:
                    delta=q_constant(i)^q_constant(i//2)
                    restored=add(restored,scale(terminal_shape(i),F.mul(delta,parent[-1])))
                assert trim(restored)==trim(add(product(P,childD),product(q(i//2),childN)))
                reverse_checks+=1
                childN,childD=childD,parent
            assert childD[-1]
            inv=F.invert(childD[-1]);outN=trim(scale(childN,inv));outD=trim(scale(childD,inv))
            assert outD==trim(product(D,padding(weight,True)))
            # The unnormalized head sequence can choose a common scalar forN.
            # Rational equality is the exact projective contract.
            assert trim(product(outN,D))==trim(product(N,outD))
            if weight%2 and weight<35:
                assert residue(padding(weight,False), (weight-1)//2)==0
                assert residue(padding(weight,True), (weight-1)//2)!=0
                old_bad+=1
            cases+=1
    return dict(all_weight_padding_rows=pads,classical_complete_pairs=cases,
                finite_zero_rejections=rejected,old_odd_boundary_collisions=old_bad,
                selected_fresh_factor_folds=selected,exact_shear_reverse_checks=reverse_checks)


def fixed_add(builder,source,target,c):
    if c:xor_linear(builder,source,target,tuple(F.mul(c,1<<bit) for bit in range(12)))


def flag_from_D(builder,D,place):
    flag=builder.alloc_qubits(1)
    apply_inplace_linear(builder,S.flat(D),S.residue_view_rows(len(D)-1,place))
    Tail.zero_xor(builder,S.flat(D[:2]),flag[0])
    apply_inplace_linear(builder,S.flat(D),S.residue_view_rows(len(D)-1,place,True))
    return flag


def erase_flag(builder,D,place,flag):
    measured=builder.alloc_bits(1);builder.hmr(flag,measured)
    apply_inplace_linear(builder,S.flat(D),S.residue_view_rows(len(D)-1,place))
    # Guard the complete zero-phase ladder, giving exactly11 meanT per fresh mask.
    builder.push_condition(measured[0]);Tail.zero_phase(builder,S.flat(D[:2]),measured[0]);builder.pop_condition()
    apply_inplace_linear(builder,S.flat(D),S.residue_view_rows(len(D)-1,place,True))
    builder.free(measured);builder.free(flag)


def carry_fanout(builder,Y,flag,shape,delta):
    assert len(shape)==len(Y)-2 and shape[-1]==1 and delta
    pivot=Y[len(shape)-1]
    for j,c in enumerate(shape[:-1]):fixed_add(builder,pivot,Y[j],c)
    H.Query.linear_scale(builder,pivot,F.invert(delta))
    builder.ccx(flag[0],Y[-1],pivot)
    H.Query.linear_scale(builder,pivot,delta)
    for j,c in enumerate(shape[:-1]):fixed_add(builder,pivot,Y[j],c)


def prefix(builder,N,D,P,slot):
    r=len(N);place=slot//2;shape=terminal_shape(slot)
    assert r==34-slot and len(shape)==r
    flag=flag_from_D(builder,D,place)
    temp=builder.alloc_qubits(24);out=list(N)+[temp[:12],temp[12:]]
    apply_inplace_linear(builder,S.flat(out),S.prefix_rows(r,place))
    carry_fanout(builder,out,flag,shape,q_constant(slot)^q_constant(place))
    S.evaluate_low(builder,out)
    for beta,target in enumerate(out):
        S.evaluation_view(builder,D,beta);S.evaluation_view(builder,P,beta)
        S.accumulate_product(builder,D[0],P[0],target)
        S.evaluation_view(builder,P,beta);S.evaluation_view(builder,D,beta)
    S.evaluate_low(builder,out,True)
    fixed_add(builder,P[1],P[0],2*place)
    builder.swap(S.flat(P),temp)
    oldP=builder.alloc_bits(24);builder.hmr(temp,oldP);builder.free(temp)
    erase_flag(builder,D,place,flag)
    return S.Record(id(builder),r,place,A.make_record(builder,oldP,delta=2048,guarded=False))


def closing(builder,N,D,P,slot,record):
    flag=flag_from_D(builder,D,slot//2)
    carry_fanout(builder,list(N)+list(P),flag,terminal_shape(slot),q_constant(slot)^q_constant(slot//2))
    erase_flag(builder,D,slot//2,flag)
    S.emit_closing(builder,N,D,P,record)


def native_audit():
    rng=random.Random(2026111393);rows=[]
    for r in (1,2,3,7):
        slot=34-r;b=km.CircuitBuilder()
        P=[b.create_quantum_register(12,f'P{i}') for i in range(2)]
        N=[b.create_quantum_register(12,f'N{i}') for i in range(r)]
        D=[b.create_quantum_register(12,f'D{i}') for i in range(r+1)]
        inputs=P+N+D;outputs=D+N+P
        probe=b.create_classical_register(12*len(outputs),'parent_probe')
        rec=prefix(b,N,D,P,slot);b.cz(probe,S.flat(outputs));closing(b,N,D,P,slot,rec)
        circuit=b.finish_circuit();values=[];phases=[];masks=[];selected=0
        for shot in range(256):
            p=[rng.randrange(4096) for _ in range(2)]
            n=[rng.randrange(4096) for _ in range(r)]
            d=[rng.randrange(4096) for _ in range(r+1)]
            if shot%2==0:
                p=[0,0];d=[0]*(r+1);n=scale(terminal_shape(slot),rng.randrange(1,4096));selected+=1
            elif residue(d,slot//2)==0:d[0]^=1
            selected_q=q(slot) if not any(d) else q(slot//2)
            y=add(product(selected_q,n),product(p,d));y=(y+[0]*(r+2))[:r+2]
            output=d+y;mask=[rng.randrange(4096) for _ in output]
            values.append(p+n+d);masks.append(mask)
            phases.append(sum((x&m).bit_count() for x,m in zip(output,mask))&1)
        values=np.array(values,dtype=np.int64);masks=np.array(masks,dtype=np.int64)
        for seed in (91,192):
            sim=km.Simulator(batch_size=len(values),seed=seed);sim.use_same_registers_as(circuit)
            for j,word in enumerate(inputs):sim.write_across_shots(word,bit_matrix(values[:,j],12))
            for j in range(len(outputs)):sim.write_across_shots(probe[12*j:12*(j+1)],bit_matrix(masks[:,j],12))
            sim.do(circuit)
            assert all(np.array_equal(sim.read_across_shots(word),bit_matrix(values[:,j],12)) for j,word in enumerate(inputs))
            assert not sim.read_across_shots([km.q(i) for i in range(12*len(inputs),circuit.num_qubits)]).any()
            assert np.array_equal(sim.read_phase_flipped_across_shots(),np.array(phases,dtype=bool))
        base=CountingBuilder();pp=[base.create_quantum_register(12,f'p{i}') for i in range(2)]
        nn=[base.create_quantum_register(12,f'n{i}') for i in range(r)]
        dd=[base.create_quantum_register(12,f'd{i}') for i in range(r+1)]
        rr=S.emit_prefix(base,nn,dd,pp,slot//2,guarded=False);S.emit_closing(base,nn,dd,pp,rr)
        counted=circuit.operation_statistics().num_toffoli_like
        assert counted-base.T==114,(r,counted,base.T)
        assert circuit.num_qubits-12*len(inputs)==25
        rows.append(dict(child_degree=r,slot=slot,native_cases=256,seeds=2,terminal_selected_cases=selected,
            T=counted,baseline_T=base.T,additional_static_T=114,additional_uniform_HMR_mean_T=92,
            helpers=25,zero_value_errors=True,zero_phase_errors=True,scratch_zero=True))
    return rows


if __name__=='__main__':
    started=time.monotonic();algebra=algebra_audit();native=native_audit()
    report=dict(copyright=NOTICE,status='EXACT_ALL_WEIGHT_PADDING_AND_NATIVE_CONDITIONAL_SHEAR_FOLD_COMPONENT',
        algebra=algebra,native=native,
        all33changed_slots=dict(additional_static_T=3762,additional_mean_T=3036,full_data_bits=864,
            unchanged_gauge_flag=1,fold_helpers=25,Q_proxy=890),
        only17postcutoff_slots=dict(additional_static_T=1938,additional_mean_T=1564,
            admission='Retains the inherited exclusion of weights and finite-zero exceptions beforecutoff17.'),
        no_new_persistent_quantum_flag=True,input_modulus_unchanged=True,
        output_common_padding_only=True,
        limitations=['This component does not construct the repeated-jet extractor or its carry normalizer.',
            'The source-zero selector is certified only on the ordinary extracted-head/true-tail domain tested and proved here; finite-zero exceptional extraction is not silently admitted.',
            'The replacement makes finalD use exactly the originalpadding polynomial for eachweight, preserving the old half-degree converter input distribution. Earlier finite-zero extraction admission still needs its own law.',
            'The field layouts and arbitrary diagonal probes pass only these native component fixtures; no official draw is run.'],
        elapsed_seconds=time.monotonic()-started)
    Path(__file__).with_suffix('.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(report,indent=2))
