# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Repay both padding-flag HMR debts on the closing's existing GF24 norm.

Only classical masks survive the interval. The unchanged source D makes the
two predicates identical, and Norm(D(alpha))=0 iff D(alpha)=0. Installation
captures the currently selected padding prefix, including its width retiming.
"""
from pathlib import Path
import sys,json,random,time,io,hashlib
ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT/'research/lead'),str(ROOT/'research/algorithm'),str(ROOT/'research/space')]
import reopen_late_pair_padding as Pad
from zero_erasure import phase_zero
NOTICE=Path(__file__).read_text().splitlines()[0][2:]
DEBT='_arithmetic_padding_norm_phase_debt'


def wrappers(original_prefix,original_closing,padding=Pad):
    """Wrap a matched pair without replacing its source/target arithmetic."""
    helper=padding.Old
    namespace=padding.S.Arithmetic.emit_closing.__globals__
    assert 'init_norm' in namespace

    def prefix(b,N,D,P,slot,spec):
        masks=[]
        old_erase=helper.erase_flag
        def defer(builder,source,place,flag):
            assert builder is b and tuple(padding.S.flat(source))==tuple(padding.S.flat(D))
            assert place==spec['slots'][slot]
            mask=builder.alloc_bits(1);builder.hmr(flag,mask);builder.free(flag)
            masks.append(mask)
        helper.erase_flag=defer
        try:record=original_prefix(b,N,D,P,slot,spec)
        finally:helper.erase_flag=old_erase
        assert len(masks)==1 and not hasattr(record,DEBT)
        setattr(record,DEBT,masks[0])
        return record

    def closing(b,N,D,P,slot,spec,record):
        prefix_mask=getattr(record,DEBT)
        assert prefix_mask is not None
        old_erase=helper.erase_flag;old_norm=namespace['init_norm']
        pending=[];paid=0;norm_calls=0
        def defer(builder,source,place,flag):
            assert builder is b and tuple(padding.S.flat(source))==tuple(padding.S.flat(D))
            assert place==spec['slots'][slot] and not pending
            mask=builder.alloc_bits(1);builder.hmr(flag,mask);builder.free(flag)
            builder.cx(prefix_mask,mask);builder.free(prefix_mask)
            pending.append(mask)
        def observe(builder,lo,hi,delta):
            nonlocal paid,norm_calls
            norm=old_norm(builder,lo,hi,delta)
            assert builder is b and tuple(lo)==tuple(D[0]) and tuple(hi)==tuple(D[1])
            norm_calls+=1
            if not paid:
                assert len(pending)==1
                phase_zero(builder,norm,pending[0][0])
                builder.free(pending.pop());paid+=1
            return norm
        helper.erase_flag=defer;namespace['init_norm']=observe
        try:result=original_closing(b,N,D,P,slot,spec,record)
        finally:helper.erase_flag=old_erase;namespace['init_norm']=old_norm
        assert paid==1 and norm_calls==2 and not pending
        setattr(record,DEBT,None)
        return result

    prefix._padding_norm_phase=True;closing._padding_norm_phase=True
    return prefix,closing


def install(key):
    """Install after width retiming; returns the captured original pair."""
    padding=key.Padding
    assert not getattr(padding.prefix,'_padding_norm_phase',False)
    original=(padding.prefix,padding.closing)
    padding.prefix,padding.closing=wrappers(*original,padding)
    return original


def main():
    # Configure only this standalone audit, never as an import side effect.
    import build_repeated_full as Full
    Full.configure()
    import reopen_padding_flag_after_output as Narrow
    from endpoint_allocation_counter import CountingBuilder
    km,S,R,np=Pad.km,Pad.S,Pad.R,Pad.np
    started=time.monotonic();rng=random.Random(20261114871);spec=R.specification(15);rows=[]
    # Test both the incumbent 25-helper prefix and the retimed 24-helper prefix.
    for name,oldprefix in (('original',Pad.prefix),('retimed',Narrow.prefix)):
        prefix,closing=wrappers(oldprefix,Pad.closing)
        for slot in range(18,33,2):
            r=34-slot;b=km.CircuitBuilder()
            words=[b.create_quantum_register(12,f'x{j}') for j in range(2*r+3)]
            P,N,D=words[:2],words[2:2+r],words[2+r:]
            probe=b.create_classical_register(12*len(words),'parent_coefficients_probe')
            rec=prefix(b,N,D,P,slot,spec)
            b.cz(probe,S.flat(D+N+P));b.ccz(N[0][2],P[-1][7],P[0][9])
            closing(b,N,D,P,slot,spec,rec);assert getattr(rec,DEBT) is None
            circ=b.finish_circuit();data=[];masks=[];expected=[]
            for case in range(512):
                p=[rng.randrange(4096) for _ in range(2)]
                n=[rng.randrange(4096) for _ in range(r)]
                d=[rng.randrange(4096) for _ in range(r+1)]
                selected=case%2==0
                if selected:
                    p=[0,0];d=[0]*(r+1)
                    lam=0 if case%32==0 else rng.randrange(1,4096)
                    n=[R.F.mul(lam,c) for c in R.shape(spec,slot)]
                elif R.R.keval(d,spec['slots'][slot])==(0,0):d[0]^=1
                node=R.padding_place(spec,slot) if selected else spec['slots'][slot]
                y=R.A.add(R.A.product(p,d),R.A.product([R.K.q_constant(node),1,1],n))
                y=(y+[0]*(r+2))[:r+2];out=d+y
                mask=[rng.randrange(4096) for _ in out]
                phase=sum((x&m).bit_count() for x,m in zip(out,mask))
                phase^=((y[0]>>2)&1)*((y[-1]>>7)&1)*((y[-2]>>9)&1)
                data.append(p+n+d);masks.append(mask);expected.append(phase&1)
            data=np.array(data,dtype=np.int64);masks=np.array(masks,dtype=np.int64)
            for seed in (20261114871,20261114872):
                sim=km.Simulator(batch_size=len(data),seed=seed);sim.use_same_registers_as(circ)
                for j,w in enumerate(words):
                    sim.write_across_shots(w,Pad.bit_matrix(data[:,j],12))
                    sim.write_across_shots(probe[12*j:12*j+12],Pad.bit_matrix(masks[:,j],12))
                sim.do(circ)
                for j,w in enumerate(words):
                    assert np.array_equal(sim.read_across_shots(w),Pad.bit_matrix(data[:,j],12)),(name,slot,j,'value')
                    assert np.array_equal(sim.read_across_shots(probe[12*j:12*j+12]),Pad.bit_matrix(masks[:,j],12)),(name,slot,j,'classical')
                assert not sim.read_across_shots([km.q(i) for i in range(12*len(words),circ.num_qubits)]).any(),(name,slot,'scratch')
                assert np.array_equal(sim.read_phase_flipped_across_shots(),np.array(expected,dtype=bool)),(name,slot,'phase')
            count=CountingBuilder();ww=[count.create_quantum_register(12,f'c{j}') for j in range(2*r+3)]
            pp,nn,dd=ww[:2],ww[2:2+r],ww[2+r:]
            oldrec=oldprefix(count,nn,dd,pp,slot,spec);Pad.closing(count,nn,dd,pp,slot,spec,oldrec)
            T=circ.operation_statistics().num_toffoli_like-1
            assert count.T-T==34 and circ.num_qubits==count.Q,(name,slot,T,count.T,circ.num_qubits,count.Q)
            stream=io.BytesIO();circ.to_file(stream,format='kmb')
            row=dict(prefix=name,slot=slot,r=r,T=T,old_T=count.T,saving_static_T=34,saving_mean_T=17,
                helpers=circ.num_qubits-12*len(words),cases=512,seeds=2,selected_cases=256,
                value_errors=0,phase_errors=0,classical_probes_preserved=True,scratch_zero=True,
                sha256=hashlib.sha256(stream.getvalue()).hexdigest())
            rows.append(row);print(json.dumps(row),flush=True)
    report=dict(notice=NOTICE,status='PASS_NATIVE_TWO_PADDING_MASKS_REPAID_ON_EXISTING_NORM',rows=rows,
        full_key_eligible_slots=list(range(18,33,2)),full_key_saving_static_T=272,full_key_saving_mean_T=136,
        incremental_qubits=0,retimed_helpers=24,
        proof='Both measured flags equal [D(alpha)=0] for the same restored source polynomial. Their phase debts XOR. The closing already computes the field norm of D(alpha), whose zero set is identical. One guarded 10-T norm-zero phase replaces two guarded 22-T residue-zero phases. All three classical masks are fair; the combined mask is fair and no quantum flag is retained.',
        source_domain='The inherited late-padding domain: either D=P=0 and N=lambda*shape, including lambda=0, or nonzero D(alpha) with arbitrary N,P. The source D must be restored exactly at matching closing.',
        installation='Call install(key) after any Padding.prefix width retiming. Captures the selected prefix and closing; no original module files are changed.',
        limits=['This receipt is the matched padding component. A full decoder composition and census remain required.','No official decoder panel or submission was run.'],seconds=time.monotonic()-started)
    Path(__file__).with_suffix('.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))


if __name__=='__main__':main()
