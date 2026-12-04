#!/usr/bin/env python3
"""Bounded exact differential scan through affine and nonlinear CCX uses.

Each unguarded CCX seeds a deletion hypothesis.  For that hypothesis, this
scanner carries the Boolean difference between the original and deleted
circuits as sparse ANFs in the current baseline wire values.  CX/SWAP/X/CCX
updates are exact coordinate changes; diagonal phase differences are expanded
as ANFs and repaired before HMR/guard mutation.  HMR resets a differing target
and receives the corresponding measurement-outcome phase correction.

The scan is conservative at classically conditional value gates, reset, other
unsupported nonlinear operations, symbolic caps, and HMRs that erase a
variable on which another live difference depends.  It never edits the
testbed or verifier and only reports algebraic candidate paths.
"""
import argparse
import json
import lzma
import sys
import time
from collections import Counter, defaultdict

MAX_POLY_TERMS = 512
MAX_PRODUCT_PAIRS = 4096
MAX_PHASE_TERMS = 512
MAX_MONOMIAL_DEGREE = 8
MAX_ACTIVE = 512
MAX_DEPENDENCY_WIRES = 128


class Overflow(Exception):
    pass


def xor_poly(a, b):
    out = set(a)
    for term in b:
        if term in out:
            out.remove(term)
        else:
            out.add(term)
    if len(out) > MAX_POLY_TERMS:
        raise Overflow
    return frozenset(out)


def mul_poly(a, b):
    if len(a) * len(b) > MAX_PRODUCT_PAIRS:
        raise Overflow
    out = set()
    for x in a:
        for y in b:
            term = x | y
            if term in out:
                out.remove(term)
            else:
                out.add(term)
            if len(out) > MAX_POLY_TERMS:
                raise Overflow
    return frozenset(out)


def atom(q):
    return frozenset((1 << q,))


def poly_support(poly):
    out = set()
    for monomial in poly:
        while monomial:
            bit = monomial & -monomial
            out.add(bit.bit_length() - 1)
            monomial ^= bit
    return out


def substitute(poly, q, repl):
    if not poly:
        return frozenset()
    without_q = set()
    with_q = set()
    bit = 1 << q
    for monomial in poly:
        if monomial & bit:
            with_q.add(monomial ^ bit)
        else:
            without_q.add(monomial)
    if not with_q:
        return poly
    # In ANF, P = P0 xor q*P1.  Boolean substitution q <- R is
    # therefore P0 xor R*P1; bitset monomials already encode idempotent
    # variables (x*x == x), so mul_poly performs the exact reduction.
    out = xor_poly(frozenset(without_q), mul_poly(frozenset(with_q), repl))
    if len(out) > MAX_POLY_TERMS:
        raise Overflow
    if any(m.bit_count() > MAX_MONOMIAL_DEGREE for m in out):
        raise Overflow
    return out


def phase_gate(monomial, guards):
    degree = monomial.bit_count()
    if degree == 0:
        op, qs = 'NEG', ()
    elif degree == 1:
        op, qs = 'Z', (monomial.bit_length() - 1,)
    elif degree == 2:
        ids = []
        while monomial:
            bit = monomial & -monomial
            ids.append(bit.bit_length() - 1)
            monomial ^= bit
        op, qs = 'CZ', tuple(ids)
    elif degree == 3:
        ids = []
        while monomial:
            bit = monomial & -monomial
            ids.append(bit.bit_length() - 1)
            monomial ^= bit
        op, qs = 'CCZ', tuple(ids)
    else:
        return None
    return op, qs, tuple(sorted(set(guards)))


def emit_phase(gate):
    op, qs, guards = gate
    lines = [f'PUSH_CONDITION if b{b}' for b in guards[:-1]]
    line = op if not qs else op + ' ' + ' '.join(f'q{q}' for q in qs)
    if guards:
        line += f' if b{guards[-1]}'
    lines.append(line)
    lines.extend('POP_CONDITION' for _ in guards[:-1])
    return lines


def qids(words):
    return [int(x[1:]) for x in words if x.startswith('q') and x[1:].isdigit()]


