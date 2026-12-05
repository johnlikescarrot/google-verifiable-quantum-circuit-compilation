import sys,json,numpy as np,kickmix as km
from verify_submission_invsqrt import half_turns_to_units,to_bits,from_bits,ProblemSpecInvSqrt,validate_registers,reference_values
A=km.Circuit.from_file('inv.kmb');B=km.Circuit.from_file('inv_three.kmb');spec=ProblemSpecInvSqrt.for_n_p(10);reg,scratch=validate_registers(A,spec);assert validate_registers(B,spec)==(reg,scratch)
# Predeclared random legal inputs plus contiguous boundary values, paired RNG.
rng=np.random.default_rng(856);batch=4096;tot=0;t=[];r=[]
for seed in [42,777,2026]:
 x=np.r_[np.arange(1,1025,dtype=np.uint64),rng.integers(1,spec.max_x+1,size=batch-1024,dtype=np.uint64)];ref,tol=reference_values(spec,x);out=[]
 for c in (A,B):
  sim=km.Simulator(batch_size=batch,debug_print=False,counting_operations=True,seed=seed);sim.write_across_shots(reg,to_bits(x,spec.width));sim.do(c);q=from_bits(sim.read_across_shots(reg));dirty=bool(sim.read_across_shots(scratch).any());theta=np.array([half_turns_to_units(sim.read_shot_phase(i)) for i in range(batch)],dtype=np.uint64);stats=sim.operation_statistics();out.append((q,dirty,theta,int(stats.num_toffoli_like),int(stats.num_t_like),int(stats.num_z_pow(min_clifford_hierarchy_level=4))));assert np.array_equal(q,x) and not dirty and np.all(np.abs((theta-ref).view(np.int64)).view(np.uint64)<=tol)
 a,b=out;assert np.array_equal(a[2],b[2]);assert a[3]==b[3] and a[5]==b[5];row={'seed':seed,'shots':batch,'phase_equal':True,'T_like_before':a[4],'T_like_after':b[4],'Toffoli_before':a[3],'Toffoli_after':b[3],'arbitrary_rotations_before':a[5],'arbitrary_rotations_after':b[5]};r.append(row);print(json.dumps(row),flush=True)
json.dump(r,open('t_native.json','w'),indent=2)
