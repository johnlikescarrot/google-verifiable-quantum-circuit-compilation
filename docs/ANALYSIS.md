# Initial frontier analysis

## Scope and evidence

The ranking snapshot in [`materials/top10.json`](../materials/top10.json) was
captured from Kaggle's public `scoreDescending` code page on 2026-12-04. The
first eight notebooks report 33.62344 and the ninth/tenth report 33.62343.
Several are credited forks of `ozertuu/google-quantum-ai-vqcc-33-62344-sota-apex`
V106, so ten notebook records do not imply ten independent portfolios.

The public leaderboard target supplied in the task is **35.26648**, currently
held by Entangled Team. A 35.26648 score is approximately 4.89% above 33.62344:

\[
35.26648 / 33.62344 - 1 = 4.887\%.
\]

Because the overall metric is a geometric mean, the required improvement can
come from any combination of task-level cost reductions whose product is at
least \(1.04887\).

### Exact per-task cost functions (competition evaluation page)

$$\text{Score}=\left(\prod_{b=1}^{3}\frac{cost_b^{\text{baseline}}}{cost_b}\right)^{1/3}$$

The hosts' reference submission scores 1.0, and halving every benchmark's cost
scores 2.0 (competition metric notebook, `metric/google-quantum-ai-metric`).

| Task | Cost | Notes |
|---|---|---|
| `invsqrt` | \(Q \times C\), \(C = T_{\text{Toffoli}} + T_{\text{T}}/4\) | per shot |
| `dqi` | \(R(\epsilon_+) \times Q^2 \times T\), \(R(\epsilon)=\ln 2-\ln(\tfrac12+2\epsilon)\) | per shot; \(\epsilon_+\) is an upper confidence bound on decoder failure |
| `dfthcsos` | \(\lambda_{\text{eff}} \times T \times Q\), \(\lambda_{\text{eff}}=E_{gap}(2\Lambda-E_{gap})\) | whole block encoding; any ANGLE circuit wider than **128 qubits** is rejected |

Consequences for the search:

- `dqi` is quadratic in qubits, so a decoder change that trades qubit count for
  a small Toffoli increase is usually favourable, while Toffoli-only savings are
  heavily diluted by \(Q^2 \approx 810{,}000\).
- `dfthcsos` cost depends on the **whole** block encoding, not just the submitted
  ANGLEs, so the 15 loaders and `submission.npz` must be optimised jointly.
- `invsqrt` is linear in qubits and nearly linear in Toffoli-equivalents, so the
  proportional saving needed there is the most directly actionable.

The leaderboard's 35.26648 requires a geometric-mean ratio of 1.04887, i.e. a
uniform **4.89%** cost cut (or an equivalent combination across tasks).

## Leading public portfolio

The leading notebooks publish an 18-member, 151,341,059-byte archive with these
key components:

| Task | Evidence | Published cost / resource summary |
|---|---|---|
| `invsqrt` | SHA-256 `19ac00a3…` | about 60,127.79; 36–37 qubit lineage; 1,433.25 executed Toffolis/shot and 4.5 T/shot |
| `dqi` | SHA-256 `3fb3bafb…` | 305,022,958,244.03; 900 qubits; 316,113.35 Toffolis/shot; five-salt PASS claimed |
| `dfthcsos` | loaders `f5edd890…`, weights `27ee56ef…` | 244,296,642.64; 13,108 Toffolis, 405 qubits, λeff 46.8615278719, 15 loaders |

The leading archive SHA-256 published by a fork is
`9654da5bdfbd885c0e3f1c941094978d4e29a02df697899f792c91b3aa7b0364`.

## Deduplicated corpus (first complete download)

All ten notebooks were downloaded completely on 2026-12-04 via versioned
notebook JSON plus signed output files. `materials/component-analysis.json`
records every portfolio's archive SHA-256, member hashes and layout validity.
Eleven archives (one notebook ships two) collapse to **four distinct component
signatures**:

| Signature | `invsqrt.kmb` | `dqi.kmb` | `submission.npz` | Archives |
|---|---|---|---|---|
| A (scored) | `19ac00a3612d` | `3fb3bafb43fe` | `27ee56ef7383` | 8 archives, incl. `9654da5bdfbd` |
| B | `19ac00a3612d` | `3fb3bafb43fe` | `738527f3287c` | `goodpjw2008` |
| C (re-draw) | `648b715b4653` | `3fb3bafb43fe` | `27ee56ef7383` | `kozykappa/submission_redraw.zip` |
| D | `19ac00a3612d` | `3fb3bafb43fe` | `e7e71e75a2df` | `prvsiyan` (1,022,173,556 B) |

All fifteen chemistry loaders (`f5edd890…`, `0022d6b1…`, …) are **byte-identical
across every archive**, and so is `dqi.kmb`. The ten notebooks therefore provide
only **two** genuinely new components beyond the scored baseline: one alternate
invsqrt (C) and two alternate factorizations (B, D).

Signature C is explicitly documented by its author as **draw noise, not a better
circuit**: 60,127.7628 vs 60,127.7864 on the default salt, obtained by swapping
one commuting CX pair. It is not a 4.89% improvement and must not be reported as
one.

## Where the remaining 4.89% can come from

Reference costs are now exact, from a notebook that reads the verifier
receipts (prvsiyan, `verifier-guided-quantum-circuit-optimization` v76):

