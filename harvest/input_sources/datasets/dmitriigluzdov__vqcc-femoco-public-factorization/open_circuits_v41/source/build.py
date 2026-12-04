# SPDX-License-Identifier: Apache-2.0
"""Rebuild ROUND32 chemistry from own plan data and NPZ; no circuit input."""
import os
os.environ.update(OMP_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1',MKL_NUM_THREADS='1')
from pathlib import Path
import sys,json,time,hashlib,shutil,argparse
import numpy as np
HERE=Path(__file__).resolve().parent
def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--out',type=Path,required=True);ap.add_argument('--verify',action='store_true');ap.add_argument('--salt-prefix',default='ports32-standalone-20261029');args=ap.parse_args()
 out=args.out.resolve();out.mkdir(parents=True,exist_ok=True);C=Path(os.environ.get('QC_DATA',str(Path.home()/'quantum/data')))
 def audit(event,values):
  if event=='open' and values and isinstance(values[0],(str,bytes,os.PathLike)):
   p=os.fsdecode(values[0]).replace('\\','/').lower()
   if '/public/' in p or 'study' in p:raise RuntimeError('study/public input forbidden: '+p)
 sys.addaudithook(audit)
 manifest=json.loads((HERE/'input_manifest.json').read_text());assert all(sha(HERE/p)==h for p,h in manifest.items())
 sys.path[:0]=[str(C/'kickmix'),str(C/'verifiers'),str(HERE/'source')]
 from staged_b154 import paired_anf as A,planio as P
 from staged_b154.validation_helpers import assert_independent,independent_truth
 from xor_check import xor_check
 import streamed_emitter as E
 import round29_synthesis as G
 choices=json.loads((HERE/'data/choices.json').read_text());F=out/'dfthcsos';F.mkdir(exist_ok=True)
 npz=HERE/'data/selected.npz';shutil.copyfile(npz,F/'submission.npz')
 with np.load(npz,allow_pickle=False) as z:deltas=A.batch_deltas(z['angle_words'],5)
 rows=[]
 for k,delta in enumerate(deltas):
  p=P.plan_from_dict(json.loads((HERE/f'data/baseline_plans/plan_{k}.json').read_text()))
  assert_independent(p,delta);proof=dict(own_baseline_plan=True)
  if str(k) in choices:p,proof=G.compile_plan(p,A.anf(delta,8),choices[str(k)],A,independent_truth)
  assert_independent(p,delta)
  schedule=dict(label='own_full_low_cache',capacity=11,low_computations=11,product_order=list(range(len(p.products))),events=[dict(kind='products',cache=2047,indices=list(range(len(p.products))))]+[dict(kind='pure_low',cache=2047,monomial=m) for m in p.pure if m<16 and m.bit_count()>=2])
  c,meta=E.build_staged(p,schedule);xor_check(c,delta,320029+k,promise_equal=True)
  path=F/f'angle_k_{k}.kmb';c.to_file(str(path),format='kmb')
  row=dict(k=k,metadata=meta,proof=proof,sha256=sha(path),contract_check='PASS',shots_per_address=64,contract_seed=320029+k,directions=['forward','back'],contract='STREAMED ONLY: valid addresses0..1219; dedicated workspace initially zero; incoming bits7=bits6 per8-bit word; other35 target bits arbitrary')
  rows.append(row);(out/'build.json').write_text(json.dumps(rows,indent=1));print(json.dumps(dict(stage='built',k=k,T=meta['T'],Q=meta['Q'])),flush=True)
 expected=json.loads((HERE/'payload_hashes.json').read_text());actual={p.name:sha(p) for p in F.iterdir() if p.is_file()};assert actual==expected,(actual,expected)
 (out/'payload_hashes.json').write_text(json.dumps(actual,indent=1))
 if args.verify:
  from dfthcsos import verify as official
  before={str(p.relative_to(C/'verifiers')):sha(p) for p in (C/'verifiers').rglob('*.py')};(out/'official_before.json').write_text(json.dumps(before));reports=[]
  for i in (1,2):
   salt=f'{args.salt_prefix}-full-{i}';t=time.monotonic();r=official.verify(F,salt=salt);r.update(salt=salt,seconds=time.monotonic()-t);reports.append(r);(out/'official_results.json').write_text(json.dumps(reports,indent=1));assert r['status']=='PASS' and r['verified_shots']==78080;print(json.dumps(dict(stage='verified',salt=salt,T=r['toffoli_count'],Q=r['num_qubits'],cost=r['score'],lambda_eff=r['lambda_eff'])),flush=True)
  after={str(p.relative_to(C/'verifiers')):sha(p) for p in (C/'verifiers').rglob('*.py')};(out/'official_after.json').write_text(json.dumps(after));assert before==after
if __name__=='__main__':main()
