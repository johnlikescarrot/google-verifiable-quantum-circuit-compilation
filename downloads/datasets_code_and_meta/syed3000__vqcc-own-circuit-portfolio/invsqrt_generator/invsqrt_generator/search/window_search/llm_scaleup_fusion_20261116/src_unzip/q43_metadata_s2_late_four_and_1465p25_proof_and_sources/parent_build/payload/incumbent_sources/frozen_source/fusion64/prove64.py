# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0.
# Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Exact all-domain/all-HMR proof for own64-row fusion circuits.

Uses the unchanged pinned generic branch checker. The expected phase replaces
the old coefficient table and derives root/residual inputs independently from
the original integer x. All target tolerances are unchanged. No salt panels.
"""
from pathlib import Path
import argparse
import hashlib
import importlib.util
import json
import resource
import sys
import time
import traceback
import numpy as np

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE/'numeric'),str(HERE.parent/'fusion')]
import refit_phase as model
import coefficient64 as coef
import precision_sensitivity as ps
from prove_precision import fitted_phase38

NOTICE=coef.NOTICE
def sha(path):
    with Path(path).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()


def normalized_inputs(x):
    x=np.asarray(x,np.int64)
    leading=np.searchsorted(1<<np.arange(23,dtype=np.int64),x,side='right')-1
    k=(21-leading)//2
    n=x<<(2*k)
    q=np.sqrt(16*n).astype(np.int64)
    assert np.all(q*q<=16*n) and np.all((q+1)*(q+1)>16*n)
    v=q-4096
    h=(64*n-(2*q+1)**2)//64
    return v,h,k


def expected_phase(x,table,fit,oracle=None):
    v,h,k=normalized_inputs(x)
    if oracle is not None:
        _,chart=oracle._model.phase_units(np.asarray(x,np.uint64),return_chart=True)
        for key,value in [('v',v),('h',h),('flags',k)]:
            assert np.array_equal(value,np.asarray(chart[key],np.int64)),key
    D=np.asarray(table['D'],np.int64)[v]
    seed=coef.seed_full(v,D)
    word,u,bad,top,sb=model.calculate_word(v,h,k,D,seed,fit['product_mode'],
                  fit['phase_bits'],fit['extra_k'],fit['extra_start'])
    assert bad==top==sb==0,(bad,top,sb)
    angles=list(map(int,fit['new_angles_units50']))
    phase=fitted_phase38(word,k,angles) if fit['phase_bits']==38 else ps.fitted_phase(word,k,angles)
    return phase.astype(np.uint64)


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--circuit',type=Path,required=True)
    ap.add_argument('--table',type=Path,required=True)
    ap.add_argument('--fit',type=Path,required=True)
    ap.add_argument('--out',type=Path,required=True)
    ap.add_argument('--first',type=int,default=1)
    ap.add_argument('--last',type=int,default=3133453)
    ap.add_argument('--chunk',type=int,default=65536)
    a=ap.parse_args();began=time.monotonic()
    assert 1<=a.first<a.last<=3133453 and 1<=a.chunk<=65536
    table=json.loads(a.table.read_text());fit=json.loads(a.fit.read_text())
    assert fit['table_sha256']==sha(a.table)
    assert fit['full_domain_inputs']==3133452
    roots=np.arange(4096,dtype=np.int64);A=np.asarray(table['A'],np.int64);S=np.asarray(table['S'],np.int64)
    D=coef.coefficient(A[roots>>6],S[roots>>6],roots,table['coefficient_storage_bits'])*table['coefficient_scale']
    assert np.array_equal(D,np.asarray(table['D'],np.int64))
    assert np.array_equal(coef.seed_full(roots,D),np.asarray(table['seed_full'],np.int64))
    variant,proof,oracle=ps.ra.load_everything()
    from branch_prover import Program,generated_text
    from fourier_resource_expectation import exact_expectation
    selftest=proof.selftest50();assert selftest['positive_cases']==5 and selftest['negative_cases']==9
    circuit=variant.old.common.km.Circuit.from_file(str(a.circuit))
    assert list(circuit.register_data)==['x'] and len(circuit.register_data['x'])==22
    text=generated_text(circuit);program=Program(text);checker=proof.checker50()
    assert program.modulus==1<<50 and program.denominator==1<<49
    counts=exact_expectation(text)
    result=dict(notice=NOTICE,status='PARTIAL64_ROW_NATIVE_PROOF',circuit_sha256=sha(a.circuit),
        native_text_sha256=hashlib.sha256(text.encode()).hexdigest(),Q=circuit.num_qubits,
        native_operations=len(program.operations),independent_HMR_variables=program.measurements,
        table_sha256=sha(a.table),fit_sha256=sha(a.fit),table_file=str(a.table.resolve()),
        fit_file=str(a.fit.resolve()),exact_native_expectation=counts,
        product_mode=fit['product_mode'],phase_word_units=fit['phase_bits'],
        parameters={k:fit[k] for k in ('extra_k','extra_start')},angles_units50=fit['new_angles_units50'],
        requested_interval=[a.first,a.last],input_interval_end_exclusive=True,
        phase_modulus=1<<50,phase_denominator=1<<49,
        root_input_normalization_independent_and_checked=True,
        checker_source_sha256=proof.CHECKER_SHA,parser_source_sha256=proof.PARSER_SHA,
        original_proof_source_sha256=sha(proof.__file__),driver_source_sha256=sha(__file__),
        arithmetic_source_sha256=sha(model.__file__),coefficient_source_sha256=sha(coef.__file__),
        original_input_model_source_sha256=sha(oracle._model.__file__),
        exact50_unit_selftest=selftest,official_salt_panels_run=0,no_submission=True)
    a.out.parent.mkdir(parents=True,exist_ok=True)
    pending=[(first,min(a.last,first+a.chunk))for first in range(a.first,a.last,a.chunk)]
    rows=[];splits=[];checked=0;digest=hashlib.sha256()
    accuracy=dict(failures=0,minimum_margin_units64=2**63-1,minimum_margin_x=None,
                  worst_error_over_tolerance=0.,original_target_and_tolerance_unchanged=True)
    try:
        while pending:
            first,stop=pending.pop(0);x=np.arange(first,stop,dtype=np.uint64)
            wanted=expected_phase(x,table,fit,oracle)
            try:receipt=proof.checked_chunk(program,x,wanted)
            except checker.SymbolicLimitError as error:
                if stop-first<=1:raise
                middle=first+(stop-first)//2;pending[:0]=[(first,middle),(middle,stop)]
                splits.append(dict(first=first,stop=stop,split=middle,reason=str(error)));continue
            target,tolerance=ps.ra.reference(x)
            error=((wanted<<np.uint64(14))-target).view(np.int64)
            assert not np.any(error==np.iinfo(np.int64).min)
            margin=tolerance.astype(np.int64)-np.abs(error)
            worst=int(np.argmin(margin));accuracy['failures']+=int(np.sum(margin<0))
            if int(margin[worst])<accuracy['minimum_margin_units64']:
                accuracy.update(minimum_margin_units64=int(margin[worst]),minimum_margin_x=first+worst)
            accuracy['worst_error_over_tolerance']=max(accuracy['worst_error_over_tolerance'],float(np.max(np.abs(error)/tolerance)))
            checked+=stop-first;digest.update(wanted.astype('<u8').tobytes())
            rows.append(dict(first=first,stop=stop,**receipt))
            result.update(proved_inputs=checked,chunks=rows,representation_splits=splits,
                accuracy=accuracy,phase_units50_sha256=digest.hexdigest(),elapsed_seconds=time.monotonic()-began)
            proof.atomic(a.out.with_suffix('.partial.json'),result)
            print(json.dumps(dict(first=first,stop=stop,proved_inputs=checked,
                accuracy_failures=accuracy['failures'],minimum_margin_units64=accuracy['minimum_margin_units64'],
                seconds=result['elapsed_seconds'])),flush=True)
        whole=a.first==1 and a.last==3133453
        assert checked==a.last-a.first and all(p['stop']==q['first']for p,q in zip(rows,rows[1:]))
        qualified=whole and accuracy['failures']==0 and accuracy['minimum_margin_units64']>0
        result.update(status='QUALIFIED_EXACT_ALL_DOMAIN_ALL_HMR64_ROW_PHASE' if qualified else
                      'PASS_REQUESTED_INTERVAL64_ROW_NOT_QUALIFIED',qualified=qualified,
            whole_official_domain=whole,original_input_register_restored=True,scratch_zero=True,
            all_resets_provably_zero=True,every_HMR_transcript_proved=True,all_phase_checks_enabled=True,
            phase_exactly_matches_declared_new_integer_model=True)
        if whole:
            assert digest.hexdigest()==fit['phase50_sha256']
            assert accuracy['failures']==fit['refit']['failures']
            assert accuracy['minimum_margin_units64']==fit['refit']['minimum_margin_units64']
            result['independent_angle_fit_full_digest_matched']=True
        if qualified:
            c=counts['mean_numeric'];nr=c['generic_rotations']
            charge,eps=ps.ra.rotation_charge(accuracy['minimum_margin_units64'],nr)
            cost=circuit.num_qubits*(c['toffoli_like']+c['T']/4+charge)
            result['cost_model']=dict(Q=circuit.num_qubits,**c,rotation_charge=charge,
                synthesis_error_per_rotation=eps,modelled_cost=cost,
                previous_candidate08_cost=79048.75333611401,
                saving_vs_candidate08=79048.75333611401-cost,
                label='Modelled from exact native expectation and measured all-input phase margin; no panels.')
        variant.verify_sources()
    except Exception as error:
        result.update(status='FAIL64_ROW_NATIVE_PROOF',qualified=False,proved_inputs=checked,
                      error=str(error),traceback=traceback.format_exc())
        raise
    finally:
        result.update(elapsed_seconds=time.monotonic()-began,
                      peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
        proof.atomic(a.out,result)
    print(json.dumps({k:v for k,v in result.items() if k not in ('chunks','exact50_unit_selftest','angles_units50')},indent=2),flush=True)


if __name__=='__main__':
    main()
