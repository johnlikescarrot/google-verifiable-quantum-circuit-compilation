"""Load, validate, rebuild and export the Verified Circuit Optimization Atlas.
SPDX-License-Identifier: Apache-2.0
"""
import hashlib,json,math,shutil,sys,zipfile
from pathlib import Path

def sha(path):
    with Path(path).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()

def load_manifest(root):
    root=Path(root);m=json.loads((root/'atlas_manifest.json').read_text())
    if m['schema_version']!='1.0.0':raise ValueError('Unsupported atlas schema')
    return m

def verify_integrity(root):
    root=Path(root);m=load_manifest(root)
    for name,item in m['files'].items():
        p=root/name
        if not p.is_file():raise FileNotFoundError(f'Incomplete atlas: {name}')
        if p.stat().st_size!=item['bytes'] or sha(p)!=item['sha256']:
            raise ValueError(f'Atlas checksum mismatch: {name}')
    return dict(status='PASS',files=len(m['files']),bytes=sum(v['bytes'] for v in m['files'].values()))

def attach_competition(root):
    p=Path(root);sys.path[:0]=[str(p/'kickmix'),str(p/'verifiers')]
    import kickmix as km
    if not (p/'verifiers/invsqrt/verify_submission_invsqrt.py').exists():
        raise FileNotFoundError('Official competition dataset is required')
    return km

def dependency_fingerprint(competition):
    import kickmix as km
    root=Path(competition);h=hashlib.sha256()
    for p in sorted((root/'verifiers').rglob('*.py')):
        h.update(str(p.relative_to(root)).encode());h.update(p.read_bytes())
    p=root/'kickmix/kickmix.so'
    h.update(sha(p if p.exists() else km.__file__).encode())
    return h.hexdigest()

def check_oracle(root, *, full=True):
    import numpy as np
    from atlas_data import fusion_oracle
    root=Path(root)
    with np.load(root/'fusion/selected_coefficients.npz',allow_pickle=False) as z:
        coeff=z['table'];config=z['config'].tolist();drop=z['drop'].tolist()
    name='all_inputs.npz' if full else 'boundary_cases.npz'
    with np.load(root/'fusion'/name,allow_pickle=False) as z:
        saved={k:z[k] for k in z.files}
    N=len(saved['x']);worst=0.;margin=(1<<64)-1
    for start in range(0,N,65536):
        xs=saved['x'][start:start+65536]
        actual=fusion_oracle(xs,coeff,config,drop)
        for k,a in actual.items():
            assert np.array_equal(a,saved[k][start:start+len(xs)]),f'Oracle mismatch: {k}'
        err=np.abs((actual['selected_phase_units']-actual['reference_phase_units']).view(np.int64)).astype(np.uint64)
        tol=actual['tolerance_units'];assert (err<tol).all()
        worst=max(worst,float((err/tol).max()));margin=min(margin,int((tol-err).min()))
    return dict(status='PASS',rows=N,worst_error_over_tolerance=worst,minimum_margin_units=margin)

def rebuild_selected(root,destination, *, decoder=False):
    """Regenerate changed arithmetic/ANGLE circuits; optionally rerun decoder pass."""
    import numpy as np
    import kickmix as km
    import compact_horner as H
    from memory_schedule import build_split_circuit,folded_gadd
    from banked_angles import batch_deltas,build_qroam2
    root=Path(root);dest=Path(destination);dest.mkdir(parents=True,exist_ok=True)
    with np.load(root/'fusion/selected_coefficients.npz',allow_pickle=False) as z:
        cfg=H.Cfg(*z['config'].tolist(),tuple(z['drop'].tolist()))
        tabs={(e,a):tuple(map(int,z['table'][128*e+a])) for e in(0,1) for a in range(128)}
        lay=H.layout(cfg,tabs,LB=int(z['LB']),S=int(z['S']))
    c=build_split_circuit(cfg,tabs,lay,adder=folded_gadd,borrow_top=True)
    c.to_file(dest/'invsqrt.kmb',format='kmb')
    folder=dest/'dfthcsos';folder.mkdir(exist_ok=True)
    with np.load(root/'selected/dfthcsos/submission.npz',allow_pickle=False) as z:words=z['angle_words']
    for k,delta in enumerate(batch_deltas(words,5)):
        c=build_qroam2(delta,10);assert c.num_qubits<=128
        c.to_file(folder/f'angle_k_{k}.kmb',format='kmb')
    shutil.copyfile(root/'selected/dfthcsos/submission.npz',folder/'submission.npz')
    if decoder:
        from exact_compile import compile_kmx
        a=dest/'decoder_source.kmx';b=dest/'decoder_exact.kmx'
        km.Circuit.from_file(root/'source/decoder_input.kmb').to_file(a,format='kmx')
        compile_kmx(a,b,progress_every=5000000)
        km.Circuit.from_file(b,format='kmx').to_file(dest/'dqi.kmb',format='kmb')
        a.unlink();b.unlink()
    else:shutil.copyfile(root/'selected/dqi.kmb',dest/'dqi.kmb')
    expected=load_manifest(root)['selected_files']
    assert {n:sha(dest/n) for n in expected}==expected,'Regeneration differed; a fresh full check is required before use'
    return dict(status='PASS',files=len(expected),decoder_regenerated=decoder)

