# VQCC Loader Workbench

Tools for working with other teams' published circuits and generators in the Google Quantum AI *Verifiable Quantum
Circuit Compilation* competition. Everything here is ours and Apache-2.0. Inputs (generators, tables, circuits) stay in
their authors' own Apache-2.0 datasets and are credited where used. The companion notebook, *Working with a chemistry
loader, end to end*, runs the tools on real public files.

The tools are **prototypes**: each result they print is checked as stated, but their interfaces will change.

**Version 3 (22 Nov 2026):** the tools read the number of words from each circuit and refuse loaders with an address
other than 11 bits, with a clear message; adds the corpus, redundancy, merge and task-set tools above.

**Version 2 (22 Nov 2026).** Version 1's lifter treated every loader as starting from zero words. The verifier
starts loader k > 0 from the words loader k−1 left, so v1's Python was right only for `angle_k_0`. v2 lifts a family
in chain order (`loader_ir.py`), adds `loader_emit.py` (IR back to a circuit), and corrects the k2 description below.

| Path | What it does |
| --- | --- |
| `tools/loader_cache_census.py` | Lists what a chemistry loader caches. Each cached AND (a Toffoli onto a zero wire that is later erased by measurement) is reported with its exact Boolean function of the 11 address bits (degree, variables) and what it was built from. |
| `tools/loader_lift.py` | The symbolic lift both tools below use: every wire as an XOR of named terms (address bits, previous-word bits `o<w>_<b>`, ANDs). Its standalone CLI lifts one loader from zero words, which is right for `angle_k_0` only. |
| `tools/loader_ir.py` | **Two-layer IR of a loader family**, in chain order. Inputs: address bits and the previous loader's word bits. Layer 1: every AND as `(linear form) & (linear form)`, labelled cached or product, with role, exact degree, and whether it reads the previous words. Layer 2: a GF(2) readout into the new word bits. Writes JSON and Python per loader and checks, on all 2,048 addresses, forward pass = circuit simulation, reverse pass = previous words, and every AND equal on both passes. `python3 tools/loader_ir.py FAMILY_KMX_DIR OUT_DIR` |
| `tools/loader_emit.py` | **IR back to a circuit** (prototype). Tracks every live wire as an XOR over the IR's columns, builds each AND input by GF(2) elimination, applies the old-word matrix T as a CNOT network, erases cached ANDs by measurement plus conditioned CZ. `python3 tools/loader_emit.py IR_DIR OUT_DIR --check --reference FAMILY_KMX_DIR`. On maoxin123's family it rebuilds all 15 loaders exactly; the 5 heaviest still exceed the 128-qubit cap (191–194 qubits). A family with the 10 emitted loaders that fit passes the official verifier at the original's cost. |
| `tools/loader_corpus.py` | The IR of every chemistry family in a public circuits dataset tree, keyed by (loader SHA-256, incoming words), with provenance. On our 22 Nov dataset: 403/407 families pass every check (4 have a 12-bit address and are reported unsupported). |
| `tools/loader_redundancy.py`, `tools/loader_merge_scan.py` | Exact searches for an AND a loader does not need, and for two ANDs that can become one, on the verifier's forward and reverse domains. Both found none in all 403 families (positive controls pass). |
| `tools/loader_tasks.py` | A verifiable question set about loaders, answered by an independent raw-circuit simulation, with a checker: for testing whether a model reasons better from the IR than from the raw circuit. |
| `tools/loader_lookup.py` | Bounded, exact lookup tools over a loader's IR for a model with a small context: summary, features, linear forms, readout rows, `evaluate_words` (exact evaluation at one address) and `bit_support` (which address bits an output bit depends on, on the family chain; needs the previous loader's words per address). Standard library only. On 32 questions with independently simulated answers, `bit_support` answers 32/32. Note: on the chain every sampled output bit depends on all 11 address bits, so that question does not separate good reasoning from a default guess. |
| `kitenv/` | Runs a contestant's Linux generator kit **unchanged** on macOS and logs every adaptation in a receipt (`kitrun.py`, `kitenv_shim/`, `recipes.json`). |
| `examples/k2/` | Cache census and IR (JSON + Python) of loader `angle_k_2` in two families (see below). |

## Loaders in one paragraph

A dfthcsos loader (`angle_k_*.kmb`) loads five 7-bit angle words for an 11-bit address a, under a 128-qubit cap per
loader. The verifier runs the 15 loaders as a chain: loader 0 turns zero words into words₀(a), each later loader turns
the previous loader's words into its own, and then the chain runs in reverse. A loader is therefore a transition, and
the previous words are free inputs to it: in the four public families, 53–61% of the ANDs read them. Its cost is its
Toffolis. A Toffoli either **caches** a product of
address functions on a spare wire, erased later at no Toffoli cost by measurement plus a phase fix-up, or writes a
**product** into the output words. More cache wires mean cheaper products, until the 128-qubit cap is reached.

