# Provenance, credits and licence record

This repository is a **public** working repo for Kaggle's
*Google Quantum AI – Verifiable Quantum Circuit Compilation* (competition id `161954`).
Everything below records where each circuit byte came from, so that a submission built
here can be credited correctly (Apache-2.0 §4) and audited later.

## Hard environment facts (measured, 2026-12-04)

| Fact | Evidence |
|---|---|
| The agent sandbox **cannot reach Kaggle** (TCP/TLS blocked; `curl` → `000`). Allowed hosts: `github.com`, `codeload.github.com`, `api.github.com`, `registry.npmjs.org`, `pypi.org`, `files.pythonhosted.org`. | `curl https://www.kaggle.com` → `000`; `https://release-assets.githubusercontent.com` → `000` |
| The GitHub Actions **runner can reach Kaggle** (`https://www.kaggle.com` → 200) but has **no Kaggle credentials**. | workflow run `47363025342` (`reports/probe.md`) |
| `gh` token is fine-grained: 403 on Actions secrets/variables APIs; workflows therefore only run `on: push`. | `gh api .../actions/secrets` → 403 |
| Local `kickmix` from PyPI (cp311, `b4152a84…`) loads; the competition's own `kickmix.so` (`c66b3216…`) needs `GLIBCXX_3.4.32`, absent in the sandbox, present on `ubuntu-latest`. | `ImportError: version GLIBCXX_3.4.32 not found` |
| No public GitHub repository carries the current 33.62-class frontier binaries. 179 VQCC-related repos + release assets were enumerated (2026-12-04). | `reports/gh_circuit_scan.md` |

## The best *source-buildable* public portfolio found

`tonylica/quantum-ai-32-85306-task-generators` (Kaggle dataset, Apache-2.0), vendored
publicly inside `maxoubvd/google-quantum-ai` as
`third_party/tonylica-32-85306-task-generators/` (101 MB). It rebuilds a complete
18-member submission whose official local scores are

| Task | Q | Toffolis | Cost | Ratio |
|---|---:|---:|---:|---:|
| invsqrt (`68eb8c13`) | 39 | 1,581.9 T-eq | 61,696.23 | 33.66× |
| dqi (`4b572141`) | 900 | ~317 k | 3.0545e11 | 80.00× |
| dfthcsos (15 loaders + `3f95076d` npz) | 405 | 13,430 | 255,214,794.21 | 13.13× |
| **geometric mean** | | | | **≈ 32.85** |

Every member is checked against `expected_sha256.json` by the dataset's own `generate.py`.

### Credit chain (as the sources state it; not independently verified here)

* **Syed Asad Ali** (`syed3000/vqcc-own-circuit-portfolio`, Apache-2.0) built the original
  invsqrt and DQI generator lines. His NOTICE asks to be named first in any lineage.
* **Team ThemBones (Danish Ali)** — invsqrt family-C design (39-qubit line), DQI decoder
  kit, chemistry table/word assembly, loaders.
* **Rithvik Redrouthu** — 37-qubit invsqrt layout (`d2148a7c`); **varianceofx**,
  **evgendvorkin** — T-gate phase folds; **maoxin123** — 36-qubit `c52e0b94`.
* **Tony Li / tonylica** — 900-qubit DQI `4b572141` builder (the generator we can rebuild).
* **Almond Labs** — six recompiled chemistry loaders + fitted weights used by tonylica's set.
* **Atakan Aldemir, somejoint, James Day (jday96314), Lera/marculera, ozertuu (Ertuğrul Özer),
  zhuangbility, prvsiyan, leotaro09, goodpjw2008, boristown, konradbhopenottaken,
  b05204047elias (Elias T.-H. Shieh), Aaron Flouro, manwithacat (James Barlow),
  heliosli, jinusun, alexchilton, mizeroluckygall** — upstream parts of the same lines.
* **Google Quantum AI** — kickmix simulator, verifiers, task definitions.

### Frontier that is *not* reachable from this environment

The public-board leaders' files (33.10 / 33.31 / 33.62 / 33.62315 class) exist only as
Kaggle dataset/notebook outputs: `aaronflouro/vqcc-33-62172-bundle`,
`konradbhopenottaken/qcc-light-mu-selector-dqi`, `manwithacat/vqcc-hedge-wizardry`,
`goodpjw2008`'s notebooks. None is mirrored on GitHub. Reaching them requires Kaggle
credentials in Actions (`KAGGLE_USERNAME`, `KAGGLE_KEY` as repository secrets).

## What this repository commits and what it does not

* **Commits**: reports (JSON/Markdown), SHA-256 pins, scripts, provenance, verification logs.
* **Does not commit**: competition data (verifiers, FCIDUMP, kickmix), third-party circuit
  binaries, or `submission.zip`. Those are produced inside the Actions runner and kept as
  short-retention workflow artifacts. This keeps the public repo clear of redistributed
  competition data (rules §B.4.b) and of third-party binaries whose notices belong to their
  authors.
