#!/usr/bin/env python3
# Copyright 2026 James Barlow
# SPDX-License-Identifier: Apache-2.0
# AI-assisted (Claude, Anthropic), under the repository owner's direction.
"""loader_redundancy (C57 / C59): find ANDs a loader does not need, over a loader corpus.

    python3 loader_redundancy.py CORPUS_DIR OUT.json [--workers 8]

An AND f of a loader is *redundant on the verifier's domains* when no other AND reads it and its truth table on both
domains the official verifier runs (forward: previous words = the previous loader's words; reverse: previous words =
this loader's own words) is an XOR of the loader's other columns (constant, address bits, previous-word bits, other
ANDs) on the same two domains. Then the readout can use that XOR instead of f, and the loader needs one Toffoli fewer
with the same words on both passes. ANDs are removed greedily in reverse order (each removal re-tests the rest), so the
count per loader is achievable together. Static and exact on those domains; a hit becomes a score claim only after
the edited IR is emitted and the official verifier passes the family.
"""
from __future__ import annotations

import argparse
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


def span_test(vecs, target):
    basis = []
    for v in vecs:
        for pb, bv in basis:
            if v & pb:
                v ^= bv
        if v:
            basis.append((v & -v, v))
    for pb, bv in basis:
        if target & pb:
            target ^= bv
    return target == 0


def scan_loader(ir, prev):
    tf, new = E.ir_truth(ir, prev)
    tr, _ = E.ir_truth(ir, new)
    pairs = [a | (b << 2048) for a, b in zip(tf, tr)]
    cols = ir["readout"]["columns"]
    forms = {f["name"]: f["terms"] for f in ir["linear_forms"]}
    used_as_input = set()
    for f in ir["features"]:
        for txt in f["inputs"]:
            for t in txt.split(" ^ "):
                t = t.strip()
                used_as_input.update(forms.get(t, [t]))
    col = {c: i for i, c in enumerate(cols)}
    removed = []
    for f in reversed(ir["features"]):
        n = f["name"]
        if n in used_as_input:
            continue
        others = [pairs[i] for i, c in enumerate(cols) if c != n and c not in removed]
        if span_test(others, pairs[col[n]]):
            removed.append(n)
    return removed, new


def family(args):
    corpus, fam = args
    rec = json.loads((corpus / "families" / f"{fam}.json").read_text())
    prev, hits = None, []
    for k, key in enumerate(rec["loaders"]):
        ir = load(corpus, key)
        prev = prev or [0] * sum(ir["word_bits"])
        removed, prev = scan_loader(ir, prev)
        if removed:
            hits.append(dict(slot=k, loader=key, toffolis=ir["circuit"]["toffolis"], redundant=removed))
    return fam, len(rec["loaders"]), hits


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("corpus", type=Path)
    ap.add_argument("out", type=Path)
    ap.add_argument("--workers", type=int, default=8)
    a = ap.parse_args()
    fams = [p.stem for p in sorted((a.corpus / "families").glob("*.json"))
            if json.loads(p.read_text()).get("all_checks_pass")]
    res = {}
    with cf.ProcessPoolExecutor(a.workers) as ex:
        for fam, n, hits in ex.map(family, [(a.corpus, f) for f in fams], chunksize=2):
            res[fam] = dict(loaders=n, hits=hits)
    total = sum(len(h["redundant"]) for r in res.values() for h in r["hits"])
    out = dict(families_scanned=len(res), families_with_hits=sum(1 for r in res.values() if r["hits"]),
               redundant_ands_total=total, results=res)
    a.out.write_text(json.dumps(out, indent=1) + "\n")
    print(json.dumps({k: v for k, v in out.items() if k != "results"}))


if __name__ == "__main__":
    main()
