# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Own22-helper endpoint fold; optional caller-owned rank1 and order flags.

/usr/bin/python3.13 -B research/arithmetic/two_endpoint_fold_lowspace.py
Domains are the three promised seed domains documented in two_endpoint_fold.
"""
from pathlib import Path
import hashlib,io,json,random,time
import two_endpoint_fold as F
R,C=F.R,F.C
from tower_inverse import phase_product,kernel
DELTA=2048^C.B.FIELD.mul(66,66)^66

def core_forward(builder,P,N,D):
    a,b=P;c,d=D
    R.xor_product(builder,b,d,N)
    mb=R.product_replace(builder,b,c)
    R.xor_product(builder,a,d,b)
    ma=R.product_replace(builder,a,c)
    return ma,mb

def core_closing(builder,P,N,D,masks):
    a,b=P;c,d=D
    mc=R.inverse_replace(builder,c)
    mac=R.product_replace(builder,a,c)
    R.xor_product(builder,a,d,b)
    mbc=R.product_replace(builder,b,c)
    mI=R.inverse_replace(builder,c)
    builder.cz(mc,c);builder.free(mc)
    phase_product(builder,a,c,mac,kernel(12));builder.free(mac)
    phase_product(builder,b,c,mbc,kernel(12));builder.free(mbc)
    C.B.phase_inverse_twelve_polynomial(builder,c,mI);builder.free(mI)
    R.xor_product(builder,b,d,N)
    for word,mask in zip((a,b),masks):builder.cz(mask,word);builder.free(mask)

def padding(builder,P,N,D):
    # After rank1 pre-swap, D0==0 iff the whole child denominator is zero.
    zero=builder.alloc_qubits(1);F.toggle_zero(builder,D[0],zero[0])
    helper=builder.alloc_qubits(1)
    for i in range(12):
        builder.init_and(zero[0],N[i],helper[0])
        column=C.B.FIELD.mul(DELTA,1<<i)
        for j in range(12):
            if column>>j&1:builder.cx(helper[0],P[0][j])
        builder.cx(helper[0],P[1][i])
        builder.del_and(zero[0],N[i],helper[0])
    builder.free(helper);F.erase_zero(builder,D[0],zero);builder.free(zero)

def combined_D_swap(builder,D,rank1,order):
    if order is not None:builder.cx(order,rank1)
    builder.cswap(rank1,D[0],D[1])
    if order is not None:builder.cx(order,rank1)

def forward(builder,P,N,D,*,rank1_flag=None,orderflag=None):
    owned=rank1_flag is None
    rank1=builder.alloc_qubits(1) if owned else C.km.array([rank1_flag])
    if owned:F.toggle_zero(builder,N,rank1[0])
    builder.cswap(rank1[0],D[0],D[1])
    masks=core_forward(builder,P,N,D);padding(builder,P,N,D)
    combined_D_swap(builder,D,rank1[0],orderflag);F.rotate(builder,P,N,rank1[0])
    if orderflag is not None:builder.cswap(orderflag,P[0],N)
    return rank1,masks,owned

def closing(builder,P,N,D,record,*,orderflag=None):
    rank1,masks,owned=record
    if orderflag is not None:builder.cswap(orderflag,P[0],N)
    F.rotate(builder,P,N,rank1[0],True);combined_D_swap(builder,D,rank1[0],orderflag)
    padding(builder,P,N,D);core_closing(builder,P,N,D,masks)
    builder.cswap(rank1[0],D[0],D[1])
    if owned:F.erase_zero(builder,N,rank1);builder.free(rank1)

def reference(row,order):
    a,b,n,d,e=map(int,row)
    if n==0:
        assert d==0 and e;out=[0,C.B.FIELD.mul(a,e),C.B.FIELD.mul(b,e),0,e]
    elif d==e==0:
        assert a==b==0;out=[C.B.FIELD.mul(DELTA,n),n,n,0,0]
    else:
        assert d;out=[C.B.FIELD.mul(a,d),C.B.FIELD.mul(a,e)^C.B.FIELD.mul(b,d),n^C.B.FIELD.mul(b,e),d,e]
    return list(reversed(out[:3]))+list(reversed(out[3:])) if order else out

def build(ordered,external):
    b=C.km.CircuitBuilder();words=[b.create_quantum_register(12,n) for n in ('p0','p1','n','d0','d1')]
    order=b.create_quantum_register(1,'order') if ordered else None
    rank=b.create_quantum_register(1,'caller_rank1') if external else None
    probe=b.create_classical_register(60,'parent_probe');P,N,D=words[:2],words[2],words[3:]
    of=order[0] if ordered else None;rf=rank[0] if external else None
    rec=forward(b,P,N,D,rank1_flag=rf,orderflag=of)
    b.cz(probe,C.km.array([q for w in words for q in w]));closing(b,P,N,D,rec,orderflag=of)
    return b.finish_circuit(),words,probe,order,rank

def main():
    started=time.monotonic();rng=random.Random(2026111338);rows=[]
    assert C.B._trace(DELTA)==1
    assert DELTA not in [2048^C.B.FIELD.mul(2*i,2*i)^(2*i) for i in range(33)]
    for ordered,external in ((False,False),(True,False),(False,True),(True,True)):
        data=[]
        for kind in ('rank2','rank1','rank0','infinity_tail'):
            for _ in range(128):
                lam=rng.randrange(1,4096)
                if kind=='rank2':row=[rng.randrange(4096),rng.randrange(4096),lam,rng.randrange(1,4096),rng.randrange(4096)]
                elif kind=='rank1':row=[rng.randrange(4096),rng.randrange(4096),0,0,lam]
                elif kind=='rank0':row=[0,0,lam,0,0]
                else:row=[0,0,0,0,lam]
                data.append(row)
        orders=C.np.array([rng.randrange(2) if ordered else 0 for _ in data],dtype=C.np.int64)
        ranks=C.np.array([int(row[2]==0) for row in data],dtype=C.np.int64)
        masks=C.np.array([[rng.randrange(4096) for _ in range(5)] for _ in data],dtype=C.np.int64)
        expected=[sum(C.parity(x&int(m)) for x,m in zip(reference(row,int(o)),mask))&1 for row,o,mask in zip(data,orders,masks)]
        data=C.np.array(data,dtype=C.np.int64)
        circuit,words,probe,order,rank=build(ordered,external)
        expectedT=655+21*(not external)+24*ordered
        assert circuit.operation_statistics().num_toffoli_like==expectedT,circuit.operation_statistics()
        assert circuit.num_qubits==83+ordered,circuit.num_qubits
        sim=C.km.Simulator(batch_size=len(data),seed=2026111338+2*ordered+external);sim.use_same_registers_as(circuit)
        for j,w in enumerate(words):sim.write_across_shots(w,C.bit_matrix(data[:,j],12))
        for j in range(5):sim.write_across_shots(probe[12*j:12*(j+1)],C.bit_matrix(masks[:,j],12))
        if ordered:sim.write_across_shots(order,C.bit_matrix(orders,1))
        if external:sim.write_across_shots(rank,C.bit_matrix(ranks,1))
        sim.do(circuit)
        for j,w in enumerate(words):assert C.np.array_equal(sim.read_across_shots(w),C.bit_matrix(data[:,j],12))
        if ordered:assert C.np.array_equal(sim.read_across_shots(order),C.bit_matrix(orders,1))
        if external:assert C.np.array_equal(sim.read_across_shots(rank),C.bit_matrix(ranks,1))
        assert not sim.read_across_shots([C.km.q(i) for i in range(60+ordered+external,circuit.num_qubits)]).any()
        assert C.np.array_equal(sim.read_phase_flipped_across_shots(),C.np.array(expected,dtype=bool))
        stream=io.BytesIO();circuit.to_file(stream,format='kmb')
        rows.append(dict(ordered=ordered,caller_owned_rank1=external,static_T=expectedT,total_Q=circuit.num_qubits,
            uniform_HMR_mean_T=expectedT-10-5*(not external)-27/4096,
            input_Q=60+ordered+external,arithmetic_helpers=22,native_shots=len(data),native_value_failures=0,native_phase_failures=0,
            sha256=hashlib.sha256(stream.getvalue()).hexdigest(),circuit_bytes=len(stream.getvalue())))
    report=dict(copyright=Path(__file__).read_text().splitlines()[0][2:],
      classification='MEASURED_NATIVE_LOCAL_LOWSPACE_FOLD_WITH_CALLER_FLAGS',variants=rows,
      cost_components=dict(triangular_fold_pair=493,rank1_permutations=96,owned_rank1_predicate_if_needed=21,transient_padding=66),
      fresh_irreducible_q33=[DELTA,1,1],disjoint_from_first33_public_q=True,
      modeled_global_Q_with864data_axis_order_tail=889,optional_order_merge_saving_T=24,
      all_inputs_and_caller_flags_preserved=True,all_scratch_zero=True,seconds=time.monotonic()-started,
      limitations=['Whole864data andcallerflaglifetime assumptions require integration audit.',
       'Input-to-seed conversion and exact domain admission remain external obligations.',
       'Rank0 requires P=D=0,Nunit; not a general singular polynomial fold.',
       'No full decoder or official panel.'])
    Path(__file__).with_suffix('.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
if __name__=='__main__':main()
