#!/usr/bin/env python3
# Copyright 2026 James Barlow
# SPDX-License-Identifier: Apache-2.0
# AI-assisted (Claude, Anthropic), under the repository owner's direction.
"""loader_corpus (C59 S3): the two-layer IR of every chemistry loader family in the public circuits dataset.

    python3 loader_corpus.py DATASET_STAGE OUT_DIR --kmpy KICKMIX_PYTHON [--workers 8] [--limit N]

DATASET_STAGE is the manwithacat/vqcc-apache-public-circuits tree (manifest.csv, circuits/chemistry/<sha12>/).
A loader's IR depends on the words the previous loader leaves, so records are keyed by (loader SHA-256, SHA-256 of the
incoming words); a loader reused across families with the same incoming words is lifted once.

OUT_DIR gets:
  loaders/<sha12>-<in12>.json.gz  one IR record per key (loader_ir schema) plus provenance: the families that use it
  families/<sha12>.json         per family: author, source, licence, cost and tier from the manifest, and its chain of keys
  corpus.jsonl                  one line per family, for streaming; index.json: counts, failures, tool versions
Every record carries loader_ir's own checks; a family whose loaders do not all pass is listed under failures.
Tier: static (exact classical functions of the circuit files); costs are copied from the manifest with their tier.
"""
from __future__ import annotations

import argparse
import concurrent.futures as cf
import csv
import gzip
import hashlib
import json
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import loader_ir  # noqa: E402
import loader_lift as LL  # noqa: E402

CONVERT = ("import sys, kickmix as km\nfrom pathlib import Path\nout = Path(sys.argv[1])\n"
           "for line in sys.stdin:\n    src, sha = line.split()\n    dst = out / (sha + '.kmx')\n"
           "    if not dst.exists():\n"
           "        km.Circuit.from_file(src, format='kmb').to_file(str(dst), format='kmx')\n")
MANIFEST_FIELDS = ["author", "source_notebook_url", "source_notebook_version", "release_date", "licence",
                   "local_task_score", "local_score_tier", "lambda_eff", "T_total", "T_angles", "Q_total", "brot",
                   "core_author", "core_design", "public_since"]


