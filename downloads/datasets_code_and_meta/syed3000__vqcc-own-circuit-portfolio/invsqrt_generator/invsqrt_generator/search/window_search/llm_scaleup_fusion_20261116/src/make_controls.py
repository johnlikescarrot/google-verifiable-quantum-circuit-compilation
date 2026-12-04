# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Control tasks in the scale-up format: P01 (real row21 fusion merge, needs q21=1 => q15=1; known
reference, excluded from the gate) and S01 (easy smoke window, cancel through a SWAP).
usage: make_controls.py compare_tasks.json out.json"""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import winlib, wcheck  # noqa: E402
from facts_run import local_anf  # noqa: E402
from kmscan import parse_line  # noqa: E402
import select_build  # noqa: E402


def build(tid, src, title, smoke=False):
    wq, wb = src['qubits'], src['bits']
    n = len(wq) + len(wb)
    T = []
    for v in range(1 << n):
        bits = {w: (v >> i) & 1 for i, w in enumerate(wq)}
        if any(bits[z] for z in src.get('zero', [])):
            continue
        if any(bits[a] and not bits[b] for a, b in src.get('implies', [])):
            continue
        T.append(v)
    names = ['q%d' % q for q in wq] + ['b%d' % b for b in wb]
    import numpy as np
    F = winlib.facts(np.array(T, dtype=np.int64), names)
    ops = [parse_line(l) for l in src['window'].strip().splitlines()]
    t = dict(id=tid, title=title, line_first=0, line_last=0, n_ops=len(ops), window=src['window'], wires_q=wq,
             wires_b=wb, ancillas=[], fresh_bits=src.get('fresh_bits', []) or select_build.FRESH, T=T, W=[1] * len(T),
             denom=len(T), dead_qubits=[], dead_bits=[], ztest='n/a', facts=F, facts_text=winlib.facts_text(F),
             local=local_anf(ops, wq, wb), control=True, smoke=smoke, ref=src.get('ref'))
    tk = wcheck.Task(t)
    t['exp_cost'] = tk.exp_orig; t['static_orig'] = tk.static_orig; t['rows'] = tk.N
    t['lower_bound'] = tk.lower_bound(); t['headroom'] = t['exp_cost'] - t['lower_bound']
    t['prompt'] = select_build.user_prompt(t)
    r = tk.check(src['ref'])
    assert r['status'] == 'valid', (tid, r)
    return t


def main():
    C = {t['id']: t for t in json.load(open(sys.argv[1]))}
    out = [build('P01_row21_control', C['P01_fusion_q28_real'],
                 'Window P01 from an earlier version of our fusion circuit'),
           build('S01_smoke', C['P05_cancel_swap'], 'Window S01 (small test window)', smoke=True)]
    json.dump(out, open(sys.argv[2], 'w'))
    for t in out:
        print(t['id'], 'cost', t['exp_cost'], 'LB', t['lower_bound'])
        print(t['prompt'])


if __name__ == '__main__':
    main()
