# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Native unit-chart two-head map for one repeated irreducible place.

This first model retains a GF24 carrier and uses existing own/source
arithmetic interfaces without changing any banked module.
"""
from pathlib import Path
import hashlib,io,json,random,sys
ROOT=Path(__file__).resolve().parents[2]
SOURCE=ROOT/'research/common/dqi_source/src/controller_work'
sys.path.insert(0,str(SOURCE/'after_v3/integration_v7'))
import v7_pipeline as Binding
Binding.configure()
import kickmix as km
import gf24_arithmetic as Ar
import direct_carry_arithmetic as Div
from tower_inverse import apply_inplace_linear,rows_from_columns
from quantum_reciprocal import bit_matrix
import numpy as np
import two_endpoint_reference as K
NOTICE=Path(__file__).read_text().splitlines()[0][2:]

def unpack(x):return int(x)&4095,int(x)>>12
def pack(x):return x[0]|(x[1]<<12)
def powk(x,k):
    out=(1,0)
    while k:
        if k&1:out=K.kmul(out,x)
        x=K.kmul(x,x);k>>=1
    return out

def square(builder,word,reverse=False):
    power=(1<<23) if reverse else 2
    columns=[pack(powk(unpack(1<<j),power)) for j in range(24)]
    apply_inplace_linear(builder,word,rows_from_columns(columns))

def prefix(builder,N,D,Z):
    first=Div.divide_deferred(builder,N,D)
    square(builder,N);derivative=Div.divide_deferred(builder,N,Z);square(builder,N,True)
    builder.cx(D[12:],Z[:12])
    second=Ar.inverse_deferred(builder,Z)
    return first,derivative,second

def closing(builder,N,D,Z,record):
    first,derivative,second=record
    Ar.inverse_closed(builder,Z);Ar.repay_source_masks(builder,Z,second)
    builder.cx(D[12:],Z[:12])
    square(builder,N);Div.restore_with_shared_norm(builder,N,Z,derivative);square(builder,N,True)
    Div.restore_with_shared_norm(builder,N,D,first)

def build():
    b=km.CircuitBuilder();words=[b.create_quantum_register(24,n) for n in ('N','D','Z')]
    probe=b.create_classical_register(72,'carry_first_head_second_head_probe')
    record=prefix(b,*words);b.cz(probe,km.array([x for w in words for x in w]));closing(b,*words,record)
    return b.finish_circuit(),words,probe

def main():
    rng=random.Random(2026111363);data=[];masks=[];phases=[]
    while len(data)<512:
        n=(rng.randrange(4096),rng.randrange(4096));d=(rng.randrange(4096),rng.randrange(4096));z=(rng.randrange(4096),rng.randrange(4096))
        if n==(0,0) or d==(0,0):continue
        ni=K.kinv(n);h0=K.kmul(d,ni);v=K.kadd(K.kmul(z,K.kmul(ni,ni)),(h0[1],0))
        if v==(0,0):continue
        output=[pack(n),pack(h0),pack(K.kinv(v))];mask=[rng.randrange(1<<24) for _ in range(3)]
        data.append([pack(n),pack(d),pack(z)]);masks.append(mask)
        phases.append(sum((x&m).bit_count() for x,m in zip(output,mask))&1)
    data=np.array(data,dtype=np.int64);masks=np.array(masks,dtype=np.int64);phases=np.array(phases,dtype=bool)
    circuit,words,probe=build()
    for seed in (2026111363,2026111364):
        sim=km.Simulator(batch_size=len(data),seed=seed);sim.use_same_registers_as(circuit)
        for j,w in enumerate(words):sim.write_across_shots(w,bit_matrix(data[:,j],24))
        for j in range(3):sim.write_across_shots(probe[24*j:24*j+24],bit_matrix(masks[:,j],24))
        sim.do(circuit)
        for j,w in enumerate(words):assert np.array_equal(sim.read_across_shots(w),bit_matrix(data[:,j],24))
        assert not sim.read_across_shots([km.q(i) for i in range(72,circuit.num_qubits)]).any()
        assert np.array_equal(sim.read_phase_flipped_across_shots(),phases)
    stream=io.BytesIO();circuit.to_file(stream,format='kmb')
    out=dict(notice=NOTICE,status='PASS_NATIVE_REPEATED_IRREDUCIBLE_UNIT_LOCAL_MAP',
        input='GF24 N,D,Z; N,D and Z/N²+(D/N)_hi units',
        output='N retained; D←H0=D/N; Z←H1=1/(Z/N²+(H0)_hi)',
        static_T=circuit.operation_statistics().num_toffoli_like,total_Q=circuit.num_qubits,
        data_Q=72,helper_Q=circuit.num_qubits-72,native_cases=512,native_seeds=2,
        native_value_failures=0,native_phase_failures=0,all_helpers_zero=True,
        sha256=hashlib.sha256(stream.getvalue()).hexdigest(),
        limitations=['No zero firstvalue or zero secondvalue branch; actual low-weight terminal cases are not included.',
        'Input λ,λ² encoding and its shared return phase are not included.',
        'Current independent return norm passes are not fused.',
        'No complete key, synthesis, converter or oracle budget.'])
    Path(__file__).with_suffix('.json').write_text(json.dumps(out,indent=2)+'\n');print(json.dumps(out,indent=2))

if __name__=='__main__':main()
