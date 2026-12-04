# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0.
# Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
#!/usr/bin/env python3
# Copyright 2026 Syed Asad Ali. SPDX-License-Identifier: Apache-2.0.
# Credits: Opus and Astra.
"""Exact minimum-AND synthesis of one Boolean function with don't-cares, by SAT (CryptoMiniSat, native XOR).

Model: a straight-line program with k AND gates. Gate g computes (affine form over inputs and earlier
gates) AND (affine form over inputs and earlier gates); the output is an affine form over the inputs
and all k gates. Constants inside gate inputs are not needed: (l+a)(r+b) = lr + b*l + a*r + ab, and
the extra terms are affine in inputs and earlier gates, so they can always be absorbed downstream.
Only the care rows given are constrained (everything else is a don't-care).

Care table JSON: {"inputs": [names], "rows": [[x0, ..., x_{n-1}, f], ...]}  (distinct input patterns).
Usage:
  python minand_sat.py --tt table.json --k 5 [--seconds 600] [--out form.json] [--threads 1]
Exit status in the JSON: SAT (form found and re-checked on every care row), UNSAT (no k-AND program
exists: exact), or TIMEOUT.
"""
from pathlib import Path
import argparse, json, sys, time


def synthesize(names, rows, k, seconds=None, threads=1, verbose=False, max_fanin=None, seed=None, helpers=None):
    import pycryptosat
    n = len(names)
    R = len(rows)
    solver = pycryptosat.Solver(threads=threads, time_limit=seconds) if seconds else pycryptosat.Solver(threads=threads)
    counter = [0]

    def new():
        counter[0] += 1
        return counter[0]

    # selectors
    L = [[new() for _ in range(n + g)] for g in range(k)]
    Rr = [[new() for _ in range(n + g)] for g in range(k)]
    if helpers is not None:
        for g in range(k):
            for h in range(g):
                if h >= helpers:
                    solver.add_clause([-L[g][n+h]]); solver.add_clause([-Rr[g][n+h]])
    O = [new() for _ in range(n + k)]
    Oc = new()
    out = [[new() for _ in range(R)] for _ in range(k)]
    for g in range(k):
        # Canonical two-dimensional factor space: left and right are RREF rows.
        # Changing LR to L(L+R) adds an affine term, absorbable downstream.
        for i in range(n + g):
            solver.add_clause([-Rr[g][i]] + L[g][:i])
            solver.add_clause([-Rr[g][i], -L[g][i]] + Rr[g][:i])
        for side in (L[g], Rr[g]):
            # non-zero form
            solver.add_clause(list(side))
        # symmetry: left selector vector lexicographically >= right is expensive; use a light break:
        # the first set selector of the left form is not later than... (skipped; keep it simple)
        for r in range(R):
            x = rows[r][:n]
            vals = []
            for side in (L[g], Rr[g]):
                terms = [side[j] for j in range(n) if x[j]]
                for h in range(g):
                    a = new()
                    # a = side[n+h] AND out[h][r]
                    solver.add_clause([-a, side[n + h]]); solver.add_clause([-a, out[h][r]])
                    solver.add_clause([a, -side[n + h], -out[h][r]])
                    terms.append(a)
                v = new()
                solver.add_xor_clause(terms + [v], False)   # v = xor(terms)
                vals.append(v)
            o = out[g][r]
            solver.add_clause([-o, vals[0]]); solver.add_clause([-o, vals[1]])
            solver.add_clause([o, -vals[0], -vals[1]])
    for r in range(R):
        x = rows[r][:n]; f = bool(rows[r][n])
        terms = [O[j] for j in range(n) if x[j]]
        for h in range(k):
            a = new()
            solver.add_clause([-a, O[n + h]]); solver.add_clause([-a, out[h][r]])
            solver.add_clause([a, -O[n + h], -out[h][r]])
            terms.append(a)
        terms.append(Oc)
        solver.add_xor_clause(terms, f)
    # every gate must be used by a later gate or by the output (prunes useless programs)
    for g in range(k):
        users = [O[n + g]] + [L[h][n + g] for h in range(g + 1, k)] + [Rr[h][n + g] for h in range(g + 1, k)]
        solver.add_clause(users)
    began = time.monotonic()
    sat, model = solver.solve()
    elapsed = time.monotonic() - began
    if sat is None:
        return dict(status='TIMEOUT', k=k, seconds=elapsed)
    if not sat:
        return dict(status='UNSAT', k=k, seconds=elapsed)
    gates = []
    for g in range(k):
        gates.append(dict(left=[j for j in range(n + g) if model[L[g][j]]], right=[j for j in range(n + g) if model[Rr[g][j]]]))
    output = dict(constant=int(bool(model[Oc])), terms=[j for j in range(n + k) if model[O[j]]])
    form = dict(status='SAT', k=k, seconds=elapsed, inputs=list(names), gates=gates, output=output)
    check(form, rows)
    form['text'] = pretty(form)
    return form


def evaluate(form, x):
    vals = list(x)
    for g in form['gates']:
        l = 0
        for j in g['left']:
            l ^= vals[j]
        r = 0
        for j in g['right']:
            r ^= vals[j]
        vals.append(l & r)
    o = form['output']['constant']
    for j in form['output']['terms']:
        o ^= vals[j]
    return o


def check(form, rows):
    n = len(form['inputs'])
    for row in rows:
        assert evaluate(form, row[:n]) == row[n], ('form disagrees with the care table', row)


def pretty(form):
    n = len(form['inputs'])
    names = list(form['inputs']) + ['g%d' % i for i in range(len(form['gates']))]
    lines = []
    for i, g in enumerate(form['gates']):
        lines.append('g%d = (%s) & (%s)' % (i, ' ^ '.join(names[j] for j in g['left']), ' ^ '.join(names[j] for j in g['right'])))
    terms = [names[j] for j in form['output']['terms']]
    if form['output']['constant']:
        terms.append('1')
    lines.append('f = ' + ' ^ '.join(terms))
    return lines


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--tt', type=Path, required=True)
    ap.add_argument('--k', type=int, required=True)
    ap.add_argument('--seconds', type=float, default=None)
    ap.add_argument('--threads', type=int, default=1)
    ap.add_argument('--out', type=Path, default=None)
    ap.add_argument('--helpers',type=int,default=None)
    ap.add_argument('--shuffle', type=int, default=None, help='seed: permute input order and row order (diversifies the SAT search)')
    args = ap.parse_args()
    table = json.loads(args.tt.read_text())
    names, rows = table['inputs'], table['rows']
    if args.shuffle is not None:
        import random
        rng = random.Random(args.shuffle)
        perm = list(range(len(names))); rng.shuffle(perm)
        names = [names[i] for i in perm]
        rows = [[row[i] for i in perm] + [row[-1]] for row in rows]
        rng.shuffle(rows)
    seen = {}
    for row in rows:
        key = tuple(row[:-1])
        assert seen.setdefault(key, row[-1]) == row[-1], 'conflicting care rows: the output is not a function of the inputs'
    rows = [list(key) + [value] for key, value in seen.items()]
    result = synthesize(names, rows, args.k, seconds=args.seconds, threads=args.threads, helpers=args.helpers)
    result['care_rows'] = len(rows); result['table'] = str(args.tt)
    print(json.dumps(result, indent=1))
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(json.dumps(result, indent=1) + '\n')


if __name__ == '__main__':
    main()
