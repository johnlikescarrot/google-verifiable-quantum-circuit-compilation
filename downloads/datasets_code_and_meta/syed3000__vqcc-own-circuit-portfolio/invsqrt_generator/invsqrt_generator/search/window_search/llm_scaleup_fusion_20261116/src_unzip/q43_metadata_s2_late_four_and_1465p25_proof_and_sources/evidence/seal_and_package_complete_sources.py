# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0.
# Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro,
# Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science
# supporting the research.
"""Seal two complete source rebuilds and archive their full proof/source pair."""
from pathlib import Path
from fractions import Fraction
import hashlib
import json
import shutil
import zipfile
from map_incumbent_width import BASE, NOTICE, sha

WORKS=[BASE/'agents/paid_helper/a4e2_portable_test_v1',BASE/'root/a4e2_full_chain_second_v1']

def save(p,o): p.write_text(json.dumps(o,indent=2)+'\n')

def main():
    for variant,cost,label in [('late_four','5861/4','1465p25')]:
        source=BASE/f'root/q43_s2_{variant}_and_complete_release_sources_v1'
        cfg=json.loads((source/'RELEASE.json').read_text())
        acceptance_path=BASE/f'root/Q43_S2_{variant.upper()}_AND_NATIVE_QUALIFICATION_ROOT_ACCEPTANCE.json'
        acceptance=json.loads(acceptance_path.read_text())
        packaged_path=BASE/f'root/Q43_S2_{variant.upper()}_AND_RELEASE_PACKAGE_RECEIPT.json'
        packaged=json.loads(packaged_path.read_text())
        proofdir=BASE/f'root/q43_s2_{variant}_and_physical_proof_v1'
        original_proof=json.loads((proofdir/'proof.json').read_text())
        assert cfg['expected_Toffolis']==cost==acceptance['measured_expected_Toffolis']
        assert cfg['circuit_sha256']==acceptance['circuit_sha256']==packaged['circuit_sha256']
        assert packaged['unchanged_files']==packaged['unchanged_compressed_local_records']==17
        parent_records=[];extensions=[];proof_records=[]
        for i,work in enumerate(WORKS):
            parent_path=work/'BUILD_RECEIPT.json'; parent=json.loads(parent_path.read_text())
            assert len(parent['stages'])==30 and parent['all_sources_and_witnesses_unchanged']
            assert parent['no_prebuilt_native_intermediates_used'] and parent['no_searches_executed']
            for st in parent['stages']:
                assert st['status']=='NATIVE_BOUNDARY_BYTE_HASH_PASS'
                for row in st['exports']:assert sha(work/row['path'])==row['sha256']
            if i:
                assert [[s['stage'],s['stage_source_sha256'],s['exports']] for s in parent['stages']]==parent_records[0]['boundaries']
            parent_records.append(dict(build=i+1,receipt_sha256=sha(parent_path),
                seconds=parent['seconds'],native_sha256=parent['final_native_sha256'],
                boundaries=[[s['stage'],s['stage_source_sha256'],s['exports']] for s in parent['stages']]))
            release=work/'_release'/variant
            er=release/'COMPLETE_SOURCE_REBUILD_RECEIPT.json'; record=json.loads(er.read_text())
            assert record['all_30_parent_boundaries_rebuilt_and_checked']
            assert record['all_sources_unchanged'] and record['no_prebuilt_native_intermediate_inputs']
            assert record['parent_build_receipt_sha256']==sha(parent_path)
            assert record['source_manifest_sha256']==sha(source/'SOURCE_MANIFEST.json')
            assert record['driver_sha256']==sha(source/'reproduce.py')
            assert len(record['comparisons'])==9
            for row in cfg['expected_outputs']:
                p=release/row['path']; assert sha(p)==row['sha256']
                if i:assert p.read_bytes()==(WORKS[0]/'_release'/variant/row['path']).read_bytes()
            extensions.append(dict(build=i+1,receipt_sha256=sha(er),extension_seconds=record['extension_seconds']))
            if record['complete_proof']:
                pp=release/record['complete_proof']['path']; proof=json.loads(pp.read_text())
                assert sha(pp)==record['complete_proof']['sha256']
                assert proof['qualified'] and proof['whole_official_domain']
                assert proof['proved_inputs']==3133452 and proof['every_HMR_transcript_proved']
                for field in ['scratch_zero','original_input_register_restored','all_resets_provably_zero',
                              'all_phase_checks_enabled','phase_exactly_matches_declared_new_integer_model',
                              'independent_angle_fit_full_digest_matched']:
                    assert proof[field] is True
                assert proof['Q']==43 and proof['official_salt_panels_run']==0 and proof['no_submission']
                assert proof['exact_native_expectation']['mean']==dict(toffoli_like=cost,T='1',generic_rotations='34')
                for field in ['circuit_sha256','accuracy','phase_units50_sha256','angles_units50','table_sha256','fit_sha256']:
                    assert proof[field]==original_proof[field],field
                proof_records.append(dict(build=i+1,proof_sha256=sha(pp),proved_inputs=3133452,
                    every_HMR_transcript_proved=True,all_phase_checks_enabled=True))
        assert len(proof_records)==1
        result=dict(notice=NOTICE,
            status='QUALIFIED_Q43_COMPLETE_FROZEN_SOURCE_TWO_BUILD_GATE_AND_UNCHANGED_PROOF_PASS',
            variant=variant,Q=43,measured_expected_Toffolis=cost,measured_T=1,measured_rotations=34,
            circuit_sha256=cfg['circuit_sha256'],physical_native_sha256=cfg['physical_native_sha256'],
            full_source_builds=2,parent_stages_per_build=30,
            complete_source_payload_files=277,frozen_original_combined_source_files=203,
            no_prebuilt_native_intermediate_inputs=True,
            fixed_window1114_literal_source_fragment_is_not_a_prebuilt_intermediate=True,
            all_source_bytes_and_fixed_witnesses_unchanged=True,
            all_30_native_boundaries_equal_between_fresh_builds=True,
            all_nine_final_artifacts_byte_identical_between_builds=True,
            rebuilt_unchanged_full_proofs=proof_records,
            original_full_proof_sha256=sha(proofdir/'proof.json'),
            original_root_acceptance_sha256=sha(acceptance_path),
            old_parent_source_chain_pending_flag_superseded=True,
            unchanged_accuracy=acceptance['unchanged_accuracy'],
            unchanged_phase_digest=acceptance['unchanged_phase_digest'],
            modelled_rotation_plus_T_charge=acceptance['modelled_rotation_plus_T_charge'],
            modelled_Q43_score=acceptance['modelled_Q43_score'],
            modelled_score_decrease_from_Q44=acceptance['modelled_score_decrease'],
            source_manifest_sha256=sha(source/'SOURCE_MANIFEST.json'),
            parent_builds=parent_records,extensions=extensions,
            release_zip_sha256=packaged['sha256'],other_release_files_unchanged=17,
            root_sealer_source_sha256=sha(Path(__file__)),no_panels=True,no_submission=True)
        acceptance2=BASE/f'root/Q43_S2_{variant.upper()}_AND_COMPLETE_SOURCE_BUILD_ROOT_ACCEPTANCE.json'
        save(acceptance2,result)
        evidence=source/'evidence';evidence.mkdir(exist_ok=False)
        paths=[(acceptance2,'COMPLETE_SOURCE_BUILD_ROOT_ACCEPTANCE.json'),
               (acceptance_path,'NATIVE_QUALIFICATION_ROOT_ACCEPTANCE.json'),
               (packaged_path,'RELEASE_PACKAGE_RECEIPT.json'),
               (proofdir/'proof.json','QUALIFIED_PROOF.json'),
               (proofdir/'ROOT_PROOF_RECEIPT.json','QUALIFIED_PROOF_DRIVER_RECEIPT.json'),
               (BASE/f'root/S2_{variant.upper()}_AND_WITNESS_ROOT_ACCEPTANCE.json','WITNESS_ROOT_ACCEPTANCE.json'),
               (BASE/f'root/audit_s2_{variant}_and_witness.py','audit_witness.py'),
               (Path(__file__),'seal_and_package_complete_sources.py')]
        for i,work in enumerate(WORKS):
            paths += [(work/'BUILD_RECEIPT.json',f'COMPLETE_PARENT_BUILD_{i+1}.json'),
                      (work/'_release'/variant/'COMPLETE_SOURCE_REBUILD_RECEIPT.json',f'COMPLETE_RELEASE_BUILD_{i+1}.json')]
            if (work/'_release'/variant/'proof/proof.json').exists():
                paths.append((work/'_release'/variant/'proof/proof.json','PORTABLE_REPRODUCED_PROOF.json'))
        logical=BASE/f'agents/temporal_merges/q43_metadata_s2_{variant}_and_native_v1'
        for name in ['VALUE_WITNESS.json','NATIVE_GATE_PLAN.json','OPERATION_MAP.json.gz','EMISSION_RECEIPT.json','REPORT.json']:
            paths.append((logical/name,'logical_'+name))
        physical=BASE/f'root/q43_s2_{variant}_and_physical_first_v1'
        for name in ['PHYSICAL_ALLOCATION.json.gz','SOURCE_ALL_INPUT_ALL_HMR_OCCUPANCY.json.gz','REPORT.json']:
            paths.append((physical/name,'physical_'+name))
        for p,name in paths:shutil.copyfile(p,evidence/name)
        release=source/'release';release.mkdir()
        shutil.copyfile(proofdir/'candidate.kmb',release/'invsqrt.kmb')
        shutil.copyfile(physical/'candidate_text.kmx',release/'candidate_text.kmx')
        readme=f'''{NOTICE}

QUALIFIED Q43 METADATA S2 {variant.upper()}-AND RELEASE

This is the complete proof-and-sources companion to
{Path(packaged['local_path']).name}
Submission ZIP SHA-256: {packaged['sha256']}
Circuit SHA-256: {cfg['circuit_sha256']}

Measured exactly: Q=43, expected Toffolis={cost}={float(Fraction(cost))},
one T gate, 34 generic rotations. Every one of 3,133,452 legal original
inputs and every independent HMR outcome is covered by the unchanged
complete prover. All scratch is zero and the original input register is
restored. The fractional angles, complete phase digest and exact worst
error margin are unchanged from the qualified Q44 incumbent.

Modelled with the official formula and the unchanged proved error margin:
rotation plus T charge={acceptance['modelled_rotation_plus_T_charge']},
Q43 fusion cost={acceptance['modelled_Q43_score']}, compared with
{acceptance['modelled_incumbent_score']} for Q44 at1428.5625.
No salt panels were run and no submission was made.

Reproduction
------------
Requirements: Python3.13, NumPy, and the authenticated official pkg from
vqcc_pro_package_20261113.zip. The parent driver verifies pkg/SHA256SUMS.
PROMPT.md is not used. No historical checkpoints or omitted research
caches are needed. See parent_build/BUILD_GUIDE.txt for the one checked
historical runtime compatibility symlink used by an unchanged source.

Run from this directory, substituting your real package and new paths:

python3.13 -B reproduce.py --package /path/to/pkg --workspace /fresh/build-one
python3.13 -B reproduce.py --package /path/to/pkg --workspace /fresh/build-two --rebuild-only

The first command performs the entire source build and unchanged proof.
The second independently repeats every source stage, literal emission,
complete physical allocation and native compilation for the byte-rebuild
gate. It intentionally does not claim a new proof. Compare the two
_release/{variant}/compiled/candidate.kmb files; both must have the circuit
hash above. --extend-completed-parent is a recorded diagnostic continuation
option only: it checks all30 immutable parent boundaries before extending.

Included sources and evidence
-----------------------------
parent_build/: all277 owned sources/fixed witnesses, including the203
unchanged original combined-release source files; full30-stage build DAG;
portable driver. The small window1114_replacement.kmx is a frozen literal
source fragment. No complete native intermediate is a build input.
extra_sources/: the fixed metadata emitter, literal witness construction,
whole-domain physical allocator and unchanged full-prover invocation.
RELEASE.json and SOURCE_MANIFEST.json bind all build inputs and all nine
expected final outputs. All sources remained byte-identical throughout.
evidence/: both complete fresh parent builds, both final release builds,
the original full proof and an unchanged full proof from the portable
reproduction path, root acceptance, literal factor/phase witness and
all-input/all-HMR physical allocation. The original acceptance's historical
parent-source-freezing flag is superseded by COMPLETE_SOURCE_BUILD_ROOT_ACCEPTANCE.
release/: the qualified changed circuit and native text, for review only;
neither is consumed as an input by the reproduction driver.

The 18-file submission ZIP leaves the other17 files unchanged. Its exact
payload hashes and preservation of their compressed records are included
in evidence/RELEASE_PACKAGE_RECEIPT.json. This proof/source archive omits
those unchanged large payloads, keeping the durable research bundle small.
'''
        (source/'README.txt').write_text(readme)
        payloads=[p for p in sorted(source.rglob('*')) if p.is_file()]
        manifest=[dict(path=str(p.relative_to(source)),bytes=p.stat().st_size,sha256=sha(p)) for p in payloads]
        save(source/'MANIFEST.json',dict(notice=NOTICE,status='COMPLETE_QUALIFIED_RELEASE_PROOF_AND_SOURCES',files=manifest))
        payloads.append(source/'MANIFEST.json');payloads.sort()
        (source/'SHA256SUMS').write_text(''.join(f'{sha(p)}  {p.relative_to(source)}\n' for p in payloads))
        payloads.append(source/'SHA256SUMS');payloads.sort()
        out=BASE/f'deliverables/vqcc_fusion_q43_metadata_s2_{variant}_and_{label}_proof_and_sources_20261116.zip'
        assert not out.exists()
        prefix=f'q43_metadata_s2_{variant}_and_{label}_proof_and_sources'
        with zipfile.ZipFile(out,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=9) as z:
            for p in payloads:
                info=zipfile.ZipInfo(prefix+'/'+str(p.relative_to(source)),(2026,11,16,0,0,0))
                info.external_attr=0o100644<<16;info.compress_type=zipfile.ZIP_DEFLATED
                z.writestr(info,p.read_bytes(),compress_type=zipfile.ZIP_DEFLATED,compresslevel=9)
        with zipfile.ZipFile(out) as z:
            assert z.testzip() is None and len(z.namelist())==len(payloads)
            for p in payloads:assert hashlib.sha256(z.read(prefix+'/'+str(p.relative_to(source)))).hexdigest()==sha(p)
        receipt=dict(notice=NOTICE,status='COMPLETE_Q43_PROOF_AND_SOURCES_ARCHIVE_VERIFIED',
            variant=variant,local_path=str(out),bytes=out.stat().st_size,sha256=sha(out),files=len(payloads),
            circuit_sha256=cfg['circuit_sha256'],Q=43,measured_expected_Toffolis=cost,
            complete_fresh_source_builds=2,unchanged_full_domain_all_HMR_proof=True,
            source_gate_acceptance_sha256=sha(acceptance2),source_manifest_sha256=sha(source/'SOURCE_MANIFEST.json'),
            no_panels=True,no_submission=True)
        save(BASE/f'root/Q43_S2_{variant.upper()}_AND_PROOF_SOURCES_PACKAGE_RECEIPT.json',receipt)
        print(json.dumps(receipt),flush=True)

if __name__=='__main__':main()