def phase_support(phase):
    return poly_support(frozenset(m for m, _g in phase))


def deps(st):
    out = set(st['delta'])
    for poly in st['delta'].values():
        out.update(poly_support(poly))
    out.update(phase_support(st['phase']))
    return out


def rename_poly(poly, a, b):
    out = set()
    for m in poly:
        ia, ib = (m >> a) & 1, (m >> b) & 1
        if ia != ib:
            m ^= (1 << a) | (1 << b)
        out.add(m)
    return frozenset(out)


def transform_state_ccx(st, a, b, t):
    da = st['delta'].get(a, frozenset())
    db = st['delta'].get(b, frozenset())
    dt = st['delta'].get(t, frozenset())
    change_t = xor_poly(dt, mul_poly(da, atom(b)))
    change_t = xor_poly(change_t, mul_poly(db, atom(a)))
    change_t = xor_poly(change_t, mul_poly(da, db))
    repl = frozenset((1 << t, (1 << a) | (1 << b)))
    new_delta = {}
    for q, poly in st['delta'].items():
        use = change_t if q == t else poly
        use = substitute(use, t, repl)
        if use:
            new_delta[q] = use
    if change_t:
        new_delta[t] = substitute(change_t, t, repl)
    st['delta'] = new_delta
    new_phase = set()
    for monomial, guards in st['phase']:
        out = substitute(frozenset((monomial,)), t, repl)
        for m in out:
            key = (m, guards)
            if key in new_phase:
                new_phase.remove(key)
            else:
                new_phase.add(key)
    st['phase'] = new_phase


def transform_state_cx(st, c, t):
    dc = st['delta'].get(c, frozenset())
    dt = st['delta'].get(t, frozenset())
    change_t = xor_poly(dt, dc)
    repl = frozenset((1 << t, 1 << c))
    new_delta = {}
    for q, poly in st['delta'].items():
        use = change_t if q == t else poly
        use = substitute(use, t, repl)
        if use:
            new_delta[q] = use
    if change_t:
        new_delta[t] = substitute(change_t, t, repl)
    st['delta'] = new_delta
    new_phase = set()
    for monomial, guards in st['phase']:
        out = substitute(frozenset((monomial,)), t, repl)
        for m in out:
            key = (m, guards)
            if key in new_phase:
                new_phase.remove(key)
            else:
                new_phase.add(key)
    st['phase'] = new_phase


def transform_state_x(st, q):
    repl = frozenset((1 << q, 0))
    st['delta'] = {wire: substitute(poly, q, repl)
                   for wire, poly in st['delta'].items()}
    st['delta'] = {wire: poly for wire, poly in st['delta'].items() if poly}
    new_phase = set()
    for monomial, guards in st['phase']:
        out = substitute(frozenset((monomial,)), q, repl)
        for m in out:
            key = (m, guards)
            if key in new_phase:
                new_phase.remove(key)
            else:
                new_phase.add(key)
    st['phase'] = new_phase


def transform_state_swap(st, a, b):
    new_delta = {}
    for q, poly in st['delta'].items():
        nq = b if q == a else a if q == b else q
        new_delta[nq] = rename_poly(poly, a, b)
    st['delta'] = new_delta
    st['phase'] = {(m2, g) for m, g in st['phase']
                   for m2 in rename_poly(frozenset((m,)), a, b)}


def add_phase(st, poly, guards):
    for monomial in poly:
        if monomial.bit_count() > MAX_MONOMIAL_DEGREE:
            raise Overflow
        key = (monomial, tuple(guards))
        if key in st['phase']:
            st['phase'].remove(key)
        else:
            st['phase'].add(key)
        if len(st['phase']) > MAX_PHASE_TERMS:
            raise Overflow


def phase_difference(st, qs):
    base = frozenset((0,))
    perturbed = frozenset((0,))
    for q in qs:
        base = mul_poly(base, atom(q))
        perturbed = mul_poly(perturbed,
                             xor_poly(atom(q), st['delta'].get(q, frozenset())))
    return xor_poly(base, perturbed)


