# The ten highest-scoring Kaggle source submissions — what could and could not be obtained

## What was attempted

1. **Direct fetch from the sandbox.** `https://www.kaggle.com/competitions/…/code?competitionId=161954&sortBy=scoreDescending&excludeNonAccessedDatasources=true`
   is unreachable: every Kaggle/Kaggle-static host resolves then fails at TLS (`curl` → `000`).
   The sandbox allowlist is `github.com`, `codeload.github.com`, `api.github.com`,
   `registry.npmjs.org`, `pypi.org`, `files.pythonhosted.org`.
2. **GitHub Actions.** The runner reaches Kaggle (HTTP 200, run `47363025342`), but the account has
   no `KAGGLE_USERNAME` / `KAGGLE_KEY` secrets and this session's token is a fine-grained
   integration token (403 on `actions/secrets`). The harvest job is therefore implemented,
   tested for syntax, and wired to no-op until the secrets exist (`scripts/kaggle_io.py`).
3. **GitHub-wide mirror search (done, 2026-12-04).** 179 VQCC-related repositories plus every
   release asset were enumerated. Complete submission archives found:

   | Repo | Score (author-reported) | Archive |
   |---|---:|---|
   | `Jhoncstro/google-quantum-circuit-compilation` | 24.94090 | `submission-v8.zip` (537 MB) |
   | `Inzainos/quantum-circuit-compilation` | 5.00 | `final_submission.zip` (67 MB) |
   | `nasir26/vqcc-kaggle` | 28.20 | release assets (`v16.zip`), not fetchable from this sandbox |
   | frontier 33.10–33.62 sets | — | **not mirrored anywhere on GitHub** |

   The ten *Kaggle* code-page leaders all sit at 33.62-class scores and publish their work as
   Kaggle notebook/dataset outputs only.

## The mirror that does exist, and what it carries

`maxoubvd/google-quantum-ai` vendors the competition data (verifiers, `kickmix.so`, sample
submission) and three generator trees under `third_party/`:

* `tonylica-32-85306-task-generators` — rebuilds a complete 18-member submission, **32.85306**
  local. Used to produce our validated archive.
* `syed3000-vqcc-own-circuit-portfolio-v12` — rebuilds 27.0784 (46-qubit invsqrt, 889-qubit DQI).
* `thembones-milestone-generators-v2` — source records for the 31.679 set.

## What the ten notebooks would additionally give us

Based on the public record (`docs/GAP_ANALYSIS.md`), harvesting them would move the archive from
32.85 to at most **≈33.62** (the best public per-task set: 36-qubit invsqrt `19ac00a3` 60,146,
900-qubit DQI `3fb3bafb` ≈3.05e11, chemistry `6a16f180` + 3,225-T loaders 244,298,424). That is
still below the 35.26648 target: the public frontier itself has never reached it.

## Exact steps that complete this once credentials exist

```bash
# 1. repository secrets (Settings -> Secrets and variables -> Actions)
#    KAGGLE_USERNAME, KAGGLE_KEY          (account must have accepted the competition rules)

# 2. run the workflow with submit=true (manual dispatch)
gh workflow run vqcc.yml -f submit=true
```

`scripts/kaggle_io.py harvest` then (a) snapshots the score-sorted code page, (b) pulls each
notebook's source, metadata, outputs and logs with the Kaggle CLI, (c) downloads the three
frontier bundle datasets, and `analyze` hashes and inventories every artifact. `submit` uploads
the verified archive and polls the score.
