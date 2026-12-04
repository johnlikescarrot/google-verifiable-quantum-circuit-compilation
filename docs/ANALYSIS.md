# VQCC competition analysis (working document)

Competition: [Google Quantum AI — Verifiable Quantum Circuit Compilation](https://www.kaggle.com/competitions/google-verifiable-quantum-circuit-compilation) (id 161954).
Target: **> 35.26648** (current #1 public-LB score, team "Entangled Team").
Final submission deadline: 2027-01-20 23:59 UTC. 10,714 entrants, 71,006 submissions.

## Scoring (metric notebook v10, fetched anonymously; verifiers from the data mirror)

`score = geomean(baseline_cost / cost)` over the 3 benchmarks; reference `sample_submission` = 1.0.
Each benchmark × split verified under a **secret salt** (Fiat–Shamir: tests seeded from
`SHA256(circuit bytes) ⊕ salt`), so circuits must be exactly correct on the fuzz distribution.
Public LB ≈ 50% of test data; final standings use the other 50%.

### Host baseline costs (sample_submission, measured locally by jday96314 & nasir26)

| Task | Baseline cost | Q | Mean Toffolis | Shots |
|---|---:|---:|---:|---:|
| invsqrt | 2,076,774.2337 | 260 | 7,735 (+rotation synthesis → C=7,987.59) | 200,540,928 (all x∈[1,3,133,452] × 64) |
| dqi | 24,439,463,583,672.93 | 1,893 | 5,725,108.38 | 102,400 (R≈1.19126 even at 0 errors) |
| dfthcsos | 3,355,599,588.3155 | 730 | 93,237 | 254,464 (64/address × 3,976 addresses) |

### Task contracts (from verifiers + SCORING_README.md + jday/docs/verifiers.md)

- **invsqrt**: one 22-qubit register `x` (little endian), |x⟩|0⟩↦e^{2πi/√x}|x⟩|0⟩, every x
  tested 64×; tolerance 2^-24/√x turns; 64-bit fixed-point phase compare; **0 failures allowed**.
  Cost `Q × (meanCCX/CCZ/CSWAP + T/4)`; non-Clifford Z_POW rotations synthesized at
  `T(ε)=0.56·log2(1/ε)+5.3` each with ε the largest that fits the leftover phase margin.
- **dqi**: RS(4095,4025)/GF(2^12); registers `S0..S69` (quantum syndromes) + `E0..E4094`
  (classical masks); restore syndromes + clean scratch while applying
  `(−1)^{Σ_j popcount(e_j & M_j)}`; **Z_POW prohibited**; 102,400 shots in batches of 256;
  error weights 0..35 drawn from squared principal-eigenvector weights.
  Cost `R(ε⁺)·Q²·meanT`, `R(ε)=ln2/(−ln(½+2√ε))`; Clopper–Pearson ε⁺ (conf 1−2^-128) must be < 1/16.
- **dfthcsos**: FeMoCo76o113e (76 orbitals, 113 electrons, E_upper=−22140.27335 Ha).
  ANGLE_k family: `ANGLE_k: |a⟩|z⟩→|a⟩|z⊕δ[k,a]⟩` with δ[k,a]=batch[k,a]⊕batch[k−1,a]
  (δ[0,a]=batch[0,a]); `selection` = exactly ceil(log2(76+R·B)) qubits; `word_0..word_{J-1}`
  registers of `brot` qubits each; XOR-difference streaming; reverse traversal clears words;
  **no Z_POW**; workspace clean; 64 shots/address. NPZ: U(R,B,76), W(R,B,C), H2_I(R,C),
  H1_I(), Hsym_lower(2926,), tree_edges(75,2) uint; H1_I/Hsym_lower ignored (host shifts used).
  Acceptance: error_1, error_2 ≤ 0.020 Ha; **Λ > 49.0** and **E_gap > 3.914898 Ha** (strict);
  0 < E_gap < 2Λ. Cost `λ_eff·T_total·Q_total`, `λ_eff = sqrt(E_gap·(2Λ−E_gap))`,
  T_total = simulated ANGLE (fwd+rev) + analytic PREPARE/Givens; Q_total = persistent +
  max(shared temporaries). Baseline: (R,B,C)=(65,60,60), brot=12, J=8, K=10 circuits,
  119 q / 3,974 T each; heuristic 13,757 T; T_total 93,237; Q_total 730; λ_eff 49.3014.

## Public leaderboard (2026-12-04)

1. **Entangled Team** (Sypetkowski, Day, Yeo, Jack vd, **Tony Li/tonylica**) — **35.26648**
2. Cat with 2 Qubits (ren4yu, pjmathematician, dziyanavalenta, cody11null, **Syed Asad Ali/syed3000**) — 35.03188
3. Z³C¹oherence — 34.38385 · 4. Murad — 34.16254 · 5. Quinn Gao — 34.14833 · 6. Jongwon — 34.11107
7. SuperPosition — 34.10444 · 8. David Pilný — 34.09100 · 9. Remielle Dan — 34.07840 · 10. Yuqi_Jiang_PSU — 34.04173

## Public frontier (code tab, all top-10 notebooks ≈ 33.6234)

Best known public per-task costs (alexchilton's salt-survival study, v85):

| Task | Best public cost | Ratio | What it is |
|---|---:|---:|---|
| invsqrt | 60,127.79 | 34.54 | 36 qubits, 1,433.25 T/shot, 4.5 T, 33 rotations — Elias T.-H. Shieh's deferred phase repair on maoxin123's c52e0b94, second pass + "Win A" edit by Aaron Flouro (dataset `aaronflouro/vqcc-33-62172-bundle`) |
| dqi | 3.05023e11 | 80.12 | 900 q, ~316,111 T/shot, 1 failed shot @default salt — The Loose Goose's 6-anchor selector `3fb3bafb` on **Tony Li's decoder `4b572141`** + 10 public gate rewrites (dataset `qcc-light-mu-selector-dqi`) |
| dfthcsos | 2.442966e8 | 13.74 | λ_eff 46.8615, T_total 12,872, Q 405 — goodpjw2008's 4th one-norm refit of Aaron Flouro's weights (npz `27ee56ef`, 11,024 zero W entries) on Aaron Flouro's 15 loaders; 3,225 angle T/pass |

Geomean check: (34.54 × 80.12 × 13.74)^⅓ = **33.624** ✓ = the public plateau.
To beat 35.26648: product of ratios > **43,878** (public best = 38,027; need **+15.4%**).
E.g. chemistry 13.74→15.9 alone, or ~+5% on every task, or better dqi+invsqrt combos.

Competitor intel (mirror `Analysis/IDEAS.md`, 2026-11-18): leaders' gap ≈ 28% cost cut on ONE
task (invsqrt ≈32 qubits or dqi ≈264k Toffolis at the time); chemistry "boxed in" by the cost
model (λ_eff near its floor; realistic total −2.5..−3.5%).

## Materials located (no Kaggle login needed)

| What | Where | Notes |
|---|---|---|
| **Full competition data mirror** (kickmix.so, verifiers/, sample_submission/, paper PDF, Kaggle discussions, generators, analyses) | github.com/**maxoubvd/google-quantum-ai** (531 MB, cloned to /tmp/gqai) | Apache-2.0; contains `third_party/tonylica-32-85306-task-generators` (**offline rebuild of Tony Li's 32.85306 submission**: dqi.kmb `4b572141…`, 15 chemistry loaders, invsqrt `68eb8c13`, `generate.py`, `expected_sha256.json`), `third_party/syed3000-vqcc-own-circuit-portfolio-v12` (LB#2 member's source portfolio), `third_party/thembones-milestone-generators-v2`, own `generators/`, `Analysis/`, `Instructions/discussion/`, `changelog/` |
| Solution archive w/ docs (verifier contracts, host baselines, 6 optimization iterations, Schur/CF DQI research) | github.com/**jday96314/QuantumAI-archive** (25 MB, /tmp/jday) | Apache-2.0; `docs/host_baselines.md`, `docs/verifiers.md`, iterations 1-6; author of Kaggle dataset "QCC Schur CF dqi rebuild" |
| Circuit anatomy + measured ledgers (invsqrt/dqi/dfthcsos), vendored metric harness | github.com/**nasir26/vqcc-kaggle** (/tmp/nasir) | `docs/*_anatomy.md`, `ledger/baseline_costs.json`, `harness/score.py` |
| Early-entry reproducible build (ANGLE loaders 4,503/pass; DQI 893→892 q) | github.com/**wahyurahmaniar/Verifiable-Quantum-Circuit-Compilation** (/tmp/vqcc_wahyu) | points to dataset `ahoirg/qcc-reproducible-circuit-assets` (build_dqi.py, dqi-source-bundle.json, invsqrt.kmb `bce2948f`, C40 table npz) |
| kickmix library (PyPI 1.0.0 installed in `.venv-vqcc`; C++ source + docs) | pypi + github.com/quantumlib/Qualtran (`kickmix/`, `docs/kickmix/`) | PyPI build works on py3.11 here; competition `.so` needs py3.13+GLIBCXX_3.4.32 → use Actions runners for `.so`-bound steps |
| Paper (full text) | arxiv.org/abs/2610.23832 (fetch_page OK) | §III = benchmark contracts; Baseline I details: normalize→cubic poly (coeffs a0..a3/b0..b3)→Newton→Z_POW per bit→uncompute |

Still Kaggle-only (needs `KAGGLE_USERNAME`/`KAGGLE_KEY` secrets): the frontier **compiled**
circuits — `aaronflouro/vqcc-33-62172-bundle` (best invsqrt + 15 loaders + refit npz),
`qcc-light-mu-selector-dqi`, `prvsiyan/vqcc-frontier-components`, goodpjw2008's archives,
"Circuits That Survived the Salt", `ahoirg/qcc-reproducible-circuit-assets`, and the final
`kaggle competitions submit` itself.

## Top-10 public notebooks (code tab, score-desc, 2026-12-04)

kozykappa/vqcc-33-62344-where-the-frontier-is-tight · dennis6886/quantum-circuits-21-37712-fused-dqi-reproduction ·
areebbb/qai-trim-the-loader-tune-the-circuit-33-62344 · alexchilton/33-62-lb-which-circuits-survive-private-salt ·
ozertuu/google-quantum-ai-vqcc-33-62344-sota-apex · mizeroluckygall/quantum-circuits-33-62344-one-norm-kink-refit ·
jinusun/vqcc-lb-33-62344-slack-step-kink-audit · goodpjw2008/qcc-past-the-one-norm-kink-lb-33-62344 ·
prvsiyan/verifier-guided-quantum-circuit-optimization · ghazarosbarseghyan91/vqcc-eda-errors-ablation-explainability-etc

Collection status: anonymous HTTP fetch of all 10 pages + metric + log/output views committed
(`kaggle_raw/`); pages are JS shells, so full notebook JSON needs the Playwright job (fixing)
or Kaggle API creds. Notebook *content* is being read directly via the rendered-page path for
analysis (alexchilton v85 = 86 chunks read selectively).

## Local toolchain status

- `.venv-vqcc`: kickmix 1.0.0 (PyPI) + numpy — works on py3.11.
- `work/verifiers` + `work/sample_submission` copied from the mirror (gitignored; dqi.kmb
  886 MB extracted from xz).
- **invsqrt baseline verification running in background** (`work/invsqrt_baseline.log`) —
  expect score ≈ 2,076,774.23 (empty salt, local).
- Sandbox: 2 CPU / 3 GB RAM → full DQI verification (886 MB circuit) belongs on Actions runners.

## Optimization plan (toward > 35.26648)

1. ✅ Collect: mirror + GitHub archives (done); Kaggle notebook/dataset pulls (needs secrets).
2. **Rebuild known-best circuits from source** (Actions, py3.13): Tony Li generator →
   dqi `4b572141` (sha-pinned); verify hash; then apply the documented public rewrites
   (goodpjw2008 zero-test cuts, Dvorkin CCZ→CZ, Özer CCZ deletion, Loose Goose selector)
   where sources exist.
3. **Chemistry**: rebuild loaders from `loaders_kmx`/plans; evaluate factorization variants
   (one-norm/sparse refits à la goodpjw2008/Atakan) against error_1/error_2 ≤ 0.02, Λ>49,
   E_gap>3.9149 with the local verifier; push T_total and Q_total down (smaller brot?
   fewer passes? better trees? joint W/H2_I refits).
4. **invsqrt**: start from reference builder; port documented gains (36-qubit family-C m=7
   pipeline, deferred phase repair, rotation minimax LP refits); target < 60,128.
5. **dqi**: start from Tony Li's 4b572141 rebuild; port selector/rewrite lineage; watch
   failed-shot risk under multiple salts (each failed shot ≈ +0.45% DQI ratio cost).
6. Package `submission/submission.zip` (exact layout), validate, multi-salt verify (Actions),
   submit via `kaggle_submit` workflow once secrets exist.

## Blockers / needs from the user

- Repo secrets `KAGGLE_USERNAME` + `KAGGLE_KEY` (account must have joined the competition):
  needed for frontier compiled circuits (Kaggle datasets) and the final submission.
  Add under Settings → Secrets and variables → Actions. Never paste them in chat.
## Addendum (2026-12-04, post-analysis): what beating 35.26648 actually takes

**The 35.26648 set (kozykappa audit, "VQCC 33.62344 | Where the Frontier Is Tight" v16):**
zip `9654da5bdfbd885c…`, 151,341,059 bytes, 18 members, all sha256-pinned:
- invsqrt `19ac00a3` (36 Q, 60,127.7864, 1,433.25 T/shot, 4.5 T, 33 rotations)
- DQI `3fb3bafb` (900 Q, 316,111 T/shot, six-anchor selector, goodpjw2008 commuting-CX draw)
- chemistry: Aaron Flouro's 15 loaders (`f5edd890…`, 3,225 T/pass, Q 405, T 12,872) + weights `27ee56ef` (λ_eff 46.86152, ~10⁻⁴ % below 33.62341's table)
- kozykappa's audit: 0 of 3,225 chemistry Toffolis removable (no constant/equal controls, no
  dead gates; re-synthesis needed); C=44/43 breaks the 20 mHa limit; invsqrt has 48 never-run
  Toffolis (cost-free) and 0.00014 rotation minimax left; a commuting-CX swap re-draw
  (`648b715b`, 4 bytes) scored 60,127.7628 — pure draw noise, not a better circuit.
- So the public frontier is a *fixed point*: the remaining board gaps (33.6234 → 35.26648, +4.9%)
  come from private-set advantages — different bytes in the DQI/chemistry draws and/or
  circuits we have not seen. Any 35.27+ submission we make must therefore be *our own
  improvement*, not the frontier set.

**Lever prices (priyanshuanubis Cayley notebook, official cost formulas):**
- chemistry: one T off per loader pass = +0.00174 score; C 45→44 = +0.0707 (infeasible at 20 mHa);
  λ_eff −0.001 = +0.00024
- invsqrt: one T-equivalent/shot = +0.0067; **one qubit (36→35) = +0.3167**
- dqi: one T/shot = +0.00004; **one qubit (900→899) = +0.0249**
→ 4.9% needs a structural win, not refits.

**Licensing map (critical for what we may ship):**
- Syed Asad Ali (syed3000/vqcc-own-circuit-portfolio): Apache-2.0 with a mandatory
  lineage NOTICE naming him FIRST; all three generator lines descend from his work.
- jday96314's DQI decoder: consented (discussion 753660); his full Apache-2.0 repo returns
  if he ranks gold or contenders depend on it.
- Aaron Flouro bundle, Konrad's selector, manwithacat HW-32, goodpjw2008 loaders: Apache-2.0
  with credits (bundle NOTICE.txt; carried in work/public_floor_20261201_evidence/).
- Host rule (D-CLAUDE-20261130-01 via clduab11): finished third-party circuits earn rank/medals
  but NOT prize money; "finished circuit files, not generators".
- Our standing decision S1.3: no submitted compiled third-party files — value must be
  re-implemented in our own source. Kaggle dataset mirrors are used only as *verification
  oracles* (cost/draw checks), which is also what the frontier notebooks themselves do.

**DQI draw sensitivity (public-floor salt sweep, official verifier):** same circuit
`3fb3bafb`: salt0 → 0 failures (cost 305,022,852,895); salt2 → 2 failures
(cost 307,613,275,612, +0.85%). One failed shot ≈ +0.45% DQI ratio cost. Private-salt
robustness is a hard gate on any DQI candidate.

**Full verification budgets (clduab11, on their machine):** invsqrt 2,100–2,700 s;
dqi 2,700–2,800 s (900q, full 102,400 shots); chemistry ~28 s. Peak mem 2.92 GB.
GitHub runners (4 cores/16 GB) can run all three; the 2-core/3 GB sandbox can only smoke-test.
