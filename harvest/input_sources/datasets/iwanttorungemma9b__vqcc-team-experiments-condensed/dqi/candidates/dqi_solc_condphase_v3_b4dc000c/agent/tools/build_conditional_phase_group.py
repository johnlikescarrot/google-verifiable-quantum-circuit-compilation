"""Emit a complete native group with cheaper executed private phase work.

The arithmetic schedule is the saved prefix-fused v2 design. Pure phase
zero-tests run only when their classical phase mask is1; classical GF64
inverse characters use the supplied six-executed-T mask-normalized circuit.
All output is new research material, never a saved candidate overwrite.
"""
import argparse
import collections
import datetime
import hashlib
import json
import re
from pathlib import Path

import build_prefix_fused_normalizer as fused
import build_postprefix_reference as ref
from exp.phase24_tradeoff.phase6small import phase_inverse6_classical6

W=Path('out/work/reverse_arch')
OLD_PHASE6=ref.inverse_phase6
OLD_ZERO12=ref.scalar_zero_phase
OLD_ZERO6=fused.phase_zero6_three_clean


def guarded(function):
    def wrapped(b,x,mask):
        b.push_condition(mask)
        function(b,x,mask)
        b.pop_condition()
    return wrapped


def traced(name,old,new,changed):
    def wrapped(b,x,mask):
        record=dict(name=name,start=len(b.lines),source=list(x),
                    mask=list(mask)if isinstance(mask,(list,tuple))else[mask],
                    clean=list(b.available),classical_start=b.nbits)
        if changed:
            shadow=ref.Builder(list(b.available),optimized=True,leaves=True)
            shadow.nbits=b.nbits;old(shadow,x,mask)
            b.nbits=getattr(b,'phase_bits',150000)
            record['temporary_bit_start']=b.nbits
            new(b,x,mask);b.phase_bits=b.nbits
            assert set(b.available)==set(shadow.available) and b.live==shadow.live
            # All released scratch is proven zero. Keep the old allocation
            # order and old caller bit counter so every surrounding byte
            # remains identical to the proved v2 circuit.
            b.available=list(shadow.available);b.nbits=shadow.nbits
        else:
            record['temporary_bit_start']=b.nbits;old(b,x,mask)
        record['end']=len(b.lines)
        if not hasattr(b,'phase_records'):b.phase_records=[]
        b.phase_records.append(record)
    return wrapped


def assemble(directory,frame,changed):
    ref.inverse_phase6=traced('inverse6_phase',OLD_PHASE6,phase_inverse6_classical6,changed)
    ref.scalar_zero_phase=traced('zero12_phase',OLD_ZERO12,guarded(OLD_ZERO12),changed)
    fused.phase_zero6_three_clean=traced('zero6_phase',OLD_ZERO6,guarded(OLD_ZERO6),changed)
    cut=json.loads((directory/'prepared_source_probe.json').read_text())['hits'][0]
    outer,inner=[row[0] for row in cut['flag_mapping']]
    assert not outer['complement'] and not inner['complement']
    b=ref.Builder([],optimized=True,leaves=True)
    b.lines=(directory/'core.kmx').read_text().splitlines()[:cut['after_prefix_line']]
    q=lambda ids:[f'q{i}' for i in ids]
    D,A,R,H=q(frame['input_U']['q']),q(frame['input_A']),q(frame['input_R']['q']),q(frame['head0'])
    fused.mul_xor_noscratch(b,D[:12],A[12:],A[:12])
    b.cx(H[:12],A[12:]);F=fused.ar.field(12)
    for j in range(12):
        for k in fused.ar.bits(F.mul(frame['gamma_low'],1<<j)):b.cx(H[j+12],A[k+12])
    b.hmr(A[12:],[f'b{i}' for i in frame['outgoing_low_b']])
    b.swap(A[12:],R[:12]);b.free(R[:12])
    fused.consume_prepared_inverse12(b,D[12:],f'q{outer["q"]}',f'q{inner["q"]}',use17=True)
    fused.fused_postprefix(b,frame)
    return b


def normalized(raw,record):
    qmap={token:f'q{i}'for i,token in enumerate(record['source'])}
    qmap.update({token:f'q{len(record["source"])+i}'for i,token in enumerate(record['clean'])})
    bmap={token:f'b{i}'for i,token in enumerate(record['mask'])}
    def token(match):
        value=match.group()
        if value.startswith('q'):return qmap[value]
        if value in bmap:return bmap[value]
        bid=int(value[1:]);assert bid>=record['temporary_bit_start']
        return f'b{len(bmap)+bid-record["temporary_bit_start"]}'
    return re.sub(r'\b[qb][0-9]+\b',token,raw)