def flush_phase(st, before_line):
    gates, kmx = [], []
    for monomial, guards in sorted(st['phase']):
        gate = phase_gate(monomial, guards)
        if gate is None:
            return None
        gates.append(gate)
        kmx.extend(emit_phase(gate))
    st['phase'].clear()
    if kmx:
        st['insertions'].append({'before_line': before_line,
                                 'kind': 'diagonal_phase_debt', 'gates': kmx})
        st['added_ccz'] += sum(g[0] == 'CCZ' for g in gates)
    return len(gates)


def correct_hmr(st, q, bit, line):
    delta = st['delta'].get(q, frozenset())
    if not delta:
        return True
    if any((m >> q) & 1 for m in delta):
        return False
    for wire, poly in st['delta'].items():
        if wire != q and any((m >> q) & 1 for m in poly):
            return False
    gates, kmx = [], []
    for monomial in sorted(delta):
        gate = phase_gate(monomial, (bit,))
        if gate is None:
            return False
        gates.append(gate)
        kmx.extend(emit_phase(gate))
    if kmx:
        st['insertions'].append({'after_line': line, 'kind': 'HMR_delta', 'gates': kmx})
        st['added_ccz'] += sum(g[0] == 'CCZ' for g in gates)
    st['hmrs'].append({'q': q, 'bit': bit, 'line': line,
                       'delta_terms': [hex(m) for m in sorted(delta)]})
    del st['delta'][q]
    return True