def sha256(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def bits_hash(bits):
    h = hashlib.sha256()
    for b in bits:
        h.update(b.to_bytes(256, "little"))
    return h.hexdigest()


def family_job(args):
    """Lift one family in chain order; returns (sha12, chain, records{key: rec}, error)."""
    sha12, loaders, kmx_dir, have = args
    prev, chain, recs = None, [], {}
    try:
        for k, sha in enumerate(loaders):
            f = Path(kmx_dir) / f"{sha}.kmx"
            named, _ = LL.parse(f)
            nb = sum(len(w) for w in LL.word_regs(named))
            prev = prev or [0] * nb
            key = f"{sha[:12]}-{bits_hash(prev)[:12]}"
            rec, new = loader_ir.build_loader(f, prev)
            rec["circuit"]["file"] = f"angle_k_{k}.kmb"
            chain.append(key)
            if key not in have:
                recs[key] = rec
            prev = new
        return sha12, chain, recs, None
    except loader_ir.Unsupported as e:
        return sha12, chain, recs, f"UNSUPPORTED {e}"
    except Exception as e:  # recorded, never fatal for the corpus
        return sha12, chain, recs, f"{type(e).__name__}: {e}"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("stage", type=Path)
    ap.add_argument("out", type=Path)
    ap.add_argument("--kmpy", required=True, help="a Python that can import kickmix (for .kmb -> .kmx)")
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--limit", type=int)
    a = ap.parse_args()
    t0 = time.time()
    a.out.mkdir(parents=True, exist_ok=False)
    for d in ("loaders", "families", "kmx"):
        (a.out / d).mkdir()
    rows = {r["sha12"]: r for r in csv.DictReader(open(a.stage / "manifest.csv")) if r["task"] == "chemistry"}
    fam_dirs = sorted(d for d in (a.stage / "circuits" / "chemistry").iterdir() if d.is_dir())
    if a.limit:
        fam_dirs = fam_dirs[: a.limit]
    families = {}
    for d in fam_dirs:
        files = sorted(d.glob("angle_k_*.kmb"), key=lambda p: int(p.stem.split("_")[-1]))
        families[d.name] = [(p, sha256(p)) for p in files]
    unique = {sha: p for fam in families.values() for p, sha in fam}
    # .kmb -> .kmx once per unique loader (kickmix)
    feed = "".join(f"{p} {sha}\n" for sha, p in unique.items())
    subprocess.run([a.kmpy, "-I", "-c", CONVERT, str(a.out / "kmx")], input=feed, text=True, check=True)
    t1 = time.time()
    users = {}
    for fam, files in families.items():
        for _, sha in files:
            users.setdefault(sha, []).append(fam)
    done, chains, failures = set(), {}, {}
    jobs = [(fam, [sha for _, sha in files], str(a.out / "kmx"), frozenset()) for fam, files in families.items()]
    with cf.ProcessPoolExecutor(a.workers) as ex:
        for sha12, chain, recs, err in ex.map(family_job, jobs, chunksize=2):
            chains[sha12] = chain
            if err:
                failures[sha12] = err
            for key, rec in recs.items():
                if key in done:
                    continue
                done.add(key)
                rec["provenance"] = dict(loader_sha256=unique_sha(key, unique),
                                         used_by_families=sorted(users.get(unique_sha(key, unique), [])),
                                         dataset="manwithacat/vqcc-apache-public-circuits")
                with gzip.open(a.out / "loaders" / f"{key}.json.gz", "wt") as fh:
                    fh.write(json.dumps(rec, separators=(",", ":")) + "\n")
    t2 = time.time()
    lines, bad_families = [], {}
    for fam, files in families.items():
        chain = chains.get(fam, [])
        ok = len(chain) == len(files) and fam not in failures
        summaries = []
        for key in chain:
            with gzip.open(a.out / "loaders" / f"{key}.json.gz", "rt") as fh:
                rec = json.load(fh)
            checks = all(v for v in rec["checks"].values() if isinstance(v, bool))
            ok &= checks
            summaries.append(dict(key=key, checks_pass=checks, toffolis=rec["circuit"]["toffolis"],
                                  qubits=rec["circuit"]["qubits"], **rec["summary"]))
        r = rows.get(fam, {})
        fam_rec = dict(schema="vqcc.loader_corpus.family/0.1", family=fam, loaders=chain, all_checks_pass=ok,
                       manifest={k: r.get(k, "") for k in MANIFEST_FIELDS}, loader_summaries=summaries,
                       angle_toffolis_per_pass=sum(s["toffolis"] for s in summaries))
        if not ok:
            bad_families[fam] = failures.get(fam, "a loader check failed")
        fam_rec_status = "unsupported" if failures.get(fam, "").startswith("UNSUPPORTED") else ("ok" if ok else "failed")
        fam_rec["status"] = fam_rec_status
        (a.out / "families" / f"{fam}.json").write_text(json.dumps(fam_rec, indent=1) + "\n")
        lines.append(json.dumps(fam_rec, separators=(",", ":")))
    (a.out / "corpus.jsonl").write_text("\n".join(lines) + "\n")
    index = dict(schema="vqcc.loader_corpus/0.1", tool=loader_ir.TOOL, ir_schema=loader_ir.SCHEMA,
                 families=len(families), loader_files=sum(len(f) for f in families.values()),
                 unique_loaders=len(unique), ir_records=len(done), families_all_checks_pass=len(families) - len(bad_families),
                 unsupported={f: e for f, e in bad_families.items() if e.startswith("UNSUPPORTED")},
                 failures={f: e for f, e in bad_families.items() if not e.startswith("UNSUPPORTED")}, seconds=dict(convert=round(t1 - t0), lift=round(t2 - t1), total=round(time.time() - t0)))
    (a.out / "index.json").write_text(json.dumps(index, indent=1) + "\n")
    print(json.dumps({k: v for k, v in index.items() if k != "failures"}), f"failures {len(bad_families)}")


def unique_sha(key, unique):
    pre = key.split("-")[0]
    return next(s for s in unique if s.startswith(pre))


if __name__ == "__main__":
    main()
