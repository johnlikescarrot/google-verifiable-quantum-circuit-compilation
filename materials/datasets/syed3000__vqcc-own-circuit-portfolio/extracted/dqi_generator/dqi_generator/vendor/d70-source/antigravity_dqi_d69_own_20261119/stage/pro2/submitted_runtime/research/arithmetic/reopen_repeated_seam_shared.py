# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Repeated local return sharing its norm with the next raw jet encoding."""
from pathlib import Path
import json,random,hashlib,io,time
from fractions import Fraction
import reopen_repeated_local_fused as F
S,B,km,Ar,Div,K,np=F.S,F.B,F.km,F.Ar,F.Div,F.K,F.np
from tower_inverse import init_norm,erase_norm,phase_product,kernel
from projective_carry import square as square12
import phase_inverse12 as Phase12
from raw_query_extractor import query_step

def input_prefix(b,N,words):
    records=[]
    for j,w in enumerate(words):
        if j:B.square(b,N)
        records.append(Ar.emit_prefix(b,N,w))
        if j:B.square(b,N,True)
    return records

def closing(b,N,D,Z,record,next_words=(),next_inputs=(),*,retain_child=False):
    assert len(next_words)==len(next_inputs)<=2
    assert not retain_child or not next_words
    mD,mZ,halvesD,halvesZ,mask=record
    retD=Ar.emit_prefix(b,N,D)
    B.square(b,N);retZ=Ar.emit_prefix(b,N,Z);B.square(b,N,True)
    old_next=[]
    for j,w in enumerate(next_words):
        if j:B.square(b,N)
        old_next.append(Div._adjoint_consume(b,N,w,2048))
        if j:B.square(b,N,True)
    if retain_child:
        inverse_norm=init_norm(b,N[:12],N[12:],2048)
        norm_masks,child=B.Binding.Last.inverse_twelve_keep_child(b,inverse_norm)
        Div.A._repay_norm_source_masks(b,N,norm_masks,2048)
    else:inverse_norm=Div._inverse_norm(b,N,2048)
    halves_next=[]
    for j,w in enumerate(next_words):
        if j:square12(b,inverse_norm)
        halves_next.append(Div._consume_halves(b,inverse_norm,w))
        if j:square12(b,inverse_norm,True)
    b.cz(mD,D);b.free(mD);b.cz(mZ,Z);b.free(mZ)
    b.cx(N[12:],N[:12]);phase_product(b,N,D,km.array([*halvesD[0],*halvesD[1]]),Ar.tensor24());b.cx(N[12:],N[:12])
    B.square(b,N);b.cx(N[12:],N[:12]);phase_product(b,N,Z,km.array([*halvesZ[0],*halvesZ[1]]),Ar.tensor24());b.cx(N[12:],N[:12]);B.square(b,N,True)
    for part in (*halvesD,*halvesZ):b.free(part)
    b.cz(mask,inverse_norm);b.free(mask)
    F.P.phase_pair(b,N,inverse_norm,D,Z,retD.old_target_mask,retZ.old_target_mask)
    Ar.free_product_mask(b,retD);Ar.free_product_mask(b,retZ)
    for j,(w,old,rec) in enumerate(zip(next_words,old_next,next_inputs)):
        if j:B.square(b,N)
        phase_product(b,N,w,old,Ar.tensor24());b.free(old)
        if j:B.square(b,N,True)
        Ar.repay_product_input(b,w,rec)
    if retain_child:
        B.Binding.Last._repay_inverse_and_child(b,N,inverse_norm,child,2048)
        return
    mask=b.alloc_bits(12);b.hmr(inverse_norm,mask);b.free(inverse_norm)
    norm=init_norm(b,N[:12],N[12:],2048)
    Phase12.phase_inverse_twelve_polynomial(b,norm,mask);b.free(mask)
    for j,(w,masks) in enumerate(zip(next_words,halves_next)):
        if j:square12(b,norm)
        for half,mask in zip((w[:12],w[12:]),masks):
            phase_product(b,norm,half,mask,kernel(12));b.free(mask)
        if j:square12(b,norm,True)
    erase_norm(b,N[:12],N[12:],norm,2048);b.free(norm)