def scan(path, start=1, end=None, trace_barriers=0):
    begun = time.monotonic()
    states = {}
    by_wire = defaultdict(set)
    serial = 0
    stack = []
    counts, killed = Counter(), Counter()
    events, near = [], []
    barrier_samples = []
    highwater = 0

    def unindex(sid, st):
        for q in st['deps']:
            by_wire[q].discard(sid)

    def widen_deps(sid, st, qs):
        # A monotone over-approximation avoids rescanning every ANF monomial
        # after each gate. Stale dependencies only cause extra updates or
        # conservative barriers, so this cannot create a false candidate.
        new = set(qs) - st['deps']
        if len(st['deps']) + len(new) > MAX_DEPENDENCY_WIRES:
            raise Overflow
        for q in new:
            by_wire[q].add(sid)
        st['deps'].update(new)

    def kill(sid, reason):
        st = states.pop(sid, None)
        if st is None:
            return
        unindex(sid, st)
        killed[reason] += 1

    def close(sid, line, end_reason):
        st = states.get(sid)
        if st is None or st['delta']:
            return False
        flushed = flush_phase(st, line)
        if flushed is None:
            kill(sid, 'phase_flush_unemittable')
            return True
        if st['hmrs']:
            ev = {'ccx_line': st['start_line'], 'close_line': line,
                  'close_reason': end_reason, 'hmrs': st['hmrs'],
                  'added_ccz': st['added_ccz'],
                  'net_toffoli_saving': 1 - st['added_ccz'],
                  'insertions': st['insertions']}
            if ev['net_toffoli_saving'] > 0:
                events.append(ev); counts['closed_positive_paths'] += 1
            else:
                near.append(ev); counts['closed_nonpositive_paths'] += 1
        else:
            counts['closed_without_hmr'] += 1
        kill(sid, 'closed')
        return True

    def flush_all_before(line):
        for sid in list(states):
            st = states.get(sid)
            if st is None or not st['phase']:
                continue
            if flush_phase(st, line) is None:
                kill(sid, 'phase_flush_unemittable')

    with lzma.open(path, 'rt') as f:
        for lineno, line in enumerate(f, 1):
            if lineno < start:
                continue
            if end is not None and lineno >= end:
                break
            if lineno % 500000 == 0:
                print(f'PROGRESS file={path} line={lineno} elapsed_s={time.monotonic()-begun:.1f} active={len(states)}',
                      file=sys.stderr, flush=True)
            w = line.split()
            if not w:
                continue
            op = w[0]
            counts['op:' + op] += 1
            if op == 'INFO_TAG' or op.startswith('@'):
                continue
            if op == 'PUSH_CONDITION':
                stack.append(int(w[2][1:])); continue
            if op == 'POP_CONDITION':
                if not stack:
                    raise ValueError(f'unmatched POP at {lineno}')
                stack.pop(); continue
            conditional = bool(stack) or 'if' in w

            if op in ('CCX', 'CX', 'X', 'SWAP'):
                qs = qids(w[1:w.index('if')] if 'if' in w else w[1:])
                touched = set()
                for q in qs:
                    touched.update(by_wire[q])
                for sid in list(touched):
                    st = states.get(sid)
                    if st is None:
                        continue
                    if conditional:
                        kill(sid, 'conditional_value_gate')
                        continue
                    try:
                        if op == 'CCX':
                            a, b, t = qs
                            transform_state_ccx(st, a, b, t)
                        elif op == 'CX':
                            c, t = qs
                            transform_state_cx(st, c, t)
                        elif op == 'X':
                            transform_state_x(st, qs[0])
                        else:
                            transform_state_swap(st, qs[0], qs[1])
                        widen_deps(sid, st, qs)
                    except Overflow:
                        kill(sid, 'anf_or_dependency_cap')
                        continue
                    if sid in states and not st['delta'] and st['hmrs']:
                        close(sid, lineno, 'differential_zero')
                if op == 'CCX' and not conditional:
                    if len(states) >= MAX_ACTIVE:
                        counts['seeds_skipped_active_cap'] += 1
                    else:
                        a, b, t = qs
                        sid = serial; serial += 1
                        st = {'start_line': lineno, 'delta': {t: frozenset((1 << a | 1 << b,))},
                              'phase': set(), 'deps': set(), 'hmrs': [],
                              'added_ccz': 0, 'insertions': []}
                        states[sid] = st
                        st['deps'] = deps(st)
                        for q in st['deps']:
                            by_wire[q].add(sid)
                        counts['unconditional_ccx_seeds'] += 1
                        highwater = max(highwater, len(states))
                continue

            if op in ('Z', 'CZ', 'CCZ'):
                qs = qids(w[1:w.index('if')] if 'if' in w else w[1:])
                guards = list(stack)
                if 'if' in w:
                    guards.append(int(w[w.index('if') + 1][1:]))
                for sid in list(set().union(*(by_wire[q] for q in qs)) if qs else set()):
                    st = states.get(sid)
                    if st is None:
                        continue
                    try:
                        add_phase(st, phase_difference(st, qs), tuple(sorted(set(guards))))
                        widen_deps(sid, st, qs)
                    except Overflow:
                        kill(sid, 'phase_or_dependency_cap')
                continue

            if op == 'HMR':
                q, bit = int(w[1][1:]), int(w[2][1:])
                touched = list(by_wire[q])
                for sid in touched:
                    st = states.get(sid)
                    if st is None:
                        continue
                    if conditional:
                        kill(sid, 'conditional_hmr')
                        continue
                    flushed = flush_phase(st, lineno)
                    if flushed is None:
                        kill(sid, 'phase_flush_unemittable')
                        continue
                    dependent_deltas = [(wire, poly) for wire, poly in st['delta'].items()
                                        if wire != q and any((m >> q) & 1 for m in poly)]
                    if dependent_deltas:
                        if len(barrier_samples) < trace_barriers:
                            barrier_samples.append({
                                'seed_ccx_line': st['start_line'],
                                'hmr_line': lineno,
                                'measured_wire': q,
                                'measurement_bit': bit,
                                'measured_wire_delta_terms': [hex(m) for m in sorted(st['delta'].get(q, ()))],
                                'dependent_deltas': [
                                    {'wire': wire,
                                     'term_count': len(poly),
                                     'terms_referencing_measured_wire': [
                                         hex(m) for m in sorted(poly) if (m >> q) & 1
                                     ][:64],
                                     'referencing_term_count': sum((m >> q) & 1 for m in poly)}
                                    for wire, poly in dependent_deltas[:32]
                                ],
                                'dependent_wire_count': len(dependent_deltas),
                                'prior_hmr_count': len(st['hmrs']),
                                'phase_terms_after_flush': len(st['phase'])
                            })
                        kill(sid, 'hmr_erases_live_delta_variable')
                        continue
                    try:
                        if not correct_hmr(st, q, bit, lineno):
                            kill(sid, 'hmr_difference_not_repairable')
                            continue
                    except Overflow:
                        kill(sid, 'hmr_correction_cap')
                        continue
                    try:
                        widen_deps(sid, st, (q,))
                    except Overflow:
                        kill(sid, 'dependency_cap')
                        continue
                    if not st['delta']:
                        close(sid, lineno, 'HMR_closed')
                continue

            if op in ('BIT_STORE0', 'BIT_STORE1', 'BIT_INVERT'):
                flush_all_before(lineno)
                continue

            if op == 'R':
                q = int(w[1][1:])
                for sid in list(by_wire[q]):
                    kill(sid, 'reset_touches_path')
                continue

            if op == 'NEG':
                continue

            # The operation is harmless to a path if it is disjoint. Otherwise
            # this prototype does not model its differential action.
            qs = qids(w)
            touched = set()
            for q in qs:
                touched.update(by_wire[q])
            for sid in list(touched):
                kill(sid, 'unsupported:' + op)

    for sid in list(states):
        close(sid, end or 0, 'section_end')
        if sid in states:
            kill(sid, 'section_end_unsettled')
    return {'input': path, 'start': start, 'end': end,
            'candidate_count': len(events),
            'net_toffoli_saving': sum(e['net_toffoli_saving'] for e in events),
            'events': events, 'counts': dict(counts), 'killed': dict(killed),
            'hmr_barrier_samples': barrier_samples,
            'near_miss_count': len(near), 'near_misses': near,
            'highwater_active_paths': highwater,
            'elapsed_seconds': round(time.monotonic() - begun, 3),
            'caps': {'anf_terms_per_poly': MAX_POLY_TERMS,
                     'product_pairs': MAX_PRODUCT_PAIRS,
                     'phase_terms': MAX_PHASE_TERMS,
                     'monomial_degree': MAX_MONOMIAL_DEGREE,
                     'active_paths': MAX_ACTIVE,
                     'dependency_wires': MAX_DEPENDENCY_WIRES}}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('input')
    ap.add_argument('--start', type=int, default=1)
    ap.add_argument('--end', type=int)
    ap.add_argument('--output', required=True)
    ap.add_argument('--anf-terms', type=int)
    ap.add_argument('--product-pairs', type=int)
    ap.add_argument('--phase-terms', type=int)
    ap.add_argument('--monomial-degree', type=int)
    ap.add_argument('--active-paths', type=int)
    ap.add_argument('--dependency-wires', type=int)
    ap.add_argument('--trace-hmr-barriers', type=int, default=0,
                    help='retain details for the first N HMR barriers where another live delta depends on the measured wire')
    args = ap.parse_args()
    global MAX_POLY_TERMS, MAX_PRODUCT_PAIRS, MAX_PHASE_TERMS
    global MAX_MONOMIAL_DEGREE, MAX_ACTIVE, MAX_DEPENDENCY_WIRES
    for arg_name, global_name in (
            ('anf_terms', 'MAX_POLY_TERMS'),
            ('product_pairs', 'MAX_PRODUCT_PAIRS'),
            ('phase_terms', 'MAX_PHASE_TERMS'),
            ('monomial_degree', 'MAX_MONOMIAL_DEGREE'),
            ('active_paths', 'MAX_ACTIVE'),
            ('dependency_wires', 'MAX_DEPENDENCY_WIRES')):
        value = getattr(args, arg_name)
        if value is not None:
            globals()[global_name] = value
    result = scan(args.input, args.start, args.end, args.trace_hmr_barriers)
    with open(args.output, 'w') as f:
        json.dump(result, f, indent=2)
        f.write('\n')
    summary = {k: result[k] for k in ('candidate_count', 'net_toffoli_saving',
                                      'near_miss_count', 'highwater_active_paths',
                                      'elapsed_seconds', 'counts', 'killed')}
    print(json.dumps(summary, indent=2))


if __name__ == '__main__':
    main()
