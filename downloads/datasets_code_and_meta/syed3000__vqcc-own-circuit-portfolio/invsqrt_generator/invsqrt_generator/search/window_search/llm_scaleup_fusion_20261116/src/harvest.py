# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Harvest candidate windows (syntactic stage): contiguous balanced spans that start and end on a
Toffoli-like op (CCX/CCZ/CSWAP), hold 2..6 of them, touch at most QMAX qubits, contain no Z_POW/R,
and record the structural links between their Toffolis (same target, shared control, or one
Toffoli's target read by a later Toffoli of the window). Writes windows_cand.json.

usage: harvest.py circuit.kmx out.json [QMAX=12] [KMAX=6]
(v2: windows without a structural link are kept too; the exact lower bound in select_build.py decides.)"""
import json
import sys
from collections import Counter

sys.path.insert(0, __file__.rsplit('/', 1)[0])
from kmscan import parse_kmx, TOFFOLI_LIKE  # noqa: E402
from winlib import depths, balanced_span, window_wires  # noqa: E402


def roles(op):
    """(controls, targets) of a Toffoli-like op."""
    if op.name == 'CCX':
        return set(op.qs[:2]), {op.qs[2]}
    if op.name == 'CSWAP':
        return {op.qs[0]}, set(op.qs[1:])
    return set(op.qs), set()  # CCZ: phase only


def links(tops):
    same_t = shared_c = feed = 0
    for x in range(len(tops)):
        cx, tx = roles(tops[x])
        for y in range(x + 1, len(tops)):
            cy, ty = roles(tops[y])
            if tx & ty:
                same_t += 1
            if cx & cy:
                shared_c += 1
            if tx & cy or (tops[y].name == 'CCZ' and tx & set(tops[y].qs)):
                feed += 1
    return same_t, shared_c, feed


def main(path, out, qmax=12, kmax=6):
    ops = parse_kmx(path)
    db, da = depths(ops)
    T = [i for i, o in enumerate(ops) if o.name in TOFFOLI_LIKE]
    seen = set()
    cands = []
    stats = Counter()
    for a in range(len(T)):
        for k in range(1, kmax):
            if a + k >= len(T):
                break
            s, e, base = balanced_span(db, da, T[a], T[a + k])
            if (s, e) in seen:
                continue
            seen.add((s, e))
            w = ops[s:e + 1]
            if any(o.name in ('Z_POW', 'R') for o in w):
                stats['zpow_or_R'] += 1
                continue
            qs, bs = window_wires(w)
            if len(qs) > qmax:
                stats['too_many_qubits'] += 1
                continue
            tops = [o for o in w if o.name in TOFFOLI_LIKE]
            if not (2 <= len(tops) <= kmax):
                stats['toffoli_count_out_of_range'] += 1
                continue
            st, sc, fd = links(tops)
            if st + sc + fd == 0:
                stats['no_link_kept'] += 1
            hmr = sum(1 for o in w if o.name == 'HMR')
            if hmr > 8:
                stats['too_many_hmr'] += 1
                continue
            stats['kept'] += 1
            cands.append(dict(s=s, e=e, line_first=s + 1, line_last=e + 1, base_depth=base, n_ops=len(w),
                              n_toffoli=len(tops), toffoli_lines=[i + 1 for i in range(s, e + 1)
                                                                  if ops[i].name in TOFFOLI_LIKE],
                              qubits=qs, bits=bs, n_hmr=hmr, same_target=st, shared_control=sc, feed=fd,
                              n_cond_ops=sum(1 for o in w if o.cond is not None) + sum(
                                  1 for i in range(s, e + 1) if db[i] > base)))
    for i, c in enumerate(cands):
        c['id'] = 'W%05d' % i
    json.dump(dict(circuit=path, qmax=qmax, kmax=kmax, stats=dict(stats), windows=cands), open(out, 'w'))
    print(json.dumps(dict(stats)), len(cands))
    print('by n_toffoli', sorted(Counter(c['n_toffoli'] for c in cands).items()))
    print('by qubits', sorted(Counter(len(c['qubits']) for c in cands).items()))
    print('same_target>0', sum(c['same_target'] > 0 for c in cands))


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2], *(int(x) for x in sys.argv[3:]))
