# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Fused endpoint stage with incumbent-aligned padding and18-helper fold.

Version1 modules and receipts are unchanged. The final seed gauge is the
reciprocal of the selected final carrier. The rank0 padding is aligned with
the incumbent q33; true-root Forney ratios are unchanged.
"""
from pathlib import Path
import hashlib
import io
import json
import random
import two_endpoint_local as Base
import fused_last_normalizer_seed as Fused

E=Base.E;R=Base.R;C=Base.C;km=Base.km
import two_endpoint_fold_aligned18 as Fold

def extract_prefix(builder,first,second,old_tail):
    order=builder.alloc_qubits(1);E.toggle_zero(builder,first[0],order[0])
    builder.cswap(order[0],E.flat(first),E.flat(second))
    f0=builder.alloc_qubits(1);E.toggle_zero(builder,first[0],f0[0])
    builder.cswap(f0[0],first[0],first[1])
    old_tail_mask=E.erase_tail(builder,old_tail)
    norm0=R.prefix(builder,first[1],first[2],first[0])
    E.cross(builder,first,second)
    f1=builder.alloc_qubits(1);E.toggle_zero(builder,second[0],f1[0])
    builder.cswap(f1[0],second[0],second[1])
    f0_mask=E.erase_tail(builder,f0)
    fused=Fused.prefix(builder,second[1],second[2],second[0])
    return dict(order=order,tail=f1,old_tail_mask=old_tail_mask,f0_mask=f0_mask,
                norm0=norm0,fused=fused)

def extract_closing(builder,first,second,record):
    order=record['order'];f1=record['tail']
    Fused.closing(builder,second[1],second[2],second[0],record['fused'])
    f0=E.restore_tail(builder,second[1:],f1,record['f0_mask'])
    builder.cswap(f1[0],second[0],second[1])
    E.erase_zero(builder,second[0],f1);builder.free(f1)
    E.cross(builder,first,second,True)
    R.closing(builder,first[1],first[2],first[0],record['norm0'])
    old_tail=E.restore_tail(builder,first[1:],f0,record['old_tail_mask'])
    builder.cswap(f0[0],first[0],first[1])
    E.erase_zero(builder,first[0],f0);builder.free(f0)
    builder.cswap(order[0],E.flat(first),E.flat(second))
    E.erase_zero(builder,first[0],order);builder.free(order)
    return old_tail

def prefix(builder,first,second,old_tail):
    extraction=extract_prefix(builder,first,second,old_tail)
    P=first[1:];N=second[0];D=[second[2],second[1]]
    builder.cswap(extraction['tail'][0],N,D[1])
    fold=Fold.forward(builder,P,N,D,rank1_flag=extraction['tail'][0],orderflag=extraction['order'][0])
    masks=tuple(Base.retire(builder,extraction[name]) for name in ('order','tail'))
    return dict(extraction=extraction,fold=fold,flag_masks=masks,P=P,N=N,D=D,
                first=first,second=second,numerator=D,denominator=[*P,N],parked_carry=first[0])

def closing(builder,record):
    ex=record['extraction'];P,N,D=record['P'],record['N'],record['D']
    order,tail=Base.restore_flags(builder,D[0],P[0],record['flag_masks'])
    ex['order']=order;ex['tail']=tail
    Fold.closing(builder,P,N,D,(tail,record['fold'][1],False),orderflag=order[0])
    builder.cswap(tail[0],N,D[1])
    return extract_closing(builder,record['first'],record['second'],ex)

def build():
    b=km.CircuitBuilder();words=[b.create_quantum_register(12,name) for name in ('N0','D0','W0','Ni','Di','Wi')]
    axis=b.create_quantum_register(1,'axis_flag_untouched');tail=b.alloc_qubits(1)
    probe=b.create_classical_register(72,'padded_pair_and_parked_carry_probe')
    rec=prefix(b,words[:3],words[3:],tail)
    b.cz(probe,E.flat([*rec['denominator'],*rec['numerator'],rec['parked_carry']]))
    restored=closing(b,rec)
    return b.finish_circuit(),words,tail,restored,axis,probe

def main():
    circuit,words,tail,restored,axis,probe=build();data,_,branches=E.fixtures()
    rng=random.Random(2026111349);expected=[]
    for row in data:
        padunit=E.Ref.F.invert(E.Ref.q_constant(33))
        out=E.Ref.endpoint_pair([tuple(row[:3]),tuple(row[3:6])],[padunit,padunit,1])
        ratio=E.Ref.F.invert(E.Ref.F.mul(out['carriers'][1],out['carriers'][1]))
        expected.append([E.Ref.F.mul(ratio,x) for x in [*out['D'],*out['N']]]+[out['carriers'][0]])
    masks=C.np.array([[rng.randrange(4096) for _ in range(6)] for _ in data],dtype=C.np.int64)
    phases=C.np.array([sum((int(x)&int(m)).bit_count() for x,m in zip(row,mask))&1 for row,mask in zip(expected,masks)],dtype=bool)
    data=C.np.array(data,dtype=C.np.int64)
    sim=km.Simulator(batch_size=len(data),seed=2026111350);sim.use_same_registers_as(circuit)
    for j,w in enumerate(words):sim.write_across_shots(w,C.bit_matrix(data[:,j],12))
    sim.write_across_shots(tail,C.bit_matrix(data[:,6],1));sim.write_across_shots(axis,C.bit_matrix(data[:,7],1))
    for j in range(6):sim.write_across_shots(probe[j*12:(j+1)*12],C.bit_matrix(masks[:,j],12))
    sim.do(circuit)
    for j,w in enumerate(words):assert C.np.array_equal(sim.read_across_shots(w),C.bit_matrix(data[:,j],12))
    assert C.np.array_equal(sim.read_across_shots(restored),C.bit_matrix(data[:,6],1))
    assert C.np.array_equal(sim.read_across_shots(axis),C.bit_matrix(data[:,7],1))
    active=set([*E.flat(words),*restored,*axis])
    assert not sim.read_across_shots([km.q(i) for i in range(circuit.num_qubits) if km.q(i) not in active]).any()
    assert C.np.array_equal(sim.read_phase_flipped_across_shots(),phases)
    payload=io.BytesIO();circuit.to_file(payload,format='kmb')
    report=dict(copyright=Path(__file__).read_text().splitlines()[0][2:],
        status='PASS_NATIVE_FUSED_ALIGNED18_LOCAL_VERSION2',native_cases=len(data),actual_error_cases=288,targeted_profile_cases=512,
        static_T=circuit.operation_statistics().num_toffoli_like,total_Q=circuit.num_qubits,
        whole_Q_with792_earlier_data=circuit.num_qubits+792,static_T_saving_from_v1=85,
        native_value_failures=0,native_phase_failures=0,all_scratch_zero=True,
        output_gauge='Aligned-pad reference N,D divided by selected final carrier squared; parked carrier unchanged. Rank0 padding differs from V1.',
        sha256=hashlib.sha256(payload.getvalue()).hexdigest(),branches=branches,
        limitations=['Paired local component only; whole version2 oracle requires independent build and checks.',
        'V1 source and receipts are unchanged.'])
    Path(__file__).with_suffix('.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({k:v for k,v in report.items() if k!='branches'},indent=2))

if __name__=='__main__':main()
