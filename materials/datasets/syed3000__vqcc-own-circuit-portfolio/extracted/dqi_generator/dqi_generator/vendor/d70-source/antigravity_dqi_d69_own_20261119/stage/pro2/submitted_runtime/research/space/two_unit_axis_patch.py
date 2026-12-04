# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Injective one-flag patch from a nonzero field pair to two field units.
Native matched value/phase component only; no hybrid decoder is emitted.
"""
from pathlib import Path
import sys,json,io,hashlib,time
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'research/common/dqi_source/src/controller_work/after_v3/integration_v7'))
import v7_pipeline as Bind
Bind.configure()
import kickmix as km
import numpy as np
from coherent_border import toggle_zero
from tower_inverse import apply_inplace_linear,rows_from_columns
from quantum_reciprocal import bit_matrix
F=km.GF2Field(12)

def controlled_scale_add(builder,flag,source,target,c):
 rows=rows_from_columns([F.mul(c,1<<j) for j in range(12)])
 back=rows_from_columns([F.mul(F.invert(c),1<<j) for j in range(12)])
 apply_inplace_linear(builder,source,rows)
 builder.ccx(flag,source,target)
 apply_inplace_linear(builder,source,back)

def prefix(builder,a,b):
 flag=builder.alloc_qubits(1)
 toggle_zero(builder,a,flag[0]);toggle_zero(builder,b,flag[0])
 builder.ccx(flag[0],b,a)
 controlled_scale_add(builder,flag[0],a,b,2)
 return flag

def closing(builder,a,b,flag):
 controlled_scale_add(builder,flag[0],a,b,2)
 builder.ccx(flag[0],b,a)
 toggle_zero(builder,b,flag[0]);toggle_zero(builder,a,flag[0])
 builder.free(flag)

def reference(a,b):
 assert a or b
 f=int(a==0)^int(b==0)
 if f:a^=b;b^=F.mul(2,a)
 assert a and b
 return a,b,f

def main():
 started=time.monotonic()
 # All axes over GF4096, two diagonal examples, and4096 generic unit pairs.
 input_rng=np.random.default_rng(2026111340)
 generic=[tuple(map(int,row)) for row in input_rng.integers(1,4096,size=(4096,2))]
 data=np.array([(0,t) for t in range(1,4096)]+[(t,0) for t in range(1,4096)]+[(1,1),(2,3)]+generic,dtype=np.int64)
 vals=[reference(int(a),int(b)) for a,b in data]
 for (a,b),(u,v,f) in zip(data,vals):
  if f:v^=F.mul(2,u);u^=v
  assert (u,v)==(a,b)
 rng=np.random.default_rng(2026111341)
 masks=rng.integers(0,4096,size=(len(data),2),dtype=np.int64)
 fm=rng.integers(0,2,size=len(data),dtype=np.int64)
 expected=np.array([((int(x)&int(m0)).bit_count()+(int(y)&int(m1)).bit_count()+f*int(mf))&1 for (x,y,f),(m0,m1),mf in zip(vals,masks,fm)],dtype=bool)
 b=km.CircuitBuilder();a=b.create_quantum_register(12,'a');c=b.create_quantum_register(12,'b');probe=b.create_classical_register(25,'boundary_mask')
 flag=prefix(b,a,c);prefixT=b.num_allocated_qubits
 b.cz(probe[:12],a);b.cz(probe[12:24],c);b.cz(probe[24],flag[0])
 closing(b,a,c,flag);circuit=b.finish_circuit()
 assert circuit.operation_statistics().num_toffoli_like==92
 assert circuit.num_qubits==35
 sim=km.Simulator(batch_size=len(data),seed=2026111341);sim.use_same_registers_as(circuit)
 sim.write_across_shots(a,bit_matrix(data[:,0],12));sim.write_across_shots(c,bit_matrix(data[:,1],12))
 sim.write_across_shots(probe[:12],bit_matrix(masks[:,0],12));sim.write_across_shots(probe[12:24],bit_matrix(masks[:,1],12));sim.write_across_shots(probe[24:25],bit_matrix(fm,1));sim.do(circuit)
 assert np.array_equal(sim.read_across_shots(a),bit_matrix(data[:,0],12));assert np.array_equal(sim.read_across_shots(c),bit_matrix(data[:,1],12))
 assert not sim.read_across_shots([km.q(i) for i in range(24,35)]).any()
 assert np.array_equal(sim.read_phase_flipped_across_shots(),expected)
 payload=io.BytesIO();circuit.to_file(payload,format='kmb')
 report=dict(copyright=Path(__file__).read_text().splitlines()[0][2:],status='PASS_NATIVE_MATCHED_VALUE_PHASE_ALL_GF4096_AXES',forward_T=46,roundtrip_T=92,input_Q=24,retained_axis_flag=1,maximum_query_helpers=10,total_Q=35,normalization_boundary_live_Q=25,native_cases=len(data),full_nonzero_axis_cases=8190,generic_nonzero_pair_cases=4098,native_seed=2026111341,value_failures=0,phase_failures=0,final_scratch_zero=True,circuit_sha256=hashlib.sha256(payload.getvalue()).hexdigest(),circuit_bytes=len(payload.getvalue()),seconds=time.monotonic()-started,contract='(a,b) != (0,0); one retained flag is necessary for this unit patch; exact inverse restores original pair and clears flag',matrix_on_axis_flag_one=[[1,1],[2,3]],matrix_determinant=1,limitations=['This does not clear the axis flag before the paired inverse.','Two-endpoint query and seed integration is not built or tested here.','Conditional hybrid width864 data+axis/order/tail3 flags+22 reciprocal helpers=889 awaits a full window census.'])
 Path(__file__).with_suffix('.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
if __name__=='__main__':main()
