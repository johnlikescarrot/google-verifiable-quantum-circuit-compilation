# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0.
# Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Unchanged generic all-HMR checker against an explicit new integer phase model.

This driver separately records exact circuit equivalence and exact original
target/tolerance accuracy. No official verifier, salt panel, or submission runs.
"""
from pathlib import Path
import argparse
import hashlib
import json
import resource
import time
import traceback
import numpy as np
import precision_sensitivity as ps


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def fitted_phase38(word,k,angles):
    assert len(angles)==35
    z=word&((1<<28)-1);p=((z>>k)|(z<<(28-k)))&((1<<28)-1)
    w=p>>1;r=((w<<k)|(w>>(27-k)))&((1<<27)-1)
    phase=np.full(len(r),angles[34],dtype=np.int64)
    for i in range(27):phase+=((r>>i)&1)*angles[i]
    for j in range(7):phase+=((r>>j)&1)*(k>j)*angles[27+j]
    for j in (7,8,9):phase+=((r>>j)&1)*(k>j)*(1<<(40+j))
    return phase&((1<<50)-1)


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--circuit',type=Path,required=True)
    ap.add_argument('--out',type=Path,required=True)
    ap.add_argument('--angles',type=Path)
    ap.add_argument('--extra-k',type=int)
    ap.add_argument('--extra-start',type=int)
    ap.add_argument('--up-rows')
    ap.add_argument('--k-overrides')
    ap.add_argument('--round-product',type=int)
    ap.add_argument('--last-row',type=int)
    ap.add_argument('--product-k-rows')
    ap.add_argument('--product-rounding',choices=('nearest','floor','exact_nearest','oldcarry'))
    ap.add_argument('--half-numerator',action='store_true')
    ap.add_argument('--half-rounding-mask',type=int)
    ap.add_argument('--half-last-zero',action='store_true')
    ap.add_argument('--phase-word-units',type=int,choices=(37,38))
    ap.add_argument('--first',type=int,default=1)
    ap.add_argument('--last',type=int,default=ps.ra.MAX_X+1)
    ap.add_argument('--chunk',type=int,default=65536)
    a=ap.parse_args();started=time.monotonic()
    assert 1<=a.first<a.last<=ps.ra.MAX_X+1 and 1<=a.chunk<=65536
    variant,proof,oracle=ps.ra.load_everything()
    from branch_prover import Program,generated_text
    from fourier_resource_expectation import exact_expectation
    angle_data=json.loads(a.angles.read_text()) if a.angles else {}
    angles=list(map(int,angle_data.get('new_angles_units50',oracle.ANGLES)))
    phase_word_units=a.phase_word_units or int(angle_data.get('phase_word_units',37))
    assert len(angles)==phase_word_units-3
    params=dict(extra_k=0,extra_start=25,up_rows=[],k_overrides={},round_product=0,last_row=35,
                product_k_rows={},product_rounding='nearest')
    params.update({k:v for k,v in angle_data.get('case',{}).items() if k in params})
    for key in ('extra_k','extra_start','round_product','last_row'):
        value=getattr(a,key)
        if value is not None:params[key]=value
    if a.up_rows is not None:params['up_rows']=[int(s) for s in a.up_rows.split(',') if s]
    if a.k_overrides is not None:params['k_overrides']={int(k):int(v) for k,v in (s.split(':') for s in a.k_overrides.split(',') if s)}
    if a.product_k_rows is not None:params['product_k_rows']={int(k):int(v) for k,v in (s.split(':') for s in a.product_k_rows.split(',') if s)}
    if a.product_rounding is not None:params['product_rounding']=a.product_rounding
    half_numerator=a.half_numerator or bool(angle_data.get('half_numerator',False))
    half_rounding_mask=a.half_rounding_mask if a.half_rounding_mask is not None else int(angle_data.get('rounding_mask',0))
    half_last_zero=a.half_last_zero or bool(angle_data.get('last_zero',False))
    if half_numerator:
        import root12_half_product as half_product
        import root12_half_rounding as half_rounding
    if phase_word_units==38:
        assert half_numerator and not params['up_rows'] and not params['round_product'] and not params['product_k_rows']
        import refit_half_phase38 as phase38_model
    tests=proof.selftest50()
    assert tests['positive_cases']==5 and tests['negative_cases']==9
    circuit=variant.old.common.km.Circuit.from_file(str(a.circuit))
    assert list(circuit.register_data)==['x'] and len(circuit.register_data['x'])==22
    text=generated_text(circuit);program=Program(text);checker=proof.checker50()
    assert program.modulus==1<<50 and program.denominator==1<<49
    expectation=exact_expectation(text)
    result=dict(status='PARTIAL_NEW_INTEGER_MODEL_PROOF',Q=circuit.num_qubits,
        circuit_sha256=sha(a.circuit),native_text_sha256=hashlib.sha256(text.encode()).hexdigest(),
        native_operations=len(program.operations),independent_HMR_variables=program.measurements,
        exact_native_expectation=expectation,parameters=params,angles_units50=angles,
        angles_file=str(a.angles.resolve()) if a.angles else None,
        angles_file_sha256=sha(a.angles) if a.angles else None,
        requested_interval=[a.first,a.last],input_interval_end_exclusive=True,
        phase_modulus=1<<50,phase_denominator=1<<49,
        arithmetic_source_sha256=sha(Path(ps.__file__)),driver_source_sha256=sha(Path(__file__)),
        checker_source_sha256=proof.CHECKER_SHA,parser_source_sha256=proof.PARSER_SHA,
        original_proof_source_sha256=sha(Path(proof.__file__)),
        original_oracle_source_sha256=sha(Path(oracle.__file__)),
        original_input_model_source_sha256=sha(Path(oracle._model.__file__)),
        exact50_unit_selftest=tests,official_verifier=False,official_salt_panels_run=0,no_submission=True)
    result['half_numerator']=half_numerator
    result['phase_word_units']=phase_word_units
    if phase_word_units==38:result['phase38_arithmetic_source_sha256']=sha(Path(phase38_model.__file__))
    if half_numerator:
        result.update(half_numerator_source_sha256=sha(Path(half_product.__file__)),
            half_rounding_source_sha256=sha(Path(half_rounding.__file__)),
            half_rounding_mask=half_rounding_mask,half_last_zero=half_last_zero)
    if a.angles and angle_data.get('phase50_sha256'):
        result['independent_angle_fit_phase50_sha256']=angle_data['phase50_sha256']
    a.out.parent.mkdir(parents=True,exist_ok=True)
    rows=[];splits=[];digest=hashlib.sha256();checked=0
    accuracy=dict(failures=0,minimum_margin_units64=2**63-1,minimum_margin_x=None,
                  worst_error_over_tolerance=0.0,worst_x=None,original_target_and_tolerance_unchanged=True)
    pending=[(start,min(a.last,start+a.chunk)) for start in range(a.first,a.last,a.chunk)]
    try:
        while pending:
            first,stop=pending.pop(0);xs=np.arange(first,stop,dtype=np.uint64)
            _,chart=oracle._model.phase_units(xs,return_chart=True)
            v=np.asarray(chart['v'],dtype=np.int64);u=np.asarray(chart['U'],dtype=np.int64);k=np.asarray(chart['flags'],dtype=np.int64)
            if half_numerator:
                halfword=half_rounding.product_word(chart['D'],np.asarray(chart['seed'],np.int64)//2,
                    chart['h'],half_rounding_mask,half_last_zero)
                u=2*half_product.signed_u(halfword)
            if phase_word_units==38:
                word=phase38_model.phase_word38(v,u,k,extra_k=params['extra_k'],
                    extra_start=params['extra_start'],k_overrides=params['k_overrides'])
                wanted=fitted_phase38(word,k,angles).astype(np.uint64)
            else:
                word=ps.coarse_word(v,u,k,D=chart['D'],seed=chart['seed'],h=chart['h'],**params)
                wanted=ps.fitted_phase(word,k,angles).astype(np.uint64)
            try:receipt=proof.checked_chunk(program,xs,wanted)
            except checker.SymbolicLimitError as error:
                if stop-first<=1:raise
                middle=first+(stop-first)//2;pending[:0]=[(first,middle),(middle,stop)]
                splits.append(dict(first=first,stop=stop,split=middle,reason=str(error)));continue
            target,tol=ps.ra.reference(xs)
            error=((wanted<<np.uint64(14))-target).view(np.int64)
            assert not np.any(error==np.iinfo(np.int64).min)
            used=np.abs(error);margin=tol.astype(np.int64)-used;ratio=used/tol
            accuracy['failures']+=int(np.sum(margin<0));worst=int(np.argmin(margin));worst_ratio=int(np.argmax(ratio))
            if int(margin[worst])<accuracy['minimum_margin_units64']:
                accuracy.update(minimum_margin_units64=int(margin[worst]),minimum_margin_x=first+worst)
            if float(ratio[worst_ratio])>accuracy['worst_error_over_tolerance']:
                accuracy.update(worst_error_over_tolerance=float(ratio[worst_ratio]),worst_x=first+worst_ratio)
            digest.update(wanted.astype('<u8',copy=False).tobytes());rows.append(dict(first=first,stop=stop,**receipt));checked+=stop-first
            result.update(proved_inputs=checked,chunks=rows,representation_splits=splits,accuracy=accuracy,
                          phase_units50_sha256=digest.hexdigest(),elapsed_seconds=time.monotonic()-started)
            proof.atomic(a.out.with_suffix('.partial.json'),result)
            print(json.dumps(dict(first=first,stop=stop,proved_inputs=checked,accuracy_failures=accuracy['failures'],
                                  minimum_margin_units64=accuracy['minimum_margin_units64'],seconds=result['elapsed_seconds'])),flush=True)
        whole=a.first==1 and a.last==ps.ra.MAX_X+1
        assert checked==a.last-a.first and all(p['stop']==q['first'] for p,q in zip(rows,rows[1:]))
        qualified=whole and accuracy['failures']==0 and accuracy['minimum_margin_units64']>0
        result.update(status=('QUALIFIED_EXACT_ALL_DOMAIN_ALL_HMR_NEW_PHASE' if qualified else
                              'PASS_EXACT_CIRCUIT_NEW_MODEL_ACCURACY_NOT_QUALIFIED' if whole else
                              'PASS_EXACT_REQUESTED_INTERVAL_NEW_MODEL_NOT_FULL_DOMAIN'),
            whole_official_domain=whole,original_input_register_restored=True,scratch_zero=True,
            all_resets_provably_zero=True,every_HMR_transcript_proved=True,all_phase_checks_enabled=True,
            phase_exactly_matches_declared_new_integer_model=True,
            unchanged_frozen_phase_function_claimed=False,qualified=qualified)
        if whole and result.get('independent_angle_fit_phase50_sha256'):
            assert result['phase_units50_sha256']==result['independent_angle_fit_phase50_sha256'], 'Independent fit phase digest differs.'
            result['independent_angle_fit_full_digest_matched']=True
        if qualified:
            counts=expectation['mean_numeric'];rot=counts['generic_rotations']
            charge,eps=ps.ra.rotation_charge(accuracy['minimum_margin_units64'],rot)
            cost=circuit.num_qubits*(counts['toffoli_like']+counts['T']/4+charge)
            result['cost_model']=dict(Q=circuit.num_qubits,**counts,rotation_charge=charge,
                synthesis_error_per_rotation=eps,modelled_cost=cost,incumbent_cost=79932.74511023414,
                improvement=79932.74511023414-cost,
                label='Modelled from exact gate expectation and measured exact full-domain phase margin; no official panels.')
        variant.verify_sources()
    except Exception as error:
        result.update(status='FAIL_NEW_MODEL_PROOF',proved_inputs=checked,error=str(error),traceback=traceback.format_exc(),qualified=False)
        raise
    finally:
        result.update(elapsed_seconds=time.monotonic()-started,peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
        proof.atomic(a.out,result)
    print(json.dumps({k:v for k,v in result.items() if k not in ('chunks','exact50_unit_selftest','angles_units50')},indent=2),flush=True)


if __name__=='__main__':main()
