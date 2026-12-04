# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Separate endpoint-fold variant aligning rank0 padding after order reversal.

/usr/bin/python3.13 -B research/arithmetic/two_endpoint_fold_aligned_pad.py
Frozen prior low-space fold source and receipts are not modified.
"""
from pathlib import Path
import hashlib,io,json,random,time
import two_endpoint_fold_lowspace as L
R,C=L.R,L.C
OLD_CONSTANT=2069
PAD_CONSTANT=C.B.FIELD.invert(OLD_CONSTANT)
PAD_LINEAR=PAD_CONSTANT

def padding(builder,P,N,D):
    zero=builder.alloc_qubits(1);L.F.toggle_zero(builder,D[0],zero[0])
    helper=builder.alloc_qubits(1)
    for i in range(12):
        builder.init_and(zero[0],N[i],helper[0])
        for word,coefficient in zip(P,(PAD_CONSTANT,PAD_LINEAR)):
            column=C.B.FIELD.mul(coefficient,1<<i)
            for j in range(12):
                if column>>j&1:builder.cx(helper[0],word[j])
        builder.del_and(zero[0],N[i],helper[0])
    builder.free(helper);L.F.erase_zero(builder,D[0],zero);builder.free(zero)

def forward(builder,P,N,D,*,rank1_flag=None,orderflag=None):
    old=L.padding;L.padding=padding
    try:return L.forward(builder,P,N,D,rank1_flag=rank1_flag,orderflag=orderflag)
    finally:L.padding=old

def closing(builder,P,N,D,record,*,orderflag=None):
    old=L.padding;L.padding=padding
    try:return L.closing(builder,P,N,D,record,orderflag=orderflag)
    finally:L.padding=old

def reference(row,order):
    a,b,n,d,e=map(int,row)
    if n and d==e==0:
        assert a==b==0
        out=[C.B.FIELD.mul(PAD_CONSTANT,n),C.B.FIELD.mul(PAD_LINEAR,n),n,0,0]
        return list(reversed(out[:3]))+[0,0] if order else out
    return L.reference(row,order)

def build():
    b=C.km.CircuitBuilder();words=[b.create_quantum_register(12,n) for n in ('p0','p1','n','d0','d1')]
    order=b.create_quantum_register(1,'order');rank=b.create_quantum_register(1,'caller_rank1')
    probe=b.create_classical_register(60,'parent_probe');P,N,D=words[:2],words[2],words[3:]
    rec=forward(b,P,N,D,rank1_flag=rank[0],orderflag=order[0])
    b.cz(probe,C.km.array([q for w in words for q in w]));closing(b,P,N,D,rec,orderflag=order[0])
    return b.finish_circuit(),words,probe,order,rank

def main():
    started=time.monotonic();rng=random.Random(2026111349);F=C.B.FIELD
    # For a monic quadratic x²+l*x+c, irreducibility is Tr(c/l²)=1.
    assert C.B._trace(F.mul(PAD_CONSTANT,F.invert(F.mul(PAD_LINEAR,PAD_LINEAR))))==1
    assert PAD_LINEAR!=1
    data=[];orders=[]
    for kind in ('rank2','rank1','rank0','infinity_tail'):
        for _ in range(256):
            lam=rng.randrange(1,4096)
            if kind=='rank2':row=[rng.randrange(4096),rng.randrange(4096),lam,rng.randrange(1,4096),rng.randrange(4096)]
            elif kind=='rank1':row=[rng.randrange(4096),rng.randrange(4096),0,0,lam]
            elif kind=='rank0':row=[0,0,lam,0,0]
            else:row=[0,0,0,0,lam]
            data.append(row);orders.append(1 if kind=='rank0' else rng.randrange(2))
            if kind=='rank0':
                out=reference(row,1)[:3]
                scale=F.mul(lam,PAD_CONSTANT)
                assert out==[F.mul(scale,OLD_CONSTANT),scale,scale]
    orders=C.np.array(orders,dtype=C.np.int64);ranks=C.np.array([int(row[2]==0) for row in data],dtype=C.np.int64)
    masks=C.np.array([[rng.randrange(4096) for _ in range(5)] for _ in data],dtype=C.np.int64)
    expected=[sum(C.parity(x&int(m)) for x,m in zip(reference(row,int(o)),mask))&1 for row,o,mask in zip(data,orders,masks)]
    data=C.np.array(data,dtype=C.np.int64)
    circuit,words,probe,order,rank=build()
    assert circuit.operation_statistics().num_toffoli_like==679 and circuit.num_qubits==84
    sim=C.km.Simulator(batch_size=len(data),seed=2026111349);sim.use_same_registers_as(circuit)
    for j,w in enumerate(words):sim.write_across_shots(w,C.bit_matrix(data[:,j],12))
    for j in range(5):sim.write_across_shots(probe[12*j:12*(j+1)],C.bit_matrix(masks[:,j],12))
    sim.write_across_shots(order,C.bit_matrix(orders,1));sim.write_across_shots(rank,C.bit_matrix(ranks,1))
    sim.do(circuit)
    for j,w in enumerate(words):assert C.np.array_equal(sim.read_across_shots(w),C.bit_matrix(data[:,j],12))
    assert C.np.array_equal(sim.read_across_shots(order),C.bit_matrix(orders,1))
    assert C.np.array_equal(sim.read_across_shots(rank),C.bit_matrix(ranks,1))
    assert not sim.read_across_shots([C.km.q(i) for i in range(62,84)]).any()
    assert C.np.array_equal(sim.read_phase_flipped_across_shots(),C.np.array(expected,dtype=bool))
    stream=io.BytesIO();circuit.to_file(stream,format='kmb')
    report=dict(copyright=Path(__file__).read_text().splitlines()[0][2:],
      classification='MEASURED_NATIVE_SEPARATE_PADDING_ALIGNMENT_VARIANT',static_T=679,
      uniform_HMR_mean_T=668.993408203125,total_Q=84,input_Q=62,helpers=22,
      padding_before_order=[PAD_CONSTANT,PAD_LINEAR,1],incumbent_q33=[OLD_CONSTANT,1,1],
      rank0_order1_output='lambda*(1,1/c33,1/c33), scalar-equivalent to incumbent q33',
      native_shots=len(data),native_value_failures=0,native_phase_failures=0,
      all_inputs_and_caller_flags_preserved=True,all_scratch_zero=True,
      sha256=hashlib.sha256(stream.getvalue()).hexdigest(),circuit_bytes=len(stream.getvalue()),seconds=time.monotonic()-started,
      limitations=['Actual rank0 branch must have order1; reference extraction establishes that separately.',
       'Joint old/new padded-locator equality across all terminal profiles still belongs to the complete algebraic reference.',
       'Frozen earlier variants and full decoder artifacts were not modified.'])
    Path(__file__).with_suffix('.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
if __name__=='__main__':main()