On the public 7-bit (9,127,46) table (Team ThemBones' design), compare loader `angle_k_2` in two designs:

| Design | Qubits | Toffolis | Cached ANDs | Other ANDs |
| --- | --- | --- | --- | --- |
| ThemBones' generator route (Diana's reproducible kit) | 120 | 223 | 74 | 149 |
| maoxin123, *QCC 33.135 / 3,375-Toffoli chemistry loaders* | 128 | 218 | 82 | 136 |

maoxin123 spends the 8 qubits left under the cap on a larger cache. Among the extra caches are 8 mixed products,
each nonzero at a single low address (7 or 14; low address = the 4 lowest address bits), and four of them read the
previous words. That buys 13 fewer products. We also measured that 10× more search on
the generator route does not move it below 149 products; its plan, not its search effort, sets that floor.

```
python3 tools/loader_cache_census.py angle_k_2.kmx [more.kmx ...] [--json out.json]
python3 tools/loader_ir.py family_kmx/ ir/                          # exits 1 unless every check passes
python3 tools/loader_emit.py ir/ emitted/ --check --reference family_kmx/
```
Convert a `.kmb` to `.kmx` text with kickmix: `kickmix.Circuit.from_file(p, format="kmb").to_file(q, format="kmx")`.

## kitenv: running other teams' kits on macOS

Kits are usually written for Linux, often with bubblewrap. kitenv runs them as published, in a fresh venv and a
`sandbox-exec` profile (no network; writes only to the run folder and the system temp folders; no `~/.kaggle` or
`~/.ssh`). It adapts the environment, not the kit:

- **kickmix:** any import of the competition's Linux `kickmix.so`, wherever a kit copies it, loads the macOS engine
  instead. The ELF file stays on disk, so the kit's own hash checks still pass.
- **Linux-only calls:** `os.sched_getaffinity` / `sched_setaffinity` are provided; `taskset` is a pass-through.
- **GNU tools:** `sha256sum`, GNU `sed -i`, `grep`, `xargs`, `wc` (BSD `wc` pads its counts), bash 5 and `flock`,
  on PATH as plain names (Homebrew).
- **Kits that build their own venv** from the interpreter inherit the same layers.
- **Kaggle-unpacked archives** are restored (next section).
- **Driver rewrites,** when needed, apply only to a copy of a kit's own driver scripts. Each is logged with before and
  after hashes. Generator code is never edited, and a kit's own manifest checks still run.

Every run writes `receipt.json`: kit and engine hashes, every adaptation that fired, the exit code, output hashes and
the comparison with the kit's own expected hashes.

Setup (macOS, Apple silicon):
```
brew install coreutils gnu-sed grep findutils bash flock
python3.13 -m venv venv && venv/bin/pip install kickmix==1.0.0 numpy scipy
python3 kitenv/kitrun.py --list
python3 kitenv/kitrun.py syed-v17-chem --kit <extracted kit> --run <new folder> \
    --python venv/bin/python --competition-zip google-verifiable-quantum-circuit-compilation.zip
```
Kits whose recipes set `extras` also need numba 0.68.1 / llvmlite 0.50.0 in a site directory passed with `--extras`.

Kits rebuilt **byte for byte** this way (21 Nov 2026):

| Kit (Apache-2.0) | Members |
| --- | --- |
| Matt Liston, *vqcc-milestone-generators-32-30740* | DQI (889 qubits), invsqrt, chemistry loaders |
| Syed Asad Ali, *vqcc-own-circuit-portfolio* (v17) | DQI (890 qubits), invsqrt (43 qubits), chemistry loaders |
| Diana (dziyanavalenta), *q2026-v154/v155/v156 generators* | chemistry (15 loaders + npz), invsqrt, DQI |

The DQI and chemistry results were re-checked with the public PyPI `kickmix` 1.0.0 wheel. One known difference:
mliston's optional *regenerated* gauge weights differ in their floating-point bytes on macOS. They still pass the
verifier, and the submitted weights are carried unchanged.

## A pitfall for anyone publishing a generator kit on Kaggle

Kaggle **unpacks `.zip` files** inside an uploaded dataset, and **decompresses `.gz` files** too. A kit that checks
a zip by its SHA-256 and then extracts it fails when it runs from its own Kaggle dataset, although every file is
present. To avoid it, ship archives under a non-archive name (Diana's kits use `.bin`), or check member hashes
instead of the container. kitenv repairs the kits above: it re-packs from the unpacked tree, re-checks the members
and logs the adaptation.

## Credits

The circuits and generators these tools were developed on belong to their authors (all Apache-2.0):
- Team ThemBones / Danish Ali: the 7-bit table design and the generator release;
- Syed Asad Ali: original builder of the invsqrt, DQI and chemistry generators that much of the public frontier
  descends from;
- Matt Liston; Diana (dziyanavalenta); maoxin123 (the 3,375-Toffoli loaders);
- Almond Labs and Ertuğrul Özer (the public table and weights).

The `examples/k2/*.ir.*` files are derived from maoxin123's (`ba8a0d69a2d2`) and Team ThemBones' (`ec61af680c00`)
published loaders and carry their credit.

Tools by James Barlow (manwithacat), AI-assisted (Claude, Anthropic). Apache-2.0; see LICENSE and NOTICE.
