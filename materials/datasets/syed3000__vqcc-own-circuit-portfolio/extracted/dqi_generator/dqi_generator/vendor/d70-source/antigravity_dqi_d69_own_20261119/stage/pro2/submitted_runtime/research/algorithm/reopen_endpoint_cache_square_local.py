# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Endpoint local wrapper combining shared caches and direct squared seed scale."""
from pathlib import Path
from contextlib import contextmanager
from types import SimpleNamespace
import json,random,io,hashlib,time
import two_endpoint_local_fused_aligned18 as Base
import reopen_endpoint_shared_norm_cache as Fold
import reopen_endpoint_normalizer_cache as Norm
import reopen_endpoint_direct_square_seed as Seed
E,R,C,km=Base.E,Base.R,Base.C,Base.km
A=Fold.A

@contextmanager
def binding():
    old=Base.R,Base.Fold,Base.Fused
    Base.R=SimpleNamespace(prefix=Norm.prefix,closing=Norm.closing);Base.Fold=Fold;Base.Fused=Seed
    try:yield
    finally:Base.R,Base.Fold,Base.Fused=old

def prefix(b,first,second,old_tail):
    with binding():return Base.prefix(b,first,second,old_tail)

def closing(b,record):
    with binding():return Base.closing(b,record)

def build():
    b=km.CircuitBuilder();words=[b.create_quantum_register(12,name) for name in ('N0','D0','W0','Ni','Di','Wi')]
    axis=b.create_quantum_register(1,'axis_flag_untouched');tail=b.alloc_qubits(1)
    probe=b.create_classical_register(72,'full_local_probe')
    record=prefix(b,words[:3],words[3:],tail)
    output=E.flat([*record['denominator'],*record['numerator'],record['parked_carry']])
    b.cz(probe,output);b.ccz(output[0],output[13],output[26])
    restored=closing(b,record)
    return b.finish_circuit(),words,tail,restored,axis,probe

def main():
    started=time.monotonic();rng=random.Random(20261114837);data,_,branches=E.fixtures()
    expected=[]
    for row in data:
        padunit=E.Ref.F.invert(E.Ref.q_constant(33))
        out=E.Ref.endpoint_pair([tuple(row[:3]),tuple(row[3:6])],[padunit,padunit,1])
        factor=E.Ref.F.invert(E.Ref.F.mul(out['carriers'][1],out['carriers'][1]))
        expected.append([E.Ref.F.mul(factor,x) for x in [*out['D'],*out['N']]]+[out['carriers'][0]])
    masks=C.np.array([[rng.randrange(4096) for _ in range(6)] for _ in data],dtype=C.np.int64)
    phases=C.np.array([(sum((x&int(m)).bit_count() for x,m in zip(row,mask))^((row[0]&1)*((row[1]>>1)&1)*((row[2]>>2)&1)))&1 for row,mask in zip(expected,masks)],dtype=bool)
    data=C.np.array(data,dtype=C.np.int64);circ,words,tail,restored,axis,probe=build()
    for seed in (20261114837,20261114838):
        sim=km.Simulator(batch_size=len(data),seed=seed);sim.use_same_registers_as(circ)
        for j,w in enumerate(words):sim.write_across_shots(w,C.bit_matrix(data[:,j],12))
        sim.write_across_shots(tail,C.bit_matrix(data[:,6],1));sim.write_across_shots(axis,C.bit_matrix(data[:,7],1))
        for j in range(6):sim.write_across_shots(probe[12*j:12*(j+1)],C.bit_matrix(masks[:,j],12))
        sim.do(circ)
        for j,w in enumerate(words):assert C.np.array_equal(sim.read_across_shots(w),C.bit_matrix(data[:,j],12))
        assert C.np.array_equal(sim.read_across_shots(restored),C.bit_matrix(data[:,6],1))
        assert C.np.array_equal(sim.read_across_shots(axis),C.bit_matrix(data[:,7],1))
        for j in range(6):assert C.np.array_equal(sim.read_across_shots(probe[12*j:12*(j+1)]),C.bit_matrix(masks[:,j],12))
        active=set([*E.flat(words),*restored,*axis]);assert not sim.read_across_shots([km.q(i) for i in range(circ.num_qubits) if km.q(i) not in active]).any()
        assert C.np.array_equal(sim.read_phase_flipped_across_shots(),phases)
    old=Base.build()[0];stream=io.BytesIO();circ.to_file(stream,format='kmb')
    result=dict(notice=Path(__file__).read_text().splitlines()[0][2:],status='PASS_NATIVE_FULL_ENDPOINT_CACHE_AND_SQUARE_LOCAL',
                T=circ.operation_statistics().num_toffoli_like-1,old_T=old.operation_statistics().num_toffoli_like,
                Q=circ.num_qubits,old_Q=old.num_qubits,static_saving_T=153,expected_mean_saving_T=126+27*(2**-24)*(1-2**-12)+62*(2**-12-2**-24),
                cases=len(data),seeds=2,value_errors=0,phase_errors=0,scratch_zero=True,masks_preserved=True,branches=branches,
                sha256=hashlib.sha256(stream.getvalue()).hexdigest(),seconds=time.monotonic()-started,
                limitations=['Actual finite-key geometry and source scans are outside this component; output is exactly the original aligned18 local polynomial and parked-carry ABI.','One midpoint CCZ probe is excluded from the quoted T.'])
    assert result['old_T']-result['T']==153,result
    assert result['Q']<=result['old_Q'],result
    Path(__file__).with_suffix('.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps({k:v for k,v in result.items() if k!='branches'},indent=2))
if __name__=='__main__':main()
