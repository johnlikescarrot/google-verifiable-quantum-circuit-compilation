#!/usr/bin/env python3
# Copyright 2026 James Barlow
# SPDX-License-Identifier: Apache-2.0
# AI-assisted (Claude, Anthropic), under the repository owner's direction.
"""loader_merge_scan (C57): can two ANDs of a loader become one?

    python3 loader_merge_scan.py CORPUS_DIR OUT.json [--workers 8] [--max-kernel 14]

Two products f, g that no other AND reads and that appear in exactly the same readout rows are only ever used as
h = f XOR g. If h = L1 AND L2 for affine forms L1, L2 over the loader's other columns (constant, address bits,
previous-word bits, other ANDs), on both domains the verifier runs (forward chain and reverse pass), one Toffoli
computing L1 AND L2 replaces two. Test, exactly, on 4,096-bit truth tables (forward | reverse):
  1. L1 and L2 must equal 1 wherever h = 1: affine forms in V with that property are a coset c0 + K (linear algebra);
  2. L1 AND L2 must vanish off supp(h): for each L1 in the coset (|K| <= 2^max_kernel), L2 must also vanish on
     supp(L1) minus supp(h): again a coset, empty or not.
A hit is exact on the verifier's domains; it becomes a score claim only after the edited loader is emitted and the
official verifier passes the family.
"""
from __future__ import annotations

import argparse
import collections
import concurrent.futures as cf
import gzip
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import loader_emit as E  # noqa: E402


def load(corpus, key):
    with gzip.open(corpus / "loaders" / f"{key}.json.gz", "rt") as fh:
        return json.load(fh)


def reduce_basis(vecs):
    """Echelon basis of span(vecs) as (pivot bit, vector, combo) with combo a bitmask over vecs."""
    basis = []
    for i, v in enumerate(vecs):
        c = 1 << i
        for pb, bv, bc in basis:
            if v & pb:
                v ^= bv
                c ^= bc
        if v:
            basis.append((v & -v, v, c))
    return basis


def coset_equal_one_on(vecs, S, extra_zero=0):
    """Affine forms L = sum c_i vecs_i with L = 1 on S and L = 0 on extra_zero. Returns (particular, kernel list) as
    full vectors, or None. vecs[0] is the constant."""
    mask = S | extra_zero
    rv = [v & mask for v in vecs]
    basis = reduce_basis(rv)
    target = S
    c = 0
    for pb, bv, bc in basis:
        if target & pb:
            target ^= bv
            c ^= bc
    if target:
        return None
    full = lambda combo: _combine(vecs, combo)
    # kernel: combos whose restriction vanishes; one per non-pivot vector
    kern = []
    for i, v in enumerate(rv):
        cc = 1 << i
        for pb, bv, bc in basis:
            if v & pb:
                v ^= bv
                cc ^= bc
        if not v:
            k = full(cc)
            if k:
                kern.append(k)
    kb = [bv for _, bv, _ in reduce_basis(kern)]
    return full(c), kb


def _combine(vecs, combo):
    v, i = 0, 0
    while combo:
        if combo & 1:
            v ^= vecs[i]
        combo >>= 1
        i += 1
    return v


def scan_pair(vecs, h, max_kernel):
    r = coset_equal_one_on(vecs, h)
    if r is None:
        return None
    c0, K = r
    if len(K) > max_kernel:
        return "kernel too large"
    for m in range(1 << len(K)):
        L1 = c0
        for i in range(len(K)):
            if (m >> i) & 1:
                L1 ^= K[i]
        T = L1 & ~h
        r2 = coset_equal_one_on(vecs, h, extra_zero=T)
        if r2 is not None:
            L2 = r2[0]
            if (L1 & L2) == h:
                return dict(L1=L1, L2=L2)
    return None


def form_truth(ir, tt):
    """Truth tables of each feature's two input forms, given the column truth tables tt."""
    cols = ir["readout"]["columns"]
    col = {c: i for i, c in enumerate(cols)}
    forms = {f["name"]: f["terms"] for f in ir["linear_forms"]}

    def ev(txt):
        v = 0
        for t in txt.split(" ^ "):
            t = t.strip()
            for u in (forms[t] if t in forms else ([t] if t and t != "0" else [])):
                v ^= tt[col[u]]
        return v
    return {f["name"]: (ev(f["inputs"][0]), ev(f["inputs"][1])) for f in ir["features"]}


