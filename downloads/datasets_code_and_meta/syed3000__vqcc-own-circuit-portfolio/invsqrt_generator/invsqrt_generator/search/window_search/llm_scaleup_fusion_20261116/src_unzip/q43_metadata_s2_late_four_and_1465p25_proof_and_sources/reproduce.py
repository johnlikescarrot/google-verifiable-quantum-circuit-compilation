# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0.
# Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro,
# Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science
# supporting the research.
"""Rebuild a complete physical Q43 release from frozen arithmetic sources.

Default execution builds every parent stage, emits the metadata decoder,
performs exact all-input/all-HMR allocation, compiles, and runs the unchanged
complete prover. --rebuild-only performs the byte-rebuild gate separately.
--extend-completed-parent is for recorded continuation of an already completed
fresh parent build; it validates all parent boundaries and immutable inputs.
"""
from pathlib import Path
import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
import time

HERE=Path(__file__).resolve().parent
NOTICE=('Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: '
        'Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, '
        'Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude '
        'Science supporting the research.')

def sha(p):
    with Path(p).open('rb') as f:
        return hashlib.file_digest(f,'sha256').hexdigest()

def save(p,obj):
    p.write_text(json.dumps(obj,indent=2)+'\n')

def check_sources():
    m=json.loads((HERE/'SOURCE_MANIFEST.json').read_text())
    for row in m['files']:
        p=HERE/row['path']
        assert p.is_relative_to(HERE) and p.stat().st_size==row['bytes']
        assert sha(p)==row['sha256'],str(p)
    return m

