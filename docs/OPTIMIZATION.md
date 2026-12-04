# How to exceed 35.26648 (from the 33.62344 public frontier)

Target: beat Entangled Team's **35.26648** by **+4.89%** geometric mean.
Required product gain: `(35.26648 / 33.62344)^3 = 1.154` (**+15.4%**).

Any one of these would suffice on its own (others held fixed):
- invsqrt cost 60,128 → **52,000** (−13.5%)
- dqi cost 305B → **264B** (−13.5%)
- chemistry cost 244M → **211M** (−13.5%)

Or a combination, e.g. DQI −3.1% + chemistry −1.9% + invsqrt −10%.

## Documented levers not yet in the 33.62 portfolio

### 1. DQI shared denominator — −3.1% on dqi (≈ +1.0% overall → 33.96)
David Pilný, *ACC1: one shared denominator for a dqi decoder*:
single shared denominator for all node chains instead of one scale per node.
−31.6k Toffolis/shot for +24 qubits. Requires rebuilding the decoder from
generator code, then re-verifying with `verify_submission_dqi.py`.
Notebook: https://www.kaggle.com/code/davidpiln/acc1-one-shared-denominator-for-a-dqi-decoder

### 2. New chemistry table — −1.9% on chemistry (≈ +0.6% overall → 34.16)
RezOps Briefing 2026-12-03: "a new chemistry table cuts 1.9%".
The shipped `27ee56ef` weights are stationary (jinusun audit), so this must
be a **new factorization** (different R,B,C or longer training), not a refit.
Check with `dfthcsos/verify.py` (error_1, error_2, Lambda, E_gap, lambda_eff).

### 3. Invsqrt qubit reduction — each qubit ≈ +1.6% on invsqrt (≈ +0.5% overall)
Marginal-value calculator (Harshit Kumar): removing one qubit is worth
1.6% on invsqrt, 0.23% on dqi/chemistry. Public invsqrt is 36q.
36q → 30q would be ~+9.6% on invsqrt → ~+3.1% overall → 34.67.
Needs a new arithmetic architecture (the 46q → 37q drop is the precedent).

### 4. Chemistry loader re-synthesis — 10% loader cut ≈ +1.6% overall
Loaders are 3,225 Toffolis/pass (199–245 each). Local cleanup finds 0
removable (kozykappa), so re-synthesize whole loaders (QROM / full-XOR).
Sample loaders are 3,974 each; public loaders already cut this 16×.

### 5. DQI qubit reduction — each qubit ≈ +0.23% on dqi (cost ∝ Q²)
900q → 850q is −11% on Q² → ~+3.7% on dqi → ~+1.2% overall.
jinusun liveness shows no free qubit in `3fb3bafb`; needs a new schedule.

## What NOT to do

- **Salt re-draws**: swapping a commuting CX pair re-rolls the Fiat-Shamir
  draw (60,127.7628 vs 60,127.7864). Public salt is fixed, private salt is
  secret. Do not ship a salt-gambled circuit as the final.
- **Dead-gate removal on invsqrt**: 48 never-run Toffolis already cost 0.
- **Weight micro-refits on `27ee56ef`**: jinusun + kozykappa show it is
  stationary. Spend effort on a new table instead.

## Pipeline to produce the submission

1. Add Kaggle secrets (`KAGGLE_USERNAME`, `KAGGLE_KEY`) and accept the
   competition rules on the Kaggle website.
2. Run **Actions → Download Top-10 & Build Submission → Run workflow**
   (or `python scripts/download_top10.py` locally with credentials).
3. `scripts/analyze.py` builds the best-per-task `submission.zip`
   (33.62344 portfolio) and `analysis_report.json`.
4. Incorporate levers 1–2 above (shared-denominator DQI, new chemistry
   table) from the downloaded outputs, then re-run
   `scripts/verify_submission.py --full` to confirm lower cost.
5. Optionally submit: set `submit_to_kaggle=true` in the workflow, or run
   `kaggle competitions submit -c google-verifiable-quantum-circuit-compilation -f submission.zip -m "..."`.

## Cost formulas (for reference)

- **invsqrt**: `Q × (Toffolis + T/4)`, Q = qubits, T from Z_POW synthesis.
- **dqi**: `R(ε+) × Q² × T`, R = repetition factor from failure rate.
- **dfthcsos**: `λ_eff × T_total × Q_total`, λ_eff from factorization accuracy.
- **Score**: `(∏ baseline_cost / cost)^(1/3)`.
