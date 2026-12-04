# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0.
# Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro,
# Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science
# supporting the research.
"""Rebuild the complete a4e2 logical parent from unchanged sources and witnesses.

python3.13 build.py --package /authenticated/pkg --workspace /fresh/workspace
Run a second time with another fresh workspace for an independent full chain.
No prebuilt native intermediate is an input. Final circuit proof and physical
allocation remain separate root-owned release steps.
"""
from pathlib import Path
import argparse
import gzip
import hashlib
import json
import os
import shutil
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
NOTICE = ('Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: '
          'Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, '
          'Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude '
          'Science supporting the research.')


def sha(path):
    with Path(path).open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def load_json(path):
    raw = Path(path).read_bytes()
    if str(path).endswith('.gz'):
        raw = gzip.decompress(raw)
    return json.loads(raw)


def save(path, obj):
    Path(path).write_text(json.dumps(obj, indent=2) + '\n')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--package', type=Path)
    parser.add_argument('--workspace', type=Path)
    parser.add_argument('--resume', action='store_true')
    parser.add_argument('--validate-payload', action='store_true')
    parser.add_argument('--list', action='store_true')
    args = parser.parse_args()
    dag = load_json(HERE / 'BUILD_DAG.json')
    manifest = load_json(HERE / 'PAYLOAD_MANIFEST.json')
    for row in manifest['files']:
        p = HERE / 'payload' / row['path']
        assert p.stat().st_size == row['bytes'] and sha(p) == row['sha256'], row['path']
    if args.validate_payload:
        print(json.dumps(dict(notice=NOTICE, status='PAYLOAD_HASHES_PASS',
                              files=manifest['payload_files'], bytes=manifest['payload_bytes'])))
        return
    if args.list:
        print(json.dumps(dict(notice=NOTICE, stages=dag['stages']), indent=2))
        return
    assert args.package is not None and args.workspace is not None, '--package and --workspace are required'
    package = args.package.resolve()
    workspace = args.workspace.resolve()
    assert workspace != HERE and not HERE.is_relative_to(workspace)
    if args.resume:
        assert workspace.is_dir()
    else:
        workspace.mkdir(parents=True, exist_ok=False)
    started = time.monotonic()
    for row in manifest['files']:
        dest = workspace / row['path']
        if dest.exists():
            assert args.resume and sha(dest) == row['sha256'], ('Existing payload differs', row['path'])
        else:
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(HERE / 'payload' / row['path'], dest)
    package_manifest = package / 'SHA256SUMS'
    assert package_manifest.is_file()
    checked = 0
    for line in package_manifest.read_text().splitlines():
        if not line.strip():
            continue
        digest, name = line.split(maxsplit=1)
        name = name.lstrip('*')
        p = package / name
        if not p.exists() and name.startswith('pkg/'):
            p = package / name[4:]
        assert sha(p) == digest, ('Official package hash mismatch', name)
        checked += 1
    pkg_link = workspace / 'incumbent_sources/pkg'
    if not pkg_link.exists():
        pkg_link.symlink_to(package, target_is_directory=True)
    assert pkg_link.resolve() == package
    build_root = workspace / '_build'
    build_root.mkdir(exist_ok=True)
    logs = build_root / 'logs'
    logs.mkdir(exist_ok=True)
    env = dict(os.environ, OPENBLAS_NUM_THREADS='1', OMP_NUM_THREADS='1',
               MKL_NUM_THREADS='1', PYTHONDONTWRITEBYTECODE='1')
    env.pop('PYTHONPATH', None)
    runtime = workspace / 'incumbent_sources/frozen_source/fusion/runtime'
    setup_marker = build_root / 'RUNTIME_SETUP.json'
    if not (args.resume and setup_marker.exists()):
        command = [sys.executable, '-B', str(workspace / dag['setup_runtime_source'])]
        with (logs / 'runtime_setup.log').open('w') as log:
            subprocess.run(command, cwd=workspace, env=env, stdout=log, stderr=subprocess.STDOUT, check=True)
        for row in dag['runtime_bindings']:
            assert sha(workspace / row['path']) == row['sha256'], row['path']
        save(setup_marker, dict(notice=NOTICE, official_package_manifest_sha256=sha(package_manifest),
                               official_package_files_verified=checked, runtime_bindings=dag['runtime_bindings']))
    else:
        for row in dag['runtime_bindings']:
            assert sha(workspace / row['path']) == row['sha256'], row['path']
    legacy = Path(dag['historical_runtime_alias'])
    if not legacy.exists():
        legacy.parent.mkdir(parents=True, exist_ok=True)
        legacy.symlink_to(runtime, target_is_directory=True)
    # Preserve the frozen source's existing absolute-path dependency without
    # rewriting it or silently trusting another runtime.
    for relative in ['agents/divider/src/top12_kernel_relaxed.py', 'tools/tk/hret_s15a_s15.json']:
        assert sha(legacy / relative) == sha(runtime / relative), ('Legacy runtime byte mismatch', relative)
    optional = dag['optional_runtime_file_required_absent']
    assert not (legacy / optional).exists() and not (runtime / optional).exists(), 'Unexpected optional extra divider formulas'
    engine = runtime / 'work/c10/narrow/checkpoint002/cleanroom/baseline_stage97'
    env['PYTHONPATH'] = os.pathsep.join([str(engine / 'engine'), str(engine / 'tests'),
        str(workspace / 'restored/research_v9/second_seed_and_phases')])
    output_hashes = {e['destination']: e['expected_sha256'] for s in dag['stages'] for e in s['exports']}
    records = []
    for sequence, stage in enumerate(dag['stages']):
        identifier = stage['id']
        stage_out = build_root / f'{sequence:02d}_{identifier}'
        done = build_root / f'{sequence:02d}_{identifier}.json'
        if args.resume and done.exists():
            record = load_json(done)
            assert record['stage_source_sha256'] == stage['source_sha256']
            for row in stage['exports']:
                assert sha(workspace / row['destination']) == row['expected_sha256']
            records.append(record)
            print(json.dumps(dict(stage=identifier, status='RESUMED_VERIFIED')), flush=True)
            continue
        if stage_out.exists():
            assert args.resume
            failed = build_root / ('failed_' + stage_out.name + '_' + str(time.time_ns()))
            stage_out.rename(failed)
        source = workspace / stage['source']
        assert sha(source) == stage['source_sha256']
        for relative in stage['inputs']:
            assert sha(workspace / relative) == output_hashes[relative], relative
        replace = lambda value: value.replace('{ROOT}', str(workspace)).replace('{OUT}', str(stage_out)).replace('{PYTHON}', sys.executable)
        command = [replace(v) for v in stage['argv']]
        cwd = Path(replace(stage['cwd']))
        cwd.mkdir(parents=True, exist_ok=True)
        task_env = {k: replace(v) for k, v in stage['environment'].items()}
        print(json.dumps(dict(stage=identifier, status='START', sequence=sequence)), flush=True)
        step_started = time.monotonic()
        with (logs / (identifier + '.log')).open('w') as log:
            result = subprocess.run(command, cwd=cwd, env=dict(env, **task_env), stdout=log, stderr=subprocess.STDOUT)
        if result.returncode:
            raise RuntimeError(f"Stage {identifier} failed; inspect {logs / (identifier + '.log')}")
        exported = []
        for row in stage['exports']:
            source_output = stage_out / row['generated']
            assert sha(source_output) == row['expected_sha256'], (identifier, row['generated'], sha(source_output))
            dest = workspace / row['destination']
            assert not dest.exists(), ('Native output must not be pre-supplied', row['destination'])
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source_output, dest)
            exported.append(dict(path=row['destination'], sha256=sha(dest)))
        side_checks = []
        for row in stage.get('side_output_comparisons', []):
            generated = stage_out / row['generated']
            canonical = workspace / row['canonical']
            assert sha(canonical) == row['expected_sha256']
            assert load_json(generated) == load_json(canonical), ('Regenerated witness mismatch', identifier, row['generated'])
            side_checks.append(dict(path=row['canonical'], regenerated_sha256=sha(generated),
                                   frozen_sha256=sha(canonical), decoded_json_identical=True))
        record = dict(notice=NOTICE, stage=identifier, stage_source_sha256=sha(source), command=command,
                      exports=exported, side_output_comparisons=side_checks,
                      seconds=time.monotonic() - step_started, status='NATIVE_BOUNDARY_BYTE_HASH_PASS')
        save(done, record)
        records.append(record)
        print(json.dumps(dict(stage=identifier, status='PASS', seconds=record['seconds'],
                              native_sha256=exported[0]['sha256'])), flush=True)
    for row in manifest['files']:
        assert sha(workspace / row['path']) == row['sha256'], ('Source or witness mutated', row['path'])
    final = workspace / dag['final_native_path']
    assert sha(final) == dag['final_native_sha256']
    receipt = dict(notice=NOTICE, status='FULL_FROZEN_SOURCE_TO_A4E2_BUILD_ALL_NATIVE_BOUNDARIES_PASS',
        dag_sha256=sha(HERE / 'BUILD_DAG.json'), payload_manifest_sha256=sha(HERE / 'PAYLOAD_MANIFEST.json'),
        driver_sha256=sha(__file__), official_package_manifest_sha256=sha(package_manifest),
        stages=records, final_native_path=str(final), final_native_sha256=sha(final),
        immutable_payload_files=len(manifest['files']), all_sources_and_witnesses_unchanged=True,
        no_prebuilt_native_intermediates_used=True, no_searches_executed=True,
        expected_Toffolis='5845/4', T=1, rotations=34,
        second_full_chain_and_final_physical_release_proof_separate=True,
        seconds=time.monotonic() - started)
    save(workspace / 'BUILD_RECEIPT.json', receipt)
    print(json.dumps({k: v for k, v in receipt.items() if k != 'stages'}), flush=True)


if __name__ == '__main__':
    main()
