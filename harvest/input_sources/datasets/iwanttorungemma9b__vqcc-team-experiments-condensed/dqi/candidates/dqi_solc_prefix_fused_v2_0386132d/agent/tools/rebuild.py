"""Authenticated fourteen-core splice on the saved cd71 DQI candidate.

Run from a prepared candidate tools directory, with adjacent ../proofs/groups.
No saved file is overwritten. All bytes outside authenticated old cores are
copied directly from the native base export, including the pole tails.
"""
import argparse
import datetime
import hashlib
import json
import time
from pathlib import Path
import kickmix as km

HERE=Path(__file__).resolve().parent
BASE_SHA='cd71c4822aa090ad859a826acd0d289e699f631d4c55f6337036cccce90fa671'

def sha(p):
    with Path(p).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--base',type=Path,required=True)
    parser.add_argument('--out',type=Path,required=True);parser.add_argument('--work',type=Path,required=True)
    parser.add_argument('--base-kmx',type=Path);args=parser.parse_args()
    assert not args.out.exists() and not args.work.exists()
    assert sha(args.base)==BASE_SHA
    args.work.mkdir(parents=True);started=time.time()
    base=args.base_kmx or args.work/'base.kmx';patched=args.work/'patched.kmx'
    if args.base_kmx is None:
        c=km.Circuit.from_file(args.base);c.to_file(base,format='kmx');del c
    print('BASE_EXPORTED',flush=True)
    groups=HERE.parent/'proofs/groups';receipts=[];cursor=1
    with base.open('rb') as source,patched.open('wb') as dest:
        for gid in range(1,15):
            d=groups/f'g{gid:02d}';f=json.loads((d/'interface.json').read_text())
            m=json.loads((d/'manifest.json').read_text());cert=json.loads((d/'COMPOSITION_CERTIFICATE.json').read_text())
            assert cert['status']=='ALL_U_PREFIX_AND_ALL_NONLINEAR_SUFFIX_GATES_CERTIFIED'
            assert cert['core_sha256']==m['core_sha256']==sha(d/'core.kmx')
            while cursor<f['core_start']:
                line=source.readline();assert line;dest.write(line);cursor+=1
            old=[]
            while cursor<f['core_end']:
                line=source.readline();assert line;old.append(line);cursor+=1
            old=b''.join(old);assert hashlib.sha256(old).hexdigest()==f['core_sha256']
            replacement=(d/'core.kmx').read_bytes();dest.write(replacement)
            receipts.append(dict(group_id=gid,source_start=f['core_start'],source_end=f['core_end'],
                    old_sha256=f['core_sha256'],new_sha256=m['core_sha256'],old_T=f['core_T'],new_T=m['new_core_T'],
                    source_lines=old.count(b'\n'),replacement_lines=replacement.count(b'\n'),
                    composition_certificate_sha256=sha(d/'COMPOSITION_CERTIFICATE.json')))
            print('SPLICED',gid,flush=True)
        while chunk:=source.read(1<<20):dest.write(chunk)
    manifest=dict(utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),source_sha256=BASE_SHA,
            source_kmx_sha256=sha(base),replacement_kmx_sha256=sha(patched),sites=receipts,
            static_T_saving=sum(r['old_T']-r['new_T'] for r in receipts),
            outside_regions='Copied byte-identically, including all pole swaps and all other sections')
    assert manifest['static_T_saving']==141
    (args.work/'splice_manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
    c=km.Circuit.from_file(patched);assert c.num_qubits==892
    assert c.operation_statistics().num_toffoli_like==394557
    c.to_file(args.out,format='kmb')
    result=dict(utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),sha256=sha(args.out),Q=c.num_qubits,
                statistics=str(c.operation_statistics()),size=args.out.stat().st_size,seconds=time.time()-started)
    (args.work/'build.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result),flush=True)

if __name__=='__main__':main()
