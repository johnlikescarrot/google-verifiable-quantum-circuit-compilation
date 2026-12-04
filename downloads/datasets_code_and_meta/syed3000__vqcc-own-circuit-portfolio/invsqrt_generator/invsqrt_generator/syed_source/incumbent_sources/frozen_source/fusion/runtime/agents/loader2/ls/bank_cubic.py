# Copyright 2026 Syed Asad Ali. SPDX-License-Identifier: Apache-2.0
# Credits: Opus and Astra.
"""Agent loader2: targeted last-helper search. Keep NKEEP helpers of a bank; cubic_dir.bin proposes helpers h = P*Q that
make some output direction quadratic; each proposal is scored by the EXACT step-0 enumerator (rank-8 form = 4-product
first output). Usage: bank_cubic.py MODE BANK.json NKEEP SECONDS SEED OUTPREFIX [STOPRANK]"""
import json, subprocess, sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import s0exact
from s0exact import cb
import bank_search as bs
HERE = Path(__file__).resolve().parent
FULL = (1 << 128) - 1


def main():
    mode, bankfile, nkeep, seconds, seed, outprefix = sys.argv[1], sys.argv[2], int(sys.argv[3]), float(sys.argv[4]), int(sys.argv[5]), sys.argv[6]
    stoprank = int(sys.argv[7]) if len(sys.argv) > 7 else 8
    model = bs.checked_model()
    alloutputs = cb.word_functions(model['A'], 13) + cb.word_functions(model['stored_slope'], 3)
    targets = [alloutputs[i] for i in list(range(12)) + [13, 14, 15]]
    physical = bs.chart(mode)
    base = [dict(left=s['left'], right=s['right']) for s in json.loads(Path(bankfile).read_text())['steps'][:nkeep]]
    book = bs.helpers_of(physical, base)
    began = time.monotonic(); hits = 0; tried = 0
    while time.monotonic() - began < seconds:
        text = f'{len(book)} {len(targets)} 20 {seed} 50\n' + '\n'.join(hex(v) for v in book) + '\n' + '\n'.join(hex(v) for v in targets) + '\n'
        seed += 1
        out = subprocess.run([str(HERE / 'cubic_dir.bin')], input=text, text=True, capture_output=True).stdout.split('\n')
        for line in out:
            if not line.startswith('HIT'):
                continue
            _, P, Q = line.split()
            left, right = int(P) >> 1, int(Q) >> 1
            if not left or not right:
                continue
            trial = base + [dict(left=left, right=right)]
            functions = bs.helpers_of(physical, trial)
            span = cb.BinarySpan([FULL] + functions)
            if len(span.pivots) != len(functions) + 1 or any(span.solve(t) is not None for t in targets):
                continue
            info = s0exact.exact_plans(functions, targets, dim_only=True)
            tried += 1
            if info['crank'] < 1:
                continue
            res = s0exact.exact_plans(functions, targets, keep=4, max_dim=31, stop_rank=stoprank)
            print(json.dumps(dict(tried=tried, dim=info['dim'], crank=info['crank'], best_rank=res.get('best_rank'),
                                  left=left, right=right, seconds=round(time.monotonic() - began, 1))), flush=True)
            if res.get('best_rank', 99) <= stoprank:
                hits += 1
                o = dict(status='LOADER2_BANK_CUBIC', mode=mode, source_bank=bankfile, helper_ands=len(trial),
                         step0_exact_products=res['best_products'], S_dim=info['dim'],
                         steps=[dict(left=s['left'], right=s['right'], truth=functions[7 + i]) for i, s in enumerate(trial)])
                Path(f'{outprefix}_hit{hits}.json').write_text(json.dumps(o, indent=1) + '\n')
                print(json.dumps(dict(HIT=hits, file=f'{outprefix}_hit{hits}.json')), flush=True)
                return
    print(json.dumps(dict(done=True, tried=tried, hits=hits)), flush=True)


if __name__ == '__main__':
    main()
