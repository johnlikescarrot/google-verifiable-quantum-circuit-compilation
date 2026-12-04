"""Rebuild the candidate from authenticated cd71 bytes and proved core files."""
import argparse
import datetime
import hashlib
import json
import time
from pathlib import Path

import kickmix as km

HERE=Path(__file__).resolve().parent
BASE_SHA='cd71c4822aa090ad859a826acd0d289e699f631d4c55f6337036cccce90fa671'
KMX_SHA='a1cd8aa777442287525072ec3f5681885c6d801f19379ce842a1e4c2bc56f03a'


def sha(path):
    with Path(path).open('rb')as stream:return hashlib.file_digest(stream,'sha256').hexdigest()


def transfer(source,destination,length):
    while length:
        chunk=source.read(min(length,8<<20));assert chunk
        destination.write(chunk);length-=len(chunk)


def main():
    ap=argparse.ArgumentParser(__doc__)
    ap.add_argument('--base',type=Path,required=True);ap.add_argument('--out',type=Path,required=True)
    ap.add_argument('--work',type=Path,required=True);ap.add_argument('--base-kmx',type=Path)
    args=ap.parse_args();started=time.time()
    assert not args.out.exists()and not args.work.exists()
    assert sha(args.base)==BASE_SHA
    args.work.mkdir(parents=True)
    source=args.base_kmx or args.work/'base.kmx'
    if args.base_kmx is None:km.Circuit.from_file(args.base).to_file(source,format='kmx')
    assert sha(source)==KMX_SHA
    root=HERE.parent;records=json.loads((root/'proofs/source_slices.json').read_text())
    patched=args.work/'patched.kmx';cursor=0;receipts=[]
    with source.open('rb')as src,patched.open('wb')as dst:
        for record in records:
            group=root/'proofs/groups'/f'g{record["group_id"]:02d}'
            composition=json.loads((group/'COMPOSITION.json').read_text())
            assert composition['status']=='EXACT_LITERAL_COMPONENT_SUBSTITUTIONS_RELATIVE_TO_PROVED_FUSED_V2'
            transfer(src,dst,record['byte_start']-cursor)
            old=src.read(record['byte_end']-record['byte_start'])
            assert hashlib.sha256(old).hexdigest()==record['old_sha256']
            new=(group/'core.kmx').read_bytes()
            assert hashlib.sha256(new).hexdigest()==record['new_sha256']==composition['core_sha256']
            dst.write(new);cursor=record['byte_end'];receipts.append(record)
        while chunk:=src.read(8<<20):dst.write(chunk)
    circuit=km.Circuit.from_file(patched,format='kmx')
    expected_T=394698+sum(r['new_static_T']-r['old_static_T']for r in records)
    assert circuit.num_qubits==892 and circuit.operation_statistics().num_toffoli_like==expected_T
    circuit.to_file(args.out,format='kmb')
    result=dict(status='BUILT_PENDING_OFFICIAL_VERIFICATION',
                utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
                candidate_sha256=sha(args.out),candidate_bytes=args.out.stat().st_size,Q=circuit.num_qubits,
                static_T=expected_T,base_sha256=BASE_SHA,base_kmx_sha256=KMX_SHA,
                patched_kmx_sha256=sha(patched),sites=receipts,
                unchanged_bytes='All bytes outside the14 authenticated old core intervals copied verbatim.',
                seconds=time.time()-started)
    (args.work/'build.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps({k:v for k,v in result.items()if k!='sites'},indent=2))


if __name__=='__main__':main()
