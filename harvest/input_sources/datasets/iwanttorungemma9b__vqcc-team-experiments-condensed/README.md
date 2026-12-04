# VQCC team experiments: condensed evidence

A condensed, curated record of what our team (one lead orchestrator and several dozen AI research agents) built and tested for the Google Quantum AI **Verifiable Quantum Circuit Compilation** competition, from 2026-11-04 to 2026-11-09 (the competition itself is open until 2027-01-20): the best circuits with their official-verifier receipts, the script and result file behind every approach we tried (especially the ones that do not work), every agent's final report and the lead's full experiment log.

Guide notebook: https://www.kaggle.com/code/iwanttorungemma9b/vqcc-what-our-team-tried-and-the-evidence

## Results

| | invsqrt | DQI | chemistry | GM |
|---|---:|---:|---:|---:|
| Kaggle best (stage N) | 95,368.925 | 373,844,569,412 | 303,421,133.307 | 25.06315 (Kaggle) |
| best locally verified (not submitted) | 95,345.569 | 373,632,715,591.68 | 303,418,960.075 | 25.07000 (local) |

## Layout

* `invsqrt/`, `dqi/`, `chem/`, `common/`: files kept at their path in the full archive (`candidates/` = verified circuits with receipts and provenance; `agent__<name>/` = an agent's scripts, results and final report; `common/lead_workspace/EXPERIMENT_LOG.md` = the lead's chronological record).
* `evidence/evidence_<task>.json`: for every approach tried, the scripts, the result files and the verbatim quote that shows the outcome.
* `MANIFEST.tsv`: every file with `storage` (`copy`, or `xz` = stored as `<path>.xz`), `bytes`, `sha256` (of the published content), `source_integrity` and `why_included`.
* Personal account names are pseudonymized (Modal profiles `modal-profile-N`, GitHub/Hugging Face accounts `github-account-X` / `account-N`, the workstation `WS`); see `SECRET_SCAN.md`.
* `full_archive_index/<dataset>_INDEX.tsv.xz`: the inventory of the complete archive (about 1.3 million files, 111 GB uncompressed, kept offline).
* `SECRET_SCAN.md`: how every file was scanned for credentials before publication.

| folder | files | bytes |
|---|---:|---:|
| `chem/` | 498 | 24.6 MB |
| `common/` | 166 | 8.7 MB |
| `dqi/` | 598 | 79.3 MB |
| `invsqrt/` | 252 | 7.5 MB |

| why included | files |
|---|---:|
| candidate receipt/provenance | 613 |
| evidence | 473 |
| best circuit | 325 |
| lead notes / agent prompts | 58 |
| submission manifest/receipt | 27 |
| agent final report | 15 |
| fact-check report of the notebook drafts | 2 |
| lead log/instructions | 1 |

## Data integrity

The full archive was assembled on an external USB disk that failed on 2026-11-10 and silently corrupted some files. Every file here was copied from a source independent of that disk, or checked against one (`source_integrity` in `MANIFEST.tsv`):

| source | files |
|---|---:|
| internal disk (never on the USB drive) | 1,330 |
| sandbox export (sha-verified chunks) | 133 |
| scratch, text format check ok | 27 |
| scratch, identical to a trusted copy | 14 |
| scratch, json format check ok | 8 |
| Modal volume (fresh download) | 2 |

## Evidence labels

`official-verify` (unmodified competition verifier), `exact-proof` (symbolic/exhaustive certificate, scope stated), `measured` (an agent's own harness), `estimate` (a priced model). Local scores are never Kaggle scores unless stated.

## Licence and credits

Our own code, notes and circuits: Apache-2.0. Files derived from public notebooks keep their authors' terms; credits travel with every candidate (`PROVENANCE.md`, `*_CREDITS.md`, `NOTICE.md`) and the public notebooks we downloaded are listed in `common/third_party_index/PUBLIC_NOTEBOOKS_USED.txt`. Main lineages:

* invsqrt: mrmeows / team selenium, busyaprime (Akmal Xodarev), yoyobar, Syed Asad Ali, then Hosen42, ozertuu (Özer), kirilltym, Atakan Aldemir, maoxin123, samanyu1808, heliosli, anazemcev, kozykappa and Phuc Thai.
* DQI: SomeJoint (Agniv Banerjee), Syed Asad Ali, Ali Haydar Özdağ (flag-carry), ozertuu, kirilltym, yoyobar and Atakan Aldemir (17-product reuse), with jday96314's continued-fraction decoder as ancestor.
* Chemistry: Lera (marculera) compact-group DF-THC, Syed Asad Ali ((8,143,44) table and loader compiler), Ahmed Berat Özer (progressive rounding), Atakan Aldemir (π-gauge), Isabe11aM00re, James Barlow / manwithacat, ozertuu, kirilltym, maoxin123 and heliosli (weight refits).

The competition verifiers and kickmix are Apache-2.0 (competition data; not re-uploaded). This dataset shows circuits during an active competition on purpose: publishing what we tried, negative results included, is the point.
