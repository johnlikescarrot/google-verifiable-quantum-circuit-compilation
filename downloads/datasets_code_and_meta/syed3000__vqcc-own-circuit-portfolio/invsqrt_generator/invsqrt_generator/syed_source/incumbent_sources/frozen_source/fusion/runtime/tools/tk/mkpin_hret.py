#!/usr/bin/env python3
# Copyright 2026 Syed Asad Ali. SPDX-License-Identifier: Apache-2.0. Credits: Opus and Astra.
"""COMPOSER: freeze width2's SAT-form divider patch (agents/width2/p/patch_hret_q46s.py) for one or more forms, so a
delivered build never depends on environment variables or on files outside agents/composer/p.

    python mkpin_hret.py TAG K:FORM.json [K:FORM.json ...]   ->  agents/composer/p/patch_hret_sat_TAG.py (+ form copies)

The env reading of W2_HRET_SAT is replaced by the frozen forms (copied to agents/composer/p/hret_TAG_sK.json, SHA-256
asserted at import); roles: q16..q20,q42 -> v6..v11, q30 -> next, and v0..v11 -> themselves, s<k+1> -> next.
"""
import hashlib, shutil, sys
from pathlib import Path
FG = Path('/Users/asad.ali/codex quantum/fusion3_reduced_anchor/reference_build/incumbent_sources/frozen_source/fusion/runtime')
P = FG / 'tools/tk'
tag = sys.argv[1]
src = Path('/Users/asad.ali/codex quantum/fusion3_reduced_anchor/reference_build/incumbent_sources/frozen_source/fusion/runtime/agents/width2/p/patch_hret_q46s.py').read_text()
old = """_SAT = {}
for _item in [x for x in os.environ.get('W2_HRET_SAT', '').split(',') if x]:
    _k, _p = _item.split(':', 1)
    _SAT[int(_k)] = _json.loads(Path(_p).read_text())
    assert _SAT[int(_k)]['status'] == 'SAT'
_ROLES = dict(x.split('=') for x in os.environ.get('W2_HRET_SAT_ROLES', 'q16=v6,q17=v7,q18=v8,q19=v9,q20=v10,q42=v11,q30=next').split(','))"""
assert src.count(old) == 1
forms = []
for item in sys.argv[2:]:
    k, path = item.split(':', 1)
    dst = P / f'hret_{tag}_s{k}.json'
    shutil.copy2(path, dst)
    forms.append((int(k), str(dst), hashlib.sha256(dst.read_bytes()).hexdigest()))
new = "_SAT = {}\n"
for k, path, sha in forms:
    new += (f"assert __import__('hashlib').sha256(Path('{path}').read_bytes()).hexdigest() == '{sha}'\n"
            f"_SAT[{k}] = _json.loads(Path('{path}').read_text()); assert _SAT[{k}]['status'] == 'SAT'\n")
new += ("_ROLES = dict(x.split('=') for x in 'q16=v6,q17=v7,q18=v8,q19=v9,q20=v10,q42=v11,q30=next'.split(','))\n"
        "_ROLES.update({'v%d' % i: 'v%d' % i for i in range(12)}); _ROLES.update({'s%d' % (k + 1): 'next' for k in _SAT})")
out = src.replace(old, new)
out = out.replace('"""width2 copy of the divider patch HRET q46 with SAT-form restores:',
                  f'"""COMPOSER FROZEN PIN {tag} (forms: ' + ', '.join(f'k={k} {Path(p).name} sha {s[:12]}' for k, p, s in forms) +
                  '; environment W2_HRET_SAT ignored).\nwidth2 copy of the divider patch HRET q46 with SAT-form restores:', 1)
dst = P / f'patch_hret_sat_{tag}.py'
dst.write_text(out)
print(dst, [(k, s[:12]) for k, _, s in forms])
