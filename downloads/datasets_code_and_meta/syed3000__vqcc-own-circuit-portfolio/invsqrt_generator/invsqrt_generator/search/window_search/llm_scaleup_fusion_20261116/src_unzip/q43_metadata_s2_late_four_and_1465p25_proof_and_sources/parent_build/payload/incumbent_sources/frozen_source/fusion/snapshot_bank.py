# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0.
# Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Freeze the qualified selective-row27 source and proof without mutating it later."""
from pathlib import Path
import hashlib
import json
import shutil

HERE=Path(__file__).resolve().parent
OUT=HERE/'banked_q46_selective27'
assert not OUT.exists(), 'Do not overwrite an existing frozen bank.'
OUT.mkdir()
files=['width_probe.py','patch_divider_precision.py','precision_hret.py','patch_phase_angles.py',
       'precision_sensitivity.py','product_precision.py','prove_precision.py','finish_candidate.py',
       'patch_tail_native.py','block_replay_own.py','paid_R_cleanup45.py',
       'width_patches/patch_w47_body.py','width_patches/patch_hret_sat_s15a.py',
       'search/t17_tail_plan.json','search/root_refit_k1_from27.json']
manifest={}
for name in files:
    src=HERE/name;dest=OUT/name;dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(src,dest)
    manifest[name]=hashlib.sha256(dest.read_bytes()).hexdigest()
for name in ('q46_k1from27.kmb','q46_k1from27.build.json','q46_k1from27.proof.json','final_text.kmx'):
    src=HERE/'precision/k1from27_finished'/name;dest=OUT/name;shutil.copy2(src,dest)
    manifest[name]=hashlib.sha256(dest.read_bytes()).hexdigest()
(OUT/'runtime').symlink_to(HERE/'runtime',target_is_directory=True)
(OUT/'SOURCE_MANIFEST.json').write_text(json.dumps(dict(status='FROZEN_QUALIFIED_SOURCE_SNAPSHOT',
    required_prepared_runtime=str(HERE/'runtime'),files=manifest,official_salt_panels_run=0),indent=2)+'\n')
(OUT/'README.md').write_text('''# Qualified selective-row27 Q46 source snapshot

This frozen own-source snapshot uses the unchanged prepared runtime at `../runtime`.
The original package stays immutable. Run `research/fusion/setup_runtime.py` first
if that runtime must be recreated from the verified package.

Circuit SHA-256: `ee29cfd9c9709ac39d6d57b4b99f07522a7c0ac2876220d5301ce6d63da181fb`.
Exact full-domain/all-HMR proof: `q46_k1from27.proof.json`.
Modelled cost using its measured exact phase margin: 79,392.63819435214.

Rebuild entirely from this frozen source (the output directory is separate):

```bash
cd /workspace/scratch/394c5ff892d3/recovered/candidate32
OPENBLAS_NUM_THREADS=1 /usr/bin/python3.13 research/fusion/banked_q46_selective27/width_probe.py --base 46 --strict --windows '' --precision-k 1 --precision-start 27 --native-tail --angles research/fusion/banked_q46_selective27/search/root_refit_k1_from27.json --out research/fusion/banked_q46_selective27/rebuild_raw
OPENBLAS_NUM_THREADS=1 /usr/bin/python3.13 research/fusion/banked_q46_selective27/finish_candidate.py research/fusion/banked_q46_selective27/rebuild_raw/study.kmx --out research/fusion/banked_q46_selective27/rebuild_final --name q46_k1from27 --Q 46 --native-tail --new-phase-angles research/fusion/banked_q46_selective27/search/root_refit_k1_from27.json
```

No official salt panel or submission is part of these commands.
''')
print(OUT)
