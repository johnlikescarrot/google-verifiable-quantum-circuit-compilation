"""Native paired nonzero whole-group check and measured executed T."""
import argparse
import datetime
import hashlib
import io
import json
import re
import time
from pathlib import Path

import kickmix as km
import numpy as np
from check_whole_group_zero_native import emul,inverse,first_column,head_at,write_word
from prove_native_scalar_return import mul12

W=Path('out/work/reverse_arch')


def main():
    ap=argparse.ArgumentParser(__doc__)
    ap.add_argument('--source',required=True);ap.add_argument('--group',type=int,default=14)
    ap.add_argument('--shots',type=int,default=4096)
    args=ap.parse_args();started=time.time();group=args.group;shots=args.shots
    dest=W/'conditional_phase_groups'/f'g{group:02d}'
    manifest=json.loads((dest/'manifest.json').read_text())
    frame=next(f for f in json.loads((W/'current_groups/interfaces.json').read_text())['groups']if f['group_id']==group)
    boundary=next(f for f in json.loads((W/'reverse_scalar_prefix/boundaries.json').read_text())['groups']if f['group_id']==group)
    interval=manifest['original_interval']
    offsets={int(a):int(b) for a,b in map(str.split,(W/'scalar_return_end_offsets.txt').read_text().splitlines())}
    with Path(args.source).open('rb') as stream:
        stream.seek(boundary['seed_offset'])
        old_raw=stream.read(offsets[interval['end']-1]-boundary['seed_offset'])+stream.readline()
    assert hashlib.sha256(old_raw).hexdigest()==interval['source_sha256']
    new_raw=(dest/'whole_group.kmx').read_bytes()
    assert hashlib.sha256(new_raw).hexdigest()==manifest['whole_group_sha256']
    seed=11090420+group;rng=np.random.default_rng(seed)
    initial=rng.integers(0,2,size=(892,shots),dtype=np.uint8).astype(bool);initial[840:]=False
    length=2*frame['node'];heads=rng.integers(0,1<<24,size=(length,shots),dtype=np.uint32)
    ratio=rng.integers(0,1<<24,size=shots,dtype=np.uint32)
    payload=rng.integers(0,1<<24,size=shots,dtype=np.uint32)
    pole=np.zeros(shots,dtype=np.uint32)
    if frame['preserved_pole_qubit'] is not None:
        pole[shots//2:]=1;ratio[shots//2:]=0;heads[-2,3*shots//4:]=0
    qs=[]
    for i in range(length):
        c=2*(i//2);g=2*frame['node'];qs.append(mul12(c,c)^c^mul12(g,g)^g)
    for shot in range(shots):
        # U is the denominator of M^-1(r+p,1+p). Reject accidental zero
        # rows here; those have their own instrument/mask-map harness.
        a,c=first_column([head_at(int(v),frame['node'])for v in heads[:,shot]],qs)
        if emul(c,int(ratio[shot])^int(pole[shot]))^emul(a,1^int(pole[shot]))==0:
            assert not pole[shot];ratio[shot]^=1
    for i in range(length):write_word(initial,list(range(24*i,24*i+24)),heads[i])
    write_word(initial,frame['input_A'],ratio);write_word(initial,frame['input_B'],payload)
    if frame['preserved_pole_qubit'] is not None:initial[frame['preserved_pole_qubit']]=pole.astype(bool)
    ids=sorted({int(v)for v in re.findall(rb'\bb(\d+)\b',old_raw)})
    values=rng.integers(0,2,size=(len(ids),shots),dtype=np.uint8).astype(bool)
    qids=km.array([km.q(i)for i in range(892)]);bids=km.array([km.b(i)for i in ids])
    results=[]
    for index,raw in enumerate([old_raw,new_raw]):
        circuit=km.Circuit.from_file(io.BytesIO(raw),format='kmx')
        sim=km.Simulator(batch_size=shots,seed=seed+100+index,counting_operations=True)
        sim.use_same_registers_as(circuit);sim.write_across_shots(qids,initial);sim.write_across_shots(bids,values)
        sim.do(circuit)
        results.append((np.array(sim.read_across_shots(qids),copy=True),
                        np.array(sim.read_phase_flipped_across_shots(),copy=True),
                        sim.operation_statistics().num_toffoli_like/shots))
    value_errors=int(np.any(results[0][0]^results[1][0],axis=0).sum())
    phase_errors=int(np.logical_xor(results[0][1],results[1][1]).sum())
    assert not value_errors and not phase_errors,(value_errors,phase_errors)
    result=dict(status='PASS_NATIVE_PAIRED_NONZERO_WHOLE_GROUP_ROWS',
                utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),group_id=group,node=frame['node'],
                shots=shots,seed=seed,simulator_seeds=[seed+100,seed+101],
                value_errors=value_errors,phase_errors=phase_errors,
                old_mean_T=results[0][2],new_mean_T=results[1][2],mean_T_saving=results[0][2]-results[1][2],
                relative_group_saving=(results[0][2]-results[1][2])/results[0][2],
                Q=manifest['Q'],source_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                seconds=time.time()-started,
                limitations=['Finite free-boundary diagnostics; not a full official verifier result.',
                             'Different private measurement counts use independent simulator seeds; nonzero contract is private-outcome independent.'])
    (dest/'native_nonzero_rows.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(result,indent=2))


if __name__=='__main__':main()