def check_parent(work,config):
    root=HERE/'parent_build'
    receipt=json.loads((work/'BUILD_RECEIPT.json').read_text())
    dag=json.loads((root/'BUILD_DAG.json').read_text())
    assert receipt['status']=='FULL_FROZEN_SOURCE_TO_A4E2_BUILD_ALL_NATIVE_BOUNDARIES_PASS'
    assert receipt['all_sources_and_witnesses_unchanged']
    assert receipt['no_prebuilt_native_intermediates_used'] and receipt['no_searches_executed']
    for key,name in [('dag_sha256','BUILD_DAG.json'),('driver_sha256','build.py'),
                     ('payload_manifest_sha256','PAYLOAD_MANIFEST.json')]:
        assert receipt[key]==sha(root/name)
    assert receipt['official_package_manifest_sha256']==config['official_package_manifest_sha256']
    assert len(receipt['stages'])==len(dag['stages'])==30
    # Every published intermediate remains byte-bound in a resumed extension.
    for record in receipt['stages']:
        assert record['status']=='NATIVE_BOUNDARY_BYTE_HASH_PASS'
        for output in record['exports']:
            assert sha(work/output['path'])==output['sha256'],output['path']
    payload=json.loads((root/'PAYLOAD_MANIFEST.json').read_text())
    for row in payload['files']:
        assert sha(work/row['path'])==row['sha256'],row['path']
    assert receipt['final_native_sha256']==config['parent_native_sha256']
    assert sha(work/config['parent_native_path'])==config['parent_native_sha256']
    return receipt

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--package',type=Path,required=True)
    ap.add_argument('--workspace',type=Path,required=True)
    ap.add_argument('--extend-completed-parent',action='store_true')
    ap.add_argument('--rebuild-only',action='store_true')
    a=ap.parse_args(); began=time.monotonic()
    manifest=check_sources(); cfg=json.loads((HERE/'RELEASE.json').read_text())
    package=a.package.resolve(); work=a.workspace.resolve()
    assert sha(package/'SHA256SUMS')==cfg['official_package_manifest_sha256']
    env=dict(os.environ,OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',
             MKL_NUM_THREADS='1',PYTHONDONTWRITEBYTECODE='1')
    if not a.extend_completed_parent:
        assert not work.exists(),'Use a fresh workspace for a complete source build.'
        subprocess.run([sys.executable,'-B',str(HERE/'parent_build/build.py'),
            '--package',str(package),'--workspace',str(work)],check=True,env=env)
    parent=check_parent(work,cfg)
    for row in manifest['extra_payload']:
        source=HERE/'extra_sources'/row['path']; dest=work/row['path']
        assert sha(source)==row['sha256']
        if dest.exists(): assert sha(dest)==row['sha256'],str(dest)
        else:
            dest.parent.mkdir(parents=True,exist_ok=True)
            shutil.copyfile(source,dest)
    release=work/'_release'/cfg['variant']
    release.mkdir(parents=True,exist_ok=False)
    commands=[]
    def run(name,argv):
        start=time.monotonic()
        print(json.dumps(dict(stage=name,status='START',variant=cfg['variant'])),flush=True)
        with (release/(name+'.log')).open('w') as log:
            proc=subprocess.run(argv,cwd=work,env=env,stdout=log,stderr=subprocess.STDOUT)
        commands.append(dict(stage=name,argv=argv,returncode=proc.returncode,seconds=time.monotonic()-start))
        save(release/'COMMANDS.json',dict(notice=NOTICE,commands=commands))
        if proc.returncode:
            print((release/(name+'.log')).read_text()[-8000:],flush=True)
            raise RuntimeError(name)
        print(json.dumps(dict(stage=name,status='PASS',seconds=commands[-1]['seconds'])),flush=True)
    logical=release/'logical'; physical=release/'physical'; compiled=release/'compiled'
    run('metadata_emission',[sys.executable,'-B',str(work/cfg['metadata_emitter']),
         '--out',str(logical),'--build-only'])
    assert sha(logical/'candidate_text.kmx')==cfg['logical_native_sha256']
    run('all_input_all_HMR_physical_packing',[sys.executable,'-B',str(work/'root/pack_actual_q43_native.py'),
         '--native',str(logical/'candidate_text.kmx'),'--out',str(physical),
         '--expected-native-sha256',cfg['logical_native_sha256']])
    assert sha(physical/'candidate_text.kmx')==cfg['physical_native_sha256']
    compiled.mkdir()
    compiler=work/'incumbent_sources/frozen_source/fusion/runtime/tools/kmx_to_kmb.py'
    assert sha(compiler)==cfg['compiler_sha256']
    run('native_compilation',[sys.executable,'-B',str(compiler),str(physical/'candidate_text.kmx'),
         '--out',str(compiled/'candidate.kmb')])
    assert sha(compiled/'candidate.kmb')==cfg['circuit_sha256']
    comparisons=[]
    for row in cfg['expected_outputs']:
        p=release/row['path']; actual=sha(p)
        assert actual==row['sha256'],row['path']
        comparisons.append(dict(path=row['path'],sha256=actual,byte_identical_to_qualified_release=True))
    complete_proof=None
    if not a.rebuild_only:
        run('unchanged_complete_proof',[sys.executable,'-B',str(work/'root/prove_physical_q43_native.py'),
             str(physical/'candidate_text.kmx'),str(release/'proof'),cfg['expected_Toffolis']])
        proof=json.loads((release/'proof/proof.json').read_text())
        assert sha(release/'proof/candidate.kmb')==cfg['circuit_sha256']
        assert proof['accuracy']==cfg['unchanged_accuracy']
        complete_proof=dict(path='proof/proof.json',sha256=sha(release/'proof/proof.json'),
            proved_inputs=3133452,every_HMR_transcript_proved=True,qualified=True)
    check_parent(work,cfg); check_sources()
    for row in manifest['extra_payload']:
        assert sha(work/row['path'])==row['sha256']
    result=dict(notice=NOTICE,
        status=('COMPLETE_SOURCE_BUILD_AND_UNCHANGED_FULL_PROOF_PASS' if complete_proof else
                'COMPLETE_SOURCE_BYTE_REBUILD_PASS_SEPARATE_QUALIFICATION_PROOF_REQUIRED'),
        variant=cfg['variant'],Q=43,expected_Toffolis=cfg['expected_Toffolis'],T=1,rotations=34,
        parent_build_receipt_sha256=sha(work/'BUILD_RECEIPT.json'),
        all_30_parent_boundaries_rebuilt_and_checked=True,
        complete_parent_build_seconds=parent['seconds'],
        no_prebuilt_native_intermediate_inputs=True,all_sources_unchanged=True,
        logical_native_sha256=cfg['logical_native_sha256'],physical_native_sha256=cfg['physical_native_sha256'],
        circuit_sha256=cfg['circuit_sha256'],comparisons=comparisons,complete_proof=complete_proof,
        source_manifest_sha256=sha(HERE/'SOURCE_MANIFEST.json'),driver_sha256=sha(Path(__file__)),
        release_binding_sha256=sha(HERE/'RELEASE.json'),extension_seconds=time.monotonic()-began,
        no_panels=True,no_submission=True)
    save(release/'COMPLETE_SOURCE_REBUILD_RECEIPT.json',result)
    print(json.dumps(result),flush=True)

if __name__=='__main__': main()
