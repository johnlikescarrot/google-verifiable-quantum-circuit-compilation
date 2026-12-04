#!/usr/bin/env python3
# Copyright 2026 Syed Asad Ali. SPDX-License-Identifier: Apache-2.0.
# Credits: Opus and Astra.
"""Functional-dependency scan at one operation: which live wires are FUNCTIONS of the other live
wires on the whole official domain, a small support for each, and the algebraic normal form
(degree, number of products) on that support (unreachable rows set to 0, so the true AND count
with don't-cares can be lower). A wire with a small low-degree support can be measured away while
idle and rebuilt later (retire/restore): that buys a clean wire or a qubit of width.

Greedy support reduction runs on a 400k-input sample; the final support is confirmed exactly on
all 3,133,452 inputs (and repaired on the full domain if the sample was too optimistic).
Candidates only."""
import argparse, json, sys, time
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent))
import kmsim

RNG = np.random.default_rng(12345)
MULT = RNG.integers(1, 1 << 63, 64, dtype=np.uint64) * np.uint64(2) + np.uint64(1)


def bits(sim, w):
    return np.unpackbits(sim.get(w).view(np.uint8), bitorder='little')[:sim.n]


def is_function(target, cols, mult):
    """target constant on every joint value of the columns (64-bit hashed key, exact up to ~1e-7)."""
    if not cols:
        return bool(target.min() == target.max())
    key = np.zeros(len(target), dtype=np.uint64)
    for c, m in zip(cols, mult):
        key += c.astype(np.uint64) * m
    order = np.argsort(key, kind='stable')
    ks, ts = key[order], target[order]
    same = ks[1:] == ks[:-1]
    return not bool(np.any(same & (ts[1:] != ts[:-1])))


def anf(target, cols):
    k = len(cols); size = 1 << k
    key = np.zeros(len(target), dtype=np.int64)
    for i, c in enumerate(cols):
        key |= c.astype(np.int64) << i
    table = np.zeros(size, dtype=np.uint8); table[key] = target
    reach = np.zeros(size, dtype=bool); reach[key] = True
    f = table.copy()
    for i in range(k):
        view = f.reshape(-1, 2, 1 << i); view[:, 1, :] ^= view[:, 0, :]
    return [m for m in range(size) if f[m]], int(reach.sum())


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('kmx', type=Path); ap.add_argument('--op', type=int, required=True)
    ap.add_argument('--out', type=Path); ap.add_argument('--max-support', type=int, default=14)
    ap.add_argument('--wires', help='comma list: only test these wires')
    args = ap.parse_args(); began = time.monotonic()
    ops, registers = kmsim.parse(args.kmx.read_text()); qw = kmsim.quantum_wires(ops)
    sim = kmsim.Sim(ops, registers['x']); sim.run(stop=args.op)
    live = [w for w in qw if sim.get(w).any()]
    col = {w: bits(sim, w) for w in live}
    sample = np.sort(RNG.choice(sim.n, size=min(sim.n, 400000), replace=False))
    scol = {w: col[w][sample] for w in live}
    mult = {w: MULT[i % 64] for i, w in enumerate(live)}
    wanted = args.wires.split(',') if args.wires else live
    rows = []
    for w in wanted:
        others = [u for u in live if u != w]
        if not is_function(scol[w], [scol[u] for u in others], [mult[u] for u in others]):
            continue
        support = list(others)
        for u in list(support):
            trial = [s for s in support if s != u]
            if is_function(scol[w], [scol[s] for s in trial], [mult[s] for s in trial]):
                support = trial
        # exact confirmation; if the sample was optimistic, grow the support back on the full domain
        exact = is_function(col[w], [col[s] for s in support], [mult[s] for s in support])
        if not exact:
            for u in others:
                if u in support: continue
                support.append(u)
                if is_function(col[w], [col[s] for s in support], [mult[s] for s in support]):
                    exact = True; break
        if not exact:
            continue
        row = dict(wire=w, support=support, support_size=len(support))
        if len(support) <= args.max_support:
            mons, reach = anf(col[w], [col[s] for s in support])
            deg = max((bin(m).count('1') for m in mons), default=0)
            row.update(anf_degree=deg, anf_terms=len(mons), nonlinear_terms=sum(1 for m in mons if bin(m).count('1') >= 2),
                       reachable_rows=reach, anf=[[support[i] for i in range(len(support)) if m >> i & 1] for m in mons])
        rows.append(row)
        print(w, 'support', len(support), support if len(support) <= 16 else '...',
              {k: row[k] for k in ('anf_degree', 'anf_terms', 'nonlinear_terms', 'reachable_rows') if k in row}, flush=True)
    print('op', args.op, 'live', len(live), 'functionally dependent wires', len(rows), '%.1fs' % (time.monotonic() - began))
    if args.out:
        args.out.write_text(json.dumps(dict(op=args.op, live=live, rows=rows), indent=1) + '\n')


if __name__ == '__main__':
    main()
