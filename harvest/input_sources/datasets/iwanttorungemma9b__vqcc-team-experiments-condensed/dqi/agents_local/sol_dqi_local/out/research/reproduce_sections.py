"""Independent native section cost reproduction; never edits the bundle."""
import json, lzma, sys, time
from pathlib import Path
import numpy as np
import kickmix as km

W=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(W/'bundle/verifiers'))
from dqi import verify_submission_dqi as V

def main():
    shots=256
    spec=V.ProblemSpecDQI.benchmark_instance(num_shots=shots)
    inputs,masks,expected_phase=V.sample_shots(spec,V.FieldTables(km.GF2Field(12)),np.random.default_rng(20261109),shots)
    sim=km.Simulator(batch_size=shots,counting_operations=True,seed=20261109)
    sim.use_same_registers_as(km.Circuit('X q891\nX q891'))
    sim.write_across_shots(km.array([km.q(i) for i in range(840)]),V.to_bits(inputs,12))
    report={}
    for name in ('prefix','extract','synthesis','convert','scan','unconvert','unsynthesis','unextract'):
        t=time.monotonic()
        with lzma.open(W/f'bundle/sections_cd71/{name}.kmx.xz','rb') as f:
            c=km.Circuit.from_file(f,format='kmx')
        sim.use_same_registers_as(c)
        if name=='prefix':
            mb=km.array([x for j in range(4095) for x in c.register_data[f'E{j}']])
            sim.write_across_shots(mb,V.to_bits(masks,12))
        before=sim.operation_statistics().num_toffoli_like
        sim.do(c)
        after=sim.operation_statistics().num_toffoli_like
        report[name]={'mean_T':(after-before)/shots,'static_T':c.operation_statistics().num_toffoli_like,'Q':c.num_qubits,'seconds':round(time.monotonic()-t,2)}
        print(name,report[name],flush=True)
        (W/'out/baseline/native_sections.json').write_text(json.dumps(report,indent=2)+'\n')
        del c
    bad=(sim.read_across_shots(km.array([km.q(i) for i in range(840)]))^V.to_bits(inputs,12)).any(axis=0)
    dirty=sim.read_across_shots(km.array([km.q(i) for i in range(840,892)])).any(axis=0)
    phase=sim.read_phase_flipped_across_shots()^expected_phase
    validation={'claim':'harness/measured incremental native stream, not official-verify','shots':shots,
                'value_failures':int(bad.sum()),'dirty_failures':int(dirty.sum()),'phase_failures':int(phase.sum()),
                'total_mean_T':sim.operation_statistics().num_toffoli_like/shots}
    (W/'out/baseline/native_section_validation.json').write_text(json.dumps(validation,indent=2)+'\n')
    print(validation,flush=True)

if __name__=='__main__':main()
