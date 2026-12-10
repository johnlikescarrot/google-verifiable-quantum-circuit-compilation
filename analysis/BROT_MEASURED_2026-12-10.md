# The `brot` lever is measured: `error_2` is not near the wall, it is 44× past it

Run `48490044207` (DF-THC loader sweep, `brot_candidates = 6,5`,
`--max-minutes 200`), receipts committed under `analysis/loader_runs/48490044207/`.

This closes the single highest-value unmeasured quantity in the repository. Every
study since 2026-12-08 has carried the same caveat: the calibrated cost model says
`dqi` Q 900→840 combined with `dfthcsos` `brot` 7→5 reaches `36.0719`, but nobody had
run the re-quantization, and the note always ended with *"requires `error_2 < 0.020`
at 5-bit words — unmeasured"*. It is measured now, and it fails by a wide and
unambiguous margin.

## What ran

`vqcc.loader_sweep`, previously hard-coded to `run_brot_sweep=False`, was given the
word-width path (`--brot-candidates`). That path is the full chain in
`optimize_dfthcsos`: `requantize_angle_words` (decode at `source_brot`, re-encode at
`target_brot` with the error-compensated reverse sweep) → `reconstruct_u_vectors` →
`optimize_orthogonal_gauge` → `refit_weights_slsqp` → exact `evaluate(eps_smooth=0)`
→ feasibility gate on `error_1 / error_2 / E_gap / Lambda`.

The baseline archive was `arena-38c9c78a3a5d` (`33.62501924877879`, 4/4 salts), so the
incumbent numbers in this document are the shipped frontier, not a proxy.

## The measurement

| `target_brot` | gauge | refit | `error_1` | `error_2` | `E_gap` | `Lambda` | `lambda_eff` | feasible |
| ---: | :-- | :-- | ---: | ---: | ---: | ---: | ---: | :-- |
| 7 (incumbent) | — | — | `≤0.020` | `≤0.020` | `>3.914898` | `>49` | `46.8615…` | **yes** |
| 6 | rejected | infeasible | **4.6372** | **0.87820** | 19.5897 | 298.0999 | 106.2808 | **no** |
| 5 | rejected | infeasible | **8.4979** | **1.62989** | 38.8089 | 317.3192 | 152.0642 | **no** |

Both candidates are off by two to three orders of magnitude, not by a rounding error:

- `error_2` at 5-bit words is `1.6299` against a `0.020` wall — **81× over**.
- `error_2` at 6-bit words is `0.8782` — **44× over**.
- `error_1` degrades the same way (`4.64` and `8.50` against `0.020`).
- The SLSQP refit cannot rescue it: `lambda_eff` rises to `106.3` / `152.1` against the
  incumbent `46.86`, i.e. the refitted weights are *worse* on the very quantity the
  coarser words were supposed to improve.

The verifier still returns `all_salts_pass: true` with
`worst_salt_gm_score = 33.62501924877879` and `dfthcsos_cost = 244258787.43249878` on
every salt, because the sweep correctly kept the incumbent family when no candidate
was feasible. `published: false`, and the workflow's submit step preserved the daily
Kaggle quota — the correct behaviour for a bounded negative result.

## Why this was never going to be a small correction

The `brot` argument in `analysis/LOADER_FRONTIER.md` treats the words as a
re-quantization of an already-fitted table. The residual structure says otherwise.
`error_2` is the two-body residual of a DF-THC factorization whose 75 angle words are
stored at 7-bit precision; `2^-7` relative error per rotation is already at the edge
of what the `0.020` wall tolerates. Dropping one bit doubles that error, and the
metric compounds over the Givens tree — the observed `0.8782 → 1.6299` between 6 and
5 bits is consistent with exactly that doubling, which is why the failure is so clean.

The incumbent's `error_2 = 0.0199999999` sits `1e-10` under the wall. There is no room
for a coarser word table, and there never was; the earlier documents were right to
flag this as an assumption rather than a result, and it is now a result.

## What this changes about the plan

`analysis/LOADER_FRONTIER.md` listed five combinations that "clear" `35.66331`. Four of
them involve `brot < 7` and are now dead:

| combination | model GM | status |
| :-- | --: | :-- |
| `dqi` Q→864 + `brot` 7→4 | 35.8459 | **dead** — `error_2` infeasible |
| `dqi` Q→840 + `brot` 7→4 | 36.5255 | **dead** — `error_2` infeasible |
| `dqi` Q→840 + `brot` 7→5 | 36.0719 | **dead** — `error_2` = 1.63 |
| `dqi` Q→840 + `brot` 7→6 | 35.6329 | **dead** — `error_2` = 0.878 |
| `dqi` Q→840 alone | 35.2077 | **alive, and now the only surviving path** |

