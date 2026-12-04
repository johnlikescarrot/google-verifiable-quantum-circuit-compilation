# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0.
# Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Freeze the qualified Q45 half-numerator phase38 source and exact proof."""
from pathlib import Path
import hashlib
import json
import shutil

HERE=Path(__file__).resolve().parent
OUT=HERE/'banked_q45_half_phase38'
assert not OUT.exists(), 'Never overwrite an existing frozen bank.'
qualified=HERE/'precision/root12_half_q45_phase38_finished'
proof=json.loads((qualified/'q45_half_phase38.proof.json').read_text())
assert proof['status']=='QUALIFIED_EXACT_ALL_DOMAIN_ALL_HMR_NEW_PHASE'
assert proof['proved_inputs']==3133452 and proof['accuracy']['failures']==0
assert proof['circuit_sha256']=='e18c44c267cd111949e2d70a65e907fe58300d19cfb873c9aed20c269b61d0a4'
OUT.mkdir()
files=['width_probe.py','patch_divider_precision.py','precision_hret.py','patch_phase_angles.py',
       'precision_sensitivity.py','product_precision.py','prove_precision.py','finish_candidate.py',
       'patch_tail_native.py','block_replay_own.py','paid_R_cleanup45.py',
       'width_patches/patch_w47_body.py','width_patches/patch_hret_sat_s15a.py',
       'endpoint45_core.py','patch_coef_inverse45.py','patch_half_numerator.py',
       'patch_half_zero_feed.py','second_loader_absent_zero.py','endpoint38_core.py',
       'patch_half_endpoint38.py','root12_half_product.py','root12_half_rounding.py',
       'root11_product.py','root11_extra_bit_phase.py','refit_half_phase38.py',
       'search/t17_dirty45_plan.json','search/t17_tail_plan.json',
       'search/root12_half_lastzero_baseline38_native_model.json',
       'search/root12_half_lastzero_baseline_phase38.json']
manifest={}
for name in files:
    src=HERE/name;dest=OUT/name;dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(src,dest)
    manifest[name]=hashlib.sha256(dest.read_bytes()).hexdigest()
for name in ('q45_half_phase38.kmb','q45_half_phase38.build.json','q45_half_phase38.proof.json','final_text.kmx'):
    src=qualified/name;dest=OUT/name;shutil.copy2(src,dest)
    manifest[name]=hashlib.sha256(dest.read_bytes()).hexdigest()
(OUT/'runtime').symlink_to(HERE/'runtime',target_is_directory=True)
report=dict(status='FROZEN_QUALIFIED_SOURCE_SNAPSHOT',required_prepared_runtime=str(HERE/'runtime'),
    files=manifest,raw_circuit_sha256='f9c4ee54f5643ca0783a22e9b5c6be15cc6c5cf8ccd16b4d129f896e4b1b5008',
    qualified_circuit_sha256=proof['circuit_sha256'],modelled_cost=proof['cost_model']['modelled_cost'],
    previous_bank_cost=79392.63819435214,improvement_over_previous_bank=79392.63819435214-proof['cost_model']['modelled_cost'],
    official_salt_panels_run=0,no_submission=True)
(OUT/'SOURCE_MANIFEST.json').write_text(json.dumps(report,indent=2)+'\n')
(OUT/'README.md').write_text('''# Qualified Q45 half-numerator phase38 source snapshot

This own-source snapshot uses the unchanged prepared runtime at `../runtime`.
The original package remains immutable. `research/fusion/setup_runtime.py`
recreates the shared runtime from the verified package if needed.

The circuit passed every one of3,133,452 original inputs and every HMR branch,
with restored input, zero scratch/resets, and zero accuracy failures. Its
phase hash is `ea8c8df38ca0d5e90c1694359005ab932b5b7002bd49ec32e4a3a2d2d343efa6`.
The minimum measured phase margin is53,678,717 units64. The circuit uses45
qubits, mean1512.5703125 Toffolis,1 T gate, and34 generic rotations.
The modelled rotation charge is243.81865052475584, giving total cost
79,048.75333611401. This improves the previous Q46 bank by343.88485823813.
No official salt panel or submission was run.

Circuit SHA256: `e18c44c267cd111949e2d70a65e907fe58300d19cfb873c9aed20c269b61d0a4`.
The proof and build records are beside the circuit. The source manifest binds
every frozen source/model file and the unchanged prepared runtime dependency.

The product uses floor(seed/2), a15-bit consuming word, and a zero final carry.
Its literal-zero dividend bit has no physical owner outside the divider.
The additional quotient sign overwrites unused remainder bit u12 reversibly,
and the ring27 endpoint restores all data before the original divider inverse.

Rebuild from the frozen source:

```bash
cd /workspace/scratch/394c5ff892d3/recovered/candidate32
FUSION_TAIL_PLAN=/workspace/scratch/394c5ff892d3/recovered/candidate32/research/fusion/banked_q45_half_phase38/search/t17_dirty45_plan.json PYTHONPATH=/workspace/scratch/394c5ff892d3/recovered/candidate32/runtime_deps OPENBLAS_NUM_THREADS=1 /usr/bin/python3.13 research/fusion/banked_q45_half_phase38/width_probe.py --base 45 --pack --endpoint45 --coefinverse45 --native-tail --strict --windows '' --precision-k 0 --precision-start 27 --half-numerator --half-zero-feed --half-absent-zero --half-last-zero --half-phase38 --angles research/fusion/banked_q45_half_phase38/search/root12_half_lastzero_baseline_phase38.json --out research/fusion/banked_q45_half_phase38/rebuild_raw
PYTHONPATH=/workspace/scratch/394c5ff892d3/recovered/candidate32/runtime_deps OPENBLAS_NUM_THREADS=1 /usr/bin/python3.13 research/fusion/banked_q45_half_phase38/finish_candidate.py research/fusion/banked_q45_half_phase38/rebuild_raw/study.kmx --out research/fusion/banked_q45_half_phase38/rebuild_final --name q45_half_phase38 --Q 45 --native-tail --new-phase-angles research/fusion/banked_q45_half_phase38/search/root12_half_lastzero_baseline38_native_model.json
```

The raw rebuilt circuit must have SHA256
`f9c4ee54f5643ca0783a22e9b5c6be15cc6c5cf8ccd16b4d129f896e4b1b5008`.
The final circuit must have the qualified SHA256 above. The full-domain proof
is rerun by the second command; a partial or model-only check is insufficient.
''')
print(json.dumps(dict(directory=str(OUT),**{k:report[k] for k in ('qualified_circuit_sha256','modelled_cost','improvement_over_previous_bank')}),indent=2))
