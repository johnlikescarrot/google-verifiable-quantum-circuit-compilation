# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Checker feedback for the try-check-fix loop (Colab VM). The verdict is wcheck.Task.check UNCHANGED (copied
from llm_scaleup_fusion_20261116/src, sha 736d59e3...); this module only turns it into the next user message:
  parse/resource/structure error -> the reason;
  not_equivalent -> one concrete reachable counterexample (entry qubits and bits, fresh bits, HMR outcomes) with
                    the original's and the proposal's final values and sign, plus how many cases differ;
  not_cheaper    -> both expected costs (and static Toffoli-like counts);
  missing        -> no <window> block and no NO_CHEAPER in the final answer.
The counterexample is re-simulated from the same row tables the checker used, so it is exact."""
from __future__ import annotations

import numpy as np

import wcheck

ROUNDS_MAX = 6
TAIL = ("Revise your window. End your reply with the complete replacement window inside <window> and </window>, "
        "or with the single word NO_CHEAPER (after a short reason) if you are now confident that no cheaper exactly "
        "equivalent window exists.")

_CACHE = {}


def get_task(t):
    tk = _CACHE.get(t['id'])
    if tk is None:
        tk = wcheck.Task(t)
        _CACHE[t['id']] = tk
    return tk


def _fmt(vals):
    return ' '.join('%s=%d' % (k, v) for k, v in vals)


def counterexample(tk, text, res):
    """Exact counterexample for a not_equivalent proposal (row = the checker's first_bad_row)."""
    new = wcheck.parse_ops(text)
    q1, b1, s1, _ = wcheck.simulate(new, tk.q0, tk.b0, tk.outcomes, tk.N)
    q0, b0, s0, _ = tk.ref
    r = int(res['first_bad_row'])
    diff = np.zeros(tk.N, dtype=bool)
    names = []
    for q in tk.wq:
        if q in tk.dead_q:
            continue
        d = q0[q] != q1[q]
        diff |= d
        if d[r]:
            names.append('q%d' % q)
    for b in tk.wb:
        if b in tk.dead_b:
            continue
        d = b0[b] != b1[b]
        diff |= d
        if d[r]:
            names.append('b%d' % b)
    d = s0 != s1
    diff |= d
    if d[r]:
        names.append('sign')
    wsum = float(tk.w.sum())
    frac = float(tk.w[diff].sum()) / wsum if wsum > 0 else 0.0
    entry_q = [('q%d' % q, int(tk.q0[q][r])) for q in tk.wq]
    entry_b = [('b%d' % b, int(tk.b0[b][r])) for b in tk.wb]
    fresh = [('b%d' % b, int(tk.b0[b][r])) for b in tk.fresh]
    outs = [('m%d' % (j + 1), int(tk.outcomes[j][r])) for j in range(tk.k)]
    live_b = [b for b in tk.wb if b not in tk.dead_b]
    fin0 = [('q%d' % q, int(q0[q][r])) for q in tk.wq if q not in tk.dead_q] + \
           [('b%d' % b, int(b0[b][r])) for b in live_b] + [('sign_flip', int(s0[r]))]
    fin1 = [('q%d' % q, int(q1[q][r])) for q in tk.wq if q not in tk.dead_q] + \
           [('b%d' % b, int(b1[b][r])) for b in live_b] + [('sign_flip', int(s1[r]))]
    return dict(row=r, wires=names, entry_q=entry_q, entry_b=entry_b, fresh=fresh, outcomes=outs,
                final_orig=fin0, final_new=fin1, n_bad=int(diff.sum()), n_cases=int(tk.N), frac=frac,
                all_bad=res.get('why', ''))


def verdict(t, kind, text, content=''):
    """kind/text from run_scale.extract. Returns (result dict, feedback message or None when the window stops)."""
    if kind == 'none':
        return {'status': 'none'}, None
    if kind != 'window':
        res = {'status': 'missing'}
        msg = ("Checker result: NO ANSWER. Your previous reply contained no <window>...</window> block and no "
               "NO_CHEAPER (it may have ended while still thinking). " + TAIL)
        return res, msg
    tk = get_task(t)
    res = tk.check(text)
    st = res['status']
    if st == 'valid':
        return res, None
    if st in ('bad_syntax', 'bad_resource', 'bad_structure'):
        msg = ("Checker result: REJECTED (%s): %s. Use only the listed qubits, bits and fresh bits, the ops of the "
               "format (qubit operands are qN, bit operands bN), the same number of HMR ops, and balanced "
               "PUSH_CONDITION/POP_CONDITION. " % (st, res.get('why', '')) + TAIL)
        return res, msg
    if st == 'not_cheaper':
        msg = ("Checker result: EQUIVALENT BUT NOT CHEAPER. Your window is exactly equivalent on every reachable "
               "entry state and every measurement outcome, but its expected Toffoli-like cost is %.6g (%d static "
               "Toffoli-like ops) versus %.6g (%d static) for the original. A valid answer needs an expected cost "
               "strictly below %.6g. " % (res['exp_new'], res['static_new'], res['exp_orig'], res['static_orig'],
                                          res['exp_orig']) + TAIL)
        return res, msg
    # not_equivalent
    try:
        ce = counterexample(tk, text, res)
    except Exception as e:  # noqa
        res['ce_error'] = str(e)[:200]
        msg = "Checker result: NOT EQUIVALENT (%s). " % res.get('why', '') + TAIL
        return res, msg
    res['counterexample'] = ce
    parts = ["Checker result: NOT EQUIVALENT (%s; expected cost of your window %.6g vs original %.6g)."
             % (res.get('why', ''), res['exp_new'], res['exp_orig']),
             "Concrete counterexample (a reachable entry state: it satisfies every entry fact):",
             "  entry qubits: " + _fmt(ce['entry_q'])]
    if ce['entry_b']:
        parts.append("  entry bits: " + _fmt(ce['entry_b']))
    if ce['fresh']:
        parts.append("  fresh bits at entry: " + _fmt(ce['fresh']))
    if ce['outcomes']:
        parts.append("  HMR outcomes (k-th HMR of either window): " + _fmt(ce['outcomes']))
    parts.append("  original final: " + _fmt(ce['final_orig']))
    parts.append("  your final:     " + _fmt(ce['final_new']))
    parts.append("  differing here: " + ', '.join(ce['wires']))
    parts.append("Over all %d checked cases (reachable entry states x HMR outcomes x fresh-bit values) your window "
                 "differs in %d (probability %.4g under the exact entry distribution)." %
                 (ce['n_cases'], ce['n_bad'], ce['frac']))
    parts.append(TAIL)
    return res, '\n'.join(parts)
