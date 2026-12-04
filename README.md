# Google Verifiable Quantum Circuit Compilation — frontier audit

An incremental, reproducible audit of the ten highest-scoring public Kaggle
notebook submissions for
[Google Quantum AI — Verifiable Quantum Circuit Compilation](https://www.kaggle.com/competitions/google-verifiable-quantum-circuit-compilation).

The goal is a `submission.zip` that beats the public frontier **35.26648**. It
does **not** exist yet, and this branch does not claim to have one; see
[`docs/ANALYSIS.md`](docs/ANALYSIS.md) for why and for what would be required.
No pull request created from this branch is to be merged automatically.

## Current status

| Item | State |
|---|---|
| Ranking snapshot | [`materials/top10.json`](materials/top10.json), all ten with pinned `script_version_id` |
| Ten-notebook download | **complete**, 10/10 source+output pairs, 14.8 GB inventoried |
| Deduplicated corpus | **4** distinct component signatures, see [`materials/component-analysis.json`](materials/component-analysis.json) |
| Structural validation | **10/10 archives valid**, see [`materials/portfolio-audits.json`](materials/portfolio-audits.json) |
| Reproduced baseline | **33.62342**, see [`materials/score-baseline.json`](materials/score-baseline.json) |
| Candidate above 35.26648 | **not found**; needs new synthesis, not selection |

The public target is 4.89% above the baseline in geometric-mean terms, i.e. a
single task must improve by 1.1546x. The measured local headroom on `invsqrt`
is 0.000139, the 15 chemistry loaders are byte-identical in every archive with
0 of 3,225 removable Toffolis, and the DQI failure draw is worth only 0.15% on
the score. Details and arithmetic are in
[`docs/ANALYSIS.md`](docs/ANALYSIS.md).

## Layout

```
tools/kaggle_materials.py       discover, download, analyze, publish-audits
tools/build_submission.py       deterministic 18-member ZIP builder
tools/score_components.py       geometric-mean score reconstruction
tools/validate_submission.py    enforce the competition's hard constraints
tools/audit_circuit.py          per-task costs, qubits and static headroom
tests/                          unit tests for the validator and auditor
```

## Reproduce

```bash
python -m pip install -r requirements.txt
python -m pytest tests -q
python tools/kaggle_materials.py download \
  --manifest materials/top10.json --root materials/downloads --limit 10
python tools/kaggle_materials.py analyze \
  --root materials/downloads --output materials/downloads/analysis.json \
  --compact-output materials/component-analysis.json
python tools/score_components.py --invsqrt 60127.7864 \
  --dqi 305023195110.0 --dfthcsos 244296667.97
```

To download in CI, run the **Download top 10 Kaggle submissions** workflow
manually. It is `workflow_dispatch`-only on purpose: it moves tens of gigabytes
and should never fire implicitly on a push.

`only=<author/slug substring>` restricts a run to one portfolio; those runs
also upload the output archives, because the full ten-notebook tree is about
14.8 GB. Analysis, logs, audits and notebook sources are always uploaded.

## Download routes

The workflow needs no Kaggle credentials. It tries, in order: the Kaggle
CLI/SDK if credentials exist, the public SDK output listing
(`POST /v1/kernels.KernelsApiService/ListKernelSessionOutput`), signed GCS URLs
found on the public output page, and the public
`GET /api/v1/kernels/output` log endpoint. Executed notebook JSON (source,
outputs, verifier logs) comes from the public `scriptcontent` route.

## Integrity policy

Every downloaded file is recorded with its byte length and SHA-256, and a
partial download is never recorded as complete. A notebook only counts as
complete when its source, output archive and logs are each in a known-good
state. Submission assembly is hash-driven: a candidate component is accepted
only when its digest matches the selected provenance record, and the packager
refuses path traversal, duplicate members, missing tasks and non-contiguous
chemistry numbering.
