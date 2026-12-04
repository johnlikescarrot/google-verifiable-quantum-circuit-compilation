# Copyright 2026 Syed Asad Ali. SPDX-License-Identifier: Apache-2.0.
# Credits: Opus and Astra.
"""Lead copy of agents/width/patch_second_own.py reading tools/loader_lead/second_cap20_71_v13s7Q210003.json (71 Toffolis, loader agent v13 constructor: output-aware 9-helper bank and in-place full-book plans, sweep 7 worker Q seed 210003).
Agent width: OWN strict-Q47 second loader (cap-20 v5_q47 search result plans/second_cap20_best.json) for the SECOND table load only; Pro 2 q47_loaders.load code reused unchanged.

Source (read-only, unchanged, sha-checked): FG/work/pro2_q47_loader/work/loaders/q47_loader_native_v1/q47_loaders.py
(from research/fusion_gold_shared_20261112/fusion_q47_loader_native_component_20261112_0730.zip).
The first load keeps candidate10's first61 (it fits at 47 once h0 is packed: patch_w47_pack.py).
Replaces only tables07.load_joint16 for variant='second'.
"""
from pathlib import Path
import hashlib, importlib.util, sys

LOADERS = Path('/Users/asad.ali/codex quantum/fusion3_reduced_anchor/reference_build/incumbent_sources/frozen_source/fusion/runtime/tools/loader_lead/'
               'q47_loaders_lead.py')
LOADERS_SHA = None   # filled at first load and reported; the module itself pins its paper JSON by sha
REPORT = {}


def apply(ctx):
    import os
    os.environ['LEAD_SECOND_JSON'] = '/Users/asad.ali/codex quantum/fusion3_reduced_anchor/reference_build/incumbent_sources/frozen_source/fusion/runtime/tools/loader_lead/second_cap20_71_v13s7Q210003.json'
    raw = LOADERS.read_bytes()
    REPORT['q47_loaders_sha256'] = hashlib.sha256(raw).hexdigest()
    name = 'lead_own_q47_second_loader_71'
    if name not in sys.modules:
        spec = importlib.util.spec_from_file_location(name, LOADERS)
        module = importlib.util.module_from_spec(spec)
        sys.modules[name] = module
        spec.loader.exec_module(module)
    q47 = sys.modules[name]
    tables = ctx.tables
    adapted = q47.adapter(tables)
    original = tables.load_joint16

    def load_joint16(builder, address7, *, variant, debts):
        if variant == 'second':
            return adapted.load_joint16(builder, address7, variant='second', debts=debts)
        return original(builder, address7, variant=variant, debts=debts)
    tables.load_joint16 = load_joint16
