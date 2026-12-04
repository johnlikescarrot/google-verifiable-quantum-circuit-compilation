#!/usr/bin/env python3
# Copyright 2026 Syed Asad Ali. SPDX-License-Identifier: Apache-2.0. Credits: Opus and Astra.
"""Append a qualified candidate's row to RESULTS.md from runs/NAME/final/QUALIFICATION.json."""
import json, sys
from pathlib import Path
FG = Path(__file__).resolve().parents[1]
name, description = sys.argv[1], sys.argv[2]
q = json.loads((FG / 'runs' / name / 'final' / 'QUALIFICATION.json').read_text())
assert q['status'] == 'QUALIFIED_EXACT_PROOF_AND_FOUR_KME_SALTS'
m = json.loads((FG / 'runs' / name / 'final' / f'{name}.build.json').read_text())['cost_model']
s = q['scores']
row = (f"| {name} ({description}) | {q['Q']} | {m['toffoli_like']:,.4f} | {m['T']:.0f} | {m['generic_rotations']:.0f} | "
       f"{s['default']:,.4f} | {s['1']:,.4f} | {s['2']:,.4f} | {s['3']:,.4f} | {q['maximum_measured_cost']:,.4f} | "
       f"{q['kmb_sha256'][:8]}...{q['kmb_sha256'][-5:]} |\n")
path = FG / 'RESULTS.md'
text = path.read_text()
assert f'| {name} (' not in text, 'already recorded'
anchor = text.index('\nEvidence for every row:')
path.write_text(text[:anchor].rstrip('\n') + '\n' + row + text[anchor:])
print(row)