def shared_factor(Ff, Fg):
    """f = a1 b1, g = a2 b2 on the domains: if a factor of f equals a factor of g, f ^ g = common & (rest ^ rest)."""
    for i in (0, 1):
        for j in (0, 1):
            if Ff[i] == Fg[j]:
                return Ff[i], Ff[1 - i] ^ Fg[1 - j], (i, j)
    return None


def scan_loader(ir, prev, max_kernel):
    tf, new = E.ir_truth(ir, prev)
    tr, _ = E.ir_truth(ir, new)
    full = (1 << 4096) - 1
    pairs = [(a | (b << 2048)) & full for a, b in zip(tf, tr)]
    ff, fr = form_truth(ir, tf), form_truth(ir, tr)
    fpair = {n: (ff[n][0] | (fr[n][0] << 2048), ff[n][1] | (fr[n][1] << 2048)) for n in ff}
    cols = ir["readout"]["columns"]
    rows = ir["readout"]["rows"]
    forms = {f["name"]: f["terms"] for f in ir["linear_forms"]}
    used = set()
    for f in ir["features"]:
        for t in " ^ ".join(f["inputs"]).split(" ^ "):
            used.update(forms.get(t.strip(), [t.strip()]))
    sig = collections.defaultdict(list)
    for f in ir["features"]:
        if f["name"] in used:
            continue
        j = cols.index(f["name"])
        s = tuple(i for i, r in enumerate(rows) if j in r["terms"])
        if s:
            sig[s].append(j)
    hits, tested, big = [], 0, 0
    for js in sig.values():
        for x in range(len(js)):
            for y in range(x + 1, len(js)):
                f, g = js[x], js[y]
                h = pairs[f] ^ pairs[g]
                vecs = [pairs[i] for i in range(len(cols)) if i not in (f, g)]
                tested += 1
                sf = shared_factor(fpair[cols[f]], fpair[cols[g]])
                if sf:
                    hits.append(dict(f=cols[f], g=cols[g], method="shared factor", factors=sf[2]))
                    continue
                r = scan_pair(vecs, h, max_kernel)
                if r == "kernel too large":
                    big += 1
                elif r:
                    hits.append(dict(f=cols[f], g=cols[g], method="coset"))
    return hits, tested, big, new


def family(args):
    corpus, fam, max_kernel = args
    rec = json.loads((corpus / "families" / f"{fam}.json").read_text())
    prev, out, tested, big = None, [], 0, 0
    for k, key in enumerate(rec["loaders"]):
        ir = load(corpus, key)
        prev = prev or [0] * sum(ir["word_bits"])
        hits, t, b, prev = scan_loader(ir, prev, max_kernel)
        tested += t
        big += b
        if hits:
            out.append(dict(slot=k, loader=key, toffolis=ir["circuit"]["toffolis"], merges=hits))
    return fam, out, tested, big


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("corpus", type=Path)
    ap.add_argument("out", type=Path)
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--max-kernel", type=int, default=14)
    ap.add_argument("--families", nargs="*")
    a = ap.parse_args()
    fams = a.families or [p.stem for p in sorted((a.corpus / "families").glob("*.json"))
                          if json.loads(p.read_text()).get("all_checks_pass")]
    res, tested, big = {}, 0, 0
    with cf.ProcessPoolExecutor(a.workers) as ex:
        for fam, out, t, b in ex.map(family, [(a.corpus, f, a.max_kernel) for f in fams], chunksize=1):
            res[fam] = out
            tested += t
            big += b
    hits = sum(len(h["merges"]) for v in res.values() for h in v)
    summary = dict(families=len(res), pairs_tested=tested, kernel_too_large=big, merges_found=hits,
                   families_with_merges=sum(1 for v in res.values() if v))
    a.out.write_text(json.dumps(dict(summary, results={k: v for k, v in res.items() if v}), indent=1) + "\n")
    print(json.dumps(summary))


if __name__ == "__main__":
    main()
