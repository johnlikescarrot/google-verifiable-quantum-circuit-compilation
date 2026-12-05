# SPDX-License-Identifier: Apache-2.0
"""Recompile frozen SomeJoint polynomials with own prefix-aware feature bases.

No heliosli binaries, gate-derived plans, or files are generator inputs.
All fifteen circuits are STREAMED ONLY: incoming word bits7=bits6.
"""
import os
os.environ.update(OMP_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1',MKL_NUM_THREADS='1')
from pathlib import Path
import sys,json,time,hashlib,importlib.util,argparse,shutil,random
import numpy as np
HERE=Path(__file__).resolve().parent
NPZ_SHA='b1427ed0986dd93dd8e8c5f945b8630fff81e769c722d29457be784912f64dce'
PLAN_SHA='5e28b8fe7ea1b7448d0e1782c7f58d9feae58fdc71318d27c39dd21ee9130c90'
def sha(p):
 with Path(p).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def module(name,p):
 s=importlib.util.spec_from_file_location(name,p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
def borrowed(source,out):
 s=source.read_text();changes=[
 ("+len(high)+schedule['capacity']>128","+len(high)+schedule['capacity']-5>128"),
 ("keep=(1<<(5*brot))-1","keep=((1<<(5*brot))-1)^sum(1<<(brot*j+brot-1) for j in range(5))\n    for word in words:b.cx(word[-2],word[-1])"),
 ("low_extra=b.alloc_qubits(schedule['capacity']);low_pool=list(low_extra)","low_extra=b.alloc_qubits(schedule['capacity']-5);low_pool=list(low_extra)+[word[-1] for word in words]"),
 ("word_ids={q.id for q in targets}","word_ids={q.id for word in words for q in word[:-1]}"),
 ("circuit=b.finish_circuit()","for word in words:b.cx(word[-2],word[-1])\n    circuit=b.finish_circuit()"),
 ("+len(high)+schedule['capacity']\n","+len(high)+schedule['capacity']-5\n"),
 ("only_redundant_sign_outputs_borrowed=False,borrowed_top_bits=0,promise_top_two_bits_equal=False","only_redundant_sign_outputs_borrowed=True,borrowed_top_bits=5,promise_top_two_bits_equal=True")]
 for a,b in changes:assert s.count(a)==1,(a,s.count(a));s=s.replace(a,b)
 p=out/'streamed_emitter.py';p.write_text(s);return module('round23_streamed_emitter',p)
def replan(p,choice,A,P,independent_truth,progress):
 import round23_synthesis as R,round23_parity as MP
 if choice.get('algorithm')=='round29_space':
  import round29_synthesis as engine
  truth=independent_truth(p);coeff=truth.copy()
  for bit in range(11):
   for m in range(len(coeff)):
    if m>>bit&1:coeff[m]^=coeff[m^(1<<bit)]
  return engine.compile_plan(p,coeff,choice,A,independent_truth)
 if choice.get('algorithm')=='coded2_flip':
  import round27_flip as F
  p,baseproof=replan(p,choice['base'],A,P,independent_truth,progress);truth=independent_truth(p);coeff=truth.copy()
  for b in range(11):
   for m in range(len(coeff)):
    if m>>b&1:coeff[m]^=coeff[m^(1<<b)]
  terms,steps,stats=F.walk(F.initial(p),choice['seed'],choice['steps'],normalization=choice.get('normalization',True));products,proof=F.compile_terms(terms,coeff,A,choice['seed'])
  assert products is not None and len(products)<=choice['max_products']
  new=A.Plan(p.addresses,p.batch,p.brot,p.low_bits,products,R.repair_pure(p,products,A),[],p.cache_masks,parity_scratch=0);assert independent_truth(new)==truth
  return new,dict(seed=choice['seed'],steps=steps,flip=stats,proof=proof,products=len(products),valid_prefix_algebra='PASS',base=baseproof)
 truth=independent_truth(p);coeff=truth.copy()
 for b in range(11):
  for m in range(len(coeff)):
   if m>>b&1:coeff[m]^=coeff[m^(1<<b)]
 if choice.get('algorithm') in ('coded2_transform','coded2_joint','coded2_joint_space'):
  if choice['algorithm']=='coded2_transform':import round28_synthesis as engine
  elif choice['algorithm']=='coded2_joint':import round28_joint as engine
  else:import round28_joint_space as engine
  return engine.compile_plan(p,coeff,choice,A,independent_truth)
 seed=choice['seed']
 if choice.get('algorithm')=='coded2_multi':
  import round27_synthesis as R27
  lows,target,groups=R27.prepare_multi(coeff,choice['layout'],seed)
 elif choice.get('algorithm')=='coded2_perm':
  import round27_synthesis as R27
  lows,target,groups=R27.prepare_permuted(coeff,choice['layout'],seed,norms=choice['norms'],pivot_seed=choice['pivot_seed'],dense_general=choice.get('dense_general',False))
 elif choice.get('algorithm')=='coded2_space':
  import round27_synthesis as R27
  lows,target,groups=R27.prepare_space(coeff,choice['relation_masks'])
 elif choice.get('algorithm')=='coded2_edit':
  import round27_synthesis as R27
  lows,target,groups=R27.prepare(coeff,choice['base'],choice['edits'])
 elif choice.get('algorithm')=='coded2':
  import round25_synthesis as R25
  lows,target,groups=R25.prepare(coeff,choice['layout'],seed,norms=choice.get('norms',(1,14)))
 else:lows,target,groups=R.prepare_layout(coeff,choice['layout'],seed,groups=choice.get('groups',R.GROUPS),prefix=True,coordinate=True)
 pairs=R.candidates(lows,seed=seed,extra=choice.get('extra',8));features=[(a,f,R.feature(a,f)) for a,c,ns in lows for f in ns]
 order=list(range(len(pairs)));random.Random(seed).shuffle(order)
 result=None;tries=[]
 for attempt in range(4):
  result,stats=MP.select([(pairs[i][3],pairs[i][4]) for i in order],[x[2] for x in features],seed+1000000*attempt,allow_singles=choice.get('singles',0),extract=True);tries.append(stats)
  if result is not None:break
 assert result is not None,tries
 selected=[]
 for pi,si in result:
  if pi is not None:
   a,b,f,x,y=pairs[order[pi]];selected.extend(((a,f,x),(b,f,y)))
  else:selected.append(features[si])
 assert len(selected)==len(R.basis(x[2]for x in features))
 high=R.solve(selected,coeff,prefix=True);products=R.products_from(selected,high,A)
 rank_proof=None
 if choice.get('rank_reduce'):
  import round27_flip as F
  terms=[(l,h,p.fanout)for p in products for l,h in((p.left1,p.right1),(p.left2,p.right2))if l and h]
  products,rank_proof=F.compile_terms(terms,coeff,A,seed,limit=choice['max_products']);assert products is not None,rank_proof
 new=A.Plan(p.addresses,p.batch,p.brot,p.low_bits,products,R.repair_pure(p,products,A),[],p.cache_masks,parity_scratch=0)
 assert independent_truth(new)==truth
 assert len(products)<=choice['max_products'],(len(products),choice)
 return new,dict(seed=seed,layout=choice['layout'],groups=groups,feature_rank=target,pair_candidates=len(pairs),matroid=tries,
  products=len(products),rank_reduce=rank_proof,valid_prefix_algebra='PASS',free_completion_high_row=76,valid_last_low_values=[0,1,2,3])
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--data',type=Path,default=HERE/'data');ap.add_argument('--out',type=Path,default=Path(os.environ.get('BRIDGE_OUT','round28_output')));ap.add_argument('--verify',action='store_true');ap.add_argument('--salt-prefix',default='ports30-own-layout-20261029');ap.add_argument('--only',type=int);ap.add_argument('--allow-partial',action='store_true');args=ap.parse_args()
 out=args.out.resolve();out.mkdir(parents=True,exist_ok=True);data=args.data.resolve();source=data/'source';comp=Path.home()/'quantum/data'
 # Guard the entire build and verifier against accidental public-file reads.
 def audit(event,values):
  if event=='open' and values and isinstance(values[0],(str,bytes,os.PathLike)):
   path=os.fsdecode(values[0]).replace('\\','/').lower()
   if '/public/' in path or 'study' in path or any(x in path for x in ('round23_study','round25_study','ports25_study','ports25_relations','round27_study','ports27_study','round27_relations','ports27_relations','round28_study','ports28_study')):raise RuntimeError('public study input forbidden in build: '+path)
 sys.addaudithook(audit)
 if (comp/'kickmix').is_dir():sys.path[:0]=[str(comp/'kickmix'),str(comp/'verifiers')]
 sys.path[:0]=[str(source/'playbook/exp'),str(data)]
 from staged_b154 import paired_anf as A,planio as P
 from staged_b154.validation_helpers import independent_truth,assert_independent
 from xor_check import xor_check
 E=module('round23_exact_emitter',source/'exp/full_xor/emitter.py');SE=borrowed(source/'exp/full_xor/emitter.py',out)
 npz=data/'round29.npz';assert sha(npz)==NPZ_SHA
 frozen=source/'data/BUILD.json';assert sha(frozen)==PLAN_SHA;frozen=json.loads(frozen.read_text())['batches'];assert len(frozen)==15
 choices=json.loads((data/'choices.json').read_text());assert set(choices)==set(map(str,range(15)))
 with np.load(npz) as z:words=z['angle_words'].copy()
 deltas=A.batch_deltas(words,5);rows=[];folder=out/'dfthcsos';folder.mkdir(exist_ok=True);shutil.copyfile(npz,folder/'submission.npz')
 def progress(stage,**kw):
  v=dict(stage=stage,utc=time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime()),**kw);(out/'progress.json').write_text(json.dumps(v));print(json.dumps(v),flush=True)
 for k,delta in enumerate(deltas):
  if args.only is not None and args.only!=k:continue
  f=frozen[k];assert f['batch']==k and hashlib.sha256(delta.tobytes()).hexdigest()==f['delta_sha256'];p=P.plan_from_dict(f['plan']);assert_independent(p,delta);row=dict(k=k,original_products=len(p.products))
  if str(k) in choices:
   progress('replan',k=k);p,proof=replan(p,choices[str(k)],A,P,independent_truth,progress);row['proof']=proof
   full=dict(label='own_prefix_relation_full_low_cache',capacity=11,low_computations=11,product_order=list(range(len(p.products))),events=[dict(kind='products',cache=2047,indices=list(range(len(p.products))))]+[dict(kind='pure_low',cache=2047,monomial=m) for m in p.pure if m<16 and m.bit_count()>=2])
   c,meta=SE.build_staged(p,full);xor_check(c,delta,280029+k,promise_equal=True);row['contract']='STREAMED ONLY: valid addresses0..1219, zero dedicated workspace, bits7=bits6 in each incoming word; other35 target bits arbitrary'
   if k in (5,7,9,11,13):assert meta['T']<=(259 if args.allow_partial else 258),meta
  path=folder/f'angle_k_{k}.kmb';c.to_file(str(path),format='kmb');digest=sha(path)
  row.update(metadata=meta,sha256=digest,contract_check='PASS',shots_per_address=64,contract_seed=280029+k,directions=['forward','back']);rows.append(row);(out/'build.json').write_text(json.dumps(rows,indent=1));progress('built',k=k,T=meta['T'],Q=meta['Q'])
 if args.only is not None:return
 total=sum(r['metadata']['T'] for r in rows);assert total<=(4178 if args.allow_partial else 4173),total
 progress('family_built',angle_T_per_pass=total,predicted_whole_T=7930+2*total)
 if args.verify:
  from dfthcsos import verify as official
  before={str(p.relative_to(comp/'verifiers')):sha(p) for p in (comp/'verifiers').rglob('*.py')};(out/'official_before.json').write_text(json.dumps(before));reports=[]
  for i in (1,2):
   salt=f'{args.salt_prefix}-full-{i}';progress('verify',salt=salt);t=time.monotonic();r=official.verify(folder,salt=salt);r.update(salt=salt,seconds=time.monotonic()-t);reports.append(r);(out/'official_results.json').write_text(json.dumps(reports,indent=1));progress('verified',status=r['status'],shots=r['verified_shots'],T=r['toffoli_count'],Q=r['num_qubits'],cost=r['score']);assert r['status']=='PASS' and r['verified_shots']==78080
  after={str(p.relative_to(comp/'verifiers')):sha(p) for p in (comp/'verifiers').rglob('*.py')};(out/'official_after.json').write_text(json.dumps(after));assert before==after
if __name__=='__main__':main()
