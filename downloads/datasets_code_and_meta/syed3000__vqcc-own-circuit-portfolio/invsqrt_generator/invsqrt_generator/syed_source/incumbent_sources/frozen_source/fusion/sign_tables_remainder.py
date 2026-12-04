# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0.
# Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
#!/usr/bin/env python3
# Copyright 2026 Syed Asad Ali. SPDX-License-Identifier: Apache-2.0.
# Credits: Opus and Astra.
"""Care tables for the divider's history signs, from the pinned integer model, for tools/minand_sat.py.

Replays the model's remainder recurrence (work/c10/narrow/native/candidate01/whole_model.py, same
arithmetic, asserted equal on the final phase word) on every official input and records the sign
s_j of every row j = 9..35, the root bits v0..v11, the product bits P0..P14 and the flags.
Then, for a target sign and a list of input names, it checks that the target is a function of those
inputs on the reachable rows and writes the care table.

Usage: macrun.py tools/sign_tables.py --target s15 --inputs v6,v7,v8,v9,v10,v11,s16 --out runs/minand/s15_a.json
"""
from pathlib import Path
import argparse, json, sys
import numpy as np

HERE = Path(__file__).resolve().parent / 'runtime/tools'
sys.path.insert(0, str(HERE))
import refit_angles as ra


def wires(model):
    MAX_X = model.MAX_X
    x = np.arange(1, MAX_X + 1, dtype=np.int64)
    leading = np.searchsorted(np.left_shift(np.ones(22, dtype=np.int64), np.arange(22)), x, side='right') - 1
    exponent = (21 - leading) // 2; norm = x << (2 * exponent)
    Q = np.sqrt(norm << 4).astype(np.int64)
    assert np.all(Q * Q <= norm << 4) and np.all((Q + 1) * (Q + 1) > norm << 4)
    v = Q - 4096; d = 2 * Q + 1; h = ((norm << 6) - d * d) // 64
    C = model.C_TABLE[v]; U0 = model.SEED_TABLE[v]; q = h + 512
    F = np.zeros(len(x), dtype=np.int64)
    for i in range(10):
        shift = 8 - i
        term = (C + (1 << (shift - 1))) >> shift if shift > 0 else C if shift == 0 else 2 * C + 1
        F += (2 * ((q >> i) & 1) - 1) * term
    U = U0 - F // 2
    product = U & 32767; r = 4096 - d
    phase = np.full(len(x), -((1 << 37) - (1 << 29)), dtype=np.int64)
    out = {}
    for i in range(12):
        out['v%d' % i] = ((v >> i) & 1).astype(np.uint8)
    for i in range(15):
        out['P%d' % i] = ((product >> i) & 1).astype(np.uint8)
    for i in range(4):
        out['f%d' % i] = ((exponent >> i) & 1).astype(np.uint8)
    for j in range(9, 36):
        sign = (r < 0).astype(np.int64); phase -= sign << (37 - j)
        if j in (15,16,17): out['s%d' % j] = sign.astype(np.uint8)
        if j==17:
            for bit in range(6,14):out[f'u17_{bit}']=((r//2>>bit)&1).astype(np.uint8)
        if j <= 23:
            bit = (product >> (23 - j)) & 1
            if j == 9:
                bit = -bit
            raw = 2 * r + (2 * sign - 1) * d + bit
        elif j == 24:
            raw = 2 * r + (2 * sign - 1) * d
        else:
            k = j - 26 if j >= 28 else 0; V = d // 2
            A = ((((V >> (k + 1)) + ((V >> k) & 1)) << (k + 1)) - (V & 1)) if k else V
            u = (r - 1) // 2; raw = 2 * (2 * u + sign + (2 * sign - 1) * A) + 1
        nextu = raw // 2
        nextu = ((nextu + 8192) & 16383) - 8192; r = 2 * nextu + (raw & 1)
    out['s36'] = (r < 0).astype(np.uint8)
    phase -= (r < 0).astype(np.int64) << 1; p = (phase - 1) & ((1 << 37) - 1)
    word = ((p << exponent) + (p >> (27 - exponent))) & ((1 << 37) - 1)
    assert np.array_equal(word.astype(np.uint64), model.phase_units(x)), 'replay differs from the pinned model'
    return out


def care_table(w, target, names):
    cols = np.stack([w[n] for n in names] + [w[target]], axis=1)
    packed = np.zeros(len(cols), dtype=np.int64)
    for i in range(cols.shape[1]):
        packed |= cols[:, i].astype(np.int64) << i
    uniq = np.unique(packed)
    n = len(names)
    keys = uniq & ((1 << n) - 1)
    ok = len(np.unique(keys)) == len(uniq)
    rows = [[int((u >> i) & 1) for i in range(n + 1)] for u in uniq.tolist()]
    return ok, rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--target', required=True)
    ap.add_argument('--inputs', required=True)
    ap.add_argument('--out', type=Path, default=None)
    args = ap.parse_args()
    variant, proof, oracle = ra.load_everything()
    w = wires(oracle._model)
    names = args.inputs.split(',')
    ok, rows = care_table(w, args.target, names)
    print(json.dumps(dict(target=args.target, inputs=names, function=ok, care_rows=len(rows), of=1 << len(names))))
    if ok and args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(json.dumps(dict(target=args.target, inputs=names, rows=rows)) + '\n')


if __name__ == '__main__':
    main()
