#!/usr/bin/env python3
# Copyright 2026 Syed Asad Ali. SPDX-License-Identifier: Apache-2.0.
# Credits: Opus and Astra.
"""Root decoder tail, reordered: a0 without a4, then a4 at the very end with a nested 2-AND program.

In the delivered circuits the decoder computes a4 (wire q8, 4 ANDs) before a0 (wire q13, 4 ANDs, using a4 in its
frames). Exact minimum-AND synthesis (tools/minand_sat_multi.py) shows that, once every other raw address bit is
available, a4 needs only 2 ANDs (nested, one helper wire), and a helper wire is clean at the end of the decoder.
This pass, on a final kmx text:
  (a) deletes a4's accumulation segment and the following CX a4->R (its second copy inside a0's segment cancels it),
  (b) replaces a0's segment by an exact program for the same change of q13 from the wires live there WITHOUT a4
      (helper: the still-clean a4 wire), plus the CX list for the net linear change of the R wire,
  (c) just before the R un-frame (its first reader), computes a4 into the wire that holds it there, from the live
      wires at that point, erasing the helper by HMR + a conditional CZ of its two factor forms.
All tables come from a full-domain simulation (runs/dec/tables2.py, runs/dec/q18check.py); nothing counts before the
exact proof and kme.

Usage: decoder_reorder.py IN.kmx --plan runs/dec/plan2.json --a0 FORM.json --a4 FORM.json --r-terms q7,q10,... --out OUT.kmx
"""
from pathlib import Path
import argparse, json, sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from resynth_seg import frame


def single(form):
    """(inputs, gates, output dict) from either synthesizer's JSON."""
    assert form['status'] == 'SAT'
    out = form['output'] if 'output' in form else form['outputs'][0]
    return form['inputs'], form['gates'], out


def program(form, target, helper_wires, bit):
    names, gates, out = single(form)
    n, k = len(names), len(gates)
    feeding = sorted({x - n for g in gates for x in g['left'] + g['right'] if x >= n})
    assert len(feeding) <= len(helper_wires), ('helpers needed', feeding, helper_wires)
    hw = {g: helper_wires[i] for i, g in enumerate(feeding)}
    assert target not in names and not (set(hw.values()) & set(names))
    def wire(x):
        return names[x] if x < n else hw[x - n]
    body = []
    def product(g, tgt):
        L = [wire(x) for x in gates[g]['left']]; R = [wire(x) for x in gates[g]['right']]
        i, j, cxs, extra = frame(L, R)
        body.extend('CX %s %s' % c for c in cxs)
        body.append('CCX %s %s %s' % (i, j, tgt))
        body.extend('CX %s %s' % c for c in reversed(cxs))
        body.extend('CX %s %s' % (w, tgt) for w in extra)
    if out['constant']:
        body.append('X ' + target)
    for x in out['terms']:
        if x < n:
            body.append('CX %s %s' % (names[x], target))
    for g in range(k):
        if g in hw:
            product(g, hw[g])
            if n + g in out['terms']:
                body.append('CX %s %s' % (hw[g], target))
        else:
            assert n + g in out['terms'], 'gate neither used nor output'
            product(g, target)
    for g in reversed(feeding):
        L = [wire(x) for x in gates[g]['left']]; R = [wire(x) for x in gates[g]['right']]
        i, j, cxs, extra = frame(L, R)
        body.append('HMR %s %s' % (hw[g], bit))
        body.append('PUSH_CONDITION if ' + bit)
        body.extend('CX %s %s' % c for c in cxs)
        body.append('CZ %s %s' % (i, j))
        body.extend('CX %s %s' % c for c in reversed(cxs))
        body.extend('Z ' + w for w in extra)
        body.append('POP_CONDITION')
    return body, k


def safe_bit(lines, start):
    """A classical bit whose next occurrence at or after line index `start` is as an HMR target."""
    for i in range(start, len(lines)):
        tk = lines[i].split()
        if tk and tk[0] == 'HMR':
            cand = tk[2]
            if not any(cand in lines[j].split() for j in range(start, i)):
                return cand
    raise SystemExit('no safe classical bit')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('kmx', type=Path); ap.add_argument('--plan', type=Path, required=True)
    ap.add_argument('--a0', type=Path, required=True); ap.add_argument('--a4', type=Path, required=True)
    ap.add_argument('--r-terms', required=True); ap.add_argument('--out', type=Path, required=True)
    args = ap.parse_args()
    lines = args.kmx.read_text().split('\n')
    P = json.loads(args.plan.read_text()); L = P['lines']
    s8, e8, s13, e13, hi = L['s8'] - 1, L['e8'] - 1, L['s13'] - 1, L['e13'] - 1, L['hi'] - 1     # 0-based line indices
    assert lines[e8] == 'CX q8 q18' and lines[hi] == 'CCX q7 q20 q18', (lines[e8], lines[hi])
    assert s13 == e8 + 1
    # the moved output is inserted just before the R un-frame (line pos_line), where it is first needed
    pos = P['pos_line'] - 1
    assert e13 < pos <= hi and lines[pos] == 'CX q18 q28', lines[pos]
    holder = P['holder_pos'][0]; helpers_pos = list(P['free_pos'])
    a4_body, k4 = program(json.loads(args.a4.read_text()), holder, helpers_pos, safe_bit(lines, pos))
    a0_body, k0 = program(json.loads(args.a0.read_text()), 'q13', ['q8'], safe_bit(lines, e13))
    r_body = ['CX %s q18' % w for w in args.r_terms.split(',') if w]
    new = lines[:s8] + a0_body + r_body + lines[e13:pos] + a4_body + lines[pos:]
    helper_end = helpers_pos
    args.out.write_text('\n'.join(new))
    print(json.dumps(dict(a0_ands=k0, a4_ands=k4, removed_lines=e13 - s8, added_lines=len(a0_body) + len(r_body) + len(a4_body),
                          holder=holder, helper_end=helper_end)))


if __name__ == '__main__':
    main()
