# Copyright 2026 Syed Asad Ali. SPDX-License-Identifier: Apache-2.0.
# Credits: Opus and Astra.
"""LOADER2 copy of tools/loader_lead/patch_second_lead71.py reading the certificate in CERT below (set by mkpin47 in agents/loader2/pin47.sh); sha pinned.
Original header: Lead copy of agents/width/patch_second_own.py reading tools/loader_lead/second_cap20_71_v13s7Q210003.json.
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


CERT = '/Users/asad.ali/codex quantum/fusion3_reduced_anchor/reference_build/incumbent_sources/frozen_source/fusion/runtime/agents/loader2/certs/second_cap20_70nb1.json'
CERT_SHA256 = '6e0407abd14349a802f46be101fa156124443b6783018262b2d46a50429d55c8'


def apply(ctx):
    import os
    assert hashlib.sha256(Path(CERT).read_bytes()).hexdigest() == CERT_SHA256
    os.environ['LEAD_SECOND_JSON'] = CERT
    raw = LOADERS.read_bytes()
    REPORT['q47_loaders_sha256'] = hashlib.sha256(raw).hexdigest()
    name = 'loader2_q47_second_loader_pinned'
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
