# State

Updated: 2026-12-04 16:00 UTC (session 1)

## Headline

* **Verified submission in hand: GEOMEAN 32.85306, all three tasks PASS with the
  official verifiers** (`reports/gen_verify.json`, run by GitHub Actions on
  CPython 3.13 + official `kickmix.so`).
* Built **from source** by the public Apache-2.0 generator kit
  (tonylica 32.85306), byte-identical on all 18 members
  (`reports/gen_hashes.json` = ALL MATCH). This is a reproducible, licensed
  portfolio, not a copy of someone's zip.
* Target is **> 35.26648** (current LB #1). Gap = 7.3% in score.

## The score, decomposed (official verifiers, empty salt)

| task | cost | reference | ratio |
|---|---:|---:|---:|
| invsqrt | 61,696.23146663024 | 2,076,774.233715282 | **33.661282** |
| dqi | 305,041,647,011.3978 | 24,439,463,583,672.93 | **80.118449** |
| dfthcsos | 255,214,794.2056 | 3,355,599,588.3155365 | **13.148139** |
| **geomean** | | | **32.85306** |

Details worth keeping:
* invsqrt: Q 39, mean Toffolis 1,339.875, 33 rotations (eps 1.24e-13), T 1,
  worst error/tolerance **0.99982** (nothing left in the phase budget).
* dqi: Q 900, mean Toffolis 316,131.2216, R(eps+)=1.19126 (0 failures on
  salt ''), 69.8 M instructions.
* dfthcsos: brot 7, 405 qubits, 13,430 Toffolis, lambda_eff 46.9218,
  error_2 = 20.000 mHa (numerically dead on the 20 mHa gate),
  E_gap 3.914898003 (just above the 3.914898 floor), Lambda 283.1.

## Public frontier (what the leaders are at)

From public notebooks (2026-12-04) and repo records:

| task | best public member | cost | ratio | delta needed from ours |
|---|---|---:|---:|---:|
| invsqrt | `19ac00a3` (36 Q) | ~60,128 | 34.54 | +2.6% |
| dqi | `3fb3bafb` (900 Q) | 3.05028e11 | 80.12 | ~0 (we equal it) |
| chemistry | `f5edd890` loaders + `27ee56ef` weights | ~2.4827e8 | 13.51 | +2.7% |
| 33.62344 set together | | | | 33.62 |

So the top-public set is only 2.3% above our verified 32.853; the LB #1 at
35.26648 is ~7.3% above. Chemistry (T*Q) and invsqrt (Q*C) are where the
remaining public gains are; dqi is saturated at 80.1 and only moves with a
lower-rank GF(2^12) multiplier or a narrower decoder.

## Next actions

1. assemble the 33.62344-era public set as a second portfolio (invsqrt
   `19ac00a3`, dqi `3fb3bafb`, chemistry `f5edd890`+`27ee56ef`) — needs those
   circuit files, which are only published inside Kaggle notebook outputs.
2. mine the 15 vendored public generator kits for a cheaper chemistry loader /
   invsqrt table (our own knobs: brot, (R,B,C), loader chain, weight refit).
3. keep every result committed here with the exact verifier JSON.
