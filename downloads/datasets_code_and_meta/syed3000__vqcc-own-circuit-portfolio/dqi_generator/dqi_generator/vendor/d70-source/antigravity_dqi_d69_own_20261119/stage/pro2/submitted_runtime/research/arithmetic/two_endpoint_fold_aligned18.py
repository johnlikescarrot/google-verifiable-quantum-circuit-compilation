# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Separate18-helper aligned endpoint fold using closed norm-cache inverses.

/usr/bin/python3.13 -B research/arithmetic/two_endpoint_fold_aligned18.py
Prior frozen components remain unchanged. Same domain and caller-flag API.
"""
from pathlib import Path
import hashlib,io,json,random,time
import two_endpoint_fold_aligned_pad as A
L,R,C=A.L,A.R,A.C
from norm_cached_field import invert_twelve
from tower_inverse import phase_product,kernel

def core_closing(builder,P,N,D,masks):
    a,b=P;c,d=D
    invert_twelve(builder,c)
    mac=R.product_replace(builder,a,c)
    R.xor_product(builder,a,d,b)
    mbc=R.product_replace(builder,b,c)
    invert_twelve(builder,c)
    phase_product(builder,a,c,mac,kernel(12));builder.free(mac)
    phase_product(builder,b,c,mbc,kernel(12));builder.free(mbc)
    R.xor_product(builder,b,d,N)
    for word,mask in zip((a,b),masks):builder.cz(mask,word);builder.free(mask)

def forward(builder,P,N,D,*,rank1_flag=None,orderflag=None):
    return A.forward(builder,P,N,D,rank1_flag=rank1_flag,orderflag=orderflag)

def closing(builder,P,N,D,record,*,orderflag=None):
    old=L.core_closing;L.core_closing=core_closing
    try:return A.closing(builder,P,N,D,record,orderflag=orderflag)
    finally:L.core_closing=old

def build():
    b=C.km.CircuitBuilder();words=[b.create_quantum_register(12,n) for n in ('p0','p1','n','d0','d1')]
    order=b.create_quantum_register(1,'order');rank=b.create_quantum_register(1,'caller_rank1')
    probe=b.create_classical_register(60,'parent_probe');P,N,D=words[:2],words[2],words[3:]
    rec=forward(b,P,N,D,rank1_flag=rank[0],orderflag=order[0])
    b.cz(probe,C.km.array([q for w in words for q in w]));closing(b,P,N,D,rec,orderflag=order[0])
    return b.finish_circuit(),words,probe,order,rank

def main():
    started=time.monotonic();rng=random.Random(2026111351);data=[];orders=[]
    for kind in ('rank2','rank1','rank0','infinity_tail'):
        for _ in range(256):
            lam=rng.randrange(1,4096)
            if kind=='rank2':row=[rng.randrange(4096),rng.randrange(4096),lam,rng.randrange(1,4096),rng.randrange(4096)]
            elif kind=='rank1':row=[rng.randrange(4096),rng.randrange(4096),0,0,lam]
            elif kind=='rank0':row=[0,0,lam,0,0]
            else:row=[0,0,0,0,lam]
            data.append(row);orders.append(1 if kind=='rank0' else rng.randrange(2))
    orders=C.np.array(orders,dtype=C.np.int64);ranks=C.np.array([int(row[2]==0) for row in data],dtype=C.np.int64)
    masks=C.np.array([[rng.randrange(4096) for _ in range(5)] for _ in data],dtype=C.np.int64)
    expected=[sum(C.parity(x&int(m)) for x,m in zip(A.reference(row,int(o)),mask))&1 for row,o,mask in zip(data,orders,masks)]
    data=C.np.array(data,dtype=C.np.int64);circuit,words,probe,order,rank=build()
    assert circuit.operation_statistics().num_toffoli_like==662,circuit.operation_statistics()
    assert circuit.num_qubits==80,circuit.num_qubits
    sim=C.km.Simulator(batch_size=len(data),seed=2026111351);sim.use_same_registers_as(circuit)
    for j,w in enumerate(words):sim.write_across_shots(w,C.bit_matrix(data[:,j],12))
    for j in range(5):sim.write_across_shots(probe[12*j:12*(j+1)],C.bit_matrix(masks[:,j],12))
    sim.write_across_shots(order,C.bit_matrix(orders,1));sim.write_across_shots(rank,C.bit_matrix(ranks,1));sim.do(circuit)
    for j,w in enumerate(words):assert C.np.array_equal(sim.read_across_shots(w),C.bit_matrix(data[:,j],12))
    assert C.np.array_equal(sim.read_across_shots(order),C.bit_matrix(orders,1))
    assert C.np.array_equal(sim.read_across_shots(rank),C.bit_matrix(ranks,1))
    assert not sim.read_across_shots([C.km.q(i) for i in range(62,80)]).any()
    assert C.np.array_equal(sim.read_phase_flipped_across_shots(),C.np.array(expected,dtype=bool))
    stream=io.BytesIO();circuit.to_file(stream,format='kmb')
    report=dict(copyright=Path(__file__).read_text().splitlines()[0][2:],
      classification='MEASURED_NATIVE_SEPARATE18_HELPER_ALIGNED_FOLD',static_T=662,
      uniform_HMR_mean_T=651.875,total_Q=80,input_Q=62,helpers=18,
      core_pair_T=476,closed_inverse_T_each=70,closed_inverse_helpers=18,
      padding_before_order=[A.PAD_CONSTANT,A.PAD_LINEAR,1],incumbent_q33=[2069,1,1],
      native_shots=len(data),native_value_failures=0,native_phase_failures=0,
      all_inputs_and_caller_flags_preserved=True,all_scratch_zero=True,
      sha256=hashlib.sha256(stream.getvalue()).hexdigest(),circuit_bytes=len(stream.getvalue()),seconds=time.monotonic()-started,
      limitations=['Same seed-domain and actual rank0 order1 obligations as aligned22-helper variant.',
       'Global width and complete decoder integration remain separate.',
       'Expected cost discounts two independent6-bit inverse-phase masks and two fair zero-predicate masks.'])
    Path(__file__).with_suffix('.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
if __name__=='__main__':main()
