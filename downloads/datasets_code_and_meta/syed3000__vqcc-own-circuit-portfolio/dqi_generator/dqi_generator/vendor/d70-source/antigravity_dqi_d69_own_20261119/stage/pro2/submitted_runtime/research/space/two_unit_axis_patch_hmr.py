# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Axis patch with exact shared-mask repayment of its one retained flag.
The two10T zero phases are correlated under one fresh classical HMR bit:
static pair90T, exact uniform-HMR mean80T.
"""
from pathlib import Path
import json,io,hashlib,time
import two_unit_axis_patch as B
from rolling_tail_conditional import zero_phase
km,np=B.km,B.np
prefix=B.prefix

def closing(builder,a,b,flag):
 B.controlled_scale_add(builder,flag[0],a,b,2)
 builder.ccx(flag[0],b,a)
 mask=builder.alloc_bits(1);builder.hmr(flag,mask);builder.free(flag)
 zero_phase(builder,a,mask[0]);zero_phase(builder,b,mask[0]);builder.free(mask)

def main():
 started=time.monotonic();input_rng=np.random.default_rng(2026111340)
 generic=[tuple(map(int,row)) for row in input_rng.integers(1,4096,size=(4096,2))]
 data=np.array([(0,t) for t in range(1,4096)]+[(t,0) for t in range(1,4096)]+[(1,1),(2,3)]+generic,dtype=np.int64)
 vals=[B.reference(int(a),int(b)) for a,b in data]
 rng=np.random.default_rng(2026111343);masks=rng.integers(0,4096,size=(len(data),2),dtype=np.int64);fm=rng.integers(0,2,size=len(data),dtype=np.int64)
 expected=np.array([((int(x)&int(m0)).bit_count()+(int(y)&int(m1)).bit_count()+f*int(mf))&1 for (x,y,f),(m0,m1),mf in zip(vals,masks,fm)],dtype=bool)
 b=km.CircuitBuilder();a=b.create_quantum_register(12,'a');c=b.create_quantum_register(12,'b');probe=b.create_classical_register(25,'boundary_mask')
 flag=prefix(b,a,c);b.cz(probe[:12],a);b.cz(probe[12:24],c);b.cz(probe[24],flag[0]);closing(b,a,c,flag);circuit=b.finish_circuit()
 assert circuit.operation_statistics().num_toffoli_like==90
 assert circuit.num_qubits==35
 sim=km.Simulator(batch_size=len(data),seed=2026111343);sim.use_same_registers_as(circuit)
 sim.write_across_shots(a,B.bit_matrix(data[:,0],12));sim.write_across_shots(c,B.bit_matrix(data[:,1],12))
 sim.write_across_shots(probe[:12],B.bit_matrix(masks[:,0],12));sim.write_across_shots(probe[12:24],B.bit_matrix(masks[:,1],12));sim.write_across_shots(probe[24:25],B.bit_matrix(fm,1));sim.do(circuit)
 assert np.array_equal(sim.read_across_shots(a),B.bit_matrix(data[:,0],12));assert np.array_equal(sim.read_across_shots(c),B.bit_matrix(data[:,1],12))
 assert not sim.read_across_shots([km.q(i) for i in range(24,35)]).any()
 assert np.array_equal(sim.read_phase_flipped_across_shots(),expected)
 payload=io.BytesIO();circuit.to_file(payload,format='kmb')
 report=dict(copyright=Path(__file__).read_text().splitlines()[0][2:],status='PASS_NATIVE_AXIS_PATCH_SHARED_HMR_PHASE',forward_T=46,pair_static_T=90,pair_uniform_HMR_mean_T=80,return_quantum_shears_T=24,return_conditional_phase_T=20,shared_fresh_mask_bits=1,input_Q=24,retained_flag=1,query_helpers=10,total_Q=35,native_cases=len(data),nonzero_axis_cases=8190,generic_cases=4098,native_seed=2026111343,value_failures=0,phase_failures=0,final_scratch_zero=True,expected_saving_vs_coherent_patch_T=12,circuit_sha256=hashlib.sha256(payload.getvalue()).hexdigest(),circuit_bytes=len(payload.getvalue()),seconds=time.monotonic()-started,contract='Nonzero(a,b), flag remainslive untilundoing thetwo conditionalunitshears, then HMRphase m*([a=0]xor[b=0]) ispaid bytwo same-mask zero phases.',full_hybrid_verified=False)
 Path(__file__).with_suffix('.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
if __name__=='__main__':main()