def build(k,backend='historical',*,retain_child=False):
    assert backend in ('historical','selected')
    inverse_provider=Ar if backend=='historical' else Div.A
    b=km.CircuitBuilder();words=[b.create_quantum_register(24,n) for n in ('N','D','Z',*['next'+str(j) for j in range(k)])]
    N,D,Z=words[:3];probe=b.create_classical_register(24*len(words),'full_seam_probe')
    division=S.divide_pair_prefix(b,N,D,Z);b.cx(D[12:],Z[:12]);inverse=inverse_provider.inverse_deferred(b,Z)
    next_inputs=input_prefix(b,N,words[3:])
    b.cz(probe,km.array([q for w in words for q in w]))
    inverse_provider.inverse_closed(b,Z);inverse_provider.repay_source_masks(b,Z,inverse);b.cx(D[12:],Z[:12])
    closing(b,N,D,Z,division,words[3:],next_inputs,retain_child=retain_child)
    return b.finish_circuit(),words,probe

def old_pair(with_next):
    b=km.CircuitBuilder();U,V,C=[b.create_quantum_register(24,n) for n in ('U','V','carry')]
    next_word=b.create_quantum_register(24,'next') if with_next else None
    r0=Div.divide_deferred(b,U,C);b.swap(U,C)
    vinput=Ar.emit_prefix(b,C,V)
    query_step(b,U,V,C,3,4)
    r1=Div.divide_deferred(b,V,C);b.swap(V,C)
    ninput=Ar.emit_prefix(b,C,next_word) if with_next else None
    b.swap(V,C)
    Div.restore_with_shared_norm(b,V,C,r1,next_word=next_word,next_input_record=ninput)
    query_step(b,U,V,C,3,4,True);b.swap(U,C)
    Div.restore_with_shared_norm(b,U,C,r0,next_word=V,next_input_record=vinput)
    return b.finish_circuit()

