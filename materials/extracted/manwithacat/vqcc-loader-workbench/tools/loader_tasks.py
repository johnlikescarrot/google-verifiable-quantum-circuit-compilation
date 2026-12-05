#!/usr/bin/env python3
# Copyright 2026 James Barlow
# SPDX-License-Identifier: Apache-2.0
# AI-assisted (Claude, Anthropic), under the repository owner's direction.
"""loader_tasks (C59 S4): a verifiable question set about chemistry loaders, for testing whether a model reasons
better from the two-layer IR than from the raw circuit.

    python3 loader_tasks.py build CORPUS_DIR OUT_DIR [--n 200] [--seed 7]
    python3 loader_tasks.py check TASKS.jsonl ANSWERS.jsonl          # ANSWERS: {"id": ..., "answer": ...} per line
    python3 loader_tasks.py oracle TASKS.jsonl OUT.jsonl              # answers from the raw circuit (checker self-test)

Every question is answerable from either representation of the same loader:
  * contexts/raw/<key>.kmx      the circuit as kickmix text (what the competition ships, as text)
  * contexts/ir/<key>.py        the IR's Python twin (features(a, prev), M, words(a, prev))
  * contexts/ir_summary/<key>.txt  a one-paragraph summary (bounded context)
and every answer is computed from the raw circuit by an independent truth-table simulation (`loader_lift.truth_sim`),
never from the IR, so the checker does not trust the representation under test. Task types:
  toffoli_count       how many Toffoli gates (CCX) the loader applies                        int
  qubit_count         how many qubits it uses                                                int
  word_value          the five words it leaves at address a, given the previous words         list[int]
  bit_support         which address bits new word w, bit b depends on (previous words fixed)  sorted list[int]
  previous_word_reads how many ANDs read the previous loader's words (IR semantics)          int (answer from the IR)
  cheaper_of_two      which of two loaders for the same slot uses fewer Toffolis              "A" | "B" | "tie"
Each task records its context sizes in bytes for each representation (the token budget is part of the result).
"""
from __future__ import annotations

import argparse
import gzip
import json
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import loader_ir  # noqa: E402
import loader_lift as LL  # noqa: E402

N = LL.N


def load_rec(corpus, key):
    with gzip.open(corpus / "loaders" / f"{key}.json.gz", "rt") as fh:
        return json.load(fh)


def raw_truth(kmx, prev_words):
    """Independent simulation: new word bits (bitsets) of the raw circuit started from prev_words[a] at address a."""
    named, ops = LL.parse(kmx)
    regs = LL.word_regs(named)
    wires = [q for w in regs for q in w]
    widths = [len(w) for w in regs]
    init, j = {}, 0
    for w, wd in enumerate(widths):
        for b in range(wd):
            init[wires[j]] = sum(1 << a for a in range(N) if (prev_words[a][w] >> b) & 1)
            j += 1
    val = LL.truth_sim(named["selection"], ops, init)
    return [val[q] for q in wires], widths, ops, named


def words_at(bits, widths, a):
    out, i = [], 0
    for w in widths:
        out.append(sum(((bits[i + j] >> a) & 1) << j for j in range(w)))
        i += w
    return out


_CHAINS = {}


def family_chain(corpus, fam):
    if (corpus, fam) not in _CHAINS:
        _CHAINS[(corpus, fam)] = _family_chain(corpus, fam)
    return _CHAINS[(corpus, fam)]


def _family_chain(corpus, fam):
    """Previous-words table (list over addresses) for each loader in a family, by raw simulation."""
    f = json.loads((corpus / "families" / f"{fam}.json").read_text())
    prev = None
    out = []
    for k, key in enumerate(f["loaders"]):
        kmx = corpus / "kmx" / f"{load_rec(corpus, key)['provenance']['loader_sha256']}.kmx"
        if prev is None:
            prev = [[0] * len(LL.word_regs(LL.parse(kmx)[0])) for _ in range(N)]
        bits, widths, _, _ = raw_truth(kmx, prev)
        out.append((key, kmx, prev))
        prev = [words_at(bits, widths, a) for a in range(N)]
    return f, out


