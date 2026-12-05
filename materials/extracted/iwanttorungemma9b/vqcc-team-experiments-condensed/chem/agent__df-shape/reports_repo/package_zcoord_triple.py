from __future__ import annotations
import hashlib,json,shutil
from pathlib import Path
ROOT=Path('/home/user/work');STAGE=ROOT/'out/zcoord_affine_set_k2_k8_k10'
BASE=ROOT/'out/candidates/public_clean_cap8s_v3_zcoord_k2_k8'
CAND=ROOT/'out/candidates/public_clean_cap8s_v3_zcoord_k2_k8_k10'
if CAND.exists():shutil.rmtree(CAND)
shutil.copytree(BASE,CAND)
shutil.copy2(ROOT/'out/zcoord_affine_k10/emit_candidate/angle_k_10.kmb',CAND/'angle_k_10.kmb')
for s in ('default','robust-a','robust-b'):shutil.copy2(STAGE/f'official/verify_{s}.json',CAND/f'verify_{s}.json')
xors=json.load(open(STAGE/'xor_summary.json'))
for s in ('12345','98765'):
 (CAND/f'xor_contract_seed{s}.json').write_text(json.dumps(xors[s],indent=2)+'\n')
 shutil.copy2(STAGE/f'xor_seed{s}.log',CAND/f'xor_contract_seed{s}.log')
(CAND/'xor_contract.json').write_text(json.dumps({'status':'PASS','trials_per_seed':8,'seeds':[12345,98765],
 'all_15_loaders_pass':True,'per_seed':{s:{'all_ok':xors[s]['all_ok'],'bad_outputs':sum(v['bad'] for v in xors[s]['per_circuit'].values()),'toffoli':xors[s]['toffoli']} for s in ('12345','98765')}},indent=2)+'\n')
bs=json.load(open(CAND/'build_stats.json'));s=json.load(open(ROOT/'out/zcoord_affine_k10/emit_candidate/build_stats.json'))
s['emitter']='cap8s_v3 affine z-coordinate conjugation';s['plan']=str(CAND/'code/plan_k10_zcoord.json')
for i,x in enumerate(bs):
 if int(x['k'])==10:bs[i]=s;break
(CAND/'build_stats.json').write_text(json.dumps(bs,indent=2)+'\n')
for k in (10,):
 z=ROOT/f'out/zcoord_affine_k{k}';
 for src,dst in [('emit_candidate/decomp.npz',f'code/decomp_k{k}_zcoord.npz'),('emit_candidate/plan.json',f'code/plan_k{k}_zcoord.json'),('emit_candidate/build_stats.json',f'code/build_stats_k{k}_zcoord.json'),('emit_candidate/emit_cap8s_zcoord.py',f'code/emit_cap8s_zcoord_k{k}.py'),('exact_price.json',f'code/exact_price_k{k}.json'),('summary.json',f'code/affine_screen_k{k}.json')]:shutil.copy2(z/src,CAND/dst)
score=json.load(open(STAGE/'official/summary.json'))['default']['score']
prov=f'''# Provenance: `public_clean_cap8s_v3_zcoord_k2_k8_k10`

This is the fully verified `public_clean_cap8s_v3_zcoord_k2_k8` family with loader10 replaced by its affine low-address coordinate conjugate. Loader2 uses columns `[2,4,8,9]`, offset 8; loader8 uses identity columns, offset 1; loader10 uses columns `[1,3,4,8]`, offset 1. Each transformed decomposition evaluates the original delta at `z_old=M z_new XOR offset`, and the circuit applies the inverse affine map to q0..q3 before the loader then restores the address afterward. Only X/CNOT address gates are used.

Each transformed loader saves one z-cache compute and one CCX against its incumbent. The family uses 4,247 forward Toffolis/pass, `T_total=15,156`, `Q_total=427`, and `lambda_eff=46.8935195217`. Official verifier score: {score:.12f}.

Validation: full-grid exact functional checks pass for loaders2,8,10; arbitrary-payload XOR contract passes on all 15 loaders at 8 trials for seeds 12345 and 98765; official verifier passes at default, robust-a and robust-b, 78,080 shots each.

Affine decompositions, exact plans, compiler copies, and search/price summaries are under `code/`. Base family: `/home/user/work/out/candidates/public_clean_cap8s_v3`.
'''
(CAND/'PROVENANCE.md').write_text(prov)
files=[CAND/'PROVENANCE.md',CAND/'submission.npz',*sorted(CAND.glob('angle_k_*.kmb')),CAND/'build_stats.json',CAND/'xor_contract.json',CAND/'verify_default.json',CAND/'verify_robust-a.json',CAND/'verify_robust-b.json']
(CAND/'SHA256SUMS').write_text(''.join(f'{hashlib.sha256(p.read_bytes()).hexdigest()}  {p.relative_to(CAND)}\n' for p in sorted(files)))

rp=ROOT/'out/results.json';data=json.load(open(rp));row={'candidate':'public_clean_cap8s_v3_zcoord_k2_k8_k10','path':str(CAND),'shape_RBC':[8,143,44],'rows':1220,'J':5,'brot':8,'loader_family':'public_clean_cap8s_v3_zcoord_k2_k8_k10','loader_toffoli_per_pass':4247.0,'stateprep_and_givens_T':6662,'T_total':15156.0,'Q_total':427,'lambda_eff':46.8935195217,'score':score,'accuracy':{'error_1':0.019999997997995105,'error_2':0.019999999780221316,'Lambda':282.80790565626677,'E_SOS':-22144.188248700997,'E_gap':3.9148987009975826,'lambda_eff':46.8935195217,'gap_in_domain':True},'official_salts':[{'salt':s,'status':'PASS','shots':78080,'score':score} for s in ['default','robust-a','robust-b']],'xor_contract':{'status':'PASS','trials_per_seed':8,'seeds':[12345,98765],'circuits_per_seed':[15,15],'bad_outputs':0},'eligibility':'fully measured; XOR contract and all three official salts pass','rank':1}
data['ranked_shapes'].insert(0,row)
for i,x in enumerate(data['ranked_shapes'][1:],2):x['rank']=i
data['continuation_results']['zcoord_affine_k2_k8_k10_candidate']={'status':'officially_verified_candidate','affine_loaders':{'2':{'columns':[2,4,8,9],'offset':8,'z_cache_computes':13},'8':{'columns':[1,2,4,8],'offset':1,'z_cache_computes':13},'10':{'columns':[1,3,4,8],'offset':1,'z_cache_computes':13}},'loader_toffoli_per_pass':4247,'score':score,'official_salts':['default','robust-a','robust-b'],'xor_seeds':[12345,98765],'xor_trials_per_seed':8,'all_15_loaders_pass':True,'candidate_path':str(CAND)}
rp.write_text(json.dumps(data,indent=2)+'\n')
print('score',score,'candidate',CAND)
