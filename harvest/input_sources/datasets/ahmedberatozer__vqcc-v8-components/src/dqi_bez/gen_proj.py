"""Generate the round17 (manwithacat/mrmeows fast) classical mask projection as a standalone fragment.

Registers: S0..S69 (quantum syndrome words), E0..E4094 (classical masks), created in the same order as
agent14's header so qubit 12i+k / bit 12j+k ids coincide.  Output: kmx fragment + JSON with residual bit ids.
Usage: python gen_proj.py <out_prefix>
"""
import sys, json
sys.path.insert(0, '/mnt/c/Users/omen/Desktop/quantumAI/paradigm/dqi/bez')
import r17_env
M = r17_env.setup()
runtime = M['runtime']
import mask_projection as MP
prefix = sys.argv[1]
b = runtime.make_builder()
S = [b.create_quantum_register(12, name=f'S{i}') for i in range(70)]
E = [b.create_classical_register(12, name=f'E{j}') for j in range(4095)]
assert [q.id for q in S[1]] == list(range(12, 24)) and [x.id for x in E[1]] == list(range(12, 24))
residual = MP.projected_record(b, S, E)
res_ids = [[x.id for x in w] for w in residual]
c = b.finish_circuit()
c.to_file(f'{prefix}.kmx', format='kmx')
st = c.operation_statistics()
info = dict(T=st.num_toffoli_like, Q=c.num_qubits, bits=c.num_bits, ops=len(c), residual=res_ids)
json.dump(info, open(f'{prefix}.json', 'w'))
print(json.dumps({k: v for k, v in info.items() if k != 'residual'}), 'res0', res_ids[0][:3], 'res70', res_ids[70][:3], 'res4094', res_ids[4094][:3])
