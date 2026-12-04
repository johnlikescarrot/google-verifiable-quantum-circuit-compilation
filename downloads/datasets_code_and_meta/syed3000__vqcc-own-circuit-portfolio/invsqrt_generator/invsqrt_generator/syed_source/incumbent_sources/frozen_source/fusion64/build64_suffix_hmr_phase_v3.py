# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0.
# Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro,
# Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science
# supporting the research.
"""Rebuild the frozen parent, then apply the bound temporal phase identity."""
from pathlib import Path
import sys

OWN = Path(__file__).resolve().parent
sys.path.insert(0, str(OWN))
from build64_conditional_early_q import main as parent_main
import suffix_hmr_phase_native_v3


if __name__ == '__main__':
    parent_main()
    position = sys.argv.index('--out')
    suffix_hmr_phase_native_v3.apply(Path(sys.argv[position + 1]))
