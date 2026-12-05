"""Native end-to-end diagnostics on field-constructed zero-U group inputs.

All literal HMR outcomes are copied to unused classical slots for comparison
with the exact zero-core/return polynomials. The first descent's field values
are calculated independently from the claimed recurrence. No verifier or
saved candidate is modified; this is a diagnostic, not a universal proof.
"""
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
from prove_native_scalar_return import emul,mul12,pow12

W=Path('out/work/reverse_arch')
P=W/'zero_scalar_return'


def inverse(x):
    a,b=x&4095,x>>12
    n=mul12(a,a)^mul12(a,b)^mul12(2048,mul12(b,b))
    inv=pow12(n,4094) if n else 0
    return mul12(a^b,inv)|(mul12(b,inv)<<12)


def square_root(x):
    for _ in range(23):x=emul(x,x)
    return x


def head_at(word,node):
    return word^mul12(2*node,word>>12)


def first_column(heads,qs):
    a,c=1,0
    for h,q in zip(heads,qs):a,c=emul(q,c),a^emul(h,c)
    return a,c


def write_word(state,qs,values):
    for j,qid in enumerate(qs):state[qid]=((values>>j)&1).astype(bool)


def check(group,source,shots,replacement=None):
    started=time.time()
    interface=next(f for f in json.loads((W/'current_groups/interfaces.json').read_text())['groups'] if f['group_id']==group)
    interval=next(f for f in json.loads((W/'reverse_scalar_prefix/WHOLE_GROUP_AUDIT.json').read_text())['rows'] if f['group_id']==group)
    boundary=next(f for f in json.loads((W/'reverse_scalar_prefix/boundaries.json').read_text())['groups'] if f['group_id']==group)
    zero=json.loads((P/f'g{group:02d}.json').read_text())
    returned=json.loads((W/'scalar_return_composition'/f'g{group:02d}.json').read_text())
    offsets={int(a):int(b) for a,b in map(str.split,(W/'scalar_return_end_offsets.txt').read_text().splitlines())}
    with source.open('rb') as stream:
        stream.seek(boundary['seed_offset'])
        raw=stream.read(offsets[interval['end']-1]-boundary['seed_offset'])+stream.readline()
    assert hashlib.sha256(raw).hexdigest()==interval['source_sha256']
    semantic_lines=None
    if replacement is not None:
        from check_current_group_contracts import GroupProof
        from prove_zero_scalar_return import columns
        from derive_g15_zero_contract import factors
        manifest=json.loads((replacement/'manifest.json').read_text())
        zero_proof=GroupProof(interface,0)
        for qid in zero['coordinate_complements']:zero_proof.q[qid]^=frozenset([0])
        zero_proof.initial_q=zero_proof.q.copy()
        zero_proof.core_path=replacement/'core.kmx';zero_proof.run()
        for label in zero_proof.labels.values():
            if label['kind']=='HMR_outcome':label['segment']='core'
        zero_proof.core_path=P/f'g{group:02d}_tail.kmx';zero_proof.start_line=interface['core_end'];zero_proof.run()
        for label in zero_proof.labels.values():
            if label['kind']=='HMR_outcome' and 'segment' not in label:label['segment']='tail'
        masks,coefficients,base=columns(zero_proof)
        zero=dict(zero,total_HMRs=zero_proof.hmrs,
            coefficient_columns=[dict(label=masks[v],monomials=[hex(k)for k in sorted(coefficients[v])])for v in sorted(coefficients)],
            retained_base_phase=[[zero_proof.labels[v]for v in factors(m)]for m in sorted(base)])
        raw=(replacement/'whole_group.kmx').read_bytes()
        prefix_lines=manifest['prefix_lines'];core_lines=manifest['replacement_core_lines']
        semantic_lines=[]
        for i in range(len(raw.splitlines())):
            if i<prefix_lines:semantic_lines.append(('prefix',interval['start']+i))
            elif i<prefix_lines+core_lines:semantic_lines.append(('core',interface['core_start']+i-prefix_lines))
            else:semantic_lines.append(('tail',interface['core_end']+i-prefix_lines-core_lines))
    captures={};lines=[]
    for index,text in enumerate(raw.decode().splitlines()):
        line=semantic_lines[index] if semantic_lines is not None else interval['start']+index
        lines.append(text)
        tokens=text.split()
        if tokens[0]=='HMR':
            capture=200000+len(captures)
            captures[line]=capture
            lines.extend([f'BIT_STORE0 b{capture}',f'BIT_INVERT b{capture} if {tokens[2]}'])
    assert len(captures)==zero['total_HMRs']
    instrumented=('\n'.join(lines)+'\n').encode()
    circuit=km.Circuit.from_file(io.BytesIO(instrumented),format='kmx')
    node=interface['node'];length=2*node;seed=11090400+group
    rng=np.random.default_rng(seed)
    initial=rng.integers(0,2,size=(892,shots),dtype=np.uint8).astype(bool)
    initial[840:]=False
    heads=rng.integers(0,1<<24,size=(length,shots),dtype=np.uint32)
    payload=rng.integers(0,1<<24,size=shots,dtype=np.uint32)
    pole=np.zeros(shots,dtype=np.uint32)
    if interface['preserved_pole_qubit'] is not None:
        pole[shots//2:]=1
        # Half of the pole rows explicitly carry the next pole.
        heads[-2,3*shots//4:]=0
    qs=[]
    for i in range(length):
        c=2*(i//2)
        qs.append(mul12(c,c)^c^mul12(2*node,2*node)^(2*node))
    ratio=np.zeros(shots,dtype=np.uint32)
    core_R=np.zeros(shots,dtype=np.uint32)
    core_A=np.zeros(shots,dtype=np.uint32)
    core_B=np.zeros(shots,dtype=np.uint32)
    for shot in range(shots):
        e=[head_at(int(heads[i,shot]),node) for i in range(length)]
        if pole[shot]:
            a,c=first_column(e[:-1],qs[:-1]);assert c
            e[-1]=emul(a,inverse(c))
            # Preserve the chosen evaluated high coordinate as well.
            h=e[-1]>>12
            low=(e[-1]&4095)^mul12(2*node,h)
            heads[-1,shot]=low|(h<<12)
        a,c=first_column(e,qs)
        if pole[shot]:assert c==0 and a
        else:
            assert c
            ratio[shot]=emul(a,inverse(c))
        n,d=int(ratio[shot])^int(pole[shot]),1^int(pole[shot])
        ell=int(payload[shot])
        for i in reversed(range(length)):
            dnew=emul(n,pow12(qs[i],4094))
            n,d=d^emul(e[i],dnew),dnew
            if i>=5:
                ci=pow12(qs[i],4094) if i&1 else 0
                h=int(heads[i,shot])>>12
                ell=emul(ell,pow12(qs[i],4094))^emul(emul(ci,e[i])^h,emul(dnew,dnew))
        assert d==0 and n
        product=1
        for q in qs[:5]:product=mul12(product,q)
        core_R[shot]=ratio[shot]
        core_A[shot]=n
        core_B[shot]=square_root(emul(ell,pow12(product,4094)))
    for i in range(length):write_word(initial,list(range(24*i,24*i+24)),heads[i])
    write_word(initial,interface['input_A'],ratio)
    write_word(initial,interface['input_B'],payload)
    if interface['preserved_pole_qubit'] is not None:initial[interface['preserved_pole_qubit']]=pole.astype(bool)
    # Only source classical IDs are populated; new diagnostic captures start0.
    old_ids=sorted({int(m) for m in re.findall(rb'\bb(\d+)\b',raw)})
    old_values=rng.integers(0,2,size=(len(old_ids),shots),dtype=np.uint8).astype(bool)
    initial_b=dict(zip(old_ids,old_values))
    sim=km.Simulator(batch_size=shots,seed=seed+1000,counting_operations=True)
    sim.use_same_registers_as(circuit)
    qids=km.array([km.q(i) for i in range(892)])
    sim.write_across_shots(qids,initial)
    sim.write_across_shots(km.array([km.b(i) for i in old_ids]),old_values)
    sim.do(circuit)
    actual=np.array(sim.read_across_shots(qids),copy=True)
    expected=initial.copy();expected[840:]=False
    e0=np.array([head_at(int(v),node) for v in heads[0]],dtype=np.uint32)
    write_word(expected,interface['output_N'],e0)
    write_word(expected,interface['output_L'],heads[0]>>12)
    if returned.get('prelude',{}).get('next_pole') is not None:
        expected[returned['prelude']['next_pole']]=pole.astype(bool)&(heads[-2]==0)
    value_errors=int(np.any(actual^expected,axis=0).sum())
    # Pull back every zero-slice input feature through the independent field
    # recurrence, with the head complements used by the symbolic adapter.
    core=initial.copy()
    write_word(core,interface['input_R']['q'],core_R)
    write_word(core,interface['input_A'],core_A)
    write_word(core,interface['input_B'],core_B)
    core[zero['coordinate_complements']]=~core[zero['coordinate_complements']]
    captured=np.array(sim.read_across_shots(km.array([km.b(captures[line]) for line in sorted(captures)])),copy=True)
    outcomes=dict(zip(sorted(captures),captured))
    phase=np.zeros(shots,dtype=bool)
    for column in zero['coefficient_columns']:
        coefficient=np.zeros(shots,dtype=bool)
        for text in column['monomials']:
            monomial=int(text,16)
            assert not monomial or monomial.bit_count()==1
            coefficient^=core[monomial.bit_length()-2] if monomial else True
        label=column['label'];key=(label['segment'],label['line']) if replacement is not None else label['line']
        phase^=coefficient&outcomes[key]
    for monomial in zero['retained_base_phase']:
        term=np.ones(shots,dtype=bool)
        for label in monomial:
            term&=core[label['q']] if label['kind']=='input_q' else initial_b[label['b']]
        phase^=term
    phase_errors=int(np.logical_xor(np.array(sim.read_phase_flipped_across_shots(),copy=True),phase).sum())
    assert not value_errors and not phase_errors,(group,value_errors,phase_errors)
    return dict(group_id=group,node=node,shots=shots,ordinary_zero_rows=int((pole==0).sum()),
                pole_zero_rows=int(pole.sum()),carried_next_pole_rows=int((pole.astype(bool)&(heads[-2]==0)).sum()),
                value_errors=value_errors,phase_errors=phase_errors,HMR_events_captured=len(captures),
                mean_T=sim.operation_statistics().num_toffoli_like/shots,
                source_interval_sha256=interval['source_sha256'],seed=seed,simulator_seed=seed+1000,
                seconds=time.time()-started)


def main():
    ap=argparse.ArgumentParser(__doc__)
    ap.add_argument('--source',required=True)
    ap.add_argument('--group',type=int)
    ap.add_argument('--shots',type=int,default=128)
    args=ap.parse_args();started=time.time();source=Path(args.source)
    rows=[]
    for group in ([args.group] if args.group else range(1,15)):
        rows.append(check(group,source,args.shots));print(json.dumps(rows[-1]),flush=True)
    result=dict(status='PASS_NATIVE_WHOLE_GROUP_ZERO_FIELD_PULLBACK_DIAGNOSTICS',
                utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),rows=rows,
                source_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                seconds=time.time()-started,evidence='Native literal-stream diagnostics, independent field input construction and first-descent arithmetic; phase comparison uses the exact generic zero-slice coefficient certificate.',
                limitation='Finite diagnostics do not prove the first-descent adapter or global decoder reachability.')
    suffix=f'_g{args.group:02d}' if args.group else ''
    (P/f'native_whole_group_check{suffix}.json').write_text(json.dumps(result,indent=2)+'\n')


if __name__=='__main__':main()
