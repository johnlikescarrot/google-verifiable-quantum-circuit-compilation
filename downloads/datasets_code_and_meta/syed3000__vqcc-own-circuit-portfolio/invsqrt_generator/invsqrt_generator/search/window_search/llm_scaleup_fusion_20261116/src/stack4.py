# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Stack4 (Colab VM only): splice stage-(a)-valid Antigravity window rewrites, whose line numbers refer to row25.kmx,
into the stack3 build (W02975 + W02950 + P000), then prove the whole circuit exactly against row25.

Line map: stack3 = row25 with edits that all lie before the first AG window, so the map is a pure shift
d = len(stack3) - len(row25); this is PROVED, not assumed: stack3[s + d:] must equal row25[s:] line for line from the
first AG window to the end, and every window's row25 text must equal the task's window text and the stack3 text at
s + d.
Fresh bits: every bit index >= the base's bit count must be unused by row25 and stack3 and, in every rewrite, first
touched by an unconditional BIT_STORE0/BIT_STORE1 at window depth 0 (so a fresh bit reused by two disjoint windows is
dead between them; stage (a) also enumerates both entry values of every fresh bit).
Exact check (XMSim, all 3,133,452 x, all HMR outcomes, HMRs coupled by order as in xm_pair.py): final qubits, sign
polynomial and ordered Z_POW list equal (= exact_equivalent, the stack3 gate); bits are compared on every base bit
(b0 .. nb_base-1) and the fresh scratch bits are listed separately.

