#!/usr/bin/env python3
"""Build and archive one sequential lean-v3 ceiling frontier point."""
import datetime as dt
import hashlib
import json
import os
import re
import signal
import shutil
import subprocess
import sys
import time
from pathlib import Path

W=Path('/workspaces/vqcc/dqi_frontier')
TMP=Path('/tmp/dqi_frontier')
PY='/workspaces/vqcc/venv/bin/python'
cap=int(sys.argv[1])
assert cap in (893,894,896,900,904,912,928,960)
work=W/'out/work/frontier'
work.mkdir(parents=True,exist_ok=True)
source=TMP/'lean_v3_source_variant'
build=TMP/'builds'/f'cap-{cap}'
assert not build.exists(), f'build output already exists: {build}'
build.parent.mkdir(parents=True,exist_ok=True)
candidate=W/'out/candidates'/f'lean_v3_cap{cap}'
assert not candidate.exists(), f'candidate path already exists: {candidate}'
status_path=work/f'cap{cap}_status.json'
metrics_path=work/f'cap{cap}_time.json'
log_path=work/f'cap{cap}_build.log'
started=dt.datetime.now(dt.timezone.utc)

prep=subprocess.run([PY,'-I','-B',str(W/'out/prepare_variants.py'),str(cap)],
                    cwd=W,text=True,capture_output=True)
(work/f'cap{cap}_prepare.json').write_text(prep.stdout)
if prep.returncode:
    raise SystemExit(prep.stderr or f'prepare_variants failed: {prep.returncode}')
cmd=[PY,'-I','-B',str(source/'rebuild_native.py'),'--out',str(build)]

def tree_rss(root_pid):
    parents,rss={},{}
    for entry in Path('/proc').iterdir():
        if not entry.name.isdigit(): continue
        pid=int(entry.name)
        try:
            raw=(entry/'stat').read_text()
            fields=raw[raw.rfind(')')+2:].split()
            parents[pid]=int(fields[1])
            rss[pid]=int((entry/'statm').read_text().split()[1])*os.sysconf('SC_PAGE_SIZE')
        except (OSError,ValueError,IndexError):
            pass
    members={root_pid}
    changed=True
    while changed:
        changed=False
        for pid,parent in parents.items():
            if parent in members and pid not in members:
                members.add(pid);changed=True
    return sum(rss.get(pid,0) for pid in members)

with log_path.open('w') as log:
    proc=subprocess.Popen(cmd,cwd=W,stdout=log,stderr=subprocess.STDOUT,start_new_session=True)
    peak=0;last_status=0;limit=5*1024**3;start_mono=time.monotonic()
    status={'state':'running','ceiling':cap,'started_utc':started.isoformat(),'pid':proc.pid,'command':cmd}
    status_path.write_text(json.dumps(status,indent=2)+'\n')
    while proc.poll() is None:
        rss=tree_rss(proc.pid);peak=max(peak,rss)
        elapsed=time.monotonic()-start_mono
        if rss>limit:
            os.killpg(proc.pid,signal.SIGTERM)
            status.update(state='stopped_rss_limit',peak_process_tree_rss_mib=round(peak/1024**2,2),elapsed_seconds=elapsed)
            status_path.write_text(json.dumps(status,indent=2)+'\n')
            proc.wait()
            break
        if time.monotonic()-last_status>=10:
            status.update(elapsed_seconds=round(elapsed,1),peak_process_tree_rss_mib=round(peak/1024**2,2))
            status_path.write_text(json.dumps(status,indent=2)+'\n')
            last_status=time.monotonic()
        time.sleep(0.5)
    rc=proc.returncode
    peak=max(peak,tree_rss(proc.pid))
    finished=dt.datetime.now(dt.timezone.utc)
    metrics={'ceiling':cap,'exit_code':rc,'started_utc':started.isoformat(),
             'finished_utc':finished.isoformat(),'wall_seconds':time.monotonic()-start_mono,
             'peak_process_tree_rss_bytes':peak,'peak_process_tree_rss_mib':round(peak/1024**2,2),
             'command':cmd}
metrics_path.write_text(json.dumps(metrics,indent=2)+'\n')

final=build/'dqi.kmb'
source_native=build/'source_native.kmb'
if final.is_file():
    artifact=final;pipeline='full_stage_replay'
elif source_native.is_file():
    artifact=source_native;pipeline='source_native_fallback'
else:
    status_path.write_text(json.dumps({'state':'failed_no_artifact',**metrics},indent=2)+'\n')
    raise SystemExit(f'No circuit artifact for ceiling {cap}; inspect {log_path}')

candidate.mkdir(parents=True)
(candidate/'verifications').mkdir()
shutil.copy2(artifact,candidate/'dqi.kmb')
with (candidate/'dqi.kmb').open('rb') as f:
    digest=hashlib.file_digest(f,'sha256').hexdigest()
