# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0.
# Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Frozen CLI for the row12 temporal phase and early bank retirement."""
from pathlib import Path
import os,sys
OWN=Path(__file__).resolve().parent
HERE=OWN.parent/'fusion'
for path in(HERE,OWN,HERE/'runtime/tools'):sys.path.insert(0,str(path))
os.environ['JOINT_DIRTY_PHASE_HELPER']=str(OWN/'third_top_phase.py')
os.environ['ROW14_COUPLED_PHASE_HELPER']=str(OWN/'row13_early_bank_retire_phase_v1.py')
os.environ['ROW14_COUPLED_PHASE_SHA256']='e39ecad78d744a1799003bedcb38aa1a6d6f1ea89ca1583072f1b3cbf30c8043'
os.environ['ROW12_EARLY_PHASE_HELPER']=str(OWN/'row12_early_bank_phase_pair_v1.py')
os.environ['ROW12_EARLY_PHASE_SHA256']='67881d75ecfa613f2248bae021a3ddc1e3d662736ed5483e81f1322f91048a66'
import build_variant as bv
import row12_temporal_early_bank_v1
old_apply=bv.PatchSet.apply
def patched(self,ctx):
    old_apply(self,ctx)
    row12_temporal_early_bank_v1.apply(ctx)
bv.PatchSet.apply=patched
from build64_decoder_seven_products import main
if __name__=='__main__':main()
