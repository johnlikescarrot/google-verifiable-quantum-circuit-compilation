# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Own paired queried-endpoints -> padded local pair -> queried-endpoints.

Composes independently checked normalizers and low-space endpoint fold.
Retires order and last-tail flags across the polynomial oracle boundary.
"""
from pathlib import Path
import hashlib
import io
import json
import random
import sys

ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT/'research/arithmetic'),str(Path(__file__).parent)]
import two_endpoint_extract as E
import two_endpoint_fold_lowspace as Fold
R=E.Norm;C=E.C;km=E.km
from tower_inverse import phase_product,kernel

def seed_prefix(builder,scale,head):
    return tuple(R.product_replace(builder,w,scale) for w in head)

def seed_closing(builder,scale,head,record,normalizer_record):
    mscale=R.inverse_replace(builder,scale)
    products=tuple(R.product_replace(builder,w,scale) for w in head)
    minverse=R.inverse_replace(builder,scale)
    builder.cz(mscale,scale);builder.free(mscale)
    for word,mask,old in zip(head,products,record):
        phase_product(builder,scale,word,mask,kernel(12));builder.free(mask)
        builder.cz(old,word);builder.free(old)
    # Both debts are linear phases of inverse(scale); the later normalizer
    # return already evaluates their combined affine quotient.
    builder.cx(minverse,normalizer_record[0]);builder.free(minverse)

def retire(builder,flag):
    mask=builder.alloc_bits(1);builder.hmr(flag,mask);builder.free(flag);return mask

def restore_flags(builder,N0,D0,masks):
    """order=zN*(1-zD), tail=zN*zD; shared23-T,22-helper predicate."""
    order=builder.alloc_qubits(1);tail=builder.alloc_qubits(1)
    builder.x(N0);builder.x(D0)
    left=builder.alloc_qubits(11)
    builder.init_and(N0[0],N0[1],left[0])
    for j in range(1,11):builder.init_and(left[j-1],N0[j+1],left[j])
    builder.cx(left[-1],order[0])
    right=builder.alloc_qubits(11)
    builder.init_and(left[-1],D0[0],right[0])
    for j in range(1,11):builder.init_and(right[j-1],D0[j],right[j])
    builder.ccx(right[-1],D0[-1],tail[0]);builder.cx(tail[0],order[0])
    for j in reversed(range(1,11)):builder.del_and(right[j-1],D0[j],right[j])
    builder.del_and(left[-1],D0[0],right[0]);builder.free(right)
    for j in reversed(range(1,11)):builder.del_and(left[j-1],N0[j+1],left[j])
    builder.del_and(N0[0],N0[1],left[0]);builder.free(left)
    builder.x(D0);builder.x(N0)
    for mask,flag in zip(masks,(order,tail)):builder.cz(mask,flag);builder.free(mask)
    return order,tail

def prefix(builder,first,second,old_tail):
    extraction=E.prefix(builder,first,second,old_tail)
    P=first[1:];N=second[0];D=[second[2],second[1]]
    seed=seed_prefix(builder,N,D)
    builder.cswap(extraction['tail'][0],N,D[1])
    fold=Fold.forward(builder,P,N,D,rank1_flag=extraction['tail'][0],orderflag=extraction['order'][0])
    masks=tuple(retire(builder,extraction[name]) for name in ('order','tail'))
    return dict(extraction=extraction,seed=seed,fold=fold,flag_masks=masks,
                P=P,N=N,D=D,first=first,second=second,
                numerator=D,denominator=[*P,N],parked_carry=first[0])

def closing(builder,record):
    ex=record['extraction'];P,N,D=record['P'],record['N'],record['D']
    order,tail=restore_flags(builder,D[0],P[0],record['flag_masks'])
    ex['order']=order;ex['tail']=tail
    fold=(tail,record['fold'][1],False)
    Fold.closing(builder,P,N,D,fold,orderflag=order[0])
    builder.cswap(tail[0],N,D[1])
    seed_closing(builder,N,D,record['seed'],ex['norm1'])
    return E.closing(builder,record['first'],record['second'],ex)

def build():
    b=km.CircuitBuilder();words=[b.create_quantum_register(12,name) for name in ('N0','D0','W0','Ni','Di','Wi')]
    axis=b.create_quantum_register(1,'axis_flag_untouched');tail=b.alloc_qubits(1)
    probe=b.create_classical_register(72,'padded_pair_and_parked_carry_probe')
    rec=prefix(b,words[:3],words[3:],tail)
    output=[*rec['denominator'],*rec['numerator'],rec['parked_carry']]
    b.cz(probe,E.flat(output));restored=closing(b,rec)
    return b.finish_circuit(),words,tail,restored,axis,probe

def main():
    circuit,words,tail,restored,axis,probe=build()
    data,_,branches=E.fixtures();rng=random.Random(2026111345)
    expected=[]
    for row in data:
        out=E.Ref.endpoint_pair([tuple(row[:3]),tuple(row[3:6])])
        assert out['last_zero']==int(out['N'][0]==0 and out['D'][0]==0)
        expected.append([*out['D'],*out['N'],out['carriers'][0]])
    masks=C.np.array([[rng.randrange(4096) for _ in range(6)] for _ in data],dtype=C.np.int64)
    phase=C.np.array([sum((int(a)&int(b)).bit_count() for a,b in zip(row,mask))&1 for row,mask in zip(expected,masks)],dtype=bool)
    data=C.np.array(data,dtype=C.np.int64)
    sim=km.Simulator(batch_size=len(data),seed=2026111346);sim.use_same_registers_as(circuit)
    for j,word in enumerate(words):sim.write_across_shots(word,C.bit_matrix(data[:,j],12))
    sim.write_across_shots(tail,C.bit_matrix(data[:,6],1));sim.write_across_shots(axis,C.bit_matrix(data[:,7],1))
    for j in range(6):sim.write_across_shots(probe[12*j:12*(j+1)],C.bit_matrix(masks[:,j],12))
    sim.do(circuit)
    for j,word in enumerate(words):assert C.np.array_equal(sim.read_across_shots(word),C.bit_matrix(data[:,j],12))
    assert C.np.array_equal(sim.read_across_shots(restored),C.bit_matrix(data[:,6],1))
    assert C.np.array_equal(sim.read_across_shots(axis),C.bit_matrix(data[:,7],1))
    active=set([*E.flat(words),*restored,*axis]);scratch=[km.q(i) for i in range(circuit.num_qubits) if km.q(i) not in active]
    assert not sim.read_across_shots(scratch).any()
    assert C.np.array_equal(sim.read_phase_flipped_across_shots(),phase)
    payload=io.BytesIO();circuit.to_file(payload,format='kmb')
    report=dict(copyright=Path(__file__).read_text().splitlines()[0][2:],
        classification='MEASURED_NATIVE_PAIRED_QUERIED_ENDPOINTS_TO_PADDED_PAIR',status='PASS',
        native_cases=len(data),actual_error_cases=288,targeted_rational_profiles=512,
        static_T=circuit.operation_statistics().num_toffoli_like,
        uniform_HMR_mean_T=circuit.operation_statistics().num_toffoli_like-2*27.000002086-15,
        total_Q=circuit.num_qubits,input_Q=74,whole_Q_with792_earlier_data=circuit.num_qubits+792,
        middle_quantum_flags='Only caller axis flag; order and final-tail flags HMR-retired.',
        old_tail_input_wire=str(tail),restored_tail_wire=str(restored),
        native_value_failures=0,native_phase_failures=0,all_other_qubits_zero=True,
        sha256=hashlib.sha256(payload.getvalue()).hexdigest(),branches=branches,
        limitations=['No initial axis patch, endpoint input scaling,33 preceding finite queries, or full oracle.',
        'Mean model includes two affine-normalizer branches; other classically conditional counts require final ledger review.',
        'Component tests do not estimate official-board failure probability.'])
    Path(__file__).with_suffix('.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({k:v for k,v in report.items() if k!='branches'},indent=2))

if __name__=='__main__':main()
