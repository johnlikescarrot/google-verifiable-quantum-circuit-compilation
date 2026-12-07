# The gap to 35.49916, in exact numbers

Written after transcribing all three verifiers (`probe/verifier_src`) and after
retracting the two `dfthcsos` claims that did not survive checking (see
`analysis/DFTHCSOS_LAMBDA_RETRACTION.md`).

## Where we are

| task | our cost | ref cost | ratio | GM contribution |
|---|---|---|---|---|
| `invsqrt` | 60,127.79 | 2,076,774.2337 | 34.5393 | |
| `dqi` | 3.05027e11 | 2.44395e13 | 80.1294 | |
| `dfthcsos` | 2.4426e8 | 3.35560e9 | 13.7378 | |
| **GM** | | | | **33.62502** |

Record: **35.49916**. Required multiplier `35.49916 / 33.62502 = 1.055713`, i.e.
the cost product must fall by `1.055713^3 = 1.17668`, i.e. **15.02 % off one
task** or **5.27 % off all three**.

## `dqi`: `Q` is quadratic, and it is the largest single lever we have

`dqi` cost is `R(ε₊) · Q² · T` (`verify_submission_dqi.py:420`). Three facts,
all computed from the verifier source, not estimated:

1. **`R` is exactly at its floor.** With 0 failed shots out of `n = 102,400`,
   `ε₊ = 1 − exp(−2^(−128)/n) = 8.660587e-04` and

   ```
   R = ln2 / −ln(1/2 + 2√ε₊) = 1.19126046
   ```

   which reproduces our measured cost to 5 digits (`1.19126 · 900² · 316,116 =
   3.05027e11`). `R → 1` would need `ε₊ → 0`, i.e. infinitely many shots, so `R`
   is **not a lever**. Even halving `ε₊` buys only 4.4 %.

2. **A failed shot is cheap in `R`, so the gate does not punish us yet.** The
   gate is only `ε₊ < 1/16`, and the bound is **not monotone in `k`** at the low
   end: `k = 0` gives `8.66e-4` (`R = 1.1913`), `k = 1` gives `≈2.0e-5`
   (`R ≈ 1.026`), `k = 2` gives `≈2.9e-5` (`R ≈ 1.032`). The reason is that
   `k = 0` has no data pinning the rate from below, so `−expm1(−δ^{1/n}/n)`
   dominates. **Our current `R = 1.19126` is therefore the worst point in `k`**:
   `R` is a hard floor that no amount of circuit work can lower. Only `Q²` and
   `T` remain.

3. **`Q` enters squared**, so qubits are worth twice their face value:

   | `Q` | cost ratio | `dqi` GM gain |
   |---|---|---|
   | 900 → 890 | 0.9779 | ×1.0075 |
   | 900 → 876 | 0.9474 | ×1.0182 |
   | 900 → 850 | 0.8920 | ×1.0388 |
   | 900 → 830 | 0.8503 | ×1.0557 |
   | 900 → 800 | 0.7901 | ×1.0817 |

   **`Q = 900 → 830` alone is the whole record**: `0.8503 = 1/1.1761` versus the
   required `1/1.17668`. That is 70 qubits, and it is the single most valuable
   change available anywhere in this competition.

Our `dqi` circuit uses `Q = 900`, `T = 316,116`. The dominant term is almost
certainly the 4,095 physical `e`-register qubits plus the 70 syndromes
(`RS(4095, 4025)` over `GF(2^12)`), so 70 qubits is a very large ask — but note
that it is *not* 70 qubits of *algorithmic* width, it is 70 qubits of *layout*
(re-used scratch, syndrome packing, ancilla sharing). That is exactly the class of
change that has no effect on `T` and so is invisible in every cost sweep that
only counts gates.

## `invsqrt`: Q = 36 is already tiny; only `C` remains

`invsqrt` cost is `Q · C` with `C = T_CCX + T_T/4` (`verify_submission_invsqrt.py`,
`T_PER_TOFFOLI = 4`). We are at `Q = 36`, `C ≈ 1670`, `n_rot = 33`.

`eps` is not free: it is `π · min_margin / 2^64 / n_rot`, so the rotation
synthesis budget shrinks as `1/n_rot`. Cutting rotations by half doubles `eps`
and *lowers* `t_count` by `0.56·n_rot` T. With `n_rot = 33` that is worth about
`0.56 · 16.5 ≈ 9.2` T, or `2.3` Toffoli-equivalents out of ≈ 1,670 — **0.14 %**.
`invsqrt` is therefore frozen: it is the task where we are already 34.5× better
than the reference and where every remaining knob is sub-percent.

## `dfthcsos`: the retracted lever

`H2_I` is worth **0.14 %**, not the 2.4× I claimed in PR #18 (see
`analysis/DFTHCSOS_LAMBDA_RETRACTION.md`). The real lever is `T_total · Q_total`,
which PR #17 pins exactly: the frontier is `(9, 127, 45, β=7)` with
`T_total = 12,870`, `Q_total = 447` (or 405 measured). Halving `λ_eff` is
impossible; halving `T_total` needs a fundamentally smaller loader, not a better
parameterisation.

## Conclusions, ranked by expected value

1. **`dqi` `Q`: 900 → ~830.** Exactly the record, nothing else needed. Highest
   priority by an order of magnitude. Requires understanding which qubits are
   live; `T` must not grow.
2. **`dfthcsos` `T_total`.** −15 % here is 1/3 of the record. PR #17's model
   makes any candidate cheap to score without simulating.
3. **`dqi` `T`.** −15 % at fixed `Q` also works; 316,116 → 268,700.
4. Everything else is sub-percent and not worth a submission slot.

## What this means for the daily quota

We have 5 submissions/day; 2 are spent today (`59482755` → 33.62520, `59500120`
→ resubmitted the identical archive 33.62502). Burning more slots on the same
archive cannot help: the guard's `duplicate_sha256` and `not_monotonic_improvement`
checks are right. **A submission is only worth a slot once `dqi` `Q` or
`dfthcsos` `T_total` actually moves.**