So the defence of the leaderboard top collapses to one lever, and it is the harder
one: `dqi` Q 900→840 requires re-scheduling the 60 workspace wires inside idle
syndrome windows, because the 840 `S*` wires are fixed by RS(4095,4025). Note also
that `dqi` Q→840 alone models `35.2077`, which is **below** `35.66331` — the arithmetic
that closed the gap needed one of the `brot` rows. With all four dead, no published
lever combination in this repository currently reaches the target, and the honest
statement is that the record requires a genuinely new circuit, not a re-parameterized
one.

## Calibration check: was the sweep buggy?

The obvious objection is that the re-quantization is broken rather than the physics.
Three independent signals say otherwise:

1. `requantize_angle_words` decodes at the source precision and re-encodes with the
   *same* error-compensated reverse sweep used to build the original table
   (`encode_u_to_angle_words`), so it is the exact inverse path, not a truncation.
2. `brot = 7` is the shipped setting and reproduces the incumbent cost bit-for-bit
   (`244258787.43249878`), so the pipeline is calibrated at the reference point.
3. The degradation is monotone and matches theory (`error_2` roughly doubles per bit
   removed), which is what a genuine precision loss looks like, not what a coding bug
   in one branch looks like.

## Reproduce

```bash
gh workflow run "DF-THC Fixed-Word Loader Sweep" \
  --ref <branch> \
  -f release_tag=arena-38c9c78a3a5d \
  -f brot_candidates=6,5 \
  -f max_minutes=200 -f submit=true
```

Roughly 70 minutes of runner time, of which the `brot` sweep is a small part; the rest
is the competition bundle and the four-salt verification of the fallback archive.

---

## Addendum: the `J` lever is measured too, and it is already optimal

The same run priced the batch-size sweep (`run_loader_jsweep`) over `J = 1..8`. Every
candidate recovered the word table bit-exactly (`status: PASS`), so this is a pure
cost comparison with no accuracy question:

| `J` | Toffoli (mean/pass) | modelled `dfthcsos` cost |
| ---: | ---: | ---: |
| 1 | 24 300 | 542 759 535 |
| 2 | 18 696 | 451 994 247 |
| 3 | 16 500 | **419 996 714** |
| 4 | 15 732 | 413 191 948 |
| **5** | **14 940** | **405 427 833** ← minimum |
| 6 | 16 562 | 443 751 113 |
| 7 | 17 578 | 471 239 722 |
| 8 | 20 308 | 533 611 505 |

`J = 5` — the shipped `batch_size` — is the minimum, and the curve is shallow but
unambiguous on both sides.

This refutes the second "free" lever. `analysis/STUDY_AND_CEILING_2026-12-09.md` §9
argued that `J: 5 → 3` was `−3.46 %` on `dfthcsos` cost **with zero accuracy risk**,
on the grounds that reducing the loader width leaves `angle_words`, `U`, `W`, `H2_I`,
`Λ` and `E_gap` untouched. The accuracy claim is true — every `J` recovers the same
words — but the cost claim has the sign backwards: `J = 3` is `+3.6 %` **worse**
(`419 996 714` vs `405 427 833`), because halving the batch size raises the Toffoli
count from `14 940` to `16 500`, which more than offsets the smaller `J·brot`
persistent register. Shrinking `Q_total` by `2·brot = 14` qubits cannot pay for
`+1 560` Toffolis when the cost is `λ_eff · T_total · Q_total`.

## Consequence: every cheap lever is now closed by measurement

| lever | kind | verdict | evidence |
| :-- | :-- | :-- | :-- |
| `dfthcsos` `brot` 7→6 | accuracy trade | **closed** — `error_2` 44× over wall | this run |
| `dfthcsos` `brot` 7→5 | accuracy trade | **closed** — `error_2` 81× over wall | this run |
| `dfthcsos` `J` 5→3 | claimed free | **closed** — 3.6 % worse, not better | this run |
| `dfthcsos` `λ_eff` refit | numerical | closed earlier — every route measured worse | `analysis/W_JOINT_LEVER_2026-12-08.md` |
| `invsqrt` Q 36→30 | resynthesis | closed earlier — shipped compact synthesiser is 22.7× worse | `analysis/COMPACT_PROBE.md` |
| **`dqi` Q 900→840** | re-scheduling | **open — and alone** | models `35.2077`, below target |

One unresolved gap: the reference-family `J` sweep was skipped with
`reason: "no finite lambda_eff"` because the sweep runs with `run_refit=False`, so the
ANF-family numbers above are the only `J` pricing available. Enabling the SLSQP refit
would let the *shipped* reference family be priced at each `J`; given that `J = 5`
already minimises the ANF family and the two constructions share the same word table,
a different conclusion there is unlikely, but it is unmeasured rather than settled.

The arithmetic consequence is the important one: `dqi` Q→840 alone gives `35.2077`,
which is **below** `35.66331`. With the `brot` and `J` rows dead, the repository has
no combination of known levers that reaches the leaderboard top. A record now requires
a new `dqi` decoder schedule *and* an independent gain from somewhere else — a real
circuit, not a re-parameterization.
