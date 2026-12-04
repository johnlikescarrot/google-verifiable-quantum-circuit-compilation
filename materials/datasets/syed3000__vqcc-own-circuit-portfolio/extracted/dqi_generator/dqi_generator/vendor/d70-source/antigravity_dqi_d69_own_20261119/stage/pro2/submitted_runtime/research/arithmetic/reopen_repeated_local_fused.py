# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Actual repeated local two-head return with one fused84T quotient phase."""
from pathlib import Path
import json,random,hashlib,io,time
import reopen_quotient_pair_phase84 as P
S=P.S;B=P.B;km,Ar,Div,K,np=P.km,P.Ar,P.Div,P.K,P.np
from tower_inverse import init_norm,erase_norm,phase_product
import phase_inverse12 as Phase12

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
    # Only these two new return debts change. The two masks remain independent.
    P.phase_pair(builder,N,inverse_norm,D,Z,retD.old_target_mask,retZ.old_target_mask)
    Ar.free_product_mask(builder,retD);Ar.free_product_mask(builder,retZ)
    mask=builder.alloc_bits(12);builder.hmr(inverse_norm,mask);builder.free(inverse_norm)
    norm=init_norm(builder,N[:12],N[12:],2048)
    Phase12.phase_inverse_twelve_polynomial(builder,norm,mask);builder.free(mask)
    erase_norm(builder,N[:12],N[12:],norm,2048);builder.free(norm)

def build():
    b=km.CircuitBuilder();words=[b.create_quantum_register(24,name) for name in ('N','D','Z')];N,D,Z=words
    probe=b.create_classical_register(72,'carry_and_two_heads_probe')
    divisions=S.divide_pair_prefix(b,N,D,Z);b.cx(D[12:],Z[:12]);inverse=Ar.inverse_deferred(b,Z)
    b.cz(probe,km.array([q for word in words for q in word]))
    b.ccz(N[0],D[7],Z[19])
    Ar.inverse_closed(b,Z);Ar.repay_source_masks(b,Z,inverse);b.cx(D[12:],Z[:12])
    divide_pair_closing(b,N,D,Z,divisions)
    return b.finish_circuit(),words,probe

def main():
    started=time.monotonic();rng=random.Random(20261114186);data=[];masks=[];expected=[]
    while len(data)<1024:
        n,d,z=[(rng.randrange(4096),rng.randrange(4096)) for _ in range(3)]
        if n==(0,0) or d==(0,0):continue
        ni=K.kinv(n);h0=K.kmul(d,ni);v=K.kadd(K.kmul(z,K.kmul(ni,ni)),(h0[1],0))
        if v==(0,0):continue
        outputs=[B.pack(n),B.pack(h0),B.pack(K.kinv(v))]
        mask=[rng.randrange(1<<24) for _ in range(3)]
        data.append([B.pack(n),B.pack(d),B.pack(z)]);masks.append(mask)
        nonlinear=((outputs[0]>>0)&1)&((outputs[1]>>7)&1)&((outputs[2]>>19)&1)
        expected.append((sum((x&m).bit_count() for x,m in zip(outputs,mask))^nonlinear)&1)
    data=np.array(data,dtype=np.int64);masks=np.array(masks,dtype=np.int64);expected=np.array(expected,dtype=bool)
    circuit,words,probe=build();old,_,_=S.build()
    core_T=circuit.operation_statistics().num_toffoli_like-1;old_T=old.operation_statistics().num_toffoli_like
    assert old_T-core_T==84
    assert circuit.num_qubits==old.num_qubits
    for seed in (20261114186,20261114187,20261114188):
        sim=km.Simulator(batch_size=len(data),seed=seed);sim.use_same_registers_as(circuit)
        for j,word in enumerate(words):sim.write_across_shots(word,B.bit_matrix(data[:,j],24))
        for j in range(3):sim.write_across_shots(probe[24*j:24*(j+1)],B.bit_matrix(masks[:,j],24))
        sim.do(circuit)
        for j,word in enumerate(words):assert np.array_equal(sim.read_across_shots(word),B.bit_matrix(data[:,j],24))
        for j in range(3):assert np.array_equal(sim.read_across_shots(probe[24*j:24*(j+1)]),B.bit_matrix(masks[:,j],24))
        assert not sim.read_across_shots([km.q(i) for i in range(72,circuit.num_qubits)]).any()
        assert np.array_equal(sim.read_phase_flipped_across_shots(),expected)
    stream=io.BytesIO();circuit.to_file(stream,format='kmb')
    report=dict(copyright=Path(__file__).read_text().splitlines()[0][2:],classification='PASS_NATIVE_ACTUAL_REPEATED_LOCAL_FUSED_RETURN',old_local_T=old_T,new_local_T=core_T,saving_T=84,probe_T=1,total_Q=circuit.num_qubits,input_Q=72,helpers=circuit.num_qubits-72,old_total_Q=old.num_qubits,native_cases=len(data),seeds=3,value_errors=0,phase_errors=0,scratch_zero=True,classical_probe_masks_preserved=True,original_prefix_debts_preserved=True,norm_cleanup_preserved=True,sha256=hashlib.sha256(stream.getvalue()).hexdigest(),modeled15_group_saving=1260,seconds=time.monotonic()-started,limitations=['Local unit first/second-head charts, as in the original shared-norm component.','Incoming jet encoding, terminal charts, synthesis and complete decoder remain separate.','No local helper or complete peak-width saving: the pre-existing product/inverse spans still determine the peak.'])
    Path(__file__).with_suffix('.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))

if __name__=='__main__':main()