usage: stack4.py build --base row25.kmx --stack stack3.kmx --tasks tasks.json --prop ID:file [--prop ID:file] --out DIR --name N
       stack4.py pair A B out.json [--nb-base 9107]     (kmx or kmb; exact coupled comparison)"""
import argparse
import hashlib
import json
import os
import sys
import tempfile
import time
from fractions import Fraction

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kmscan import parse_kmx, TOFFOLI_LIKE  # noqa: E402
from xmsim import XMSim, polys_equal  # noqa: E402

NQ, WIDTH, MAXX = 43, 22, 3133452
STACK3_EXPECTED = Fraction(11717, 8)


def load(p):
    if p.endswith('.kmb'):
        import kickmix as km
        t = tempfile.mktemp(suffix='.kmx')
        km.Circuit.from_file(p).to_file(t, format='kmx')
        p = t
    return parse_kmx(p)


def bits_of(op):
    return set(op.bs) | ({op.cond} if op.cond is not None else set())


def nbits(*opss):
    return 1 + max(b for ops in opss for op in ops for b in bits_of(op))


def compare(ops_a, ops_b, nb_base):
    ha = [o for o in ops_a if o.name == 'HMR']
    hb = [o for o in ops_b if o.name == 'HMR']
    assert len(ha) == len(hb), (len(ha), len(hb))
    nb = nbits(ops_a, ops_b)
    xs = np.arange(1, MAXX + 1, dtype=np.uint64)
    mid, ctr = {}, [0]
    for oa, ob in zip(ha, hb):
        mid[id(oa)] = mid[id(ob)] = ctr[0]
        ctr[0] += 1
    sims = []
    for ops in (ops_a, ops_b):
        s = XMSim(len(xs), NQ, nb, max_terms=4096)
        s.track_phase = True
        s.mid, s.mid_counter = mid, ctr
        s.write_int_register(list(range(WIDTH)), xs)
        for op in ops:
            s.step(op)
        sims.append(s)
    a, b = sims
    v = a.valid
    diff_bits = [i for i in range(nb) if not polys_equal(a.b[i], b.b[i], v)]
    rep = dict(inputs=int(len(xs)), measurement_vars=[a.nm, b.nm], hmr=len(ha), nbits_compared=nb, nb_base=nb_base)
    rep['qubits_equal'] = all(polys_equal(a.q[i], b.q[i], v) for i in range(NQ))
    rep['sign_equal'] = polys_equal(a.sign, b.sign, v)
    rep['zpow_equal'] = len(a.zpow) == len(b.zpow) and all(
        ea == eb and polys_equal(pa, pb, v) for (ea, pa), (eb, pb) in zip(a.zpow, b.zpow))
    rep['zpow_count'] = [len(a.zpow), len(b.zpow)]
    rep['bits_equal_all'] = not diff_bits
    rep['bits_equal_base'] = not [i for i in diff_bits if i < nb_base]
    rep['bits_differing'] = diff_bits[:64]
    rep['scratch_zero_b'] = all(not b.norm(b.q[i]) for i in range(WIDTH, NQ))
    rep['exact_equivalent'] = rep['qubits_equal'] and rep['sign_equal'] and rep['zpow_equal']
    return rep


def window_depth_check(new_ops, fresh):
    """First touch of each fresh bit must be an unconditional BIT_STORE0/1 at window depth 0; depth must stay >= 0
    and return to 0."""
    depth, seen, first = 0, set(), {}
    for o in new_ops:
        for fb in sorted(bits_of(o) & fresh):
            if fb not in seen:
                assert o.name in ('BIT_STORE0', 'BIT_STORE1') and o.cond is None and depth == 0, ('fresh first touch', o.line)
                seen.add(fb)
                first[fb] = o.line
        if o.name == 'PUSH_CONDITION':
            depth += 1
        elif o.name == 'POP_CONDITION':
            depth -= 1
            assert depth >= 0, o.line
    assert depth == 0, 'unbalanced PUSH/POP in rewrite'
    return first


def build(a):
    import kickmix as km
    import wcheck
    t0 = time.time()
    T = {t['id']: t for t in json.load(open(a.tasks))['tasks']}
    base = parse_kmx(a.base)
    stk = parse_kmx(a.stack)
    nb_base = nbits(base)
    used_stack = set().union(*(bits_of(o) for o in stk))
    d = len(stk) - len(base)
    edits = []
    for spec in a.prop:
        tid, path = spec.split(':', 1)
        t = T[tid]
        text = open(path).read()
        r = wcheck.Task(t).check(text)
        assert r['status'] == 'valid', (tid, r)
        s, e = t['line_first'] - 1, t['line_last'] - 1
        win = t['window'].rstrip('\n')
        assert '\n'.join(o.line for o in base[s:e + 1]) == win, (tid, 'row25 window text mismatch')
        nw = wcheck.parse_ops(text)
        fresh = set().union(*(bits_of(o) for o in nw)) - set(range(nb_base))
        assert not (fresh & used_stack), (tid, 'fresh bit already used in the stack build', sorted(fresh & used_stack))
        first = window_depth_check(nw, fresh)
        oh = [o for o in base[s:e + 1] if o.name == 'HMR']
        nh = [o for o in nw if o.name == 'HMR']
        assert len(oh) == len(nh)
        edits.append(dict(s=s, e=e, new=nw, task=tid, path=path, stage_a=r, fresh=sorted(fresh), fresh_first=first,
                          saving=Fraction(str(r['saving_expected_toffoli'])), hmr_old=[o.line for o in oh],
                          hmr_new=[o.line for o in nh], proposal_sha256=hashlib.sha256(text.encode()).hexdigest()))
    edits.sort(key=lambda x: x['s'])
    for x, y in zip(edits, edits[1:]):
        assert x['e'] < y['s'], 'overlapping windows'
    s_min = edits[0]['s']
    assert s_min + d >= 0
    assert [o.line for o in stk[s_min + d:]] == [o.line for o in base[s_min:]], 'stack3 suffix != row25 suffix: not a pure shift'
    joined = '\n'.join(o.line for o in stk)
    for x in edits:
        win = '\n'.join(o.line for o in base[x['s']:x['e'] + 1])
        assert '\n'.join(o.line for o in stk[x['s'] + d:x['e'] + d + 1]) == win
        x['stack3_lines'] = [x['s'] + d + 1, x['e'] + d + 1]
        x['window_text_occurrences_in_stack3'] = joined.count(win)
    new, pos = [], 0
    for x in edits:
        new += stk[pos:x['s'] + d]
        new += x['new']
        pos = x['e'] + d + 1
    new += stk[pos:]
    fresh_all = sorted(set().union(*(set(x['fresh']) for x in edits)))
    reuse = {fb: [x['task'] for x in edits if fb in x['fresh']] for fb in fresh_all}
    os.makedirs(a.out, exist_ok=True)
    kmx = f'{a.out}/{a.name}.kmx'
    open(kmx, 'w').write(''.join(o.line + '\n' for o in new))
    c = km.Circuit.from_file(kmx)
    kmb = f'{a.out}/{a.name}.kmb'
    c.to_file(kmb, format='kmb')
    sha = hashlib.sha256(open(kmb, 'rb').read()).hexdigest()
    t1 = time.time()
    rep = compare(base, new, nb_base)
    saving = sum((x['saving'] for x in edits), Fraction(0))
    rep.update(name=a.name, windows=[x['task'] for x in edits],
               edits=[{k: (str(v) if isinstance(v, Fraction) else v) for k, v in x.items() if k != 'new'} for x in edits],
               line_shift_row25_to_stack3=d, base_kmx=a.base, stack_kmx=a.stack,
               base_sha256=hashlib.sha256(open(a.base, 'rb').read()).hexdigest(),
               stack_sha256=hashlib.sha256(open(a.stack, 'rb').read()).hexdigest(),
               fresh_bits=fresh_all, fresh_bit_windows=reuse, nb_base=nb_base,
               saving_expected_toffoli=str(saving), expected_toffoli=str(STACK3_EXPECTED - saving),
               expected_toffoli_float=float(STACK3_EXPECTED - saving), kmx=kmx, kmb=kmb, kmb_sha256=sha,
               kmx_sha256=hashlib.sha256(open(kmx, 'rb').read()).hexdigest(), num_ops_kmx_lines=len(new),
               num_qubits=int(c.num_qubits), static_toffoli_like=int(c.operation_statistics().num_toffoli_like),
               static_toffoli_like_stack3=sum(1 for o in stk if o.name in TOFFOLI_LIKE),
               seconds_build=round(t1 - t0, 1), seconds_xmsim=round(time.time() - t1, 1))
    json.dump(rep, open(f'{a.out}/{a.name}.exact_proof.json', 'w'), indent=1)
    print(json.dumps(rep))
    return 0 if rep['exact_equivalent'] else 1


def pair(a):
    t0 = time.time()
    A, B = load(a.A), load(a.B)
    rep = compare(A, B, a.nb_base)
    rep.update(a=a.A, b=a.B, seconds=round(time.time() - t0, 1))
    json.dump(rep, open(a.out, 'w'), indent=1)
    print(json.dumps(rep))
    return 0 if rep['exact_equivalent'] else 1


def main():
    ap = argparse.ArgumentParser()
    sp = ap.add_subparsers(dest='cmd', required=True)
    b = sp.add_parser('build')
    b.add_argument('--base', required=True); b.add_argument('--stack', required=True); b.add_argument('--tasks', required=True)
    b.add_argument('--prop', action='append', required=True); b.add_argument('--out', required=True); b.add_argument('--name', required=True)
    p = sp.add_parser('pair')
    p.add_argument('A'); p.add_argument('B'); p.add_argument('out'); p.add_argument('--nb-base', type=int, default=9107)
    a = ap.parse_args()
    sys.exit(build(a) if a.cmd == 'build' else pair(a))


if __name__ == '__main__':
    main()