| Task | Reference cost |
|---|---|
| `invsqrt` | 2,076,774.233715 |
| `dqi` | 24,439,463,583,672.93 |
| `dfthcsos` | 3,355,599,588.3155365 |

With those constants the score reproduces exactly: the public 33.62344 set is
`invsqrt` 60,127.7864 (34.5393x), `dqi` 3.05023e11 (80.1233x) and chemistry
244,296,667.97 (13.7358x), whose geometric mean is **33.62342**. The earlier
rounded reconstruction in this repository (33.60532) was low only because it
used approximate reference constants.

### The counted quantities

| Task | Q | counted Toffoli-like | note |
|---|---|---|---|
| `invsqrt` | 36 | 1,762 gates, 1,433.2538 executed per shot | 48 gates never execute; a 1-ULP rotation refit is worth 0.000139 |
| `dqi` | 900 | 318,962 | static \(Q^2T = 2.5836\times10^{11}\) |
| `dfthcsos` | 128 max | 3,225 total over 15 loaders | bit-identical in every archive |

The scored `dqi` cost is \(1.181\times\) the *static* \(Q^2T\). That ratio is
**not** a failure penalty: \(R(\epsilon)=\ln 2-\ln(\tfrac12+2\epsilon)\) is
*decreasing* in \(\epsilon\), already below 1.0 at \(\epsilon=0.1\), so it cannot
multiply a cost upward. The ratio simply reflects that the verifier's per-shot
Toffoli count differs from the static gate count (about 271.6k versus 319k).

### What the DQI failure draw is actually worth

prvsiyan measured the same `dqi` file on two salts: **306,423,123,329.59** when
it draws one or two failed shots, and **305,023,195,110** on the board's clean
draw. That is a 0.459% cost difference, i.e. only **+0.153%** on the score
(1.00153x). Eliminating the DQI failures entirely is worth about 0.15% of the
4.89% target, so it cannot carry the submission.

### Where the gap actually has to come from

Because the score is a geometric mean, a single task must improve by
\((35.26648/33.62342)^3 = 1.15455\times\) on its own. Equivalently:

- `invsqrt` would have to drop **13.4%** (60,127.79 → 52,109), while its
  measured local headroom is 0.000139;
- `dqi` would have to drop **13.4%** from 3.0502e11 to 2.6417e11, i.e. about
  42,700 of its ~319k counted Toffolis, a 13.4% gate-count cut on a decoder
  that already has a salt-dependent failure mode;
- chemistry would have to drop **13.4%** from 244,296,668, while 0 of 3,225
  Toffolis were removable across all 1,219 addresses and the 15 loaders are
  byte-identical in all ten archives.

or the same 13.4% could be spread over the three tasks (about 4.3% each). There
is no arithmetic combination of the *available* public components that gets
there: the corpus offers only one alternate invsqrt (worth $2\times10^{-7}$)
and two alternate factorizations that do not change the counted loaders.

**Conclusion: a competitive submission requires new synthesis, not selection.**
The highest-leverage target is the `dqi` decoder, because it is the largest
single cost term, it is gate-count dominated rather than confidence-bound, and
13.4% of 319k Toffolis is a concrete engineering goal; `invsqrt` and chemistry
are demonstrably at local optima.

## What the top notebooks already establish

- The chemistry loaders were classically simulated over all 1,219 addresses in
  both directions. The audit found **0 of 3,225** Toffolis removable by local
  dead-control, equal/opposite-control, or never-fired tests.
- The published chemistry weights are at a tight feasibility boundary:
  quantization-aware refitting did not improve them, while reducing the
  ensemble from 45 to 44 or 43 breaks the 20 mHa limit.
- The selected invsqrt has 48 statically dead Toffolis, but they are in
  unexecuted branches and therefore do not affect the scored dynamic cost.
  Rotation minimax tuning leaves only about 0.00014 cost units.
- A one-pair commuting-CX rewrite changed the measured cost by only draw noise
  (about 0.024), not a genuine circuit improvement.
- Private-salt robustness matters: the public score is not enough if a task
  fails under a fresh Fiat–Shamir salt.

## Improvement strategy

1. **Download and deduplicate all ten outputs.** Compare archive and member
   hashes to identify independent portfolios, alternate invsqrt/DQI legs,
   alternate chemistry factors, and failed experimental candidates.
2. **Build a component frontier.** Parse receipts and verifier JSON from every
   output. Select the cheapest verified component per task, not merely the
   cheapest overall notebook.
3. **Revalidate mixed portfolios.** Any cross-notebook blend must pass all three
   official verifiers, preferably on several salts, before packaging.
4. **Target chemistry architecture if the public frontier is saturated.** The
   current evidence rules out local peephole gains; a >4.89% overall gain likely
   requires fewer addressed vectors/loaders, a cheaper Givens/QROM schedule, or
   a materially better factorization rather than another weight-only refit.
5. **Target DQI only with a verified alternative.** A lower DQI cost is valuable,
   but the decoder's confidence-bound term means failure-rate changes can
   dominate small Toffoli savings. Require multi-salt verifier evidence.
6. **Package deterministically.** Preserve the 18-member layout, verify every
   selected SHA-256, and record the final archive digest and verifier outputs.

## Current conclusion

The public evidence supports a valid 33.62344 baseline but does **not yet**
support a claim of exceeding 35.26648. The next decisive step is the complete
ten-notebook download and component-level comparison. No score will be reported
as achieved unless it is backed by an actual Kaggle submission result.
