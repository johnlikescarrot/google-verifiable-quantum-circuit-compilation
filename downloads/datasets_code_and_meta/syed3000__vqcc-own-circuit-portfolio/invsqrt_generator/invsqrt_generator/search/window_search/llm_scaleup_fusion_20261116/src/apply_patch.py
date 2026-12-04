# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0.
# Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon,
# Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Apply proved rewrites (replace/insert/delete by 1-based line of the ORIGINAL kmx), write the
patched .kmx/.kmb, the unified diff, and run the exact whole-circuit equivalence proof.

Patch spec (JSON): {"edits": [{"insert_before": L, "ops": ["CX q1 q2", ...]},
                              {"delete": L, "expect": "CCX q21 q8 q28"}, ...]}
"""
from __future__ import annotations

import difflib
import hashlib
import io
import json
import sys

import kickmix as km

sys.path.insert(0, __file__.rsplit('/', 1)[0])
from kmscan import parse_kmx, parse_line, write_kmx  # noqa: E402
from xmsim import exact_equivalent  # noqa: E402


def apply(ops, spec):
    ins = {}
    dels = set()
    for e in spec['edits']:
        if 'delete' in e:
            L = e['delete']
            assert ops[L - 1].line == e['expect'], (L, ops[L - 1].line, e['expect'])
            dels.add(L - 1)
        else:
            ins.setdefault(e['insert_before'] - 1, []).extend(parse_line(s) for s in e['ops'])
    out = []
    for i, op in enumerate(ops):
        out += ins.get(i, [])
        if i not in dels:
            out.append(op)
    return out


def main(orig_kmx, spec_json, out_dir, nq, width, max_x):
    import os
    os.makedirs(out_dir, exist_ok=True)
    spec = json.load(open(spec_json))
    ops = parse_kmx(orig_kmx)
    new = apply(ops, spec)
    name = spec.get('name', 'patched')
    kmx_path = f'{out_dir}/{name}.kmx'
    write_kmx(new, kmx_path)
    c = km.Circuit.from_file(kmx_path)
    kmb_path = f'{out_dir}/{name}.kmb'
    c.to_file(kmb_path, format='kmb')
    sha = hashlib.sha256(open(kmb_path, 'rb').read()).hexdigest()
    diff = difflib.unified_diff([o.line + '\n' for o in ops], [o.line + '\n' for o in new],
                                fromfile='original.kmx', tofile=f'{name}.kmx', n=2)
    open(f'{out_dir}/{name}.diff', 'w').writelines(diff)
    nb = 1 + max([b for op in new for b in op.bs] + [op.cond for op in new if op.cond is not None])
    ok, rep = exact_equivalent(ops, new, nq, nb, width, max_x)
    st0 = km.Circuit.from_file(orig_kmx).operation_statistics()
    rep.update({'patched_kmb_sha256': sha, 'static_toffoli_like_original': int(st0.num_toffoli_like),
                'static_toffoli_like_patched': int(c.operation_statistics().num_toffoli_like),
                'num_qubits_patched': int(c.num_qubits), 'num_ops_patched': len(c),
                'exact_equivalent': ok})
    json.dump(rep, open(f'{out_dir}/{name}.exact_proof.json', 'w'), indent=1)
    print(json.dumps(rep, indent=1))
    return ok


if __name__ == '__main__':
    sys.exit(0 if main(sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4]), int(sys.argv[5]),
                       int(sys.argv[6])) else 1)
