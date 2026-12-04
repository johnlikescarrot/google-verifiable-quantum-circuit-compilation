# Copyright 2026 Syed Asad Ali. SPDX-License-Identifier: Apache-2.0
# Credits: Opus and Astra.
"""Agent loader2 (bankN_last: generalisation of bank9_last.py to NKEEP kept helpers): keep helpers 0..NKEEP-1 of a bank, draw the LAST helper at random (AND of two affine forms over
the 7 chart functions and helpers 0..7) and ask the EXACT step-0 enumerator for a 4-product first output
(rank-8 quadratic form). A hit gives head 9 + 4 = 13 instead of 14.
Usage: bank9_last.py MODE BANK.json SECONDS SEED OUTPREFIX [MINDIM]
"""
import json
import random
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import s0exact  # noqa: E402
from s0exact import cb  # noqa: E402
import bank_search as bs  # noqa: E402

FULL = (1 << 128) - 1
MINCRANK = int(sys.argv[7]) if len(sys.argv) > 7 else 1
NKEEP = int(sys.argv[8]) if len(sys.argv) > 8 else 8
STOPRANK = int(sys.argv[9]) if len(sys.argv) > 9 else 8


def main():
    mode, bankfile, seconds, seed, outprefix = sys.argv[1], sys.argv[2], float(sys.argv[3]), int(sys.argv[4]), sys.argv[5]
    mindim = int(sys.argv[6]) if len(sys.argv) > 6 else 28
    rng = random.Random(seed)
    model = bs.checked_model()
    alloutputs = cb.word_functions(model['A'], 13) + cb.word_functions(model['stored_slope'], 3)
    targets = [alloutputs[i] for i in list(range(12)) + [13, 14, 15]]
    physical = bs.chart(mode)
    base = json.loads(Path(bankfile).read_text())
    steps = [dict(left=s['left'], right=s['right']) for s in base['steps'][:9]]
    began = time.monotonic()
    tried = hits = 0
    while time.monotonic() - began < seconds:
        trial = [dict(s) for s in steps[:NKEEP]]
        w = 7 + NKEEP if rng.random() < 0.7 else 7 + rng.randrange(1, NKEEP + 1)
        trial.append(dict(left=rng.randrange(1, 1 << w), right=rng.randrange(1, 1 << w)))
        functions = bs.helpers_of(physical, trial)
        span = cb.BinarySpan([FULL] + functions)
        if len(span.pivots) != len(functions) + 1 or any(span.solve(t) is not None for t in targets):
            continue
        info = s0exact.exact_plans(functions, targets, dim_only=True)
        dim, crank = info['dim'], info['crank']
        if dim < mindim or crank < MINCRANK:
            continue
        tried += 1
        t0 = time.monotonic()
        res = s0exact.exact_plans(functions, targets, keep=4, max_dim=31, stop_rank=STOPRANK)
        line = dict(tried=tried, dim=dim, crank=crank, best_products=res.get('best_products'), seconds=round(time.monotonic() - t0, 1),
                    left=trial[-1]['left'], right=trial[-1]['right'])
        print(json.dumps(line), flush=True)
        if res.get('best_rank', 99) <= STOPRANK:
            hits += 1
            out = dict(status='LOADER2_BANKN_LAST', mode=mode, seed=seed, source_bank=bankfile, helper_ands=NKEEP + 1,
                       step0_exact_products=res['best_products'], S_dim=dim,
                       steps=[dict(left=s['left'], right=s['right'],
                                   truth=bs.helpers_of(physical, trial)[7 + i]) for i, s in enumerate(trial)])
            Path(f'{outprefix}_hit{hits}.json').write_text(json.dumps(out, indent=1) + '\n')
            print(json.dumps(dict(HIT=hits, file=f'{outprefix}_hit{hits}.json')), flush=True)
    print(json.dumps(dict(done=True, tried=tried, hits=hits)), flush=True)


if __name__ == '__main__':
    main()
