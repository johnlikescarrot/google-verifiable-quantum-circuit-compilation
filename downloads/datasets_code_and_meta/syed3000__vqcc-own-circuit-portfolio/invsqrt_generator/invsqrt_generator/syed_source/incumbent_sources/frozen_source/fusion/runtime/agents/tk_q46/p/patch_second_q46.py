# Copyright 2026 Syed Asad Ali. SPDX-License-Identifier: Apache-2.0.
# Credits: Opus and Astra.
"""tk_q46: SECOND table load from a work-cap-19 second_framed certificate (27 outside owners + 19 = 46), emitted by
p/q46_loaders.py (cap-aware copy of the lead's q47_loaders_lead.py: same load() steps, the cap/peak asserts read the
certificate). Env TK46_SECOND_JSON overrides the certificate. Replaces only tables07.load_joint16 for variant='second'.
"""
from pathlib import Path
import hashlib, importlib.util, os, sys

HERE = Path(__file__).resolve().parent
LOADERS = HERE / 'q46_loaders.py'
if not LOADERS.exists():
    LOADERS = Path('/Users/asad.ali/codex quantum/fusion3_reduced_anchor/reference_build/incumbent_sources/frozen_source/fusion/runtime/agents/tk_q46/p/q46_loaders.py')
DEFAULT = '/Users/asad.ali/codex quantum/fusion3_reduced_anchor/reference_build/incumbent_sources/frozen_source/fusion/runtime/agents/tk_q46/certs/second_cap19_83_v9H90006.json'
REPORT = {}


def apply(ctx):
    os.environ.setdefault('TK46_SECOND_JSON', DEFAULT)
    REPORT['certificate'] = os.environ['TK46_SECOND_JSON']
    REPORT['certificate_sha256'] = hashlib.sha256(Path(REPORT['certificate']).read_bytes()).hexdigest()
    name = 'tk46_q46_second_loader'
    if name not in sys.modules:
        spec = importlib.util.spec_from_file_location(name, LOADERS)
        module = importlib.util.module_from_spec(spec)
        sys.modules[name] = module
        spec.loader.exec_module(module)
    q46 = sys.modules[name]
    tables = ctx.tables
    adapted = q46.adapter(tables)
    original = tables.load_joint16

    def load_joint16(builder, address7, *, variant, debts):
        if variant == 'second':
            return adapted.load_joint16(builder, address7, variant='second', debts=debts)
        return original(builder, address7, variant=variant, debts=debts)
    tables.load_joint16 = load_joint16
