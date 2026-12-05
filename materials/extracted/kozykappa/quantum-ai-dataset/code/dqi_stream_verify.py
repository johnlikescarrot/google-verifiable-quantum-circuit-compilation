"""Memory-bounded DQI checks using the organizer's sampler and cost functions.
No reaction-depth DAG is built: it is diagnostic and absent from the loss.
The simulator checks, sampling distribution, confidence bound and loss are unchanged.
"""
import gc,hashlib,math
import numpy as np
import kickmix as km
from dqi import verify_submission_dqi as official


def stream_verify(circuit,path,*,num_shots=102400,batch_size=256,salt='independent-final-v1',log2_delta=-128.0,progress=40):
    spec=official.ProblemSpecDQI.benchmark_instance(num_shots=num_shots)
    official._validate_inputs(spec,batch_size,log2_delta,None)
    stats=circuit.operation_statistics()
    if 'Z_POW' in stats: raise ValueError('DQI does not permit Z_POW')
    syn,mbuc,anc=official.validate_registers(circuit,spec)
    syn,mbuc=km.array(syn),km.array(mbuc)
    # path must be the canonical .kmb file just written by circuit.to_file.
    h=hashlib.sha256()
    with open(path,'rb') as f:
        while block:=f.read(8<<20):h.update(block)
    digest=h.hexdigest();seed=official._initial_seed(digest,salt)
    starts=list(range(0,num_shots,batch_size))
    seeds=np.random.SeedSequence(seed,pool_size=8).generate_state(8*len(starts),dtype=np.uint64).reshape(-1,2,4)
    weights=official.optimal_dqi_weights(spec.m,spec.max_errors,spec.degree,spec.r)**2
    tables=official.FieldTables(km.GF2Field(spec.degree))
    values=phases=toffolis=0
    for i,start in enumerate(starts):
        rng=np.random.default_rng(int.from_bytes(seeds[i,0],'little'))
        syndrome,record,expected=official.sample_shots(spec,tables,rng,batch_size,weights)
        sim=km.Simulator(batch_size=batch_size,debug_print=False,counting_operations=True,seed=int.from_bytes(seeds[i,1],'little'))
        sim.use_same_registers_as(circuit)
        bits=official.to_bits(syndrome,spec.degree)
        sim.write_across_shots(syn,bits)
        sim.write_across_shots(mbuc,official.to_bits(record,spec.degree))
        sim.do(circuit)
        dirty=(sim.read_across_shots(syn)^bits).any(axis=0)
        if len(anc):dirty|=sim.read_across_shots(anc).any(axis=0)
        badphase=(sim.read_phase_flipped_across_shots()^expected)&~dirty
        values+=int(dirty.sum());phases+=int(badphase.sum())
        toffolis+=int(sim.operation_statistics().num_toffoli_like)
        if progress and ((i+1)%progress==0 or i+1==len(starts)):
            print(f'DQI {start+batch_size:,}/{num_shots:,}: value={values}, phase={phases}',flush=True)
    eps=official.clopper_pearson_upper_bound(values+phases,num_shots,log2_delta)
    if eps>=1/16:raise AssertionError(f'DQI failure upper bound {eps} >= 1/16')
    rep=official.repetition_overhead(eps);t=toffolis/num_shots
    return dict(status='PASS',score=rep*circuit.num_qubits**2*t,verified_shots=num_shots,
                value_errors=values,phase_errors=phases,empirical_error_rate=(values+phases)/num_shots,
                effective_error_rate=eps,log2_delta=log2_delta,repetition_factor=rep,
                toffoli_count=t,max_toffoli_count=stats.num_toffoli_like,num_qubits=circuit.num_qubits,
                num_ops=len(circuit),circuit_sha256=digest,
                validation='organizer sampler + kickmix, streaming hash, reaction-depth diagnostic omitted')
