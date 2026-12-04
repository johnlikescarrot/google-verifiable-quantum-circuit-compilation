# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""NEW actual GF8-norm zero test inside the existing V12 inverse.

The field norm is zero iff its argument is zero.  The installed GF24 inverse
already constructs norms24->12->6->3.  Move only the coherent zero toggle from
the actual norm12 to the actual norm3, before the existing inverse_three.
This saves9 T per call; all arithmetic, masks, source/gauge values and flags
retain their exact interfaces.  No norm query or bank is supplied for free.
"""
from contextlib import contextmanager
from pathlib import Path
import io,json,random,time
import v12_controlled_reciprocal_packets_2068 as Old

Packet,A,B,km,np=Old.Packet,Old.A,Old.B,Old.km,Old.np
Controller=Old.Controller
HERE,ROOT=Old.HERE,Old.ROOT
NOTICE=Path(__file__).read_text().splitlines()[0][2:]
OLD_SHA='f263c5078cc2c12af89ef0d4654cfd1dc722014a656d59e283054cdecbf8d83c'
Nested=A.Prior


def inverse_with_zero(b,Z,flag,closed=False):
    """Actual inverse; flag ^= [entry Z==0] from its single live norm3."""
    assert len(Z)==24
    function=A.inverse_closed if closed else A.inverse_deferred
    original=Nested.init_norm;events=[]
    def observe(builder,left,right,delta):
        norm=original(builder,left,right,delta)
        if len(left)==3:
            assert len(right)==len(norm)==3 and not events
            events.append(dict(norm=tuple(norm),live=builder.num_allocated_qubits))
            Controller.toggle_zero(builder,norm,flag)
        return norm
    Nested.init_norm=observe
    try:result=function(b,Z)
    finally:Nested.init_norm=original
    assert len(events)==1,'Exactly the existing nested GF8 norm must own the test.'
    return result


@contextmanager
def binding():
    assert Packet.sha(Old.__file__)==OLD_SHA
    before=Controller.inverse_with_zero;Controller.inverse_with_zero=inverse_with_zero
    try:yield
    finally:Controller.inverse_with_zero=before


def build(first,next_count,count=False):
    b=Packet.CountingBuilder(890) if count else km.CircuitBuilder()
    if not count:b.set_max_qubits(890)
    words=[b.create_quantum_register(24,'actual_deep_norm_word_'+str(j)) for j in range(5)]
    context=b.create_quantum_register(744,'all_actual_other_source_context');previous=b.alloc_qubits(1)
    source=km.array([*(q for w in words for q in w),*context,*previous])
    dirty=b.alloc_bits(180);b.bit_store(dirty,True);b.free(dirty)
    probe=b.create_classical_register(865,'deep_norm_late_packet_probe')
    with binding():
        rec=Old.late_prefix(b,*words[:3],previous,words[3:3+next_count],first)
        cut=km.array([*(q for w in words for q in w),*context,*rec['flag']]);prefix_T=b.T if count else None
        assert b.num_allocated_qubits==865
        b.cz(probe,cut)
        returned=Old.late_closing(b,*words[:3],words[3:3+next_count],rec)
    restore=km.array([*(q for w in words for q in w),*context,*returned]);assert b.num_allocated_qubits==865
    if count:
        expected=1509+198*next_count+(115 if first else 138)-18
        assert b.T==expected,(first,next_count,b.T,expected)
        return dict(first=first,next_count=next_count,T=b.T,prefix_T=prefix_T,closing_T=b.T-prefix_T,
                    Q=b.Q,cut_Q=865,return_Q=865,deep_queries=2,static_delta_T=-18)
    return b.finish_circuit(),words,source,cut,restore,probe


def native(first,next_count):
    census=build(first,next_count,True);circuit,words,source,cut,restore,probe=build(first,next_count)
    rng=random.Random(202611152071+int(first)*100+next_count);cases=32
    original=np.asarray([[rng.randrange(2) for _ in range(cases)] for _ in range(865)],dtype=bool)
    expected=original.copy();probes=np.asarray([[rng.randrange(2) for _ in range(cases)] for _ in range(865)],dtype=bool)
    profiles=[]
    for i in range(cases):
        n,d,z=rng.randrange(1,1<<24),rng.randrange(1,1<<24),rng.randrange(1<<24);profile=i%4
        if profile==1:n=z=0
        if profile==3:
            d=0
            if not first:z=0
        c=n or d;rho=Packet.inverse(c);h0=Packet.mul(d,rho)
        if profile==2:z=Packet.mul(Packet.mul(c,c),h0>>12)
        h1=Packet.inverse(Packet.mul(z,Packet.mul(rho,rho))^(h0>>12))
        values=[n,d,z,rng.randrange(1<<24),rng.randrange(1<<24)]
        changed=[rho,h0^int(n==0),h1,*values[3:]]
        for j in range(next_count):changed[3+j]=Packet.mul(values[3+j],rho if j==0 else Packet.mul(rho,rho))
        for j,(x,y) in enumerate(zip(values,changed)):
            original[24*j:24*(j+1),i]=Packet.bits([x],24)[:,0]
            expected[24*j:24*(j+1),i]=Packet.bits([y],24)[:,0]
        original[-1,i]=False if first else d==0;expected[-1,i]=(n==0)^(h1==0);profiles.append(profile)
    phase=((expected&probes).sum(axis=0)&1).astype(bool)
    for seed in(20261115207111,20261115207121):
        sim=km.Simulator(batch_size=cases,seed=seed);sim.use_same_registers_as(circuit)
        sim.write_across_shots(source,original);sim.write_across_shots(probe,probes);sim.do(circuit)
        assert np.array_equal(sim.read_across_shots(restore),original),('values',first,next_count,seed)
        assert np.array_equal(sim.read_across_shots(probe),probes)
        assert np.array_equal(sim.read_phase_flipped_across_shots(),phase),('phase',first,next_count,seed)
        assert not sim.read_across_shots([km.q(j) for j in range(circuit.num_qubits) if km.q(j) not in set(restore)]).any()
    assert circuit.operation_statistics().num_toffoli_like==census['T']
    one,two=io.BytesIO(),io.BytesIO();circuit.to_file(one,format='kmb');build(first,next_count)[0].to_file(two,format='kmb')
    assert one.getvalue()==two.getvalue()
    path=HERE/(Path(__file__).stem+'_f'+str(int(first))+'_k'+str(next_count)+'.kmb')
    with path.open('xb') as f:f.write(one.getvalue())
    return dict(census,cases=cases,HMR_seeds=2,profiles={str(j):profiles.count(j) for j in range(4)},
                all865_values_phase_masks_helpers=True,dirty_classical_reuse=True,byte_reproduced=True,
                native_path=str(path.relative_to(ROOT)),native_sha256=Packet.sha(path))


def main():
    out=Path(__file__).with_suffix('.json');assert not out.exists();start=time.monotonic()
    counts=[build(f,k,True) for f in(True,False) for k in(0,2)]
    print(json.dumps(dict(stage='deep_zero_actual_counts',counts=counts)),flush=True)
    natives=[native(f,k) for f,k in((True,2),(False,2),(False,0))]
    result=dict(notice=NOTICE,status='PASS_NATIVE_DEEP_NORM_ZERO_INSIDE_ACTUAL_V12_LATE_PACKETS',
        source_sha256=Packet.sha(__file__),counts=counts,natives=natives,
        exact_zero_equivalence='Z=0 iff Norm24/12(Z)=0 iff Norm12/6=0 iff Norm6/3=0',
        installed_original_late_query_calls=16,conditional_original_whole_static_delta_T=-144,
        conditional_all_packet_and_deep_query_delta_T=-868,
        conditional_raw_whole_static_T=369781-868,full_census=False,full_native=False,
        classical_fallback_removed=False,local_query_saving_executed_for_every_input=True,
        measured_qualified_mean=None,postpass_refund_assumed=False,
        original_first_predicate_24bit_and_all_other_width_peaks_unchanged=True,
        bindings={str(Path(m.__file__).resolve().relative_to(ROOT)):Packet.sha(m.__file__)
                  for m in(Old,Packet,Controller,A,Nested)},seconds=time.monotonic()-start)
    with out.open('x') as f:json.dump(result,f,indent=2);f.write('\n')
    print(json.dumps(result,indent=2),flush=True)


if __name__=='__main__':main()
