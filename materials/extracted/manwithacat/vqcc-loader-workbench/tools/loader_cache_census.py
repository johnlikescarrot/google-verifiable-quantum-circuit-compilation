#!/usr/bin/env python3
# Copyright 2026 James Barlow
# SPDX-License-Identifier: Apache-2.0
# AI-assisted (Claude, Anthropic), under the repository owner's direction.
"""C57 B1: census of a chemistry loader's cached ANDs (static, classical).

    python3 scripts/loader_cache_census.py LOADER.kmx [LOADER2.kmx ...] [--json OUT]

A loader is classical on basis inputs apart from phases. Every wire is tracked as a function of the 11 selection
bits (q0..q10, 2,048 addresses) with Python-int bitsets. A "cached AND" is a CCX whose target holds 0 before it and
which is later erased by HMR. For each one: the ANF of the cached function (degree, variables), and when it is
created and erased (op index). Also: the number of CCX that are not cache ANDs (products into word wires and other
work), the peak count of cache wires alive at once, and the qubit count.
Tier: static (exact classical function of the circuit file; phases ignored).
"""
from __future__ import annotations

import argparse
import collections
import json
from pathlib import Path

NSEL = 11
N = 1 << NSEL
ALL = (1 << N) - 1


def var_bitset(i):
    v = 0
    for a in range(N):
        if (a >> i) & 1:
            v |= 1 << a
    return v


def anf_monomials(f):
    """ANF monomials (as variable masks) of a function given as a bitset over 2^NSEL addresses."""
    t = [(f >> a) & 1 for a in range(N)]
    for i in range(NSEL):
        s = 1 << i
        for a in range(N):
            if a & s:
                t[a] ^= t[a ^ s]
    return [m for m in range(N) if t[m]]


def census(path):
    lines = [l.split() for l in Path(path).read_text().splitlines() if l and not l.startswith("#")]
    val = collections.defaultdict(int)
    for i in range(NSEL):
        val[f"q{i}"] = var_bitset(i)
    qubits = set()
    pending = {}          # target qubit -> record of a fresh AND not yet erased
    caches, other_ccx, alive, peak = [], 0, 0, 0
    for idx, t in enumerate(lines):
        op = t[0]
        for x in t[1:]:
            if x.startswith("q"):
                qubits.add(x)
        if op == "X":
            val[t[1]] ^= ALL
        elif op == "CX":
            val[t[2]] ^= val[t[1]]
        elif op == "CCX":
            a, b, c = t[1], t[2], t[3]
            fresh = val[c] == 0
            val[c] ^= val[a] & val[b]
            if fresh and c not in pending:
                kind = lambda q: "sel" if int(q[1:]) < NSEL else ("cache" if q in pending else "wire")
                pending[c] = dict(op=idx, f=val[c], ctrl=[a, b], ctrl_kind=[kind(a), kind(b)])
                alive += 1
                peak = max(peak, alive)
            else:
                other_ccx += 1
        elif op == "HMR":
            q = t[1]
            if q in pending:
                rec = pending.pop(q)
                rec["erased"] = idx
                caches.append(rec)
                alive -= 1
            val[q] = 0
    out = []
    for rec in caches:
        mons = anf_monomials(rec["f"])
        deg = max(bin(m).count("1") for m in mons) if mons else 0
        vars_ = 0
        for m in mons:
            vars_ |= m
        out.append(dict(op=rec["op"], erased=rec["erased"], degree=deg, n_monomials=len(mons),
                        ctrl=rec["ctrl"], ctrl_kind=sorted(rec["ctrl_kind"]),
                        vars=[i for i in range(NSEL) if vars_ >> i & 1]))
    ccx_total = sum(1 for t in lines if t[0] == "CCX")
    return dict(file=str(path), qubits=len(qubits), ccx=ccx_total, cache_ands=len(out), other_ccx=other_ccx,
                peak_cache_alive=peak, unerased_fresh=len(pending), caches=out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("kmx", nargs="+")
    ap.add_argument("--json")
    a = ap.parse_args()
    res = [census(p) for p in a.kmx]
    for r in res:
        deg = collections.Counter(c["degree"] for c in r["caches"])
        vs = collections.Counter(tuple(c["vars"]) for c in r["caches"])
        print(f"{Path(r['file']).name}: qubits {r['qubits']}, CCX {r['ccx']} = cache ANDs {r['cache_ands']} + other "
              f"{r['other_ccx']}; peak cache alive {r['peak_cache_alive']}; fresh-not-erased {r['unerased_fresh']}")
        print("   cache degree histogram:", dict(sorted(deg.items())))
        ck = collections.Counter((tuple(c["ctrl_kind"]), c["degree"] >= 7) for c in r["caches"])
        print("   control kinds (kinds, degree>=7):", dict(sorted(((str(k), v) for k, v in ck.items()), key=lambda kv: -kv[1])))
        print("   cache variable sets (count):", dict(sorted(((str(k), v) for k, v in vs.items()), key=lambda kv: -kv[1])[:12]))
    if a.json:
        Path(a.json).write_text(json.dumps(res, indent=1) + "\n")


if __name__ == "__main__":
    main()