def main():
    ap=argparse.ArgumentParser(__doc__)
    ap.add_argument('--source',required=True)
    ap.add_argument('--group',type=int,default=14)
    args=ap.parse_args()
    directory=W/'current_groups'/f'g{args.group:02d}'
    frame=json.loads((directory/'interface.json').read_text())
    old=assemble(directory,frame,False)
    old_raw=('\n'.join(old.lines)+'\n').encode()
    reference=(directory/'prefix_fused_v2/core.kmx').read_bytes()
    assert old_raw==reference,'reference emitter differs from proved prefix_fused_v2'
    prior_path=directory/'prefix_fused_v2/COMPOSITION_CERTIFICATE.json'
    prior=json.loads(prior_path.read_text())
    assert prior['status']=='ALL_U_PREFIX_AND_ALL_NONLINEAR_SUFFIX_GATES_CERTIFIED'
    assert prior['core_sha256']==hashlib.sha256(reference).hexdigest()
    b=assemble(directory,frame,True)
    core=('\n'.join(b.lines)+'\n').encode()
    dest=W/'conditional_phase_groups'/f'g{args.group:02d}'
    dest.mkdir(parents=True,exist_ok=True)
    (dest/'core.kmx').write_bytes(core)
    boundary=next(r for r in json.loads((W/'reverse_scalar_prefix/boundaries.json').read_text())['groups'] if r['group_id']==args.group)
    interval=next(r for r in json.loads((W/'reverse_scalar_prefix/WHOLE_GROUP_AUDIT.json').read_text())['rows'] if r['group_id']==args.group)
    start_offsets={int(a):int(b) for a,b in map(str.split,(W/'reverse_scalar_prefix/core_offsets.txt').read_text().splitlines())}
    tail_offsets={int(a):int(b) for a,b in map(str.split,(W/'scalar_return_cut_offsets.txt').read_text().splitlines())}
    end_offsets={int(a):int(b) for a,b in map(str.split,(W/'scalar_return_end_offsets.txt').read_text().splitlines())}
    swaps=(directory/'pole_swaps.kmx').read_bytes()
    core_end_offset=tail_offsets[frame['core_end']+len(swaps.splitlines())]-len(swaps)
    with Path(args.source).open('rb') as stream:
        stream.seek(boundary['seed_offset']);prefix=stream.read(start_offsets[frame['core_start']]-boundary['seed_offset'])
        old_core=stream.read(core_end_offset-start_offsets[frame['core_start']])
        suffix=stream.read(end_offsets[interval['end']-1]-core_end_offset)+stream.readline()
    assert hashlib.sha256(old_core).hexdigest()==frame['core_sha256']
    assert hashlib.sha256(prefix+old_core+suffix).hexdigest()==interval['source_sha256']
    whole=prefix+core+suffix
    (dest/'whole_group.kmx').write_bytes(whole)
    proof_path=W/'conditional_phase_groups/COMPONENT_COMPOSITION.json'
    proof=json.loads(proof_path.read_text())
    proofs={row['name']:row for row in proof['rows']}
    bindings=[];old_cursor=new_cursor=0
    assert len(old.phase_records)==len(b.phase_records)
    for before,after in zip(old.phase_records,b.phase_records):
        for key in ['name','source','mask','clean','classical_start']:assert before[key]==after[key],key
        assert old.lines[old_cursor:before['start']]==b.lines[new_cursor:after['start']], 'outside-component bytes changed'
        for label,record,lines in [('old',before,old.lines),('new',after,b.lines)]:
            name=(label+'_'+record['name'])if record['name']=='inverse6_phase'else('old_'+record['name']if label=='old'else'guarded_'+record['name'])
            literal=normalized('\n'.join(lines[record['start']:record['end']])+'\n',record)
            assert hashlib.sha256(literal.encode()).hexdigest()==proofs[name]['literal_sha256'],name
        bindings.append(dict(name=after['name'],old_start=before['start'],old_end=before['end'],
                             new_start=after['start'],new_end=after['end'],
                             physical_source=after['source'],physical_mask=after['mask'],
                             changed_literal_sha256=hashlib.sha256(('\n'.join(b.lines[after['start']:after['end']])+'\n').encode()).hexdigest()))
        old_cursor=before['end'];new_cursor=after['end']
    assert old.lines[old_cursor:]==b.lines[new_cursor:],'trailing bytes changed'
    composition=dict(status='EXACT_LITERAL_COMPONENT_SUBSTITUTIONS_RELATIVE_TO_PROVED_FUSED_V2',
                     reference_core_sha256=hashlib.sha256(reference).hexdigest(),core_sha256=hashlib.sha256(core).hexdigest(),
                     component_proof_sha256=hashlib.sha256(proof_path.read_bytes()).hexdigest(),bindings=bindings,
                     reference_composition_sha256=hashlib.sha256(prior_path.read_bytes()).hexdigest(),
                     outside_components_byte_identical=True,
                     argument='Each literal replacement normalizes byte-identically to its all-input/all-private-outcome component proof. Source/mask interfaces match; physical scratch is clean and restored. All other core bytes are exactly the previously proved v2 reference. The full group prefix/suffix are authenticated unchanged native bytes.')
    (dest/'COMPOSITION.json').write_text(json.dumps(composition,indent=2)+'\n')
    operations=collections.Counter(s.split()[0] for s in b.lines)
    total=sum(operations[op] for op in ['CCX','CCZ','CSWAP'])
    result=dict(status='EMITTED_PENDING_WHOLE_GROUP_CHECKS',
                utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),group_id=args.group,node=frame['node'],
                old_group_T=interval['T'],new_group_static_T=interval['T']-frame['core_T']+total,
                old_core_T=frame['core_T'],new_core_static_T=total,
                core_sha256=hashlib.sha256(core).hexdigest(),whole_group_sha256=hashlib.sha256(whole).hexdigest(),
                original_interval=interval,original_core_start=frame['core_start'],original_core_end=frame['core_end'],
                prefix_lines=len(prefix.splitlines()),replacement_core_lines=len(b.lines),
                Q=b.peak,clean_at_return=b.available,milestones=b.milestones,
                new_classical_end=max(b.nbits,b.phase_bits),unit_records=b.unit_records,phase_records=b.phase_records,
                expected_mean_saving='To be measured; static count includes mutually exclusive classical-mask branches.',
                required_checks=['Native old/new whole-group rows with paired inputs and incoming masks, including constructedU=0.',
                                 'Exact zero and nonzero contracts or component composition for every changed phase block.',
                                 'Full splice + lead official two salts before READY.'])
    (dest/'manifest.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps({k:result[k] for k in ['status','group_id','old_group_T','new_group_static_T','Q','core_sha256']},indent=2))


if __name__=='__main__':main()
