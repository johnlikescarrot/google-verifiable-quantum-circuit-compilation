# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0.
# Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro,
# Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science
# supporting the research.
"""Compile a physical Q43 circuit and invoke the unchanged complete prover.

Usage: NATIVE OUTPUT_DIRECTORY EXPECTED_RATIONAL_TOFFOLIS.
Only the expected resource value is parameterized; every proof gate is intact.
"""
from pathlib import Path
import json, os, subprocess, sys, time
from map_incumbent_width import BASE, NOTICE, sha


def main():
    native=Path(sys.argv[1]).resolve(); out=Path(sys.argv[2]).resolve(); expected_cost=sys.argv[3]
    assert not out.exists(); out.mkdir(parents=True)
    source=BASE/'incumbent_sources/frozen_source'
    compiler=source/'fusion/runtime/tools/kmx_to_kmb.py'
    prover=source/'fusion64/prove64.py'
    assert sha(compiler)=='b38a97b13e56550fee9cab675bb56a95b7e9985601f63fc96963e882cadc8dd4'
    assert sha(prover)=='37966e478ea653077de4fbcc32866a84aa10a66d1f1cf12ba31ba9188bf8f431'
    env=dict(os.environ,OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',MKL_NUM_THREADS='1',PYTHONDONTWRITEBYTECODE='1')
    stages=[('compile',[str(compiler),str(native),'--out',str(out/'candidate.kmb')]),
        ('full_domain_all_HMR_proof',[str(prover),'--circuit',str(out/'candidate.kmb'),
         '--table',str(source/'fusion64/numeric/lattice_d13_half38sel.json'),
         '--fit',str(source/'fusion64/numeric/lattice_d13_half38sel_fit.json'),
         '--out',str(out/'proof.json')])]
    commands=[]
    for name,args in stages:
        argv=['/usr/bin/python3.13','-B',*args]; began=time.monotonic()
        print(json.dumps(dict(stage=name,status='START')),flush=True)
        with (out/(name+'.log')).open('w') as log:
            run=subprocess.run(argv,env=env,cwd=out,stdout=log,stderr=subprocess.STDOUT)
        commands.append(dict(label=name,argv=argv,returncode=run.returncode,seconds=time.monotonic()-began))
        (out/'COMMANDS.json').write_text(json.dumps(dict(notice=NOTICE,commands=commands),indent=2)+'\n')
        if run.returncode:
            print((out/(name+'.log')).read_text()[-8000:],flush=True)
            raise RuntimeError(name)
    proof=json.loads((out/'proof.json').read_text())
    assert proof['qualified'] and proof['proved_inputs']==3133452 and proof['every_HMR_transcript_proved']
    assert proof['Q']==43 and proof['official_salt_panels_run']==0 and proof['no_submission']
    assert proof['whole_official_domain'] and proof['all_phase_checks_enabled']
    assert proof['scratch_zero'] and proof['original_input_register_restored']
    assert proof['accuracy']['original_target_and_tolerance_unchanged'] and proof['accuracy']['failures']==0
    assert proof['exact_native_expectation']['mean']==dict(toffoli_like=expected_cost,T='1',generic_rotations='34')
    result=dict(notice=NOTICE,status='ROOT_Q43_UNCHANGED_COMPLETE_PROOF_PASS_REBUILD_PENDING',
        source_native_sha256=sha(native),circuit_sha256=sha(out/'candidate.kmb'),proof_sha256=sha(out/'proof.json'),
        proved_inputs=3133452,every_HMR_transcript_proved=True,Q=43,
        measured_expected_Toffolis=expected_cost,measured_T='1',measured_rotations='34',
        byte_identical_source_rebuild_pending=True,compiler_sha256=sha(compiler),prover_sha256=sha(prover),
        no_panels=True,no_submission=True,seconds=sum(c['seconds'] for c in commands))
    (out/'ROOT_PROOF_RECEIPT.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(result),flush=True)


if __name__=='__main__': main()
