# Copyright 2026 Syed Asad Ali. SPDX-License-Identifier: Apache-2.0
# Credits: Opus and Astra.
"""Agent loader2: helper-bank search scored by the EXACT step-0 minimum (s0exact: exhaustive over the quadratic
forms of the book). Goal: a bank of B helpers whose first output costs <= P products with B + P below the
current head (9 helpers + 5 = 14).
Usage: bank_search.py MODE BANKSIZE SECONDS SEED OUT.json [START_BANK.json]
Each helper is the AND of two affine forms (masks over the 7 chart functions and the earlier helpers), the
same encoding as the agents/loader/ls/bank_*.json files ("left"/"right" masks), so make_bank() and
loader_v13b.py read the result unchanged.
"""
import json
import random
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import s0exact  # noqa: E402
from s0exact import cb  # noqa: E402
sys.path.insert(0, '/Users/asad.ali/codex quantum/fusion3_reduced_anchor/reference_build/incumbent_sources/frozen_source/fusion/runtime/agents/loader/ls')
from bank_frontier import checked_model, raw_functions, make_bank  # noqa: E402

FULL = (1 << 128) - 1
MAXDIM = [22]


def chart(mode):
    original = raw_functions(False)
    physical = list(original)
    if mode == 'second_framed':
        physical[3] = original[3] ^ original[2] ^ (original[1] & (original[2] ^ original[5]))
    return physical


def helpers_of(physical, steps):
    functions = list(physical)
    for item in steps:
        functions.append(cb.parity_function(item['left'], functions) & cb.parity_function(item['right'], functions))
    return functions


def score(physical, steps, targets):
    functions = helpers_of(physical, steps)
    span = cb.BinarySpan([FULL] + functions)
    if len(span.pivots) != len(functions) + 1:
        return None
    for t in targets:
        if span.solve(t) is not None:
            return None
    res = s0exact.exact_plans(functions, targets, keep=1, max_dim=MAXDIM[0])
    if res['status'] != 'EXACT':
        return None
    best = res['best_products'] if res['best_rank'] < 99 else 99
    hist = res['hist']
    return best, (hist[best * 2] if best < 99 else 0), res['dim']


def main():
    mode, size, seconds, seed, out = sys.argv[1], int(sys.argv[2]), float(sys.argv[3]), int(sys.argv[4]), sys.argv[5]
    rng = random.Random(seed)
    model = checked_model()
    alloutputs = cb.word_functions(model['A'], 13) + cb.word_functions(model['stored_slope'], 3)
    targets = [alloutputs[i] for i in list(range(12)) + [13, 14, 15]]
    physical = chart(mode)
    if len(sys.argv) > 6:
        start = json.loads(Path(sys.argv[6]).read_text())['steps']
        steps = [dict(left=s['left'], right=s['right']) for s in start][:size]
    else:
        steps = []
    while len(steps) < size:
        width = 7 + len(steps)
        steps.append(dict(left=rng.randrange(1, 1 << 7), right=rng.randrange(1, 1 << 7)))
    best = None
    began = time.monotonic()
    evals = 0
    found = []
    current = (score(physical, steps, targets) or (99, 0, 0))
    best = (current, [dict(s) for s in steps])
    print(json.dumps(dict(start=current)), flush=True)
    while time.monotonic() - began < seconds:
        trial = [dict(s) for s in steps]
        i = rng.randrange(size)
        # helpers only reference the 7 chart functions (keeps every helper independent of the bank order)
        w = 7 + i if rng.random() < 0.5 else 7
        trial[i] = dict(left=rng.randrange(1, 1 << w), right=rng.randrange(1, 1 << w))
        sc = score(physical, trial, targets)
        evals += 1
        if sc is None:
            continue
        key = (sc[0], -sc[1])
        if key <= (current[0], -current[1]) or rng.random() < 0.05:
            steps, current = trial, sc
        if (sc[0], -sc[1]) < (best[0][0], -best[0][1]):
            best = (sc, [dict(s) for s in trial])
            print(json.dumps(dict(evals=evals, best=sc, seconds=round(time.monotonic() - began, 1))), flush=True)
            Path(out).write_text(json.dumps(dict(status='LOADER2_BANK', mode=mode, seed=seed, helper_ands=size,
                                                 step0_exact_products=sc[0], step0_min_solutions=sc[1],
                                                 S_dim=sc[2], steps=best[1]), indent=1) + '\n')
    print(json.dumps(dict(done=True, evals=evals, best=best[0])), flush=True)


if __name__ == '__main__':
    main()
