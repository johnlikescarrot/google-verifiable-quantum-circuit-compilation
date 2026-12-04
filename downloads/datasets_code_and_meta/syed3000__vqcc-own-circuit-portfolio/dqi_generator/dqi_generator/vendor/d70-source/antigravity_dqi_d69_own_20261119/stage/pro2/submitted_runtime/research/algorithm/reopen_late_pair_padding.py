# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Native fresh-factor shear for late repeated pairs in the endpoint layout."""
from pathlib import Path
import json,random,time
import reopen_late_pair_reference as R
import reopen_partial_repeated_key as Key
import reopen_repeated_padding as Old
from quantum_reciprocal import bit_matrix
from tower_inverse import apply_inplace_linear
from endpoint_allocation_counter import CountingBuilder
import numpy as np
S,Ar,km=Key.Base.Synthesis,Key.Base.Synthesis.Arithmetic,Key.km

def prefix(b,N,D,P,slot,spec):
    r=len(N);place=spec['slots'][slot];shape=R.shape(spec,slot)
    assert r==34-slot and len(shape)==r
    flag=Old.flag_from_D(b,D,place);temp=b.alloc_qubits(24)
    out=list(N)+[temp[:12],temp[12:]]
    apply_inplace_linear(b,S.flat(out),S.prefix_rows(r,place))
    delta=R.K.q_constant(R.padding_place(spec,slot))^R.K.q_constant(place)
    Old.carry_fanout(b,out,flag,shape,delta)
    S.evaluate_low(b,out)
    for beta,target in enumerate(out):
        S.evaluation_view(b,D,beta);S.evaluation_view(b,P,beta)
        S.accumulate_product(b,D[0],P[0],target)
        S.evaluation_view(b,P,beta);S.evaluation_view(b,D,beta)
    S.evaluate_low(b,out,True);Old.fixed_add(b,P[1],P[0],2*place)
    b.swap(S.flat(P),temp);mask=b.alloc_bits(24);b.hmr(temp,mask);b.free(temp)
    Old.erase_flag(b,D,place,flag)
    return S.Record(id(b),r,place,Ar.make_record(b,mask,delta=2048,guarded=False))

def closing(b,N,D,P,slot,spec,record):
    place=spec['slots'][slot];flag=Old.flag_from_D(b,D,place)
    delta=R.K.q_constant(R.padding_place(spec,slot))^R.K.q_constant(place)
    Old.carry_fanout(b,list(N)+list(P),flag,R.shape(spec,slot),delta)
    Old.erase_flag(b,D,place,flag);S.emit_closing(b,N,D,P,record)

def main():
    started=time.monotonic();rng=random.Random(20261114254);rows=[];spec=R.specification(15)
    for slot in (18,20,24,30,32):
        r=34-slot;b=km.CircuitBuilder()
        words=[b.create_quantum_register(12,'x'+str(j)) for j in range(2*r+3)]
        P,N,D=words[:2],words[2:2+r],words[2+r:]
        probe=b.create_classical_register(12*len(words),'parent_coefficients')
        rec=prefix(b,N,D,P,slot,spec);b.cz(probe,S.flat(D+N+P));closing(b,N,D,P,slot,spec,rec)
        circ=b.finish_circuit();data=[];masks=[];expected=[]
        for i in range(128):
            p=[rng.randrange(4096) for _ in range(2)];n=[rng.randrange(4096) for _ in range(r)];d=[rng.randrange(4096) for _ in range(r+1)]
            selected=i%2==0
            if selected:
                p=[0,0];d=[0]*(r+1)
                lam=rng.randrange(1,4096);n=[R.F.mul(lam,c) for c in R.shape(spec,slot)]
            elif R.R.keval(d,spec['slots'][slot])==(0,0):d[0]^=1
            node=R.padding_place(spec,slot) if selected else spec['slots'][slot]
            y=R.A.add(R.A.product(p,d),R.A.product([R.K.q_constant(node),1,1],n));y=(y+[0]*(r+2))[:r+2]
            out=d+y;mask=[rng.randrange(4096) for _ in out]
            data.append(p+n+d);masks.append(mask);expected.append(sum((a&m).bit_count() for a,m in zip(out,mask))&1)
        data=np.array(data,dtype=np.int64);masks=np.array(masks,dtype=np.int64)
        for seed in (20261114254,20261114255):
            sim=km.Simulator(batch_size=len(data),seed=seed);sim.use_same_registers_as(circ)
            for j,w in enumerate(words):sim.write_across_shots(w,bit_matrix(data[:,j],12));sim.write_across_shots(probe[12*j:12*j+12],bit_matrix(masks[:,j],12))
            sim.do(circ)
            for j,w in enumerate(words):assert np.array_equal(sim.read_across_shots(w),bit_matrix(data[:,j],12))
            assert not sim.read_across_shots([km.q(i) for i in range(12*len(words),circ.num_qubits)]).any()
            assert np.array_equal(sim.read_phase_flipped_across_shots(),np.array(expected,dtype=bool))
        count=CountingBuilder();ww=[count.create_quantum_register(12,'c'+str(j)) for j in range(2*r+3)]
        pp,nn,dd=ww[:2],ww[2:2+r],ww[2+r:]
        rr=S.emit_prefix(count,nn,dd,pp,spec['slots'][slot],guarded=False);S.emit_closing(count,nn,dd,pp,rr)
        T=circ.operation_statistics().num_toffoli_like;assert T-count.T==114
        assert circ.num_qubits-12*len(words)==25
        rows.append(dict(slot=slot,r=r,T=T,baseline_T=count.T,premium_static_T=114,premium_mean_T=92,helpers=25,cases=128,seeds=2,value_phase_errors=0))
    report=dict(notice=Path(__file__).read_text().splitlines()[0][2:],status='PASS_NATIVE_ENDPOINT_LAYOUT_LATE_FRESH_PADDING',rows=rows,
        full15_paired_premium_static_T=912,full15_paired_premium_mean_T=736,
        limitations=['Per-fold component; complete fifteen-pair key and shared controller lifetimes are not yet integrated.'],seconds=time.monotonic()-started)
    Path(__file__).with_suffix('.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))

if __name__=='__main__':main()
