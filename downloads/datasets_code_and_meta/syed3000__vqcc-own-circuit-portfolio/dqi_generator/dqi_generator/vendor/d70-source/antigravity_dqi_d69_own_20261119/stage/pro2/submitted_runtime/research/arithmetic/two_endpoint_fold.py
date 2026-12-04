# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Exact local degree-two fold with explicit rank-one and zero-tail charts.

 /usr/bin/python3.13 -B research/arithmetic/two_endpoint_fold.py
Normal: N!=0,D0!=0. Rank1: N=D0=0,D1!=0. Rank0: P=D=0,N!=0.
The infinity axis is the rank1 case P=0. These are domain promises, not a
complete decoder controller or an input-to-seed construction.
"""
from pathlib import Path
import hashlib
import io
import json
import random
import time
import reciprocal_carry_normalization as R
C=R.C
import compact_dual_scale as Dual
Dual.compact_inverse_twelve=R.compact_inverse_twelve
import deferred_fold as Fold
from coherent_border import toggle_zero
from zero_erasure import erase as erase_zero

DELTA=next(x for x in range(1,4096) if C.B._trace(x))

def pad_add(builder,P,top,flag):
    helper=builder.alloc_qubits(1)
    for i in range(12):
        builder.init_and(flag,top[i],helper[0])
        for out in range(12):
            if C.B.FIELD.mul(DELTA,1<<i)>>out&1:builder.cx(helper[0],P[0][out])
        builder.cx(helper[0],P[1][i])
        builder.del_and(flag,top[i],helper[0])
    builder.free(helper)

def rotate(builder,P,N,flag,reverse=False):
    if reverse:
        builder.cswap(flag,P[0],P[1]);builder.cswap(flag,P[1],N)
    else:
        builder.cswap(flag,P[1],N);builder.cswap(flag,P[0],P[1])

def forward(builder,P,N,D):
    rank1=builder.alloc_qubits(1);zero=builder.alloc_qubits(1)
    toggle_zero(builder,N,rank1[0]);toggle_zero(builder,C.km.array([*D[0],*D[1]]),zero[0])
    builder.cswap(rank1[0],D[0],D[1])
    mask=Fold.emit_forward(builder,P,[N],D,0)
    pad_add(builder,P,N,zero[0])
    builder.cswap(rank1[0],D[0],D[1]);rotate(builder,P,N,rank1[0])
    return rank1,zero,mask

def closing(builder,P,N,D,record):
    rank1,zero,mask=record
    rotate(builder,P,N,rank1[0],True);builder.cswap(rank1[0],D[0],D[1])
    pad_add(builder,P,N,zero[0])
    Fold.emit_paired_reverse(builder,P,[N],D,0,mask)
    builder.cswap(rank1[0],D[0],D[1])
    erase_zero(builder,C.km.array([*D[0],*D[1]]),zero);builder.free(zero)
    erase_zero(builder,N,rank1);builder.free(rank1)

def reference(row):
    a,b,n,d,e=map(int,row)
    if n==0:
        assert d==0 and e
        return [0,C.B.FIELD.mul(a,e),C.B.FIELD.mul(b,e),0,e]
    if d==e==0:
        assert a==b==0
        return [C.B.FIELD.mul(DELTA,n),n,n,0,0]
    assert d
    return [C.B.FIELD.mul(a,d),C.B.FIELD.mul(a,e)^C.B.FIELD.mul(b,d),n^C.B.FIELD.mul(b,e),d,e]

def build():
    b=C.km.CircuitBuilder();words=[b.create_quantum_register(12,name) for name in ('p0','p1','n','d0','d1')]
    probe=b.create_classical_register(60,'parent_probe')
    P,N,D=words[:2],words[2],words[3:]
    record=forward(b,P,N,D);b.cz(probe,C.km.array([q for word in words for q in word]));closing(b,P,N,D,record)
    return b.finish_circuit(),words,probe

def main():
    started=time.monotonic();rng=random.Random(2026111337);data=[];cases=[]
    for kind in ('rank2','rank1','rank0','infinity_tail'):
        for _ in range(512):
            lam=rng.randrange(1,4096)
            if kind=='rank2':row=[rng.randrange(4096),rng.randrange(4096),lam,rng.randrange(1,4096),rng.randrange(4096)]
            elif kind=='rank1':row=[rng.randrange(4096),rng.randrange(4096),0,0,lam]
            elif kind=='rank0':row=[0,0,lam,0,0]
            else:row=[0,0,0,0,lam]
            data.append(row);cases.append(kind)
    expected_values=[reference(row) for row in data]
    masks=C.np.array([[rng.randrange(4096) for _ in range(5)] for row in data],dtype=C.np.int64)
    expected=[sum(C.parity(x&int(m)) for x,m in zip(row,mask))&1 for row,mask in zip(expected_values,masks)]
    data=C.np.array(data,dtype=C.np.int64)
    circuit,words,probe=build();static=circuit.operation_statistics().num_toffoli_like
    assert static==572,static
    assert circuit.num_qubits==86,circuit.num_qubits
    sim=C.km.Simulator(batch_size=len(data),seed=2026111337);sim.use_same_registers_as(circuit)
    for j,word in enumerate(words):sim.write_across_shots(word,C.bit_matrix(data[:,j],12))
    for j in range(5):sim.write_across_shots(probe[12*j:12*(j+1)],C.bit_matrix(masks[:,j],12))
    sim.do(circuit)
    for j,word in enumerate(words):assert C.np.array_equal(sim.read_across_shots(word),C.bit_matrix(data[:,j],12))
    assert not sim.read_across_shots([C.km.q(i) for i in range(60,86)]).any()
    assert C.np.array_equal(sim.read_phase_flipped_across_shots(),C.np.array(expected,dtype=bool))
    # Constant nonzero Dchild needs its own chart if one uses the infinity
    # q=1 fold, and arbitrary P cannot be discarded on Dchild=0.
    ambiguous_q1_inputs=[[0,7,1,1,0],[2,7,3,1,0]]
    q1_outputs=[[C.B.FIELD.mul(a,d)^n,C.B.FIELD.mul(a,e)^C.B.FIELD.mul(b,d),C.B.FIELD.mul(b,e),d,e]
                for a,b,n,d,e in ambiguous_q1_inputs]
    assert q1_outputs[0]==q1_outputs[1]
    stream=io.BytesIO();circuit.to_file(stream,format='kmb')
    report=dict(copyright=Path(__file__).read_text().splitlines()[0][2:],
      classification='MEASURED_NATIVE_LOCAL_THREE_DOMAIN_FOLD_NOT_FULL_SEED_CONTROLLER',
      static_T=static,total_Q=86,input_Q=60,extra_Q=26,arithmetic_helpers=24,retained_local_flags=2,
      cost_components=dict(deferred_fold_pair=386,rank1_chart=117,conditional_irreducible_padding=69),
      irreducible_padding=[DELTA,1,1],padding_trace_delta=1,
      native_shots=len(data),shots_each_domain=512,native_seed=2026111337,
      native_value_failures=0,native_phase_failures=0,all_input_restored=True,all_helpers_zero=True,
      q1_constant_child_collision_inputs=ambiguous_q1_inputs,q1_collision_output=q1_outputs[0],
      sha256=hashlib.sha256(stream.getvalue()).hexdigest(),circuit_bytes=len(stream.getvalue()),
      seconds=time.monotonic()-started,
      limitations=['Rank2/1/0 domain admission and extraction-to-seed mapping are external obligations.',
       'The rank0 branch requires both P fields zero; arbitrary P is not consumed there.',
       'At864other live data plusaxisflag this24-helper+2flag schedule reaches891, exceeding889.',
       'This is a costed exact component, not a complete competitive decoder.'])
    Path(__file__).with_suffix('.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
if __name__=='__main__':main()
