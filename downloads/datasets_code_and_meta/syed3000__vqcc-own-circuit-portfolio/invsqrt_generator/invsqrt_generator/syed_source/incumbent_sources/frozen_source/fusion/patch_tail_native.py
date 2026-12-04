# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0.
# Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Replay the fully checked t17 decoder directly in the source generator."""
from pathlib import Path
import importlib.util,json,os,sys
HERE=Path(__file__).resolve().parent

def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);sys.modules[name]=m;spec.loader.exec_module(m);return m

def apply(ctx):
    body=sys.modules['variant_patch_patch_w47_body'];tail=body._tail_modules()
    plan=json.loads(Path(os.environ.get('FUSION_TAIL_PLAN',HERE/'search/t17_tail_plan.json')).read_text())
    assert plan['inputs_checked']==3133452 and not plan['external_bits']
    tail['T2']=plan;tail['T2_exit']=plan['exit_owners']
    tail['replay']=load('own_fusion_block_replay',HERE/'block_replay_own.py').replay
    tail['paidR']=load('own_fusion_paid_R_cleanup',HERE/'paid_R_cleanup45.py')
