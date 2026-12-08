# Frontier analysis, 2026-12-08 — what the public entries actually contain

Written after a full pipeline run (Actions `47982276917`) that harvested **50** public
kernels, deduplicated their artifacts, verified each unique component with the official
verifiers, and measured the resulting portfolio space. Every number below is a verifier
output, not an estimate or a published claim.

## 1. Live leaderboard (read-only probe, Actions `47981552149`)

| Rank | Team | Public score |
| ---: | :--- | ---: |
| 1 | Entangled Team | **35.60678** |
| 2 | Z³C¹oherence | 35.43960 |
| 3 | Cat with 2 Qubits | 35.03188 |
| 4 | Strusia | 34.18427 |
| 5 | Quinn Gao | 34.16873 |

The requested record is **35.60678**, not the `35.49916` recorded in the 2026-12-07
snapshot — Entangled Team raised it. This account's best completed submission is
**33.62520** (ref `59500120`, archive `38c9c78a3a5d`).

## 2. The 50 harvested kernels contain three *distinct* portfolios, not fifty

Deduplicating by SHA-256 over 150 downloaded artifacts yields exactly:

| Task | Unique components | What they are |
| :--- | ---: | :--- |
| `invsqrt` | **2** | `19ac00a3612d` (frontier) and `c24e7dbf0f9c` — costs `60 127.786` vs `60 127.751` (**0.00006 % apart**) |
| `dqi` | **3** | `0af13d330e75`, `6f292c66cf0b`, `3fb3bafb43fe` — three byte-level re-draws of one decoder |
| `dfthcsos` | **5** | `738527f3287c` ×2 (byte-identical copies), `2324e5f4447d`, `556125f9099b`, `27ee56ef7383` |

The DQI re-draws measure `513 097 651 129`, `513 088 418 705`, `513 090 101 849` — a
spread of `1.8e-5` relative, i.e. pure draw luck on an identical circuit. So the
combinatorial space is `2 × 3 × 5 = 30` nominal portfolios whose measured range is
**0.0001 in GM**. Recombination cannot move this frontier: the public code is *one*
portfolio with cosmetic byte differences.

Best measured triple on salt `""`: `c24e7dbf` / `6f292c66` / `2324e5f4` →
`GM 33.6251`. That is the same archive family the account already scored 33.62520 with.

## 3. Why 5 of 5 dfthcsos families were being thrown away (fixed)

`vqcc.verifier_runner.verify_dfthcsos(strict_margins=True)` applied this
repository's *self-imposed* refit buffer (`error_1, error_2 <= 0.0199999`) as a hard
failure on top of the official verifier's PASS. The official acceptance limit is
`error < 0.020`, and every realistic public factorization sits at `0.01999999996` —
`4e-11` **inside** the real limit but `2e-12` outside the buffer:

```
[dfthcsos] 738527f3287c FAIL  error_1=0.019999999960002852 exceeds margin limit 0.0199999
[dfthcsos] 556125f9099b FAIL  error_1=0.01999999999250117  exceeds margin limit 0.0199999
[dfthcsos] 27ee56ef7383 FAIL  error_1=0.01999999995999920  exceeds margin limit 0.0199999
[dfthcsos] 2324e5f4447d PASS
```

The buffer is the right *gate for archives this repo synthesises* (it protects against
BLAS drift between the refit and the verifier), but it is the wrong gate for a
*frozen public artifact* that the official verifier has already accepted. The runner
now records `margin_buffer_ok` and leaves the PASS intact.

Consequence: the first solve run could only pair one dfthcsos family with the weakest
`invsqrt` (`c24e7dbf`) and reported `GM 28.27` — a 16 % understatement caused entirely
by the discarded pool.

## 4. Arithmetic of the gap, with the corrected record

```
GM 33.62510 -> 35.60678  =  x1.058936
product of costs must fall by 1.058936^3 = 1.18748  (15.9 % off one task,
                                                     5.6 % off all three)
```

| Task | measured cost | ratio | what 5.6 % of it means |
| :--- | ---: | ---: | :--- |
| `invsqrt` | 60 127.75 | 34.539 | −3 400 Toffoli-equivalents, or Q 36 → 34 |
| `dqi` | 513 088 418 705 | 47.63 | Q 900 → 875, or −5.6 % of the 316 116 Toffoli |
| `dfthcsos` | 244 258 787 | 13.738 | −13 700 of `λ_eff·T·Q` |

## 5. The `brot` lever, quantified

`dfthcsos` cost is `λ_eff · T_total · Q_total` with (per `scoreinfra/costs_prepare.py`)

```
T_total = angles_toffoli + outer_state_prep + inner_state_prep + 2·(N−1)·(2·brot − 1)
Q_total = outer_persistent + inner_persistent + J·brot
        + max(outer_temp, inner_temp, angles_temp),        J = ceil(75 / brot)
```

so a coarser rotation word cuts **both** score factors through the Givens term and the
persistent word registers, while `U/W/H2_I` — and therefore `error_1`, `error_2`,
`E_gap`, `Λ` — are untouched by re-quantisation. From `brot=7` to `brot=4`:
Givens `2·75·13 = 1 950 → 2·75·7 = 1 050` (−6.9 % of `T_total`), persistent words
`5·7 = 35 → 5·4 = 20` qubits (−3.7 % of `Q_total`). A −6 % `T` alone is
`+2.0 % GM`; both together are roughly `+3 %`.

The sweep is wired as `--brot-sweep` in `vqcc.portfolio_search` (see
`analysis/PORTFOLIO_SEARCH.md` for the run that evaluates it) and re-verifies every
candidate against the official margins before it can enter the pool.

## 6. `dqi`: the repetition factor is monotone, and the floor argument was wrong

`analysis/GAP_ARITHMETIC_2026-12-07.md` claimed `R(ε₊)` is *not* monotone at low
`k`, with `k = 1` giving a smaller `R` than `k = 0`. Recomputing
`R = ln2 / −ln(½ + 2·√ε₊)` with the verifier's Clopper–Pearson bound
(`log2 δ = −128`, `n = 102 400`) gives a strictly increasing sequence:

| failed shots | `ε₊` | `R` | `dqi` cost |
| ---: | ---: | ---: | ---: |
| 0 | 8.660587e−04 | 1.191260 | 305 026 837 208 |
| 1 | 9.104198e−04 | 1.196731 | 306 427 716 659 |
| 2 | 9.488156e−04 | 1.201388 | 308 620 573 522 |

So zero failed shots is strictly optimal — correct policy, wrong justification. The
real lever in `dqi` is `Q` (enters squared) and `T`; `R` can only grow.

## 7. Honest bottom line

* The public frontier is a single portfolio; no recombination of it exceeds
  `GM 33.6251`, which is ~5.9 % short of `35.60678`.
* Closing that needs a **structurally cheaper circuit** in at least two tasks. The
  largest measured single lever available to this repository is the `dfthcsos`
  `brot` re-quantisation sweep (§5, ≈ +3 % GM), then `dqi` `Q`/`T` (needs a new
  decoder synthesis), then `invsqrt` `Q`/gate cuts (already saturated at 34.5×).
* Any archive claiming the record must return `public_score > 35.60678` from Kaggle
  with a recorded submission ref before the claim is written down.
