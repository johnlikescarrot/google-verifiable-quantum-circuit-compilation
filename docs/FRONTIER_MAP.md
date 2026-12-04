# Frontier map — what 35.26648 is and how to beat it

Target: **35.26648** (LB #1, "Entangled Team" = Sypetkowski, Day, Yeo, Jack vd, Tony Li/tonylica).
Public plateau: **33.62344** (many notebooks, identical 18-member zip).

## 1. The fixed public frontier (zip `9654da5bdfbd885c…`, 151,341,059 bytes)

| member | sha (8) | identity | cost |
|---|---|---|---:|
| invsqrt.kmb | `19ac00a3` | Aaron Flouro's Win A on Elias T.-H. Shieh's deferred-phase repair on maoxin123's 36q `c52e0b94` | 60,127.7864 (36 Q, 1,433.25 T/shot) |
| dqi.kmb | `3fb3bafb` | Konrad/The Loose Goose six-anchor selector on Tony Li's `4b572141` 900q decoder, + goodpjw2008 commuting-CX draw | ~3.05023e11 (900 Q, 316,111 T/shot) |
| angle_k_0..14.kmb | `f5edd890…` | Aaron Flouro's loaders, 3,225 T/pass | Q 405, T 12,872 |
| submission.npz | `27ee56ef` | goodpjw2008 v6 weights | λ_eff 46.86152786 |

Audits (kozykappa v16, alexchilton v85, manwithacat negative-results): every local
optimization of these files is exhausted — 0 dead chemistry Toffolis, C=44 infeasible
(20.55 > 20 mHa), 48 never-run invsqrt Toffolis (free), rotation minimax 0.00014 left,
CX-swap re-draw = noise. **The public set cannot itself exceed ~33.62344 on any salt.**

Therefore: the private #1's 35.26648 must come from either (a) different DQI/chemistry
bytes whose private draws are luckier (draw noise is only ±0.00001–0.003 — too small), or
(b) genuinely better circuits that are not the public ones, or (c) the Entangled Team's
score being computed on a different metric version — all three point the same way:
**we must beat 35.26648 with our own circuits, not re-shipped files.**

## 2. What one unit is worth (official cost formulas)

| lever | score Δ | reachable? |
|---|---:|---|
| invsqrt 36→35 qubits | +0.3167 | nobody public; 36 is the floor of the family-C line |
| dqi 900→899 qubits | +0.0249 | plausible via decoder redesign (syndrome register packing) |
| dqi 10k T/shot | +0.0004 | no |
| chemistry C 45→44 | +0.0707 | blocked by error_2 (20.55 vs 20 mHa) at current words |
| chemistry T −100/pass | +0.174 | loader re-synthesis only; 0 local moves |
| invsqrt T-equivalent −100/shot | +0.67 | would need ~7% arithmetic cut |

A 4.9% board move ≈ 0.0485 in score units ≈ e.g. **invsqrt 36→33 qubits** (+~1.0), or
**dqi −60k T/shot + 2 qubits**, or **chemistry T −800 + λ_eff −0.15**. None exists publicly.

## 3. Our buildable ladder (Apache-2.0 sources, verified locally + on Actions)

| rung | source | expected value | risk |
|---|---|---|---|
| R0 sample_submission | maxoubvd mirror (local) | 1.0000 | none |
| R1 Tony Li 32.85306 rebuild | tonylica generators (sha-pinned, `generate.py`) | ≈32.85 | build drift; kickmix py3.13 only |
| R2 + Syed Asad Ali v12 portfolio | syed3000 third_party (Apache-2.0, NOTICE) | ≈33.10–33.31 | word/table differences |
| R3 + public-floor member set (c52e0b94 invsqrt, 3fb3bafb dqi, konrad loaders+refit) | clduab11 pins (Apache-2.0, credits) | ≈33.33 public | finished third-party circuits: rank yes, prize no (S1.3) |
| R4 own improvements on R3 | our refits/peepholes, re-synthesized loaders | >33.62 | engineering |
| R5 structural: invsqrt <36 q or dqi <900 q or chem new factorization | our research | >35.27 | hard; the only known route past 33.62 |

R3 is the *verification ladder*: we can only run it once Kaggle datasets are pullable
(secrets). Until then R0–R2 run from GitHub sources; R3+ needs `KAGGLE_USERNAME/KEY`.

## 4. Pipeline state (PR #16)

- `kaggle_collect.yml` — anonymous code-tab + kernel page collection (works; pages are JS
  shells) + credentialed `pull_frontier()` (datasets `aaronflouro/vqcc-33-62172-bundle`,
  `konradbhopenottaken/qcc-light-mu-selector-dqi`, `ahoirg/qcc-reproducible-circuit-assets`,
  `prvsiyan/vqcc-frontier-components`, `marculera/c40-table`; kernel outputs of the top
  notebooks; sha256 harvest + frontier-pin flags + zip unpack). No-op without secrets.
- `kickmix.yml` — clones maxoubvd mirror on runner, runs `generate.py all` (py3.13),
  sha-checks pins, runs official verifiers (smoke shots), commits receipts/logs only.
- `kaggle_submit.yml` — dispatch-triggered; needs secrets; refuses to run without them.
- Local: `.venv-vqcc` + `work/` mirror; invsqrt baseline verification running (expect
  2,076,774.2337 with empty salt) — proves the local oracle before we trust it.
## 5. Competitive context (maxoubvd PLAN.md, 2026-11-28 snapshot)

- Leaderboard rose 28.23 → 33.10 (20–21 Nov) → 33.62344 (3 Dec). Private leaders were at
  34.8–35.3 in late Nov; the public set has never reached them.
- The mirror team's own ladder: 27.00209 (v12 generators) → 28.23444 (public set) →
  33.10186 (21 Nov frontier set) → 33.29 projected (maoxin123 8-salt set, 28 Nov).
- Their Phase 3 = "beyond the public set from our own source: new kernels, widths, fits";
  Phase 4 (17–20 Jan) = private-salt robustness first. Same strategy we need.
- Exchange rates at the 21 Nov frontier (their table): chemistry was the cheapest task to
  improve per unit effort; invsqrt was qubit-floor-bound; dqi needed a decoder redesign.
