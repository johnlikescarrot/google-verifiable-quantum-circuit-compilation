# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Controlled classical-mask inverse phase, own composition of supplied kernels.

 /usr/bin/python3.13 -B research/arithmetic/controlled_inverse_phase31.py
Maps |h,f> to (-1)^(f dot(mask,inv0(h)))|h,f>, with mask classical.
All measurement cleanup remains unconditional on the quantum flag.
"""
from pathlib import Path
import hashlib
import io
import json
import random
import sys
import time
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'pkg/competition/kickmix'))
sys.path.insert(0,str(ROOT/'research/common/dqi_source/src/controller_work/work/round2/milestone152/source'))
import kickmix as km
import numpy as np
import inverse_phase27 as B
from field_tensor import apply_linear,invert_binary_columns,parity_pivot,accumulate_product
from quantum_reciprocal import bit_matrix,xor_linear
from tower_inverse import apply_inplace_linear,rows_from_columns,phase_product,phase_linear

def controlled_leaf(builder,C,relative,flag):
    """Five retained ANDs, then four quantum-controlled output bilinear phases."""
    apply_inplace_linear(builder,relative,B.GRAM_ROWS)
    signals=list(C);records=[]
    for left,right in B.LEAF_GATES:
        view,undo=B._view_pair(builder,signals,left,right)
        target=builder.alloc_qubits(1);builder.init_and(view[0],view[1],target[0])
        apply_inplace_linear(builder,view,undo)
        records.append((tuple(signals),left,right,target));signals.append(target[0])
    view=km.array(signals)
    for bit,form in enumerate(B.LEAF_OUTPUTS):
        output=parity_pivot(builder,view,form)
        builder.ccz(flag,relative[bit],output)
        parity_pivot(builder,view,form)
    for parents,left,right,target in reversed(records):
        view,undo=B._view_pair(builder,parents,left,right)
        builder.del_and(view[0],view[1],target[0]);builder.free(target)
        apply_inplace_linear(builder,view,undo)
    apply_inplace_linear(builder,relative,invert_binary_columns(rows_from_columns(B.GRAM_ROWS)))

def controlled_fixed_trace(builder,source,flag):
    info=B.cubic_basis();apply_inplace_linear(builder,source,info['to_cubic'])
    a,b,c,bc=source[:4],source[4:8],source[8:],source[4:]
    relative=builder.alloc_qubits(4);norm=builder.alloc_qubits(4)
    B._joint_init(builder,bc,relative,norm)
    squares=tuple(B.SMALL.mul(1<<j,1<<j) for j in range(4))
    for word in (a,b,c):xor_linear(builder,word,relative,squares)
    accumulate_product(builder,a,relative,norm,B.gf16_kernel())
    controlled_leaf(builder,norm,relative,flag)
    measured=builder.alloc_bits(4);builder.hmr(norm,measured)
    phase_product(builder,a,relative,measured,B.gf16_kernel())
    B._joint_phase(builder,bc,measured,4)
    builder.free(measured);builder.free(norm)
    measured=builder.alloc_bits(4);builder.hmr(relative,measured)
    for word in (a,b,c):phase_linear(builder,word,measured,squares)
    B._joint_phase(builder,bc,measured,0)
    builder.free(measured);builder.free(relative)
    apply_inplace_linear(builder,source,info['from_cubic'])

def emit(builder,source,mask,flag):
    alpha=B._classical_word(builder);xor_linear(builder,mask,alpha,B.trace_dual_columns())
    reciprocal,owned=B._classical_inverse(builder,alpha)
    active=B._classical_word(builder,1);builder.bit_store(active[0],True,control=alpha)
    builder.push_condition(active[0])
    B._classical_scale(builder,source,reciprocal,alpha)
    controlled_fixed_trace(builder,source,flag)
    B._classical_scale(builder,source,alpha,reciprocal)
    builder.pop_condition()
    for word in owned:builder.free(word)
    builder.free(active);builder.free(alpha)

def parity(x):return x.bit_count()&1

def leaf_value(C):
    values=C
    for j,(left,right) in enumerate(B.LEAF_GATES):
        values|=(parity(values&left)&parity(values&right))<<(4+j)
    return sum(parity(values&mask)<<i for i,mask in enumerate(B.LEAF_OUTPUTS))

def core_phase(source):
    v=apply_linear(B.cubic_basis()['to_cubic'],source)
    a,b,c=v&15,(v>>4)&15,v>>8;bc=v>>4
    gates=sum((parity(bc&left)&parity(bc&right))<<i for i,(left,right) in enumerate(B.JOINT_GATES))
    joint=sum((parity(bc&linear)^parity(gates&nonlinear))<<i for i,(linear,nonlinear) in enumerate(B.JOINT_OUTPUTS))
    relative=(joint&15)^B.SMALL.mul(a,a)^B.SMALL.mul(b,b)^B.SMALL.mul(c,c)
    norm=(joint>>4)^B.SMALL.mul(a,relative)
    return parity(apply_linear(B.GRAM_ROWS,relative)&leaf_value(norm))

def build():
    builder=km.CircuitBuilder();source=builder.create_quantum_register(12,'source')
    flag=builder.create_quantum_register(1,'flag');mask=builder.create_classical_register(12,'mask')
    emit(builder,source,mask,flag[0]);return builder.finish_circuit(),source,flag,mask

def main():
    started=time.monotonic();rng=random.Random(2026111331)
    for c in range(16):assert leaf_value(c)==(B.SMALL.invert(c) if c else 0)
    inverses=[B.FIELD.invert(h) if h else 0 for h in range(4096)]
    for h in range(4096):assert core_phase(h)==B._trace(inverses[h])
    # Exhaust all field elements, all polynomial-mask basis vectors, both flags.
    # Classical-mask linearity then certifies every 12-bit mask.
    alpha_columns=B.trace_dual_columns();basis_checks=0
    for bit,alpha in enumerate(alpha_columns):
        reciprocal=B.FIELD.invert(alpha)
        for h in range(4096):
            actual=core_phase(B.FIELD.mul(h,reciprocal));expected=(inverses[h]>>bit)&1
            assert actual==expected
            for flag in (0,1):assert flag*actual==flag*expected;basis_checks+=1
    circuit,source,flag,mask=build()
    statistics=circuit.operation_statistics();assert statistics.num_toffoli_like==31
    assert circuit.num_qubits==26,(circuit.num_qubits,statistics)
    stream=io.BytesIO();circuit.to_file(stream,format='kmb')
    values=np.arange(4096,dtype=np.int64)
    masks=np.array([0 if i%127==0 else (1<<(i%12) if i%3==0 else rng.randrange(4096)) for i in range(4096)],dtype=np.int64)
    flags=np.array([rng.randrange(2) for _ in range(4096)],dtype=np.int64)
    expected=np.array([int(f)*parity(int(m)&inverses[int(h)]) for h,m,f in zip(values,masks,flags)],dtype=bool)
    sim=km.Simulator(batch_size=4096,seed=2026111331);sim.use_same_registers_as(circuit)
    sim.write_across_shots(source,bit_matrix(values,12));sim.write_across_shots(mask,bit_matrix(masks,12))
    sim.write_across_shots(flag,bit_matrix(flags,1));sim.do(circuit)
    assert np.array_equal(sim.read_across_shots(source),bit_matrix(values,12))
    assert np.array_equal(sim.read_across_shots(flag),bit_matrix(flags,1))
    assert np.array_equal(sim.read_across_shots(mask),bit_matrix(masks,12))
    assert not sim.read_across_shots([km.q(i) for i in range(13,26)]).any()
    observed=sim.read_phase_flipped_across_shots();assert np.array_equal(observed,expected)
    report=dict(copyright=Path(__file__).read_text().splitlines()[0][2:],
      classification='MEASURED_NATIVE_EXACT_COMPONENT_PLUS_EXHAUSTIVE_ALGEBRA',
      static_T=31,total_Q=26,input_Q=13,helpers=13,final_scratch_zero=True,
      source_flag_and_classical_mask_preserved=True,leaf_value_exhaustive_cases=16,
      fixed_trace_field_cases=4096,full_field_basis_mask_both_flag_checks=basis_checks,
      native_shots=4096,native_seed=2026111331,native_phase_failures=0,native_value_failures=0,
      native_flag_zero_shots=int(np.count_nonzero(flags==0)),
      native_mask_zero_shots=int(np.count_nonzero(masks==0)),
      operation_count=len(circuit),circuit_bytes=len(stream.getvalue()),
      sha256=hashlib.sha256(stream.getvalue()).hexdigest(),seconds=time.monotonic()-started,
      model_4026_nonmasked_points_T=31*4026,
      limitations=['Classical 12-bit mask and one external quantum control; not an arbitrary quantum numerator.',
       'Root detection, evaluation, Hbar synthesis, exceptional controllers, and full decoder integration excluded.',
       'No official full panel or submission; circuit binary was not retained.'])
    Path(__file__).with_suffix('.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(report,indent=2))
if __name__=='__main__':main()
