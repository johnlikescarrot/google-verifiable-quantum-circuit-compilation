# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Paired repeated-place local map with a shared inverse field norm."""
from pathlib import Path
import hashlib,io,json,random
import reopen_repeated_local_native as B
from projective_carry import square as square12
from tower_inverse import init_norm,erase_norm,phase_product
import phase_inverse12 as Phase12
km,Ar,Div,K,np=B.km,B.Ar,B.Div,B.K,B.np
NOTICE=Path(__file__).read_text().splitlines()[0][2:]

def divide_pair_prefix(builder,N,D,Z):
    mD=Div._adjoint_consume(builder,N,D,2048)
    B.square(builder,N);mZ=Div._adjoint_consume(builder,N,Z,2048);B.square(builder,N,True)
    inverse_norm=Div._inverse_norm(builder,N,2048)
    halvesD=Div._consume_halves(builder,inverse_norm,D)
    square12(builder,inverse_norm);halvesZ=Div._consume_halves(builder,inverse_norm,Z);square12(builder,inverse_norm,True)
    mask=builder.alloc_bits(12);builder.hmr(inverse_norm,mask);builder.free(inverse_norm)
    return mD,mZ,halvesD,halvesZ,mask

def divide_pair_closing(builder,N,D,Z,record):
    mD,mZ,halvesD,halvesZ,mask=record
    retD=Ar.emit_prefix(builder,N,D)
    B.square(builder,N);retZ=Ar.emit_prefix(builder,N,Z);B.square(builder,N,True)
    inverse_norm=Div._inverse_norm(builder,N,2048)
    builder.cz(mD,D);builder.free(mD);builder.cz(mZ,Z);builder.free(mZ)
    builder.cx(N[12:],N[:12]);phase_product(builder,N,D,km.array([*halvesD[0],*halvesD[1]]),Ar.tensor24());builder.cx(N[12:],N[:12])
    B.square(builder,N);builder.cx(N[12:],N[:12]);phase_product(builder,N,Z,km.array([*halvesZ[0],*halvesZ[1]]),Ar.tensor24());builder.cx(N[12:],N[:12]);B.square(builder,N,True)
    for part in (*halvesD,*halvesZ):builder.free(part)
    builder.cz(mask,inverse_norm);builder.free(mask)
    Div._quotient_phase_with_norm(builder,N,inverse_norm,D,retD.old_target_mask,2048);Ar.free_product_mask(builder,retD)
    B.square(builder,N);square12(builder,inverse_norm)
    Div._quotient_phase_with_norm(builder,N,inverse_norm,Z,retZ.old_target_mask,2048);Ar.free_product_mask(builder,retZ)
    square12(builder,inverse_norm,True);B.square(builder,N,True)
    mask=builder.alloc_bits(12);builder.hmr(inverse_norm,mask);builder.free(inverse_norm)
    norm=init_norm(builder,N[:12],N[12:],2048)
    Phase12.phase_inverse_twelve_polynomial(builder,norm,mask);builder.free(mask)
    erase_norm(builder,N[:12],N[12:],norm,2048);builder.free(norm)

def build():
    b=km.CircuitBuilder();words=[b.create_quantum_register(24,n) for n in ('N','D','Z')];N,D,Z=words
    probe=b.create_classical_register(72,'carry_and_two_heads_probe')
    divisions=divide_pair_prefix(b,N,D,Z);b.cx(D[12:],Z[:12]);inverse=Ar.inverse_deferred(b,Z)
    b.cz(probe,km.array([x for w in words for x in w]))
    Ar.inverse_closed(b,Z);Ar.repay_source_masks(b,Z,inverse);b.cx(D[12:],Z[:12]);divide_pair_closing(b,N,D,Z,divisions)
    return b.finish_circuit(),words,probe

def main():
    rng=random.Random(2026111365);data=[];masks=[];phases=[]
    while len(data)<512:
        n,d,z=[(rng.randrange(4096),rng.randrange(4096)) for _ in range(3)]
        if n==(0,0) or d==(0,0):continue
        ni=K.kinv(n);h0=K.kmul(d,ni);v=K.kadd(K.kmul(z,K.kmul(ni,ni)),(h0[1],0))
        if v==(0,0):continue
        output=[B.pack(n),B.pack(h0),B.pack(K.kinv(v))];mask=[rng.randrange(1<<24) for _ in range(3)]
        data.append([B.pack(n),B.pack(d),B.pack(z)]);masks.append(mask);phases.append(sum((x&m).bit_count() for x,m in zip(output,mask))&1)
    data=np.array(data,dtype=np.int64);masks=np.array(masks,dtype=np.int64);phases=np.array(phases,dtype=bool)
    circuit,words,probe=build()
    for seed in (2026111365,2026111366):
        sim=km.Simulator(batch_size=len(data),seed=seed);sim.use_same_registers_as(circuit)
        for j,w in enumerate(words):sim.write_across_shots(w,B.bit_matrix(data[:,j],24))
        for j in range(3):sim.write_across_shots(probe[24*j:24*j+24],B.bit_matrix(masks[:,j],24))
        sim.do(circuit)
        for j,w in enumerate(words):assert np.array_equal(sim.read_across_shots(w),B.bit_matrix(data[:,j],24))
        assert not sim.read_across_shots([km.q(i) for i in range(72,circuit.num_qubits)]).any()
        assert np.array_equal(sim.read_phase_flipped_across_shots(),phases)
    stream=io.BytesIO();circuit.to_file(stream,format='kmb')
    out=dict(notice=NOTICE,status='PASS_NATIVE_REPEATED_PLACE_SHARED_NORM_LOCAL_MAP',static_T=circuit.operation_statistics().num_toffoli_like,
        total_Q=circuit.num_qubits,data_Q=72,helper_Q=circuit.num_qubits-72,
        prior_independent_norm_static_T=1780,local_static_saving=1780-circuit.operation_statistics().num_toffoli_like,
        native_cases=512,native_seeds=2,native_value_failures=0,native_phase_failures=0,all_helpers_zero=True,
        sha256=hashlib.sha256(stream.getvalue()).hexdigest(),
        limitations=['Only unit first and second head charts.', 'Incoming jet encodings and their matching return remain excluded.',
        'No odd terminal seam or repeated-factor synthesis return.', 'No whole decoder resource claim.'])
    Path(__file__).with_suffix('.json').write_text(json.dumps(out,indent=2)+'\n');print(json.dumps(out,indent=2))

if __name__=='__main__':main()
