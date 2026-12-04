# Status — VQCC (Kaggle `google-verifiable-quantum-circuit-compilation`)

_Updated by the pipeline itself; see `reports/` for machine-readable evidence._

## 1. Delivered

**A complete, validated `submission.zip`** rebuilt from public Apache-2.0 **source** and checked
with the competition's own verifiers inside GitHub Actions:

| Task | Circuit | Q | Cost | Ratio |
|---|---|---:|---:|---:|
| invsqrt | `68eb8c13` | 39 | 61,696.203 | 33.661× |
| dqi | `4b572141` | 900 | 305,041,647,011.4 | 80.118× |
| dfthcsos | 15 loaders + `3f95076d` | 405 | 255,214,794.21 | 13.148× |
| **geometric mean** | | | | **32.85306** |

18 members, 77.9 MB, `sha256 a5b97df1…` — details in `docs/SUBMISSION.md`.
Every member is byte-identical to its generator dataset's pinned hash (`reports/build_report.json`).

## 2. What this environment cannot do

* **The sandbox has no route to Kaggle** (DNS/TLS blocked). Only `github.com`, `codeload`,
  `api.github.com`, `pypi.org`/`files.pythonhosted.org`, `registry.npmjs.org` are reachable.
* **GitHub Actions can reach Kaggle** (HTTP 200 measured in run 47363025342) **but has no
  credentials**: this token is a fine-grained integration token, so `actions/secrets` returns 403.
* **No public GitHub repository carries the 33.6-class frontier binaries.** 179 VQCC-related
  repos and their release assets were enumerated on 2026-12-04; the only complete submission
  archives available are 24.94 (`Jhoncstro`, 537 MB), 28.2 (`nasir26`, release assets not
  fetchable from here), and 5.0 (`Inzainos`, 67 MB).

Consequence: **the ten top-scoring Kaggle notebooks and the frontier bundles cannot be downloaded,
and nothing can be submitted to Kaggle, from this session.** `docs/GAP_ANALYSIS.md` quantifies
what closing 32.85306 → 35.26648 requires.

## 3. One user action unblocks everything

Add **repository secrets** (Settings → Secrets and variables → Actions):

| Secret | Value |
|---|---|
| `KAGGLE_USERNAME` | the Kaggle account username |
| `KAGGLE_KEY` | the account's Kaggle API key (`kaggle.json` → `key`) |

The account must have **accepted the competition rules** once on the website. Nothing needs to be
pasted into chat.

Then run the **VQCC pipeline** workflow manually (`Run workflow`, `submit: true`). It will:

1. rebuild + verify the archive (as it already does, ~4 min),
2. snapshot the exact score-sorted code page and pull the top-10 notebooks with their outputs
   and logs (`scripts/kaggle_io.py harvest`), plus the three frontier bundles,
3. inventory/hash every artifact (`reports/kaggle/`),
4. submit the verified archive and poll the score.

## 4. Path to > 35.26648

See `docs/GAP_ANALYSIS.md`. In short: the best public set is ≈33.62, so exceeding 35.27 needs
original work beyond harvesting — invsqrt width (−2.5 % is the public gain, each further qubit is
2.8 % of the task), chemistry loaders/λ_eff (the 20 mHa budget and Λ > 49.0 floor are the binding
constraints), and DQI gate rewrites (each qubit is 0.22 %). The workflow fails closed: a zip is
never submitted unless all three official verifiers return PASS.

## 5. Guardrails kept

* Competition data, third-party binaries and `submission.zip` are **not committed**; the zip is a
  5-day Actions artifact.
* Credits and licence chain: `docs/PROVENANCE.md` (Syed Asad Ali named first, per his NOTICE).
* Deterministic, timestamp-fixed archive; every member hash pinned.
