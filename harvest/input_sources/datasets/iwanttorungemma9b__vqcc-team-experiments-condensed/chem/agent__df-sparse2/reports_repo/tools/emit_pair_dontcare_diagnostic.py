#!/usr/bin/env python3
"""Emit and exactly price the AREF .01 paired loader-9/10 completion."""
import json,sys,os,shutil,time,hashlib
from pathlib import Path
import numpy as np
ROOT=Path('/home/user/work');OUT=ROOT/'out/amplitude_pair9_compliant_diagnostic';OUT.mkdir(parents=True,exist_ok=True)
sys.path.insert(0,str(ROOT/'bundle/df_compiler/tools'))
CAND=ROOT/'out/candidates/relaxed_affine_jacobi148_k0_k2_k8_k10'
PAIR=ROOT/'out/amplitude_dontcare_screen_k0_k9_zero/pair_anneal_k9_s1'
SUB=PAIR/'completion_pair9_A0p01.npz'
DECOMP9=PAIR/'replan40_k9_padded/decomp_k9.npz'
DECOMP10=PAIR/'replan40_k10_affine_padded/decomp_k10.npz'
SYNTH10=PAIR/'planning_k10/affine_synthetic.npz'
# Preserve the full word tables and all unmodified loaders from the verified base.
for k in range(15): shutil.copy2(CAND/f'angle_k_{k}.kmb',OUT/f'angle_k_{k}.kmb')
shutil.copy2(SUB,OUT/'submission.npz')
# Loader 9 is synthesized in the original address basis by the exact 40-output plan.
from emit_compliant import emit as emit_compliant
s9=emit_compliant(9,str(DECOMP9),str(OUT/'angle_k_9.kmb'),str(SUB),verbose=True)
# Loader 10's exact 40-output plan is in the candidate's established affine z coordinates.
sys.path.insert(0,str(ROOT/'out/affine_z_screen'))
import emit_affine_cap8s as emitter
from loader_spec import delta_bits,check_products,load_words
meta=json.loads((CAND/'emit_k10.json').read_text())
d=np.load(DECOMP10); Ay,az,By,bz,c=(d[x].astype(np.uint8) for x in ('Ay','az','By','bz','c'))
words10=np.load(SYNTH10)['angle_words']; d10=delta_bits(words10,10)
assert check_products(d10,Ay,az,By,bz,c),'affine loader-10 decomposition fails exact products check'
Ay,az,By,bz,c,freeconst,clean=emitter.cleanup(Ay,az,By,bz,c)
assert check_products(d10,Ay,az,By,bz,c),'cleanup broke affine loader-10 decomposition'
transform=meta['transform']; amap=( [tuple(map(int,x)) for x in transform['input_cx_sequence']], int(transform['input_offset']) )
# Full-domain circuit simulation against the actual changed words, with the coordinate map undone.
delta_old=delta_bits(load_words(str(SUB)),10)
start=time.time(); circuit,stats=emitter.build_circuit(d10,Ay,az,By,bz,c,freeconst,address_transform=amap)
check=emitter.verify_emitted(circuit,delta_old)
assert check['n_ccx']==stats['n_ccx'] and check['qubits']<=128
circuit.to_file(str(OUT/'angle_k_10.kmb'),format='kmb')
s10={**stats,'k':10,'cleanup':clean,'self_check':check,'address_transform':transform,
     'seconds':round(time.time()-start,3),'out':str(OUT/'angle_k_10.kmb')}
(OUT/'emit_k10.json').write_text(json.dumps(s10,indent=2)+'\n')
# Preserve plans, decompositions and the exact table inputs needed to reproduce the price.
shutil.copy2(DECOMP9,OUT/'decomp_k9.npz');shutil.copy2(DECOMP10,OUT/'decomp_k10.npz');shutil.copy2(SYNTH10,OUT/'synthetic_internal_k10.npz')
(OUT/'emit_k9.json').write_text(json.dumps(s9,indent=2)+'\n')
base=json.load(open(CAND/'build_stats.json'))
old={r['k']:r['stats']['n_ccx'] for r in base['per_loader']}
new={k:int(old[k]) for k in old};new[9]=int(s9['n_ccx']);new[10]=int(stats['n_ccx'])
price={'baseline_loader_toffoli':old,'diagnostic_loader_toffoli':new,
       'baseline_toffoli_per_pass':sum(old.values()),'diagnostic_toffoli_per_pass':sum(new.values()),
       'delta_toffoli_per_pass':sum(new.values())-sum(old.values()),
       'aref_free_fraction_two_body_bits':0.0378,'warning':'accuracy-metric screen only; this completion misses both error thresholds; no candidate claimed'}
(OUT/'price.json').write_text(json.dumps(price,indent=2)+'\n')
print(json.dumps({'loader9':s9,'loader10':s10,'price':price},indent=2),flush=True)
