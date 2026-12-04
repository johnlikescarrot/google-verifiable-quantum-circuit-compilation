# In-depth analysis of the materials

Everything below is measured in this repository with the **official** verifiers
(`data/comp/verifiers`, unmodified) and the **official** `kickmix.so`
(CPython 3.13).  Raw outputs: `reports/*.json`, `reports/*.log`,
`reports/MATERIALS.md`, `data/manifests/*`.

## 1. What the materials are

| class | what we have | where |
|---|---|---|
| official bundle | kickmix.so, 3 verifiers, FCIDUMP, sample submission (1.08 GB) | `data/comp` (fetched, checksummed in `data/comp_manifest.json`) |
| complete portfolios | 4 verified `submission.zip`s (nasir v1/v2/v15/v16, Inzainos final) | `data/assets/{nasir_*,inzainos}` |
| generator kits | tonylica 32.85306 (rebuilds 18 files byte-identically), ThemBones v2 (invsqrt + chemistry loaders + dqi kit) | `data/assets/*_generators` |
| public frontier pins | sha256 + provenance of the 2026-11-19/21/29 front sets (circuits not vendored) | `data/assets/maxoubvd_frontier` |
| verifier research | cost model, k2 cliff, loader anatomy, lambda floor | `data/assets/maxoubvd_frontier`? no - `Analysis/` of the mirror, summarised here |
| top-10 Kaggle notebooks | **gated**: needs an API token; the workflow is written and inert | `scripts/kaggle_fetch.py`, `.github/workflows/kaggle.yml` |

## 2. Verified scores we own

| portfolio | invsqrt | dqi | dfthcsos | geomean | status |
|---|---:|---:|---:|---:|---|
| v16 (nasir release, re-verified here) | 27.911 | 70.551 | 11.389 | **28.20036** | PASS, `reports/verify.log` |
| v32.85306 (rebuilt from source) | 33.661 | 80.118 | 13.148 | **32.85306** | PASS, `reports/gen_verify.json` |

The second one is the deliverable (`submission.zip`, 77,892,097 bytes,
sha256 `0bd267f5…`), published as the release asset `submission-v32.85306`.

## 3. Where the remaining 7.3% (to 35.26648) can come from

### 3.1 dfthcsos — 13.148× (cost 2.552e8, T 13,430, Q 405, λ_eff 46.922)

From the verifier's own code (`verifiers/dfthcsos/verify.py`,
`scoreinfra/costs_prepare.py`):

```
T_total = 2·Σ_k Toffolis(ANGLE_k) + outer_prep + inner_prep + 2·(N−1)·(2·brot−1)
        = 2·3,225            + 337       + 4,213     + 1,950
Q_total = persistent(84) + J·brot(35) + max(temps) = 405 (selection not counted)
```

* loaders = **48.0% of T**, cost model = 48.4%, rotations = 3.6%.
* exchange rates: one Toffoli per pass = 0.0067% of T; one qubit = 0.25%;
  λ_eff is floored at 46.79 (we are 0.28% above it, E_gap already = 3.914898).
* loader census over the two public families (30 circuits): the tonylica set is
  already the cheaper one (k13 216 vs 217, k14 217 vs 217, k4 221 vs 222,
  k6 221 vs 222, k5/k7 equal); the total spread is 9 Toffolis/pass = 0.07%.
* to reach the public 13.51× we need ≤ 2,504 Toffolis/pass (−22.4%), i.e. the
  "shorter loaders / dead-word DP / smaller (R,B,C) on the 20 mHa edge" work
  that the public frontier already spent its effort on.
* shape sensitivity (`scripts/chem_surface.py`): the cost model *punishes*
  every nearby shape change (the k2 QROAM cliff at B ≤ 128, brot 9), so the
  only profitable move is a genuinely smaller factorization that still passes
  error_2 ≤ 20 mHa — a retraining problem, not a circuit problem.

### 3.2 dqi — 80.118× (Q 900, mean Toffolis 316,131, R = 1.1913, 0 failures)

* cost = R(ε+)·Q²·T.  Q is in-place (840 syndrome + 60 workspace); the public
  floor discussion puts the workspace floor at ~50.
* R(ε+) = 1.19126 is essentially the floor at zero failures; each tolerated
  verification failure costs +0.46%, so a 23% cut cannot come from ε.
* T = 316k, 81% of it in GF(2^12)/GF(2^24) multipliers (42-AND rank-42 and
  99-AND rank-99 schemes).  A rank-41 multiplier is worth ~1%; the decoder's
  arithmetic (EEA/Chien/Forney) is at a known optimal decomposition.
* Public best ≈ 305.0e9 (same 900 Q) and a claimed 301.5e9 (899 Q) from a
  "derivative-quotient" rewrite, i.e. even the community's best idea is 1.1%.

### 3.3 invsqrt — 33.661× (Q 39, 1,339.9 mean Toffolis, 33 rotations, T 1)

* cost = Q·(Toffolis + T/4); rotations cost 0.56·log2(1/ε)+5.3 each and the
  verifier sets ε from the *unused* phase budget: worst error/tolerance is
  0.99982, so ε is already maximal — 33 rotations are a floor for this phase
  structure.
* Q 39 is the smallest public layout outside the 36-37 Q family
  (`19ac00a3`/`fb9f8e5a`, cost 60,128-60,639, +0.8 to +2.6% over us).
* Q 39 · T 1,340 = 52,260; a 23.7% cut means Q 30 at the same T (impossible
  with a 22-bit input plus table) or T ≈ 1,020 (24% fewer Toffolis than the
  best published table circuit).

## 4. What the leaders plausibly have

The three ratios multiply to 35.27, e.g. (36, 90, 14.5) or (34, 85, 15.4) or
(38, 100, 12.8): i.e. +7-25% on two tasks at once.  Because our three members
are *the* public frontier members for their (Q, T) pairs, those gains are not
in any published file we can reach — they are private circuits.  That is
consistent with the audit repos (ashedrack, Acceleratorer) which record the
public frontier saturating at ~33.6.

## 5. What we do about it

1. the verified 32.85306 zip is published and ready to upload (needs the Kaggle
   token, see `docs/KAGGLE_ACCESS.md`);
2. the official lane (`kaggle.yml`) will pull the ten highest-scoring public
   notebooks and their outputs the moment a token exists, which is the only way
   to get the 33.62-era circuits (`19ac00a3`, `3fb3bafb`, `f5edd890`);
3. chemistry is the cheapest real lever (48% of T sits in 15 loader circuits
   over 1,219 addresses); `chem_experiments.yml` is the harness for trying
   loader reductions against the official verifier;
4. every number stays reproducible from this branch: `gen`, `verify`,
   `chem_experiments`, `artifacts`, `analyze` workflows.
