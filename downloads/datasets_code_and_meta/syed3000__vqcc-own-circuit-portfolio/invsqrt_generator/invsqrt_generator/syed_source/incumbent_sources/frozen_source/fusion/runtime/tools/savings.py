#!/usr/bin/env python3
# Copyright 2026 Syed Asad Ali. SPDX-License-Identifier: Apache-2.0. Credits: Opus and Astra.
"""List every agent's SAVINGS.json entries (lead's quick view)."""
import json, time
from pathlib import Path
FG = Path(__file__).resolve().parents[1]
for f in sorted((FG / 'agents').glob('*/SAVINGS.json')):
    age = (time.time() - f.stat().st_mtime) / 60
    try:
        entries = json.loads(f.read_text())
    except Exception as error:
        print(f'{f.parent.name}: unreadable ({error})'); continue
    print(f'== {f.parent.name} (updated {age:.0f} min ago)')
    for e in entries:
        sup = e.get('superseded_by') or ('' if not e.get('supersedes') else 'supersedes ' + str(e.get('supersedes'))[:40])
        print(f"   {e.get('id')}: saving {e.get('saving_expected_toffolis')} Q{e.get('Q')} patch {Path(str(e.get('patch'))).name} {('[' + str(sup)[:60] + ']') if sup else ''}")
