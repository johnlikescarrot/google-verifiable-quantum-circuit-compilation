#!/usr/bin/env python3
"""Bounded exact scan of copied CCX deltas with deferred diagonal phase debt.

Each unconditional CCX seeds a one-gate deletion hypothesis. Its Boolean delta
is propagated through X/CX/SWAP; CX control uses copy the same delta to a new
wire. Source-control affine forms and diagonal phase factors are expressed in
the current wire basis. Z/CZ/CCZ observer derivatives are accumulated, then
expanded and parity-reduced immediately before HMR or a classical guard write.
HMR settles each affected wire with the corresponding outcome phase. The scan
reports only paths with positive net Toffoli saving after exact phase reduction.

This is a conservative screen: nonlinear operations on a changed/control/phase
wire, stale guards, conditional affine mutations, and configured symbolic caps
discard the affected path. The input is streamed; no section lines are saved.
"""
import argparse
import json
import lzma
import sys
import time
from collections import Counter, defaultdict

MAX_FORM_WIDTH = 64
MAX_PHASE_TERMS = 512
MAX_ANF_MONOMIALS = 4096
MAX_PAIR_PRODUCTS = 16384


class Overflow(Exception):
    pass


def qids(words):
    return [int(x[1:]) for x in words if x.startswith('q') and x[1:].isdigit()]


def form_support(form):
    mask, _const = form
    out = set()
    while mask:
        bit = mask & -mask
        out.add(bit.bit_length() - 1)
        mask ^= bit
    return out


def expand_factors(factors):
    out = {0}
    for mask, const in factors:
        factor = {1 << q for q in form_support((mask, const))}
        if const:
            factor.add(0)
        if len(out) * len(factor) > MAX_PAIR_PRODUCTS:
            raise Overflow
        new = set()
        for a in out:
            for b in factor:
                term = a | b
                if term in new:
                    new.remove(term)
                else:
                    new.add(term)
                if len(new) > MAX_ANF_MONOMIALS:
                    raise Overflow
        out = new
    return out


def phase_gate(monomial, guards):
    qs = form_support((monomial, 0))
    qs = sorted(qs)
    if len(qs) == 0: op = 'NEG'
    elif len(qs) == 1: op = 'Z'
    elif len(qs) == 2: op = 'CZ'
    elif len(qs) == 3: op = 'CCZ'
    else: return None
    return op, tuple(qs), tuple(sorted(set(guards)))


def emit_phase(gate):
    op, qs, guards = gate
    out = [f'PUSH_CONDITION if b{b}' for b in guards[:-1]]
    if op == 'NEG': line = 'NEG'
    else: line = op + ' ' + ' '.join(f'q{q}' for q in qs)
    if guards:
        line += f' if b{guards[-1]}'
    out.append(line)
    out.extend('POP_CONDITION' for _ in guards[:-1])
    return out


def cx_form(form, c, t):
    mask, const = form
    if (mask >> t) & 1:
        mask ^= 1 << c
    return mask, const


def x_form(form, q):
    mask, const = form
    if (mask >> q) & 1:
        const ^= 1
    return mask, const


def swap_form(form, a, b):
    mask, const = form
    ia, ib = (mask >> a) & 1, (mask >> b) & 1
    if ia != ib:
        mask ^= (1 << a) | (1 << b)
    return mask, const


