#!/usr/bin/env python3
# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Retarget exact frozen reciprocal packet function ASTs to installed submitted V12.

No old configured builder is imported. D42's actual inverse_with_zero stays
installed, so the already included144T deep-zero saving is never added again.
Only the two extraction entry points are replaced by the exact2068 bodies.
This adapter alone is not a phase proof or a whole-decoder qualification.
"""
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path
from types import ModuleType, SimpleNamespace
import ast
import hashlib
import importlib
import sys

ROOT = Path(__file__).resolve().parents[2]
FROZEN = ROOT / 'latest0130/work/structural_designs'
PACKET_FILE = FROZEN / 'reciprocal_k24_carry_packet_2062.py'
NEW_FILE = FROZEN / 'v12_controlled_reciprocal_packets_2068.py'
DEEP_FILE = FROZEN / 'v12_deep_norm_zero_2071.py'
PINS = {
    PACKET_FILE: '564d0f376cc3569f100d3186c77627e55bbd3cb64f7f3c47fb3dc8136f091c5e',
    NEW_FILE: 'f263c5078cc2c12af89ef0d4654cfd1dc722014a656d59e283054cdecbf8d83c',
    DEEP_FILE: '751bb2be80d30dac377338e8fa754d5dad06415d617a26ab173c714778075c32',
}


def sha(path):
    with Path(path).open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def exact_definitions(path, names, module_name, globals):
    assert sha(path) == PINS[path]
    tree = ast.parse(path.read_text())
    selected = [node for node in tree.body if isinstance(node, (ast.FunctionDef, ast.ClassDef)) and node.name in names]
    assert {node.name for node in selected} == set(names)
    module = ModuleType(module_name)
    module.__file__ = str(path)
    module.__dict__.update(globals)
    sys.modules[module_name] = module
    # Nodes are compiled literally: only their global object bindings change.
    subset = ast.Module(body=selected, type_ignores=[])
    exec(compile(subset, str(path), 'exec'), module.__dict__)
    module.function_AST_sha256 = {
        node.name: hashlib.sha256(ast.dump(node, include_attributes=False).encode()).hexdigest()
        for node in selected
    }
    return module


def owners(key):
    for path, digest in PINS.items():
        assert sha(path) == digest
    assert Path(key.__file__).resolve().is_relative_to(ROOT / 'submitted_runtime')
    assert key.Controller.inverse_with_zero.__module__ == 'subfield64_norm_upgrade'
    assert not any(name.startswith(('v12_reciprocal_deep_whole_builder', 'v12_controlled_reciprocal_packets',
                                    'v12_reciprocal_early_packets', 'reciprocal_k24_carry_packet'))
                   for name in sys.modules)
    pair_phase = importlib.import_module('reopen_quotient_pair_phase84')
    assert Path(pair_phase.__file__).resolve().is_relative_to(ROOT / 'submitted_runtime')
    A, B = key.P.Seam.Div.A, key.P.Seam.B
    packet = exact_definitions(PACKET_FILE, ('Record', 'scaled_product', 'prefix', 'closing'),
                              'owned_submitted_reciprocal_packet2062',
                              dict(dataclass=dataclass, A=A, B=B, PairPhase=pair_phase))
    packet.A, packet.B, packet.PairPhase = A, B, pair_phase
    changed = exact_definitions(NEW_FILE,
                                ('late_prefix', 'late_closing', 'extraction_prefix', 'extraction_closing'),
                                'owned_submitted_reciprocal_extraction2068',
                                dict(Packet=packet, Key=key, P=key.P, Algebra=key.Algebra,
                                     Controller=key.Controller, SPEC=key.SPEC, A=A, B=B, km=key.km,
                                     SimpleNamespace=SimpleNamespace))
    return packet, changed


@contextmanager
def binding(key, event=None):
    packet, changed = owners(key)
    old = key.extraction_prefix, key.extraction_closing
    controller = key.Controller.inverse_with_zero
    arithmetic_closing = key.P.Base.Synthesis.Arithmetic.emit_closing
    padding_closing = key.Padding.closing
    key.extraction_prefix, key.extraction_closing = changed.extraction_prefix, changed.extraction_closing
    if event is not None:
        event.update(packet_function_AST_sha256=packet.function_AST_sha256,
                     extraction_function_AST_sha256=changed.function_AST_sha256,
                     exact_old_function_bodies=True, old_configured_builder_imported=False,
                     D42_controller_kept=True, D42_arithmetic_closing_kept=True, D42_padding_kept=True,
                     Deep_binding_installed=False, deep144_already_in_submitted_baseline=True,
                     old_packet724_additive_gain_credited=False,
                     frozen_source_bindings={str(path.relative_to(ROOT)): digest for path, digest in PINS.items()},
                     current_arithmetic_module=str(Path(packet.A.__file__).resolve().relative_to(ROOT)),
                     current_pair_phase_module=str(Path(packet.PairPhase.__file__).resolve().relative_to(ROOT)))
    try:
        yield packet, changed
    finally:
        assert key.Controller.inverse_with_zero is controller
        assert key.P.Base.Synthesis.Arithmetic.emit_closing is arithmetic_closing
        assert key.Padding.closing is padding_closing
        key.extraction_prefix, key.extraction_closing = old
