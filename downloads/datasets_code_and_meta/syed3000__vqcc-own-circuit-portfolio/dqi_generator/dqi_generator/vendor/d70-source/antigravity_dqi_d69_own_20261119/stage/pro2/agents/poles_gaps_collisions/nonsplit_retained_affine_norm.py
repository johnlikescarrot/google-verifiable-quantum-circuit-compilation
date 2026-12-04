# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Retain the actual GF64 child norm in a GF24 affine quotient phase.

This is a new phase_affine_quotient owner, separate from Design42's
emit_closing owner. Its exact entry, target and constant-mask API is
unchanged. The child inverse norm remains live through the phase and
reduces the final inverse-phase reconstruction from27 T to15+4 T.
"""
from contextlib import contextmanager
from pathlib import Path
import hashlib
import io
import json
import time

import nonsplit_cached_anchor_source as Cached
from tower_inverse import quadratic_basis,apply_inplace_linear,init_norm,erase_norm,xor_product,phase_product,kernel
from quantum_reciprocal import xor_linear
from scalar_inverse_phase import phase_inverse_six

Source,Packet,km,np=Cached.Source,Cached.Packet,Cached.km,Cached.np
A=Source.First.A
ORIGINAL=A.phase_affine_quotient
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
NOTICE=Path(__file__).read_text().splitlines()[0][2:]


def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def make_owner(events=None,capture=False):
    def owned(builder,source,targets=(),constant_mask=None,delta=A.DEFAULT_DELTA):
        targets=tuple(targets);resident=builder.num_allocated_qubits
        before=builder.T if isinstance(builder,Packet.CountingBuilder) else None
        pending=[];observations=[]
        old_inverse=A.Prior.inverse_twelve_deferred
        old_phase=A.Phase12.phase_inverse_twelve_polynomial
        def retain_child(b,word):
            assert b is builder and len(word)==12 and not pending
            info=quadratic_basis(12)
            apply_inplace_linear(b,word,info['to_tower'])
            left,right=word[:6],word[6:]
            inverse_norm=init_norm(b,left,right,info['delta'])
            child_masks=A.Prior.inverse_six_deferred(b,inverse_norm)
            A.Prior.repay_norm_entry(b,left,right,info['delta'],child_masks)
            temporary=b.alloc_qubits(6);masks=[]
            for half in (left,right):
                xor_product(b,half,inverse_norm,temporary);b.swap(half,temporary)
                mask=b.alloc_bits(6);b.hmr(temporary,mask);masks.append(mask)
            b.free(temporary);b.cx(right,left)
            # Norm6(inv0(word_entry)) equals the actual inverse_norm.
            # Retain it instead of erasing it from the returned word.
            apply_inplace_linear(b,word,info['from_tower'])
            pending.append(inverse_norm)
            if capture:
                observations.append(dict(stage='retained_inverse',circuit=b.finish_circuit(),
                                         norm=word,inverse_child=inverse_norm))
            return masks
        def pay_inverse_mask(b,original_norm,mask):
            assert b is builder and len(pending)==1
            inverse_child=pending.pop();info12=quadratic_basis(12)
            if capture:
                observations.append(dict(stage='phase_payment',circuit=b.finish_circuit(),
                                         norm=original_norm,inverse_child=inverse_child))
            tower_mask=b.alloc_bits(12);b.bit_store(tower_mask,False)
            xor_linear(b,mask,tower_mask,info12['from_tower'])
            apply_inplace_linear(b,original_norm,info12['to_tower'])
            left,right=original_norm[:6],original_norm[6:]
            b.cx(right,left)
            phase_product(b,left,inverse_child,tower_mask[:6],kernel(6))
            phase_product(b,right,inverse_child,tower_mask[6:],kernel(6))
            b.cx(right,left);b.free(tower_mask)
            # The measured child is in GF64 tower coordinates, exactly
            # the established phase_inverse_six classical-mask ABI.
            apply_inplace_linear(b,inverse_child,quadratic_basis(6)['to_tower'])
            child_mask=b.alloc_bits(6);b.hmr(inverse_child,child_mask);b.free(inverse_child)
            child=init_norm(b,left,right,info12['delta'])
            phase_inverse_six(b,child,child_mask);b.free(child_mask)
            A.record_uniform_hmr_event('retained_GF64_affine_inverse_phase',4,6)
            erase_norm(b,left,right,child,info12['delta']);b.free(child)
            apply_inplace_linear(b,original_norm,info12['from_tower'])
        A.Prior.inverse_twelve_deferred=retain_child
        A.Phase12.phase_inverse_twelve_polynomial=pay_inverse_mask
        try:ORIGINAL(builder,source,targets,constant_mask,delta)
        finally:
            A.Prior.inverse_twelve_deferred=old_inverse
            A.Phase12.phase_inverse_twelve_polynomial=old_phase
        assert not pending and builder.num_allocated_qubits==resident
        item=dict(source_ids=[q.id for q in source],targets=len(targets),has_constant=constant_mask is not None,
                  entry_resident_Q=resident,actual_T=builder.T-before if before is not None else None,
                  actual_child_reconstruction_T=15,actual_child_inverse_phase_T=4,
                  replaced_GF4096_inverse_phase_T=27,saving_T=8)
        if capture:item['observations']=observations
        if events is not None:events.append(item)
    return owned


def price(active):
    result=Cached.price(active)
    return dict(result,T=result['T']-8*active,normalizers_T=result['normalizers_T']-8*active,
                retained_affine_actual_calls=active,retained_affine_static_saving_T=8*active)


@contextmanager
def binding():
    events=[]
    with Cached.binding() as earlier:
        old,old_price=A.phase_affine_quotient,Source.price
        assert old is ORIGINAL
        A.phase_affine_quotient,Source.price=make_owner(events),price
        try:yield dict(affine_events=events,cached=earlier)
        finally:A.phase_affine_quotient,Source.price=old,old_price


def build(target_count,count=False,prior=False,capture=False):
    assert target_count in (0,2)
    b=Packet.CountingBuilder(890) if count else km.CircuitBuilder()
    if not count:b.set_max_qubits(890)
    data=b.create_quantum_register(866,'actual_affine_norm_source_context')
    source=data[:24];words=[data[24:48],data[48:72]][:target_count]
    target_masks=[b.create_classical_register(24,f'actual_affine_target_mask_{j}') for j in range(target_count)]
    constant=b.create_classical_register(24,'actual_affine_constant_mask')
    caller=b.create_classical_register(866,'actual_affine_untouched_context_mask')
    events=[]
    function=ORIGINAL if prior else make_owner(events,capture)
    function(b,source,tuple(zip(words,target_masks)),constant)
    b.cz(caller,data);assert b.num_allocated_qubits==866
    if count:
        return dict(T=b.T,Q=b.Q,target_count=target_count,resident_Q=866,helpers=b.Q-866,
                    prior=prior,events=events)
    circuit=b.finish_circuit()
    return dict(circuit=circuit,data=data,source=source,words=words,target_masks=target_masks,
                constant=constant,caller=caller,events=events)


def native(target_count):
    old,census=build(target_count,True,True),build(target_count,True)
    assert old['T']-census['T']==8 and old['Q']==census['Q']==890
    built=build(target_count,capture=True)
    values=[0,1,2,4095,4096,16777215,2117|(1391<<12),3241|(301<<12)]
    cases=len(values);gen=np.random.default_rng(20261116128100+target_count)
    before=gen.integers(0,2,(866,cases),dtype=np.uint8).astype(bool)
    for shot,value in enumerate(values):
        for bit in range(24):before[bit,shot]=bool(value>>bit&1)
    masks=[gen.integers(0,2,(24,cases),dtype=np.uint8).astype(bool) for _ in range(target_count)]
    constant=gen.integers(0,2,(24,cases),dtype=np.uint8).astype(bool)
    caller=gen.integers(0,2,(866,cases),dtype=np.uint8).astype(bool)
    phase=((before&caller).sum(axis=0)&1).astype(bool)
    norms=[];child_inverses=[]
    F6=km.GF2Field(6);info12=quadratic_basis(12)
    for shot,value in enumerate(values):
        inverse=A.inverse24(value)
        phase[shot]^=bool(sum(int(constant[bit,shot])*(inverse>>bit&1) for bit in range(24))&1)
        for index in range(target_count):
            target=sum(int(before[24*(index+1)+bit,shot])<<bit for bit in range(24))
            quotient=A.mul24(target,inverse)
            phase[shot]^=bool(sum(int(masks[index][bit,shot])*(quotient>>bit&1) for bit in range(24))&1)
        a,c=value&4095,value>>12
        norm=A.FIELD.mul(a,a)^A.FIELD.mul(a,c)^A.FIELD.mul(A.DEFAULT_DELTA,A.FIELD.mul(c,c))
        tower=sum(((row&norm).bit_count()&1)<<j for j,row in enumerate(info12['to_tower']))
        left,right=tower&63,tower>>6
        child=F6.mul(left,left)^F6.mul(left,right)^F6.mul(info12['delta'],F6.mul(right,right))
        norms.append(norm);child_inverses.append(F6.invert(child) if child else 0)
    bits=lambda values,width:np.asarray([[bool(value>>bit&1) for value in values] for bit in range(width)],dtype=bool)
    checks=[];observed=[]
    for seed in (20261116128121,20261116128122):
        for event in built['events'][0]['observations']:
            sim=km.Simulator(batch_size=cases,seed=seed);sim.use_same_registers_as(event['circuit'])
            sim.write_across_shots(built['data'],before);sim.write_across_shots(built['constant'],constant)
            for register,mask in zip(built['target_masks'],masks):sim.write_across_shots(register,mask)
            sim.do(event['circuit'])
            expected=[A.FIELD.invert(value) if value else 0 for value in norms] if event['stage']=='retained_inverse' else norms
            assert np.array_equal(sim.read_across_shots(event['norm']),bits(expected,12))
            assert np.array_equal(sim.read_across_shots(event['inverse_child']),bits(child_inverses,6))
            observed.append(dict(seed=seed,stage=event['stage'],actual_norm_values=expected,
                                 actual_inverse_child_values=child_inverses))
        sim=km.Simulator(batch_size=cases,seed=seed);sim.use_same_registers_as(built['circuit'])
        sim.write_across_shots(built['data'],before);sim.write_across_shots(built['constant'],constant)
        sim.write_across_shots(built['caller'],caller)
        for register,mask in zip(built['target_masks'],masks):sim.write_across_shots(register,mask)
        sim.do(built['circuit'])
        errors=dict(values=int(np.count_nonzero(sim.read_across_shots(built['data'])^before)),
                    constant_mask=int(np.count_nonzero(sim.read_across_shots(built['constant'])^constant)),
                    caller_masks=int(np.count_nonzero(sim.read_across_shots(built['caller'])^caller)),
                    target_masks=sum(int(np.count_nonzero(sim.read_across_shots(register)^mask)) for register,mask in zip(built['target_masks'],masks)),
                    phase=int(np.count_nonzero(sim.read_phase_flipped_across_shots()^phase)),
                    helpers=int(np.count_nonzero(sim.read_across_shots([km.q(j) for j in range(866,890)]))))
        assert not any(errors.values()),(target_count,seed,errors);checks.append(dict(seed=seed,**errors))
    one,two=io.BytesIO(),io.BytesIO();built['circuit'].to_file(one,format='kmb');build(target_count)['circuit'].to_file(two,format='kmb')
    assert one.getvalue()==two.getvalue();path=HERE/(Path(__file__).stem+f'_targets{target_count}.kmb');path.write_bytes(one.getvalue())
    return dict(census,classification='MEASURED_NATIVE_RETAINED_GF64_AFFINE_QUOTIENT_PHASE',
                prior_T=old['T'],saving_T=8,cases=cases,HMR_seeds=2,checks=checks,
                actual_norm_and_inverse_child_observations=observed,
                byte_identical=True,native_path=str(path),native_sha256=sha(path))


def main():
    start=time.monotonic();small=[native(k) for k in (0,2)]
    with binding() as ledger:full=Source.build(17,True)
    assert (full['T'],full['Q'],full['cut_Q'])==(158152,890,865)
    assert len(ledger['affine_events'])==17
    assert [event['targets'] for event in ledger['affine_events']].count(0)==1
    report=dict(notice=NOTICE,status='PASS_RETAINED_GF64_AFFINE_PHASE_AND_ACTUAL_SOURCE_CENSUS',
                source_sha256=sha(__file__),natives=small,full17_actual_census=full,
                full17_actual_affine_calls=ledger['affine_events'],source_saving_T=136,
                exact_phase_identity='For n inGF4096 and nu=Norm_GF4096/GF64(n), inv0(n)=conjugate(n)*inv0(nu). The retained six-bit child is actual inv0(nu). Its bilinear product with the reconstructed n pays the measured12-bit inverse norm mask. Measuring that child requires only recomputing nu for15T and its exact4T inverse phase. This includes n=0.',
                width='The initial parent12+child6+product6 uses24 helpers. Keeping child6 during the affine phase uses at most19. Final reconstructed parent12+child6+six-bit phase helpers uses at most24. No retained norm survives the call.',
                old_final_inverse_phase_T=27,new_final_child_norm_and_phase_T=19,
                source_calls=17,explicit_phase_bank_expectation_saving_per_call=27*(4095/4096)-(15+4*(63/64)),
                measured_whole_source_mean=False,
                separate_from_Design42='This patches only phase_affine_quotient. No emit_closing call is changed and none of its already-owned20T or49-call savings is counted again.',
                final_K17_packet_ABI_unchanged=True,no_full_source_native_emitted=True,
                exclusions=['The full17 source is recounted only; no full source native or endpoint/row join is emitted.',
                            'The previous restricted endpoint/row chart and all higher second-zero, odd common-q and gap exclusions remain.',
                            'No whole decoder or competitive score claim.'],
                bindings={str(Path(module.__file__).resolve().relative_to(ROOT)):sha(module.__file__)
                          for module in (Cached,Source,Packet,A,A.Prior,A.Phase12)},
                complete_decoder=False,whole_gain_credited=0,seconds=time.monotonic()-start)
    Path(__file__).with_suffix('.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(dict(status=report['status'],source_sha256=report['source_sha256'],
                         phases=[{key:r[key] for key in ('target_count','T','Q','prior_T','saving_T')} for r in small],
                         full={key:full[key] for key in ('T','Q','prefix_T','return_T','cut_Q')},
                         calls=len(ledger['affine_events']),seconds=report['seconds'])),flush=True)


if __name__=='__main__':main()
