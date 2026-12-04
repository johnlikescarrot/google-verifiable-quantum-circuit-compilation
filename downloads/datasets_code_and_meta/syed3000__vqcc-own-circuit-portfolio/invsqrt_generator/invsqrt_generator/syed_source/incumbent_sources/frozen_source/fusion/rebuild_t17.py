# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0.
# Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Rebuild the supplied t17 generator without running an official salt panel."""
from pathlib import Path
import hashlib
import json
import os
import subprocess
import sys

HERE = Path(__file__).resolve().parent
FG = HERE / 'runtime'
PKG = HERE.parents[1] / 'pkg'
OUT = HERE / 'rebuilt_t17'
OUT.mkdir(exist_ok=True)
ENV = dict(os.environ, OPENBLAS_NUM_THREADS='1', OMP_NUM_THREADS='1', MKL_NUM_THREADS='1')

def run(name, script, *args):
    command = [sys.executable, str(FG/'tools'/script), *map(str,args)]
    with (OUT/(name+'.log')).open('w') as log:
        subprocess.run(command, cwd=FG, env=ENV, stdout=log, stderr=subprocess.STDOUT, check=True)
    print(name, 'complete', flush=True)

patches = []
for line in (FG/'patches/PATCH_ORDER.txt').read_text().splitlines():
    terms = line.split()
    if terms and terms[0] == 'patch':
        patches += ['--patch', FG/'patches'/terms[1]]
run('generator', 'build_variant.py', '--out', OUT/'raw', '--name', 't13raw', '--Q',46,*patches)
raw = OUT/'raw/t13raw.kmx'
frozen_raw = PKG/'fusion/t17/generator/base/mechanical_passes/t13raw.kmx'
assert raw.read_bytes() == frozen_raw.read_bytes(), 'Base generation differs from supplied raw text'
mechanical = PKG/'fusion/t17/generator/base/mechanical_passes'
run('hold','hold_pass.py',raw,mechanical/'s1.pairs.json','--out',OUT/'held.kmx','--Q',46)
run('affine','postpass.py',OUT/'held.kmx',mechanical/'r1.audit.json','--out',OUT/'affine.kmx')
run('zpow','merge_zpow.py',OUT/'affine.kmx','--out',OUT/'zpow.kmx')
run('relocate','tk/relocate_cs2.py',OUT/'zpow.kmx',OUT/'t13.kmx')
assert (OUT/'t13.kmx').read_bytes() == (FG/'runs/t13/final/final_text.kmx').read_bytes(), 't13 postpass differs'
run('decoder','decoder_v9last.py',OUT/'t13.kmx','--plan',FG/'runs/dec/plan4.json',
    '--seg11',FG/'runs/dec/seg_q11.json','--workdir',OUT/'decoder','--variant','b6',
    '--a0-early','--stage','final','--a0',FG/'runs/v9end/form_b6_a0_k3_h2_s1.json',
    '--f8',FG/'runs/v9end/form_b6_f8_k3_h2_s0.json',
    '--v9',FG/'runs/v9end/form_b6_v9_k2_h1_s1.json','--out',OUT/'t17.kmx')
run('compile','kmx_to_kmb.py',OUT/'t17.kmx','--out',OUT/'t17.kmb')
digest = hashlib.sha256((OUT/'t17.kmb').read_bytes()).hexdigest()
assert digest == 'b96a82a8075f703bc9e9cbe4d2f39a3a305016780fccb679af32607677a266a2', digest
run('proof','prove_any.py','--circuit',OUT/'t17.kmb','--out',OUT/'t17.proof.json')
proof=json.loads((OUT/'t17.proof.json').read_text())
assert proof['proved_inputs']==3133452 and proof['every_HMR_transcript_proved']
print(json.dumps({'status':'REBUILT_BYTE_IDENTICAL_AND_EXACT_PROVED','sha256':digest,
                  'proved_inputs':3133452,'every_HMR_transcript':True,'official_verifier':False}))
