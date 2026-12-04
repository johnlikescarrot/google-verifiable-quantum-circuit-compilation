# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0.
# Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Frozen native shared-bank CLI with the two-CCZ three-row cascade."""
from pathlib import Path
import os
import sys
OWN = Path(__file__).resolve().parent
HERE = OWN.parent / 'fusion'
for path in (HERE, OWN, HERE / 'runtime/tools'):
    sys.path.insert(0, str(path))
os.environ['JOINT_DIRTY_PHASE_HELPER'] = str(OWN / 'third_top_phase.py')
os.environ['ROW14_COUPLED_PHASE_HELPER'] = str(OWN / 'row14_early_product_phase_v2.py')
os.environ['ROW14_COUPLED_PHASE_SHA256'] = 'fea4ead23ed99ce5c140192503a8d1b6e9d3a9cfc0d0e3c5d42c749cfbd28561'
import build_variant as bv
import row14_row13_row12_cascade_v2
old_apply = bv.PatchSet.apply
def patched(self, ctx):
    old_apply(self, ctx)
    row14_row13_row12_cascade_v2.apply(ctx)
bv.PatchSet.apply = patched
from build64_decoder_seven_products import main
if __name__ == '__main__':
    main()
