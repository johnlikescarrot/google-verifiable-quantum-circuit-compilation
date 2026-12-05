from pathlib import Path
import shutil,json
src=Path('/home/user/work/bundle/dqi_release_source/datasets/qcc-dqi-nonempty-projective-lean-source-v3')
dst=Path('/home/user/work/out/experiments/source889')
shutil.copytree(src,dst,ignore=shutil.ignore_patterns('__pycache__'))
p=dst/'SOURCE_ARGS.json'; a=json.loads(p.read_text())
for k in ('--ceiling','--flag-mbu-ceiling'):
 i=a.index(k)+1; assert a[i]=='891'; a[i]='889'
p.write_text(json.dumps(a,indent=2)+'\n')
p=dst/'rebuild_native.py'; s=p.read_text(); s=s.replace("    assert actual==set(m['files'])", "    # Modified experiment: manifest describes original source.")
s=s.replace("    for n,h in m['files'].items():assert sha(HERE/n)==h,n", "    # Modified experiment: manifest hashes describe original source.")
s=s.replace("current=native/'dqi.kmb';assert sha(current)==m['source_native_sha256']", "current=native/'dqi.kmb'")
s=s.replace("        assert sha(new)==pin", "        pin=sha(new)")
s=s.replace('assert c.num_qubits==m["Q"];del c','print("stage Q",tag,c.num_qubits,flush=True);del c')
s=s.replace("    assert sha(current)==m['expected_circuit_sha256'];os.link(current,out/'dqi.kmb')", "    os.link(current,out/'dqi.kmb')")
s=s.replace("status='ISOLATED_SOURCE_AND_PINNED_NEW_PLANS_BYTE_EXACT_PASS'", "status='EXPERIMENTAL_UNVERIFIED_REPLAY'").replace('every_native_boundary_exact=True','every_native_boundary_exact=False')
p.write_text(s)
print(dst)