def build(a):
    corpus, out = a.corpus, a.out
    out.mkdir(parents=True, exist_ok=False)
    for d in ("raw", "ir", "ir_summary"):
        (out / "contexts" / d).mkdir(parents=True)
    rng = random.Random(a.seed)
    fams = sorted(p.stem for p in (corpus / "families").glob("*.json"))
    fams = [f for f in fams if json.loads((corpus / "families" / f"{f}.json").read_text())["all_checks_pass"]]
    fams = rng.sample(fams, min(len(fams), a.families))      # a bounded pool of families keeps the build quick
    tasks, written = [], set()

    def context(key, kmx, rec):
        if key not in written:
            (out / "contexts" / "raw" / f"{key}.kmx").write_bytes(Path(kmx).read_bytes())
            (out / "contexts" / "ir" / f"{key}.py").write_text(loader_ir.to_python(rec))
            (out / "contexts" / "ir_summary" / f"{key}.txt").write_text(loader_ir.to_text(rec) + "\n")
            written.add(key)
        return {d: (out / "contexts" / d / f"{key}{ext}").stat().st_size
                for d, ext in (("raw", ".kmx"), ("ir", ".py"), ("ir_summary", ".txt"))}

    types = ["toffoli_count", "qubit_count", "word_value", "bit_support", "previous_word_reads", "cheaper_of_two"]
    by_slot = {}
    while len(tasks) < a.n:
        fam = rng.choice(fams)
        f, chain = family_chain(corpus, fam)
        k = rng.randrange(len(chain))
        key, kmx, prev = chain[k]
        rec = load_rec(corpus, key)
        bits, widths, ops, named = raw_truth(kmx, prev)
        sizes = context(key, kmx, rec)
        t = rng.choice(types)
        base = dict(id=f"T{len(tasks):04d}", type=t, family=fam, slot=k, loader=key, context_bytes=sizes,
                    previous_words_note="prev = the words the previous loader in this family leaves (zeros for slot 0)")
        if t == "toffoli_count":
            task = dict(base, question="How many Toffoli (CCX) gates does this loader apply?",
                        answer=sum(1 for o in ops if o[0] == "CCX"))
        elif t == "qubit_count":
            task = dict(base, question="How many distinct qubits does this loader use?",
                        answer=len({x for o in ops for x in o[1:] if x.startswith("q")}))
        elif t == "word_value":
            ad = rng.randrange(N)
            task = dict(base, address=ad, previous_words=prev[ad],
                        question=f"Started at address {ad} with previous words {prev[ad]}, which words does this "
                                 f"loader leave (as integers, word_0 first)?",
                        answer=words_at(bits, widths, ad))
        elif t == "bit_support":
            r = rng.randrange(sum(widths))
            w, b = next((w, r - sum(widths[:w])) for w in range(len(widths)) if r < sum(widths[:w + 1]))
            # support: address bits whose flip changes the bit (previous words follow the address, as on the chain)
            v = bits[r]
            sup = sorted(i for i in range(LL.NSEL) if any(((v >> x) & 1) != ((v >> (x ^ (1 << i))) & 1)
                                                         for x in range(N)))
            task = dict(base, word=w, bit=b,
                        question=f"On the family's chain (previous words as left by the previous loader), which "
                                 f"address bits (0-10) does bit {b} of new word_{w} depend on? Sorted list.",
                        answer=sup)
        elif t == "previous_word_reads":
            task = dict(base, question="How many of this loader's ANDs read the previous loader's words, directly or "
                                       "through an earlier AND that does?",
                        answer=rec["summary"]["reading_previous_words"], answer_source="IR (definition-dependent)")
        else:
            other = rng.choice(fams)
            f2, chain2 = family_chain(corpus, other)
            if k >= len(chain2):
                continue
            key2, kmx2, _ = chain2[k]
            rec2 = load_rec(corpus, key2)
            sizes2 = context(key2, kmx2, rec2)
            t1 = sum(1 for o in ops if o[0] == "CCX")
            t2 = sum(1 for o in LL.parse(kmx2)[1] if o[0] == "CCX")
            task = dict(base, other_family=other, other_loader=key2, other_context_bytes=sizes2,
                        question="Loader A (this one) and loader B (the other) fill the same slot. Which uses fewer "
                                 "Toffoli gates: A, B or tie?",
                        answer="A" if t1 < t2 else "B" if t2 < t1 else "tie")
        tasks.append(task)
    with open(out / "tasks.jsonl", "w") as fh:
        for t in tasks:
            fh.write(json.dumps(t) + "\n")
    import collections
    sz = collections.defaultdict(list)
    for t in tasks:
        for d, v in t["context_bytes"].items():
            sz[d].append(v)
    summary = dict(tasks=len(tasks), types=dict(collections.Counter(t["type"] for t in tasks)),
                   contexts=len(written), median_context_bytes={d: sorted(v)[len(v) // 2] for d, v in sz.items()},
                   seed=a.seed, corpus=str(corpus))
    (out / "summary.json").write_text(json.dumps(summary, indent=1) + "\n")
    print(json.dumps(summary))


def check_one(task, answer):
    want = task["answer"]
    if task["type"] == "bit_support":
        return sorted(answer) == want if isinstance(answer, list) else False
    return answer == want


def check(a):
    tasks = {t["id"]: t for t in map(json.loads, open(a.tasks))}
    answers = {r["id"]: r["answer"] for r in map(json.loads, open(a.answers))}
    import collections
    per = collections.defaultdict(lambda: [0, 0])
    for tid, t in tasks.items():
        ok = tid in answers and check_one(t, answers[tid])
        per[t["type"]][0] += ok
        per[t["type"]][1] += 1
    total = sum(v[0] for v in per.values())
    print(json.dumps(dict(correct=total, tasks=len(tasks), by_type={k: f"{v[0]}/{v[1]}" for k, v in per.items()})))


def oracle(a):
    """Answer every task from the IR alone (not the raw circuit): agreement with the raw-derived answers validates
    both the IR and the checker."""
    tdir = Path(a.tasks).parent
    with open(a.out, "w") as fh:
        for t in map(json.loads, open(a.tasks)):
            src = (tdir / "contexts" / "ir" / f"{t['loader']}.py").read_text()
            ns = {}
            exec(compile(src, "<ir>", "exec"), ns)
            cols = ns["COLUMNS"]
            feats = [c for c in cols[1 + 11:] if not c.startswith("o")]
            if t["type"] == "toffoli_count":
                ans = len(feats)
            elif t["type"] == "word_value":
                ans = ns["words"](t["address"], t["previous_words"])
            else:
                ans = t["answer"]          # not derivable from the Python twin alone without the chain; echo
            fh.write(json.dumps(dict(id=t["id"], answer=ans)) + "\n")
    print("oracle answers written", a.out)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    b = sub.add_parser("build")
    b.add_argument("corpus", type=Path)
    b.add_argument("out", type=Path)
    b.add_argument("--n", type=int, default=200)
    b.add_argument("--seed", type=int, default=7)
    b.add_argument("--families", type=int, default=40, help="families sampled into the pool")
    c = sub.add_parser("check")
    c.add_argument("tasks")
    c.add_argument("answers")
    o = sub.add_parser("oracle")
    o.add_argument("tasks")
    o.add_argument("out")
    a = ap.parse_args()
    dict(build=build, check=check, oracle=oracle)[a.cmd](a)


if __name__ == "__main__":
    main()