def main():
    started=time.monotonic();rng=random.Random(20261114247);out=[]
    for backend,k in ((backend,k) for backend in ('historical','selected') for k in range(3)):
        circ,words,probe=build(k,backend);data=[];masks=[];phases=[]
        for i in range(768):
            n=rng.randrange(1,1<<24);d=rng.randrange(1<<24);z=rng.randrange(1<<24)
            if i%4==0:d=0
            ni=Ar.inverse24(n);h0=Ar.mul24(d,ni)
            if i%4==1:z=Ar.mul24(Ar.mul24(n,n),h0>>12)
            h1=Ar.inverse24(Ar.mul24(z,Ar.mul24(ni,ni))^(h0>>12))
            rest=[rng.randrange(1<<24) for _ in range(k)]
            value=[n,d,z,*rest];output=[n,h0,h1,*[Ar.mul24(n if j==0 else Ar.mul24(n,n),v) for j,v in enumerate(rest)]]
            mask=[rng.randrange(1<<24) for _ in words]
            data.append(value);masks.append(mask);phases.append(sum((a&m).bit_count() for a,m in zip(output,mask))&1)
        data=np.array(data,dtype=np.int64);masks=np.array(masks,dtype=np.int64);phases=np.array(phases,dtype=bool)
        for seed in (20261114247,20261114248):
            sim=km.Simulator(batch_size=len(data),seed=seed);sim.use_same_registers_as(circ)
            for j,w in enumerate(words):sim.write_across_shots(w,B.bit_matrix(data[:,j],24))
            for j,w in enumerate(words):sim.write_across_shots(probe[24*j:24*j+24],B.bit_matrix(masks[:,j],24))
            sim.do(circ)
            for j,w in enumerate(words):assert np.array_equal(sim.read_across_shots(w),B.bit_matrix(data[:,j],24))
            for j,w in enumerate(words):assert np.array_equal(sim.read_across_shots(probe[24*j:24*j+24]),B.bit_matrix(masks[:,j],24))
            assert not sim.read_across_shots([km.q(i) for i in range(24*len(words),circ.num_qubits)]).any()
            assert np.array_equal(sim.read_phase_flipped_across_shots(),phases)
        stream=io.BytesIO();circ.to_file(stream,format='kmb')
        out.append(dict(backend=backend,next_inputs=k,T=circ.operation_statistics().num_toffoli_like,Q=circ.num_qubits,data_Q=24*len(words),helpers=circ.num_qubits-24*len(words),cases=len(data),seeds=2,value_phase_errors=0,sha256=hashlib.sha256(stream.getvalue()).hexdigest()))
    old=[old_pair(k).operation_statistics().num_toffoli_like for k in (False,True)]
    assert [r['T'] for r in out]==[1411,1693,1975,1401,1683,1965]
    assert old==[1782,2064],old
    report=dict(copyright=Path(__file__).read_text().splitlines()[0][2:],classification='PASS_NATIVE_REPEATED_GROUP_AND_NEXT_INPUT_NORM_SHARING',rows=out,old_two_slot_port_without_next_T=old[0],old_two_slot_port_with_next_T=old[1],old_scope='Actual selected Div emitter twice, internal 99 T query in both directions, one internal input and optional outgoing single input; no first incoming input.',paired_repeat_port_T=1975,single_repeat_exit_port_T=1693,first_seven_repeated_prefix_model=dict(old_fourteen_slots_plus_outgoing_single_T=7*2064,new_six_pair_ports_one_single_port_T=6*1975+1693,saving_T=7*2064-(6*1975+1693)),seconds=time.monotonic()-started,limitations=['Old endpoint arithmetic counted from real emitters; native checks here verify the new local group plus next-input port only.','All current N values are units. Common terminals and chart selection are excluded.','The earlier queries that produce current N,D,Z are external and can make D arbitrary even if incoming carry was one.','Changing the outgoing carry law must be integrated with full extraction/gauge/seed contracts before decoder savings are credited.'])
    report['selected_backend_seven_group_saving_T']=7*2064-(6*1965+1683)
    report['inverse_backend_provenance']=dict(historical_Ar=Ar.__file__,historical_inverse12=Ar.Prior.inverse_twelve_deferred.__module__,historical_second_inverse_pair_T=478,selected_Ar=Div.A.__file__,selected_inverse12=Div.Prior.inverse_twelve_deferred.__module__,selected_closed_inverse=Div.A.inverse_closed.__module__,selected_second_inverse_pair_T=468,shared_Div_inverse12_T=66,note='Both cases use66 in the division norm. Historical second inverse uses69; selected second inverse uses66 plus the already supplied84 T quotient phase.')
    def binary_rank(rows):
        pivots={}
        for row in rows:
            while row:
                j=row.bit_length()-1
                if j not in pivots:pivots[j]=row;break
                row^=pivots[j]
        return len(pivots)
    mask_ranks=[binary_rank(Ar._component_mask_rows(2048,c,w)) for c in range(2) for _,_,w in kernel(12)]
    assert len(mask_ranks)==84 and set(mask_ranks)=={24}
    old_discount=2*(Fraction(27,4096)+Fraction(84,1<<24))
    new_discount=Fraction(27,4096)+Fraction(84,1<<24)+Fraction(84,1<<48)
    saving=975-7*(old_discount-new_discount)
    report['exact_uniform_HMR_mean']=dict(old_per_port_discount=str(old_discount),selected_per_port_discount=str(new_discount),fused_mask_rank_per_term=48,mask_rank_checks=84,selected_seven_group_saving=str(saving),selected_seven_group_saving_float=float(saving),note='The two fresh independent24-bit quotient masks concatenate after an invertible square transpose. Every84 selected-parity coefficient map has rank48; its zero probability is2^-48. The selected closed inverse has84/2^24 bypass and its norm cleanup27/4096 bypass. Equalities use fresh-HMR uniformity, not a sampled mean.')
    Path(__file__).with_suffix('.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
if __name__=='__main__':main()
