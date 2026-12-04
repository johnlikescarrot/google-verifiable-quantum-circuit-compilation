# google-verifiable-quantum-circuit-compilation

Work for the Kaggle competition
[**Google Quantum AI – Verifiable Quantum Circuit Compilation**](https://www.kaggle.com/competitions/google-verifiable-quantum-circuit-compilation)
(arXiv:2610.23832).  The goal is a `submission.zip` of three verifiable
*kickmix* circuits — `invsqrt`, `dqi`, `dfthcsos/` — scored by

    score = ( REF_invsqrt/cost_invsqrt * REF_dqi/cost_dqi * REF_dfthcsos/cost_dfthcsos ) ^ (1/3)

## Current deliverable

| | |
|---|---|
| `submission.zip` | **77,892,097 bytes**, sha256 `0bd267f5…044980`, 18 members |
| official verification | **ALL THREE PASS, geomean 32.85306** |
| invsqrt | 61,696.2315 → **33.661×** (Q 39, 1,339.9 Toffolis, 33 rotations) |
| dqi | 305,041,647,011.4 → **80.118×** (Q 900, 316,131.2 Toffolis, 0 failures) |
| dfthcsos | 255,214,794.21 → **13.148×** (405 Q, 13,430 T, λ_eff 46.9218) |
| where | GitHub release [`submission-v32.85306`](../../releases/tag/submission-v32.85306), and the `artifacts` workflow run |
| provenance | rebuilt from the public Apache-2.0 generator kit; all 18 members **byte-identical** (`reports/gen_hashes.json`) |

Target: beat **35.26648** (LB #1 on 2026-12-04).

## How it works

```text
scripts/fetch_official_bundle.py   official kickmix.so + verifiers + FCIDUMP  -> data/comp
scripts/fetch_public_assets.py     public circuits / generator kits           -> data/assets
scripts/kaggle_fetch.py            official lane (top-10 notebooks, submit)   needs secrets
scripts/build_from_kit.py          rebuild the portfolio from source + zip
scripts/verify_submission.py       official verifiers -> exact costs + geomean
scripts/chem_surface.py            dfthcsos cost model explorer
scripts/inspect_circuits.py        static census of any .kmb/.kmx
```

Workflows: `gen` (source rebuild + verify), `verify` (score a portfolio),
`chem_experiments` (chemistry levers), `artifacts` (package the zip),
`kaggle` (the official lane, inert until credentials exist).

Everything runs with the **unmodified official verifiers**, so quoted numbers are
the numbers Kaggle produces.  `docs/ANALYSIS.md` is the in-depth analysis of all
the materials (score decomposition, exchange rates, what is left to gain).  `docs/STATE.md` is the live log: what is verified,
what the gap is and which levers remain.  `docs/KAGGLE_ACCESS.md` explains the
one manual step left (a Kaggle API token as repository secrets) and exactly what
happens after it is added.
