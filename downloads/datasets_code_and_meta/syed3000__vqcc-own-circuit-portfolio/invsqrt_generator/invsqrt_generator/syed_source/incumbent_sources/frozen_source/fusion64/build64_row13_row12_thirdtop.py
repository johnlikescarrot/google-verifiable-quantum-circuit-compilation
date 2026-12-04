# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0.
# Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Native shared bank CLI plus the three-top inverse row12 patch."""
from pathlib import Path
import os
import sys
OWN = Path(__file__).resolve().parent
HERE = OWN.parent / 'fusion'
for path in (HERE, OWN, HERE / 'runtime/tools'):
    sys.path.insert(0, str(path))
os.environ['JOINT_DIRTY_PHASE_HELPER'] = str(OWN / 'third_top_phase.py')
import build_variant as bv
import row13_row12_thirdtop_v1
old_apply = bv.PatchSet.apply
def patched(self, ctx):
    old_apply(self, ctx)
    row13_row12_thirdtop_v1.apply(ctx)
bv.PatchSet.apply = patched
from build64_decoder_seven_products import main
if __name__ == '__main__':
    main()