analysis_dir=candidate/'analysis'
analysis_log=work/f'cap{cap}_analysis.log'
analyze=subprocess.run([PY,'-I','-B',str(W/'out/analyze_candidate.py'),
                        '--circuit',str(candidate/'dqi.kmb'),'--out',str(analysis_dir)],
                       cwd=W,text=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
analysis_log.write_text(analyze.stdout)
if analyze.returncode:
    status_path.write_text(json.dumps({'state':'analysis_failed','sha256':digest,**metrics},indent=2)+'\n')
    raise SystemExit(f'Analysis failed for ceiling {cap}; inspect {analysis_log}')
analysis=json.loads((analysis_dir/'analysis.json').read_text())
source_report={}
try:
    source_report=json.loads((build/'00-source/report.json').read_text())
except (OSError,json.JSONDecodeError):
    pass
pipeline_report={}
try:
    pipeline_report=json.loads((build/'report.json').read_text())
except (OSError,json.JSONDecodeError):
    pass
build_record={'pipeline_status':pipeline,'source_stage_report':source_report,
              'pipeline_report':pipeline_report,'metrics':metrics,'artifact_sha256':digest}
(candidate/'build_report.json').write_text(json.dumps(build_record,indent=2)+'\n')
pending={'status':'PENDING_OFFICIAL_VERIFICATION','sha256':digest,
         'note':'No correctness claim until official verifier evidence is added.'}
(candidate/'verifications/official_pending.json').write_text(json.dumps(pending,indent=2)+'\n')
ratio=float(analysis['cost_ratio_vs_460973'])
score_est=float(analysis['Q']**2*analysis['static_T']*1.19126/1e9)
prov=f'''# Lean-v3 Q-frontier candidate: ceiling {cap}

- Source copy: {source}; original staged bundle was not modified.
- Retuned source --ceiling and --flag-mbu-ceiling to {cap}.
- Rebased active width-sensitive hard-coded selector/budget constants 889, 891, 892, and 900 to {cap}, following the source's Q900 choice pattern.
- Build pipeline: {pipeline}; variants skip baseline hash pins after altered width selection, while retaining packet integrity and register-schema checks at each emitted boundary.
- Wall time: {metrics['wall_seconds']:.1f} s; peak sampled process-tree RSS: {metrics['peak_process_tree_rss_mib']:.2f} MiB.
- Artifact SHA-256: {digest}.
- Q={analysis['Q']}, static T={analysis['static_T']}, requested static ratio={ratio:.6f}; reference-R score estimate={score_est:.3f} G.
- INFO_TAG section counts: {json.dumps(analysis['section_static_T'],sort_keys=True)}.
- Official verification: pending; see verifications/official_pending.json.
- Source stage static T/Q: {source_report.get('static_T','unavailable')}/{source_report.get('Q','unavailable')}.
'''
(candidate/'PROVENANCE.md').write_text(prov)

summary={'ceiling':cap,'candidate':str(candidate),'artifact_sha256':digest,
         'pipeline':pipeline,'Q':analysis['Q'],'static_T':analysis['static_T'],
         'cost_ratio_vs_460973':ratio,'section_static_T':analysis['section_static_T'],
         'build_wall_seconds':metrics['wall_seconds'],'peak_process_tree_rss_mib':metrics['peak_process_tree_rss_mib'],
         'source_stage_Q':source_report.get('Q'),'source_stage_T':source_report.get('static_T'),
         'pipeline_exit_code':rc}
summary_path=work/'summary.json'
rows=[]
if summary_path.exists():
    rows=json.loads(summary_path.read_text())
rows.append(summary)
summary_path.write_text(json.dumps(rows,indent=2)+'\n')

report_path=W/'out/REPORT.md'
report=report_path.read_text()
log_section=f"\n| {cap} | {candidate.relative_to(W)}/dqi.kmb | {analysis['Q']} | {analysis['static_T']:,} | {ratio:.6f} | {metrics['wall_seconds']:.1f} s | {metrics['peak_process_tree_rss_mib']:.0f} MiB |\n"
anchor='## Negative results\n'
if '### Frontier run log' not in report:
    report=report.replace(anchor,'### Frontier run log\n\n| Ceiling | Candidate | Q | Static T | Ratio | Wall | Peak RAM |\n|---:|---|---:|---:|---:|---:|---:|\n'+log_section+'\n'+anchor)
else:
    report=report.replace(anchor,log_section+'\n'+anchor)
if cap>892 and ratio<1:
    alert=(f"LEAD ALERT: ceiling {cap} produced Q={analysis['Q']}, static T={analysis['static_T']:,}, "
           f"ratio {ratio:.6f} vs Q=892/T=460,973. Grade: static estimate; official verifier pending.\n")
    if 'LEAD ALERT:' not in report:
        report=report.replace('\n## Executive summary\n','\n'+alert+'\n## Executive summary\n',1)
    current=re.search(r'^CANDIDATE READY:.*$',report,re.M)
    if current:
        old_ratio=re.search(r'cost ratio ([0-9.]+)',current.group(0))
        if old_ratio and ratio<float(old_ratio.group(1)):
            report=report.replace(current.group(0),
              f"CANDIDATE READY: {candidate.relative_to(W)}/dqi.kmb cost ratio {ratio:.6f} (Q²T {analysis['Q']**2*analysis['static_T']/1e9:.3f} G; score estimate {score_est:.3f} G at reference R)")
report_path.write_text(report)
status_path.write_text(json.dumps({'state':'candidate_ready',**summary},indent=2)+'\n')
print(json.dumps(summary,indent=2),flush=True)