def scan(path, start=1, end=None):
    started = time.monotonic()
    states = {}
    affected = defaultdict(set)
    control_dep = defaultdict(set)
    phase_dep = defaultdict(set)
    next_id = 0
    counts, killed = Counter(), Counter()
    events = []
    near_misses = []
    stack = []
    bver = Counter()
    highwater = 0

    def state_refs(qs):
        ids = set()
        for q in qs:
            ids.update(affected[q]); ids.update(control_dep[q]); ids.update(phase_dep[q])
        return ids

    def phase_qs(st):
        return set(st['phase_qs'])

    def reindex_phase(sid, st, old_qs):
        new_qs = set()
        for term in st['phase_terms']:
            for form in term['factors']:
                new_qs.update(form_support(form))
        for q in old_qs - new_qs:
            phase_dep[q].discard(sid)
        for q in new_qs - old_qs:
            phase_dep[q].add(sid)
        st['phase_qs'] = new_qs

    def unindex(sid, st):
        for q in st['support']:
            affected[q].discard(sid)
        for q in st['control_qs']:
            control_dep[q].discard(sid)
        for q in st['phase_qs']:
            phase_dep[q].discard(sid)

    def kill(sid, why):
        st = states.pop(sid, None)
        if st is None:
            return
        unindex(sid, st)
        killed[why] += 1

    def change_support(sid, new_support):
        st = states[sid]
        for q in st['support'] - new_support:
            affected[q].discard(sid)
        for q in new_support - st['support']:
            affected[q].add(sid)
        st['support'] = new_support

    def change_control_forms(sid, forms):
        st = states[sid]
        old = st['control_qs']
        new = set().union(*(form_support(f) for f in forms))
        for q in old - new:
            control_dep[q].discard(sid)
        for q in new - old:
            control_dep[q].add(sid)
        st['control_forms'] = [tuple(f) for f in forms]
        st['control_qs'] = new
        st['control_history_qs'].update(new)

    def add_phase_term(sid, factors, guards, line):
        st = states[sid]
        if len(st['phase_terms']) >= MAX_PHASE_TERMS:
            raise Overflow
        factors = [tuple(f) for f in factors]
        if any(mask.bit_count() > MAX_FORM_WIDTH for mask, _ in factors):
            raise Overflow
        versions = tuple((b, bver[b]) for b in guards)
        st['phase_guard_history'].update(guards)
        st['phase_terms'].append({'factors': factors, 'guards': tuple(guards),
                                  'versions': versions, 'line': line})
        old = set(st['phase_qs'])
        reindex_phase(sid, st, old)

    def transform_phase(sid, fn):
        st = states[sid]
        old = set(st['phase_qs'])
        for term in st['phase_terms']:
            term['factors'] = [fn(form) for form in term['factors']]
            if any(mask.bit_count() > MAX_FORM_WIDTH for mask, _ in term['factors']):
                raise Overflow
        reindex_phase(sid, st, old)

    def flush_phase(sid, before_line):
        st = states[sid]
        if not st['phase_terms']:
            return True
        parity = Counter()
        try:
            for term in st['phase_terms']:
                if any(bver[b] != v for b, v in term['versions']):
                    raise Overflow
                for mono in expand_factors(term['factors']):
                    parity[(mono, term['guards'])] ^= 1
        except Overflow:
            return False
        gates, kmx = [], []
        for (mono, guards), bit in parity.items():
            if not bit:
                continue
            gate = phase_gate(mono, guards)
            if gate is None:
                return False
            gates.append(gate)
            kmx.extend(emit_phase(gate))
        st['added_ccz'] += sum(op == 'CCZ' for op, _qs, _gs in gates)
        if kmx:
            st['insertions'].append({'before_line': before_line,
                                     'kind': 'phase_debt', 'gates': kmx})
        st['phase_terms'].clear()
        reindex_phase(sid, st, set(st['phase_qs']))
        return True

    def correction_for_hmr(forms, bit):
        gates = []
        for mono in sorted(expand_factors(forms)):
            gate = phase_gate(mono, (bit,))
            if gate is None:
                raise Overflow
            gates.extend(emit_phase(gate))
        return gates

    def maybe_close(sid, line):
        st = states.get(sid)
        if st is None or st['support']:
            return
        if st['has_copy'] and st['hmrs']:
            saving = 1 - st['added_ccz']
            event = {'ccx_line': st['start_line'], 'close_line': line,
                  'source_target': st['source_target'], 'source_controls': list(st['controls']),
                  'copy_count': st['copy_count'], 'hmrs': st['hmrs'],
                  'added_ccz': st['added_ccz'], 'net_toffoli_saving': saving,
                  'support_qubits': sorted({st['source_target']} | {h['q'] for h in st['hmrs']}),
                  'source_control_qubits': sorted(set().union(*(form_support(tuple(form))
                                                for h in st['hmrs'] for form in h['control_forms']))),
                  'control_history_qubits': sorted(st['control_history_qs']),
                  'phase_guard_history': sorted(st['phase_guard_history']),
                  'observer_qubits': sorted(st['observer_qubits']),
                  'replacement_insertions': st['insertions']}
            if saving > 0:
                events.append(event)
                counts['closed_positive_paths'] += 1
            else:
                near_misses.append(event)
                counts['closed_nonpositive_net_saving'] += 1
        else:
            counts['closed_uninteresting_paths'] += 1
        states.pop(sid, None)
        unindex(sid, st)

    def guards_for(words):
        gs = list(stack)
        if 'if' in words:
            gs.append(int(words[words.index('if') + 1][1:]))
        return tuple(sorted(set(gs)))

    with lzma.open(path, 'rt') as f:
        for lineno, line in enumerate(f, 1):
            if lineno < start:
                continue
            if end is not None and lineno >= end:
                break
            if lineno % 500000 == 0:
                print(f'PROGRESS file={path} line={lineno} elapsed_s={time.monotonic()-started:.1f} active={len(states)}',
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

            if op == 'CCX':
                a, b, t = map(lambda x: int(x[1:]), w[1:4])
                for sid in state_refs((a, b, t)):
                    st = states.get(sid)
                    if st is None:
                        continue
                    if (st['support'].intersection((a, b, t)) or t in st['control_qs']
                            or t in st['phase_qs']):
                        kill(sid, 'ccx_interacts_with_path')
                if not conditional:
                    sid = next_id; next_id += 1
                    st = {'start_line': lineno, 'source_target': t,
                          'controls': (a, b), 'control_forms': [(1 << a, 0), (1 << b, 0)],
                          'control_qs': {a, b}, 'control_history_qs': {a, b},
                          'phase_guard_history': set(), 'support': {t}, 'has_copy': False,
                          'copy_count': 0, 'hmrs': [], 'phase_terms': [], 'phase_qs': set(),
                          'added_ccz': 0, 'insertions': [], 'observer_qubits': set()}
                    states[sid] = st; affected[t].add(sid)
                    control_dep[a].add(sid); control_dep[b].add(sid)
                    counts['unconditional_ccx_seeds'] += 1
                    highwater = max(highwater, len(states))
                else:
                    counts['conditional_ccx_skipped'] += 1
                continue

            if op in ('Z', 'CZ', 'CCZ'):
                qs = qids(w[1:w.index('if')] if 'if' in w else w[1:])
                guards = guards_for(w)
                for sid in state_refs(qs):
                    st = states.get(sid)
                    if st is None:
                        continue
                    st['observer_qubits'].update(qs)
                    hits = st['support'].intersection(qs)
                    if not hits:
                        continue
                    others = [q for q in qs if q not in hits]
                    # For a common delta f on every changed wire, expand
                    # product(x_i xor f) xor product(x_i) over all proper
                    # subsets of the hit wires.
                    h = sorted(hits)
                    for subset_mask in range(1 << len(h)):
                        if subset_mask == (1 << len(h)) - 1:
                            continue
                        factors = list(st['control_forms'])
                        factors.extend((1 << q, 0) for q in others)
                        factors.extend((1 << h[i], 0) for i in range(len(h)) if (subset_mask >> i) & 1)
                        try:
                            add_phase_term(sid, factors, guards, lineno)
                        except Overflow:
                            kill(sid, 'phase_term_or_form_cap')
                            break
                    if sid in states:
                        counts['tracked_' + op + '_derivatives'] += 1
                continue

            if op == 'HMR':
                q, bit = int(w[1][1:]), int(w[2][1:])
                # Flush all pending diagonal debts before a measurement can
                # reset a factor or overwrite a classical guard.
                for sid in list(states):
                    st = states.get(sid)
                    if st is None:
                        continue
                    if conditional and st['phase_terms']:
                        kill(sid, 'conditional_hmr_with_phase_debt')
                        continue
                    if q in st['control_qs']:
                        kill(sid, 'hmr_source_control')
                        continue
                    if not flush_phase(sid, lineno):
                        kill(sid, 'phase_debt_flush_cap')
                        continue
                    if conditional:
                        if q in st['support']:
                            kill(sid, 'conditional_hmr_on_delta')
                        continue
                    if q in st['support']:
                        if st['has_copy']:
                            try:
                                gates = correction_for_hmr(st['control_forms'], bit)
                            except Overflow:
                                kill(sid, 'hmr_correction_cap')
                                continue
                            st['hmrs'].append({'q': q, 'bit': bit, 'line': lineno,
                                               'control_forms': [list(x) for x in st['control_forms']]})
                            if gates:
                                st['insertions'].append({'after_line': lineno,
                                  'kind': 'HMR_outcome', 'gates': gates})
                        change_support(sid, set(st['support']) - {q})
                        maybe_close(sid, lineno)
                # Other active phase debts were also flushed before this HMR,
                # so its output-bit overwrite cannot stale a term.
                bver[bit] += 1
                continue

            if op in ('BIT_STORE0', 'BIT_STORE1', 'BIT_INVERT'):
                # Preserve each observer's classical condition by settling all
                # debts immediately before a guard bit changes.
                for sid in list(states):
                    st = states.get(sid)
                    if st is None or not st['phase_terms']:
                        continue
                    if stack or not flush_phase(sid, lineno):
                        kill(sid, 'guard_mutation_with_phase_debt')
                b = int(w[1][1:]); bver[b] += 1
                continue

            if op == 'CX':
                c, t = map(lambda x: int(x[1:]), w[1:3])
                touched = state_refs((c, t))
                for sid in touched:
                    st = states.get(sid)
                    if st is None:
                        continue
                    if conditional:
                        kill(sid, 'conditional_cx_touches_path')
                        continue
                    try:
                        forms = [cx_form(form, c, t) for form in st['control_forms']]
                        if any(mask.bit_count() > MAX_FORM_WIDTH for mask, _ in forms):
                            raise Overflow
                        if forms != st['control_forms']:
                            change_control_forms(sid, forms)
                        if sid in phase_dep[t]:
                            transform_phase(sid, lambda form: cx_form(form, c, t))
                    except Overflow:
                        kill(sid, 'affine_form_cap')
                        continue
                    supp = st['support']
                    if c in supp and t not in supp:
                        st['has_copy'] = True; st['copy_count'] += 1
                    if c in supp:
                        change_support(sid, supp.symmetric_difference({t}))
                    if st['control_qs'].intersection(st['support']):
                        kill(sid, 'delta_overlaps_source_control_form')
                continue

            if op == 'X':
                q = int(w[1][1:])
                for sid in state_refs((q,)):
                    st = states.get(sid)
                    if st is None:
                        continue
                    if conditional:
                        kill(sid, 'conditional_x_touches_path'); continue
                    forms = [x_form(form, q) for form in st['control_forms']]
                    change_control_forms(sid, forms)
                    if sid in phase_dep[q]:
                        transform_phase(sid, lambda form: x_form(form, q))
                continue

            if op == 'SWAP':
                a, b = map(lambda x: int(x[1:]), w[1:3])
                for sid in state_refs((a, b)):
                    st = states.get(sid)
                    if st is None:
                        continue
                    if conditional:
                        kill(sid, 'conditional_swap_touches_path'); continue
                    ns = set(st['support']); ia, ib = a in ns, b in ns
                    if ia != ib:
                        ns.discard(a); ns.discard(b); ns.add(b if ia else a)
                        change_support(sid, ns)
                    change_control_forms(sid, [swap_form(x, a, b) for x in st['control_forms']])
                    if sid in phase_dep[a] or sid in phase_dep[b]:
                        transform_phase(sid, lambda form: swap_form(form, a, b))
                    if st['control_qs'].intersection(st['support']):
                        kill(sid, 'delta_overlaps_source_control_form')
                continue

            if op == 'R':
                q = int(w[1][1:])
                for sid in state_refs((q,)):
                    kill(sid, 'reset_touches_path')
                continue

            if op in ('NEG',):
                continue

            # Any other operation on a value/form tracked by a path is a
            # conservative barrier.  Disjoint gates preserve the hypothesis.
            qs = qids(w)
            for sid in state_refs(qs):
                kill(sid, 'unsupported:' + op)

        if stack:
            raise ValueError(f'unclosed condition stack {stack}')
    counts['open_paths_at_section_end'] = len(states)
    for sid in list(states):
        kill(sid, 'section_end_unsettled')
    return {'input': path, 'start': start, 'end': end,
      'candidate_count': len(events), 'net_toffoli_saving': sum(e['net_toffoli_saving'] for e in events),
      'events': events, 'counts': dict(counts), 'killed': dict(killed),
      'near_miss_count': len(near_misses), 'near_misses': near_misses,
      'highwater_active_paths': highwater, 'elapsed_seconds': round(time.monotonic()-started, 3),
      'caps': {'affine_form_width': MAX_FORM_WIDTH, 'phase_terms_per_path': MAX_PHASE_TERMS,
               'anf_monomials': MAX_ANF_MONOMIALS, 'pair_products': MAX_PAIR_PRODUCTS}}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('input'); ap.add_argument('--start', type=int, default=1)
    ap.add_argument('--end', type=int); ap.add_argument('--output', required=True)
    args = ap.parse_args()
    result = scan(args.input, args.start, args.end)
    with open(args.output, 'w') as f:
        json.dump(result, f, indent=2)
    print(json.dumps({k: v for k, v in result.items() if k not in ('events', 'counts', 'killed')}, indent=2))
    print('counts', json.dumps(result['counts'], sort_keys=True))
    print('killed', json.dumps(result['killed'], sort_keys=True))


if __name__ == '__main__':
    main()
