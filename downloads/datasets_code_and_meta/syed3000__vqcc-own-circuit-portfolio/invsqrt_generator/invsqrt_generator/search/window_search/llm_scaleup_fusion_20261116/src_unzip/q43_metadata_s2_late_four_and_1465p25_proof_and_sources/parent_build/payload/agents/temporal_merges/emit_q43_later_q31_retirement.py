# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0.
# Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro,
# Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science
# supporting the research.
"""Emit the late q31 borrow on the preserved first-product width candidate.

The research frame is501f cuts27071..27700; its exact operation map ports
the interval to the first-product candidate without guessing a shift. Retire
q31 with a fresh HMR, accumulate its quadratic reconstruction with no extra
quantum helper, and repay the fresh phase by Z on restored q31. Every native
operation and original HMR relationship remains. The complete local value,
classical and phase equality is checked over all3133452 legal inputs and
all formal HMR outcomes. This does not yet assert globalQ43.
"""
from pathlib import Path
from collections import Counter
from fractions import Fraction
import argparse
import gzip
import json
import sys
import time
import numpy as np
from temporal_core import NOTICE, Program, captures, mul, sha, xor
from emit_q43_deferred_idle_plans import product_lines, replay

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
REFERENCE_SHA='501f1d90c3a82c45c6a60d6ec478bd89c91ebc3f72e847cc56f8d4182a014e43'
PARENT_SHA='c8ef0a00dd40536c64719f4588724421a9bb5fce96dcd41daa9d90c907a42fab'


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--out',type=Path,required=True)
    args=ap.parse_args();began=time.monotonic()
    native=HERE/'q43_first_product_v9_native_v1/candidate_text.kmx';assert sha(native)==PARENT_SHA
    reference_path=ROOT/'root/q43_phase_and_late_width_v1/candidate_text.kmx';assert sha(reference_path)==REFERENCE_SHA
    source=HERE/'q43_late_q31_quadratic_fiber_v1/REPORT.json';certificate=json.loads(source.read_text())
    assert certificate['native_sha256']==REFERENCE_SHA and certificate['owner']=='q31'
    plan=certificate['restoration'];assert plan['paid_products']<=3
    with gzip.open(HERE/'q43_first_product_v9_native_v1/OPERATION_MAP.json.gz','rt') as f:alignment=json.load(f)
    assert alignment['parent_sha256']==REFERENCE_SHA and alignment['candidate_sha256']==PARENT_SHA
    old_a,old_b=certificate['start_cut'],certificate['end_cut']
    a,b=[alignment['old_cut_to_new_cut'][str(c)] for c in (old_a,old_b)]
    assert [old_a,old_b]==[27071,27700] and [a,b]==[27132,27761]
    text=native.read_text();parent=Program(text);reference=Program(reference_path.read_text())
    signature=lambda o:(o.kind,o.arguments,o.condition,o.half_turns)
    assert list(map(signature,parent.operations[a:b]))==list(map(signature,reference.operations[old_a:old_b]))
    assert all('q31' not in o.arguments for o in parent.operations[a:b])
    depth=0;depths=[]
    for o in parent.operations:depths.append(depth);depth+=(o.kind=='PUSH_CONDITION')-(o.kind=='POP_CONDITION')
    assert depth==0 and depths[a]==depths[b]==0
    fresh=max(int(q[1:]) for q in parent.wires if q.startswith('b'))+1
    outcome=f'b{fresh}';fresh_events={outcome:parent.measurements}
    retirement=[f'HMR q31 {outcome}'];restoration=[]
    for product in plan['products']:restoration+=product_lines(product['A'],product['B'],'q31')
    for q in plan['affine_offset']:restoration.append('X q31' if q=='constant' else f'CX {q} q31')
    restoration.append(f'Z q31 if {outcome}')
    assert sum(s.startswith('CCX ') for s in restoration)==plan['paid_products']
    inserts={a:retirement,b:restoration};by_line={o.line:i for i,o in enumerate(parent.operations)}
    lines=['# '+NOTICE];origins=[];mapping={};count=0
    for line_number,line in enumerate(text.splitlines(),1):
        i=by_line.get(line_number)
        if i is None:lines.append(line);continue
        mapping[i]=count
        added=inserts.get(i,[]);lines+=added;origins += [None]*len(added);count+=len(added)
        lines.append(line);origins.append(i);count+=1
    mapping[len(parent.operations)]=count
    changed='\n'.join(lines)+'\n';candidate=Program(changed)
    assert len(candidate.operations)==count and candidate.measurements==parent.measurements+1
    xs=np.arange(1,3133453,dtype=np.uint64);full=(1<<len(xs))-1
    frames=captures(parent,{a,b},xs,formal=True,include_classical=True)
    assert frames[a]['q31']==frames[b]['q31']
    value={}
    for product in plan['products']:
        aa=xor(*[frames[b][q] for q in product['A']]);bb=xor(*[frames[b][q] for q in product['B']])
        value=xor(value,mul(aa,bb))
    value=xor(value,*[{0:full} if q=='constant' else frames[b][q] for q in plan['affine_offset']])
    assert value==frames[b]['q31'],'FULL_DOMAIN_Q31_IDENTITY_FAILED'
    ca,cb=mapping[a],mapping[b]+len(restoration)
    old=replay(frames[a],parent.operations[a:b],list(range(a,b)),parent,fresh_events,full)
    new=replay(frames[a],candidate.operations[ca:cb],origins[ca:cb],parent,fresh_events,full)
    assert all(old[0][q]==new[0][q] for q in parent.wires)
    assert old[1]==new[1] and old[2]==new[2]
    assert max(m.bit_count() for m in new[3])<=43
    args.out.mkdir(exist_ok=False)
    destination=args.out/'candidate_text.kmx';destination.write_text(changed)
    with gzip.open(args.out/'OPERATION_MAP.json.gz','wt',compresslevel=9) as f:
        json.dump(dict(notice=NOTICE,parent_sha256=PARENT_SHA,candidate_sha256=sha(destination),
                       old_cut_to_new_cut=mapping,new_operation_origin=origins),f,separators=(',',':'))
    with gzip.open(args.out/'LOCAL_OCCUPANCY.json.gz','wt',compresslevel=9) as f:
        json.dump(dict(notice=NOTICE,parent_start_cut=a,parent_masks=old[3],candidate_start_cut=ca,
                       candidate_masks=new[3]),f,separators=(',',':'))
    engine=ROOT/'incumbent_sources/frozen_source/fusion/runtime/work/c10/narrow/checkpoint002/cleanroom/baseline_stage97'
    sys.path.insert(0,str(engine/'tests'));sys.path.insert(0,str(engine/'engine'))
    from fourier_resource_expectation import exact_expectation
    resources=exact_expectation(changed);cost=Fraction(11605,8)+plan['paid_products']
    assert Fraction(resources['mean']['toffoli_like'])==cost
    assert resources['mean']['T']=='1' and resources['mean']['generic_rotations']=='34'
    report=dict(notice=NOTICE,status='LATER_Q31_RETIREMENT_NATIVE_EMITTED_LOCAL_FULL_DOMAIN_PASS',
        numerical_verification='AGENT_VERIFIED_ROOT_REPLAY_PENDING',qualified=False,
        source_sha256=sha(__file__),parent_native_sha256=PARENT_SHA,research_reference_sha256=REFERENCE_SHA,
        candidate_native_sha256=sha(destination),restoration_certificate_sha256=sha(source),
        original_research_interval=[old_a,old_b],parent_interval=[a,b],candidate_interval=[ca,cb],
        original_interval_operation_signatures_identical=True,
        full_legal_original_inputs=len(xs),all_old_and_new_HMR_formal=True,
        fresh_outcome=outcome,fresh_HMR_event_map=fresh_events,
        retirement_gates=retirement,restoration_gates=restoration,restoration=plan,
        exact_added_expected_Toffolis=str(plan['paid_products']),exact_candidate_expected_Toffolis=str(cost),
        added_Toffoli_firing_probabilities=['1']*plan['paid_products'],extra_quantum_helpers=0,
        all_old_quantum_and_classical_values_identical_at_endpoint=True,complete_local_phase_identical=True,
        rotations_unchanged=len(old[2]),parent_local_peak=max(m.bit_count() for m in old[3]),
        candidate_local_peak=max(m.bit_count() for m in new[3]),
        parent_peak44_cuts_removed=sum(m.bit_count()==44 for m in old[3]),
        local_occupancy_histogram=dict(sorted(Counter(m.bit_count() for m in new[3]).items())),
        global_Q43_not_yet_claimed=True,official_whole_proof_and_rebuilds_pending=True,
        native_resources=resources,seconds=time.monotonic()-began)
    (args.out/'REPORT.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({k:v for k,v in report.items() if k not in ('native_resources','restoration_gates','restoration')},indent=2))


if __name__=='__main__':main()
