"""Source plus pinned-plan replay; no compiled teacher is an input."""
import argparse, hashlib, importlib.util, json, os, subprocess, sys, time
from pathlib import Path
HERE=Path(__file__).resolve().parent
def sha(p):
    with Path(p).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def main():
    p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);a=p.parse_args()
    out=a.out.resolve();assert not out.exists() and not out.is_relative_to(HERE)
    m=json.loads((HERE/'MANIFEST.json').read_text())
    actual={p.relative_to(HERE).as_posix()for p in HERE.rglob('*')if p.is_file()and'__pycache__'not in p.parts and p!=HERE/'MANIFEST.json'}
    assert actual==set(m['files'])
    for n,h in m['files'].items():assert sha(HERE/n)==h,n
    assert not list(HERE.rglob('*.kmb')) and not list(HERE.rglob('*.kmx'))
    out.mkdir();(out/'logs').mkdir();started=time.monotonic();receipts=[]
    db=HERE/'parent';base=db/'parent/parent/parent'
    paths=[HERE/'tools',base/'tools',db/'parent/parent/tools',db/'parent/tools',db/'tools']
    env=os.environ.copy();env.update(PYTHONDONTWRITEBYTECODE='1',OMP_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1',NUMBA_CACHE_DIR=str(out/'numba-cache'))
    bootstrap="import runpy,sys;sys.path[:0]=sys.argv.pop(1).split('|');runpy.run_path(sys.argv.pop(1),run_name='__main__')"
    def run(tag,script,args,source_build=False):
        if source_build:
            boot="import importlib.util,sys;from pathlib import Path;sys.path[:0]=sys.argv.pop(1).split('|');s=importlib.util.spec_from_file_location('own_group3_build',sys.argv.pop(1));m=importlib.util.module_from_spec(s);s.loader.exec_module(m);m.ROOT=Path(sys.argv.pop(1));m.main()"
            cmd=[sys.executable,'-I','-B','-X','utf8','-c',boot,'|'.join(map(str,paths)),str(script),str(HERE),*map(str,args)]
        else:cmd=[sys.executable,'-I','-B','-X','utf8','-c',bootstrap,'|'.join(map(str,paths)),str(script),*map(str,args)]
        t=time.monotonic();print(json.dumps(dict(stage=tag,elapsed=t-started)),flush=True)
        with(out/'logs'/f'{tag}.stdout.log').open('w',encoding='utf-8')as so,(out/'logs'/f'{tag}.stderr.log').open('w',encoding='utf-8')as se:
            r=subprocess.run(cmd,cwd=out,env=env,stdout=so,stderr=se)
        assert r.returncode==0,(tag,str(out/'logs'/f'{tag}.stderr.log'))
        receipts.append(dict(stage=tag,script_sha256=sha(script),seconds=time.monotonic()-t))
    native=out/'00-source'
    source_args=json.loads((HERE/'SOURCE_ARGS.json').read_text())
    run('00-source',HERE/'tools/q26_transfer_build.py',['--packet',base/'packet','--repair-bank',base/'repair',*source_args,'--phase3-proof',HERE/'proofs/phase3_unit.json','--out',native],True)
    current=native/'dqi.kmb';assert sha(current)==m['source_native_sha256']
    stages=[
        ('00-retention',base/'tools/continuation_retention_emit.py','proposals'),
        ('01-clifford',base/'tools/peak900_clifford_emit.py','proposals'),
        ('02-chain',db/'parent/parent/tools/dqi_chain_cache_emit_v4.py','plan'),
        ('03-live',db/'parent/tools/dqi_live_product_emit.py','scan'),
        ('04-conditional',db/'parent/tools/dqi_chain_cache_emit_v4.py','plan'),
        ('05-gl2',db/'tools/dqi_chain_route_emit.py','plan'),
    ]
    removed=[]
    def remove_exact(p,h):
        p=p.resolve(strict=True);assert p.is_relative_to(out)and p.suffix=='.kmb'and sha(p)==h
        removed.append(dict(path=str(p),sha256=h,bytes=p.stat().st_size));p.unlink()
    for tag,script,kind in stages:
        folder=out/(tag+'-native');plan=HERE/'plans'/tag
        args=['--input',current,'--out',folder]
        if kind=='proposals':args+=['--proposals',plan/'proposals.npy']
        elif kind=='scan':args+=['--scan',plan]
        else:args+=['--plan',plan/'report.json']
        if tag=='01-clifford':args+=['--unit-proof',base/'proofs/clifford_unit.json']
        run(tag,script,args);new=folder/'dqi.kmb';pin=m['stage_native_sha256'][tag]
        assert sha(new)==pin
        import kickmix as km
        c=km.Circuit.from_file(str(new),format='kmb');assert c.num_qubits==m["Q"];del c
        # These files are generated in this invocation; preserve reports/plans.
        if(folder/'canonical_roundtrip.kmb').exists():remove_exact(folder/'canonical_roundtrip.kmb',pin)
        remove_exact(current,sha(current));current=new
    assert sha(current)==m['expected_circuit_sha256'];os.link(current,out/'dqi.kmb')
    r=dict(status='ISOLATED_SOURCE_AND_PINNED_NEW_PLANS_BYTE_EXACT_PASS',sha256=sha(out/'dqi.kmb'),source_manifest_sha256=sha(HERE/'MANIFEST.json'),source_only=True,native_inputs=False,optimizer_search_replayed=False,every_native_boundary_exact=True,removed_generated_scratch=removed,receipts=receipts,seconds=time.monotonic()-started,universal_correctness_proven=False)
    (out/'report.json').write_text(json.dumps(r,indent=2)+'\n');print(json.dumps({k:v for k,v in r.items()if k not in('removed_generated_scratch','receipts')}),flush=True)
if __name__=='__main__':main()