def validate_selected(root,competition, *, force_full=False,workers=2,oracle=True):
    import numpy as np
    km=attach_competition(competition)
    from validation import branch_check,angle_xor_check
    from dqi_stream_verify import stream_verify
    from invsqrt import verify_submission_invsqrt as IV
    from dfthcsos import verify as C
    root=Path(root);m=load_manifest(root);integrity=verify_integrity(root)
    selected=root/'selected';fingerprint=dependency_fingerprint(competition)
    reference_matches=all((Path(competition)/n).is_file() and sha(Path(competition)/n)==digest
                          for n,digest in m['official_reference_assets'].items())
    use_recorded=not force_full and fingerprint==m['dependency_fingerprint'] and reference_matches
    reports={};fresh={}
    if oracle:fresh['full_integer_oracle']=check_oracle(root,full=True)
    c=km.Circuit.from_file(selected/'invsqrt.kmb');fresh['fusion_branches']=branch_check(c,32768)
    reports['invsqrt']=(json.loads((root/'verification/fusion_full_report.json').read_text())
        if use_recorded else IV.verify(c,IV.ProblemSpecInvSqrt.for_n_p(10),salt='atlas-full-v1',max_workers=workers))
    del c
    c=km.Circuit.from_file(selected/'dqi.kmb')
    fresh['decoder_smoke']=stream_verify(c,selected/'dqi.kmb',num_shots=2048,
                                        salt='atlas-independent-smoke-v1',progress=0)
    reports['dqi']=(json.loads((root/'verification/dqi_full_report.json').read_text())
        if use_recorded else stream_verify(c,selected/'dqi.kmb',salt='atlas-full-v1'))
    del c
    with np.load(selected/'dfthcsos/submission.npz',allow_pickle=False) as z:
        words=z['angle_words'];edges=z['tree_edges']
    cs=[km.Circuit.from_file(selected/f'dfthcsos/angle_k_{i}.kmb') for i in range(15)]
    fresh['arbitrary_target_lookup']=angle_xor_check(cs,words,5,10)
    # This reloads and checks the official scientific reference and fixed shifts.
    metrics=C.evaluate_words(C.load_inputs(selected/'dfthcsos/submission.npz'),words,edges,10)
    assert C.passes_accuracy(metrics)
    reports['dfthcsos']=(json.loads((root/'verification/chemistry_full_report.json').read_text())
        if use_recorded else C.verify(selected/'dfthcsos',salt='atlas-full-v1',shots_per_address=64))
    assert math.isclose(metrics['lambda_eff'],reports['dfthcsos']['lambda_eff'],rel_tol=1e-12)
    for task,shots in [('invsqrt',200540928),('dqi',102400),('dfthcsos',254464)]:
        r=reports[task];assert r['status']=='PASS' and r['verified_shots']==shots
        r['verification_mode']=('Recorded complete check: exact file and dependency hashes match; fresh checks repeated.'
                                if use_recorded else 'Fresh complete check in this run.')
    assert reports['dfthcsos']['resources']['angles_within_cap']
    # The immutable selected file hashes also match the original complete-check records.
    known=json.loads((root/'code/known_checks.json').read_text())
    for task in ['invsqrt','dqi','dfthcsos']:
        assert all(sha(selected/n)==digest for n,digest in known[task]['files'].items())
    return dict(status='PASS',integrity=integrity,fresh_checks=fresh,task_reports=reports,
                dependency_fingerprint=fingerprint,selected_files=m['selected_files'])

def export_submission(root,out,validation):
    root=Path(root);out=Path(out);out.mkdir(parents=True,exist_ok=True)
    assert validation['status']=='PASS'
    names=sorted(validation['selected_files']);assert len(names)==18
    archive=out/'submission.zip';pending=out/'submission.zip.pending'
    with zipfile.ZipFile(pending,'w',zipfile.ZIP_DEFLATED,compresslevel=1) as z:
        for n in names:
            p=root/'selected'/n;assert sha(p)==validation['selected_files'][n]
            z.write(p,n)
    with zipfile.ZipFile(pending) as z:
        assert z.testzip() is None and sorted(z.namelist())==names
        for n in names:
            with z.open(n) as f:assert hashlib.file_digest(f,'sha256').hexdigest()==validation['selected_files'][n]
    pending.replace(archive)
    scores=validation['task_reports'];base=dict(invsqrt=175203.331,dqi=2298006237919.148,dfthcsos=2516242481.4850717)
    projection=5.51910*math.prod(base[t]/scores[t]['score'] for t in base)**(1/3)
    report=dict(**validation,user_reported_baseline_lb=5.51910,new_confirmed_lb=None,
        local_projection=projection,archive_bytes=archive.stat().st_size,archive_sha256=sha(archive),
        scope='Reproduces the V5 portfolio from this dataset; no extra leaderboard gain is claimed.')
    (out/'atlas_validation_report.json').write_text(json.dumps(report,indent=2,default=lambda x:x.item()))
    shutil.copyfile(root/'licenses/APACHE-2.0.txt',out/'LICENSE')
    shutil.copyfile(root/'licenses/UPSTREAM_NOTICE.txt',out/'NOTICE')
    print('READY:',archive,'\nLocal projection only:',projection,flush=True)
    return report
