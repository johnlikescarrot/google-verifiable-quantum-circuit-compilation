# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0.
# Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Consider exact dirty terminals even when a clean inverse partition exists."""
from pathlib import Path
import importlib.util

def apply(ctx):
    path=Path(__file__).resolve().parent/'runtime/work/c10/narrow/research/stream_phase/inverse_policy_paper.py'
    spec=importlib.util.spec_from_file_location('own_inverse_policy_native_trial',path)
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    ctx.old.divider.inverse_add=module.inverse_add_optimized_paper
