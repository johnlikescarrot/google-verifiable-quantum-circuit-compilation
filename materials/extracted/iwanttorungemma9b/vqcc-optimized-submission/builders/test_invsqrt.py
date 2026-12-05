import sys; sys.path.insert(0,'verifiers')
import numpy as np, math
import kickmix as km
from invsqrt.verify_submission_invsqrt import ProblemSpecInvSqrt, reference_values, to_bits, from_bits, half_turns_to_units

spec = ProblemSpecInvSqrt.for_n_p(10)
circuit = km.Circuit.from_file('submission/invsqrt.kmb')
registers = circuit.register_data
x_reg = list(registers['x'])
print('registers', list(registers), 'qubits', circuit.num_qubits)
io = set(x_reg)
scratch = km.array([km.q(i) for i in range(circuit.num_qubits) if km.q(i) not in io])

rng = np.random.default_rng(7)
special = [1,2,3,4,5,16,64,1024,161,987007,2686945,2588411,3133452,3133451,1040511,41983,51199,819197]
xs_list = special + rng.integers(1, spec.max_x+1, size=2000).tolist()
# dedupe preserve
xs_list = list(dict.fromkeys(xs_list))
target_all, tol_all = reference_values(spec, np.arange(1, spec.max_x+1, dtype=np.uint64))

B=256
worst=0.0; worst_x=None; fails=0
for start in range(0, len(xs_list), B):
    xs = np.array(xs_list[start:start+B], dtype=np.uint64)
    pad = B - len(xs)
    if pad: xs = np.concatenate([xs, np.ones(pad,dtype=np.uint64)])
    sim = km.Simulator(batch_size=B, debug_print=False, counting_operations=True, seed=12345+start)
    sim.clear_for_shot()
    sim.write_across_shots(x_reg, to_bits(xs, spec.width))
    sim.do(circuit)
    back = from_bits(sim.read_across_shots(x_reg))
    nreal = B-pad
    if not np.array_equal(back[:nreal], xs[:nreal]):
        print('X NOT RESTORED', xs[:nreal][back[:nreal]!=xs[:nreal]]); fails+=1
    if len(scratch):
        bits = sim.read_across_shots(scratch)
        dirty = bits.any(axis=1)
        if dirty[:nreal].any():
            print('SCRATCH DIRTY at', xs[:nreal][dirty[:nreal]][:5]); fails+=1
    theta = np.array([half_turns_to_units(sim.read_shot_phase(i)) for i in range(B)],dtype=np.uint64)
    err = (theta - target_all[xs-1]).view(np.int64)
    used = np.abs(err).view(np.uint64)
    allowed = tol_all[xs-1]
    ratio = used/allowed
    i = int(np.argmax(ratio[:nreal]))
    if ratio[i]>worst: worst=float(ratio[i]); worst_x=int(xs[i])
    bad = np.flatnonzero(used[:nreal]>allowed[:nreal])
    if len(bad):
        print('PHASE FAIL', xs[bad][:5], ratio[bad][:5]); fails+=1
print(f"checked {len(xs_list)} x values, worst ratio={worst:.4f} at x={worst_x}, fails={fails}")
