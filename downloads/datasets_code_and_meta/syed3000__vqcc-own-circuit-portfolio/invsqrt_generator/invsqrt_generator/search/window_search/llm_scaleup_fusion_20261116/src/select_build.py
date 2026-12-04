# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Rank harvested windows by their exact facts, pick a de-duplicated ordered set, and write
tasks.json (checker records + prompt text) for the LLM run.

usage: select_build.py circuit.kmx windows_cand.json facts.jsonl out_tasks.json [--n 240]
       [--max-ops 48] [--max-hmr 5] [--ids-out ids.txt]"""
import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kmscan import parse_line, TOFFOLI_LIKE  # noqa: E402
import wcheck  # noqa: E402
from collections import Counter  # noqa: E402

FRESH = [9107, 9108]


def operand_roles(lines):
    ctrl, tgt = set(), set()
    for s in lines:
        op = parse_line(s)
        if op is None or op.name not in TOFFOLI_LIKE:
            continue
        if op.name == 'CCX':
            ctrl.update(op.qs[:2]); tgt.add(op.qs[2])
        elif op.name == 'CSWAP':
            ctrl.add(op.qs[0]); tgt.update(op.qs[1:])
        else:
            ctrl.update(op.qs)
    return ctrl, tgt


def rel_score(F, ctrl, tgt):
    """Number of non-constant facts touching a Toffoli operand, plus constants on controls."""
    ops_names = {'q%d' % q for q in ctrl | tgt}
    cn = {'q%d' % q for q in ctrl}
    r = 0
    for terms, _ in F['affine']:
        if set(terms) & ops_names:
            r += 1
    for a, _, b, _ in F['implications']:
        if {a, b} & ops_names:
            r += 1
    for terms, _ in F['quadratic']:
        names = set()
        for t in terms:
            names.update(t.split('*'))
        if names & ops_names:
            r += 1
    c = sum(1 for nm, _ in F['constants'] if nm in cn)
    return r, c


SYSTEM = """You optimise small reversible classical circuits ("windows") written in the kickmix text format. Each line is one op.
Semantics (qubits only ever hold classical 0/1 values, no superposition):
- X t: t ^= 1.   CX a t: t ^= a.   CCX a b t: t ^= a AND b (a Toffoli).   SWAP a b: exchange.   CSWAP k a b: swap a,b if k=1 (a Toffoli).
- Phase: the circuit carries a global sign. Z a: flip sign if a=1. CZ a b: flip sign if a AND b. CCZ a b c: flip if a AND b AND c (a Toffoli). NEG: flip sign.
- HMR q b: measurement. b := m where m is a fresh uniformly random bit; the sign flips if m AND q (phase kickback, using q's value before the reset); then q := 0.
- BIT_STORE0 b: b := 0.  BIT_STORE1 b: b := 1.  BIT_INVERT b: b ^= 1.
- Any op may end with "if bK": it runs only when classical bit bK is 1 at that moment. PUSH_CONDITION if bK pushes the current value of bK; until the matching POP_CONDITION every op runs only if all pushed values are 1.
Cost = expected number of executed Toffoli-like ops (CCX, CCZ, CSWAP). An op under conditions counts only when it runs. All other ops are free.
Two windows are equivalent iff for EVERY reachable entry state (the stated entry facts are exact properties of every entry state that can occur) and EVERY measurement outcome, they give identical final qubit values, identical final classical bit values (fresh bits and listed don't-care bits excepted) and an identical final sign. The k-th HMR of your window is the same random outcome as the k-th HMR of the original, so keep exactly the same number of HMR ops in the same order.
Rules: use only the listed qubits and bits, plus the listed fresh bits (fresh bits start with unknown values and their final values are ignored). Idle ancilla qubits, if listed, are exactly 0 at entry and must be 0 again at exit. Keep PUSH_CONDITION/POP_CONDITION balanced.
Task: find an exactly equivalent window with a STRICTLY lower cost. The entry facts are the key: a rewrite may be valid only because of them. Think it through carefully and verify your answer on all cases before answering.
Answer format: end your reply with the complete replacement window, one op per line, inside <window> and </window>. If you are confident no cheaper exactly-equivalent window exists, end with the single word NO_CHEAPER instead."""


def user_prompt(t):
    L = []
    head = t.get('title') or ('Window %s from our fusion circuit (kmx lines %d-%d)' % (t['id'], t['line_first'], t['line_last']))
    L.append('%s: %d ops, %d Toffoli-like, expected cost %s.' % (head, t['n_ops'], t['static_orig'], fmt(t['exp_cost'])))
    L.append(t['window'].rstrip('\n'))
    L.append('')
    qs = ' '.join('q%d' % q for q in t['wires_q'])
    L.append('Qubits you may use: ' + qs)
    if t['ancillas']:
        L.append('Idle ancillas: ' + ' '.join('q%d' % q for q in t['ancillas']) +
                 ' (exactly 0 at entry, not used by the original window; must be 0 at exit).')
    L.append('Bits: ' + (' '.join('b%d' % b for b in t['wires_b']) or '(none)'))
    L.append('Fresh bits: ' + ' '.join('b%d' % b for b in t['fresh_bits']))
    L.append('')
    L.append('Entry facts (EXACT: proved over all 3,133,452 legal inputs and every earlier measurement outcome; '
             'every entry state that can occur satisfies all of them; + is XOR, * is AND):')
    ft = t['facts_text'] or ['none']
    for s in ft:
        L.append('- ' + s)
    F = t['facts']
    nw = F['n_wires']
    if F.get('facts_exact') is True:
        L.append('These facts describe the reachable entry states exactly (%d of the 2^%d combinations of the listed qubits and bits).'
                 % (F['n_reachable'], nw))
    else:
        L.append('Reachable entry states: %d of the 2^%d combinations of the listed qubits and bits (the facts above are '
                 'all constants, linear relations, 2-variable implications and up to 10 further quadratic relations).'
                 % (F['n_reachable'], nw))
    if F.get('facts_exact') is not True and F['n_reachable'] <= 64:
        names = ['q%d' % q for q in t['wires_q']] + ['b%d' % b for b in t['wires_b']]
        const = {nm for nm, _ in F['constants']}
        idx = [k for k, nm in enumerate(names) if nm not in const]
        states = sorted({''.join(str((v >> k) & 1) for k in idx) for v in t['T']})
        L.append('Complete list of the reachable entry states, as bits of (%s) in that order:' % ' '.join(names[k] for k in idx))
        L.append('  ' + ' '.join(states))
    net = t['local']['net']
    if net:
        L.append('')
        L.append('Net effect of the original window (exact; variables are ENTRY values, m1, m2, ... are the outcomes '
                 'of its HMR ops in order):')
        for w, e in net.items():
            L.append('  %s := %s' % (w, e if e != '(long)' else '(long expression, see the ops)'))
    ph = t['local']['phase']
    if ph == '0':
        L.append('Phase obligation: the original window never changes the sign; your window must not change it on any '
                 'reachable entry state and outcome either.')
    else:
      L.append('Phase obligation: the original window flips the global sign exactly when  %s  = 1 (same variables). '
               'Your window must flip it in exactly the same cases.' % (ph if ph != '(long)' else '(long expression, see the ops)'))
    L.append('')
    dq, db = t['dead_qubits'], t['dead_bits']
    if db:
        L.append('Exit don\'t-cares: bits %s are overwritten before they are read again, so their final values do not matter.'
                 % ' '.join('b%d' % b for b in db))
    if dq:
        L.append('Exit don\'t-cares: qubits %s are never observed again (proved), so their final values do not matter.'
                 % ' '.join('q%d' % q for q in dq))
    if t.get('ztest', '').startswith('flip_exact') and not dq:
        L.append('Every qubit is live after the window (each proved by an exact flip test): all final qubit values must match.')
    L.append('Objective: an exactly equivalent window with expected cost strictly below %s.' % fmt(t['exp_cost']))
    return '\n'.join(L) + '\n'


def canon(text):
    qm, bm, out = {}, {}, []
    for l in text.splitlines():
        op = parse_line(l)
        if op is None:
            continue
        qs = [qm.setdefault(q, len(qm)) for q in op.qs]
        bs = [bm.setdefault(b, len(bm)) for b in op.bs]
        c = bm.setdefault(op.cond, len(bm)) if op.cond is not None else -1
        out.append('%s:%s:%s:%d' % (op.name, ','.join(map(str, qs)), ','.join(map(str, bs)), c))
    return '|'.join(out)


def fmt(x):
    s = ('%.6f' % x).rstrip('0').rstrip('.')
    return s


_G = {}


def score_line(l):
    """One facts record -> (task dict with exact bounds, or None; stat keys)."""
    lines, C = _G['lines'], _G['C']
    r = json.loads(l)
    if 'error' in r or 'facts' not in r:
        return None, ['facts_error']
    w = C[r['id']]
    if w['n_ops'] > _G['max_ops'] or w['n_hmr'] > _G['max_hmr']:
        return None, ['too_big']
    wl = lines[w['s']:w['e'] + 1]
    ctrl, tgt = operand_roles(wl)
    rs, cc = rel_score(r['facts'], ctrl, tgt)
    t = dict(id=r['id'], line_first=w['line_first'], line_last=w['line_last'], n_ops=w['n_ops'],
             window='\n'.join(wl) + '\n', wires_q=r['wires_q'], wires_b=r['wires_b'], ancillas=r['ancillas'],
             fresh_bits=FRESH, T=r['T'], W=r['W'], denom=r['denom'], dead_qubits=r.get('dead_qubits', []),
             dead_bits=r['dead_bits'], ztest=r.get('ztest', 'not_run'), facts=r['facts'],
             facts_text=r['facts_text'], local=r['local'], toffoli_lines=w['toffoli_lines'],
             same_target=w['same_target'], shared_control=w['shared_control'], feed=w['feed'],
             rel=rs, const_ctrl=cc)
    try:
        tk = wcheck.Task(t)
    except Exception:  # noqa
        return None, ['checker_build_error']
    t['exp_cost'] = tk.exp_orig
    t['static_orig'] = tk.static_orig
    t['rows'] = tk.N
    if tk.exp_orig <= 0:
        return None, ['zero_cost']
    keys = ['eligible']
    lb = tk.lower_bound()
    if tk.exp_orig - lb > 1e-9:
        lb0 = lb
        lb = tk.lower_bound(refine=True)
        t['lower_bound_span'] = round(lb0, 9)
        if tk.exp_orig - lb <= 1e-9:
            keys.append('irreducible_by_one_and_test')
    else:
        keys.append('irreducible_by_span_bound')
    t['lower_bound'] = round(lb, 9)
    t['headroom'] = round(tk.exp_orig - lb, 9)
    if t['headroom'] <= 1e-9:
        keys.append('provably_irreducible')
        return None, keys
    tier = 0 if (rs >= 1 and (w['same_target'] or w['shared_control'])) else (1 if rs >= 1 else (2 if cc else 3))
    t['tier'] = tier
    t['class'] = canon(t['window'])
    # priority: provable headroom per window size (compact windows are easier to reason about)
    t['priority'] = round(t['headroom'] / (1.0 + w['n_ops'] / 40.0), 6)
    t['score'] = (-t['priority'], tier, -min(rs, 6), w['n_ops'], t['id'])
    return t, keys


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('circuit'); ap.add_argument('cands'); ap.add_argument('facts'); ap.add_argument('out')
    ap.add_argument('--n', type=int, default=240); ap.add_argument('--max-ops', type=int, default=48)
    ap.add_argument('--max-hmr', type=int, default=5); ap.add_argument('--ids-out', default='')
    ap.add_argument('--jaccard', type=float, default=0.5)
    ap.add_argument('--workers', type=int, default=1)
    a = ap.parse_args()
    lines = open(a.circuit).read().splitlines()
    C = {w['id']: w for w in json.load(open(a.cands))['windows']}
    global _G
    _G = dict(lines=lines, C=C, max_ops=a.max_ops, max_hmr=a.max_hmr)
    rows = []
    stats = Counter()
    import multiprocessing as mp
    with open(a.facts) as fh:
        if a.workers > 1:
            pool = mp.get_context('fork').Pool(a.workers)
            it = pool.imap_unordered(score_line, fh, chunksize=4)
        else:
            it = map(score_line, fh)
        for t, keys in it:
            for k in keys:
                stats[k] += 1
            if t is not None:
                rows.append(t)
        if a.workers > 1:
            pool.close(); pool.join()
    rows.sort(key=lambda t: t['score'])
    # class sizes (structurally identical windows up to relabeling) over all windows with headroom
    csize = Counter(t['class'] for t in rows)
    for t in rows:
        t['class_size'] = csize[t['class']]
    picked, seen_class = [], Counter()
    for rnd in range(1, 1000):  # round r: at most r windows per structural class
        added = False
        for t in rows:
            if t.get('_picked') or seen_class[t['class']] >= rnd:
                continue
            ts = set(t['toffoli_lines'])
            if any(len(ts & set(p['toffoli_lines'])) / len(ts | set(p['toffoli_lines'])) >= a.jaccard for p in picked):
                continue
            t['_picked'] = True; seen_class[t['class']] += 1; picked.append(t); added = True
            if len(picked) >= a.n:
                break
        if len(picked) >= a.n or not added:
            break
    for k, t in enumerate(picked):
        t['rank'] = k
        t['n_ops'] = t['n_ops']
        t['prompt'] = user_prompt(t)
        del t['score']; t.pop('_picked', None)
    json.dump(dict(system=SYSTEM, tasks=picked), open(a.out, 'w'))
    if a.ids_out:
        open(a.ids_out, 'w').write(','.join(t['id'] for t in picked))
    print(dict(stats), 'with headroom', len(rows), 'classes', len(csize), 'picked', len(picked),
          'tiers', sorted(Counter(t['tier'] for t in picked).items()))
    print('headroom sum of picked', round(sum(t['headroom'] for t in picked), 3))
    print('exp cost sum of picked', round(sum(t['exp_cost'] for t in picked), 3))
    for t in picked[:12]:
        print(t['rank'], t['id'], 'L%d' % t['line_first'], 'tier', t['tier'], 'rel', t['rel'], 'ops', t['n_ops'],
              'q', len(t['wires_q']), 'exp', round(t['exp_cost'], 3), 'LB', round(t['lower_bound'], 3),
              'class_size', t['class_size'], 'rows', t['rows'], 'facts', len(t['facts_text']))


if __name__ == '__main__':
    main()
