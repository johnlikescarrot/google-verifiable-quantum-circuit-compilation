<!-- Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research. -->

# Design 60 Cumulative Whole-Decoder Upgrade (`V12 + D42 + D50 + D53 + D56 + D60`, `--pivots 3`)

## 1. Measured Summary (`Q = 890`, `--pivots 3`, `0` `Z_POW`)

| Metric | D56 Baseline (`V12+D42+D50+D53+D56`) | Design 60 (`+D60`) | Exact Delta (`D60 - D56`) | Cumulative vs Stock V12 |
|---|---:|---:|---:|---:|
| Converter Raw Static `T` (`Q = 890`) | `120,647` `[M]` | **`119,254`** `[M]` | **`-1,393`** `[M]` | `-2,738` `[M]` |
| Converter `finish_v12.py` Post-Pass `T` | `120,551` (`retain = -96`) `[M]` | **`119,118`** (`retain = -136`) `[M]` | **`-1,433`** `[M]` | — |
| Converter Sampled Mean `T` (`473` cases) | `119,997.41` `[M]` | **`118,686.21`** `[M]` | **`-1,311.19`** `[M]` | — |
| Converter Standalone `Q = 877` Raw `T` | — | **`119,265`** (`Q = 877`) `[M]` | — | — |
| Whole-Decoder Raw Static `T` | `367,057` `[M]` | **`365,664`** `[M]` | **`-1,393`** `[M]` | **`-4,117`** `[M]` |
| Whole-Decoder `retain_pass.py` Saving | `-128` `[M]` | **`-168`** `[M]` | **`-40`** `[M]` | — |
| Whole-Decoder `finish_v12.py` Post-Pass `T` | `366,929` `[M]` | **`365,496`** `[M]` | **`-1,433`** `[M]` | **`-3,933`** `[M]` |
| Whole-Decoder `512`-Shot Parity Mean `T` | `366,058.35` `[M]` | **`364,707.18`** (`0` errors) `[M]` | **`-1,351.17`** `[M]` | — |

## 2. Exact Whole-Decoder SHA-256 Receipts (`[M]`, Official `kickmix`)

- **Raw uncompressed `.kmb`** (`796,085,526` bytes, `365,664` static `T`, `Q = 890`):
  `1f0595c55eb54c04dedac8842ae7fa191216471cc8ccc435b01ab85fa372b55a`
- **Deterministic gzip `raw.kmb.gz`** (`127,191,315` bytes):
  `3fb26fa085fc135c9ff6ac546be4ff14dc2fcc7402d2f13042215d51a270624e`
- **Final `finish_v12.py` post-pass `.kmb`** (`796,276,686` bytes, `101,586,733` ops, `97,687` bits, `365,496` static `T`, `Q = 890`):
  `f23f4dccd18bcb619337e104b4c54bfd40b2f68acf6beda467028ed401dd648e`

## 3. Clean-Merge Scope (Exact Replaced V12 Functions — Converter-Only)

`design60_general_gap_converter_upgrade.install(pipeline, key)` replaces **only** these 7 converter targets (zero Key / Source Extraction / CRT / Padding / Scan / Gauge overlap; `56E` `transpose14_core.frame` preserved untouched):
1. `window_forward_retained_flag.emit` (`research/common/dqi_source/src/controller_work/after_v3/blocks/window_forward_retained_flag.py`)
2. `window_transpose_handoff.emit` (`research/common/dqi_source/src/controller_work/after_v3/blocks/window_transpose_handoff.py`)
3. `transpose14_window.{WINDOWS, TRANSPOSE_WINDOWS, emit, Step.shared_source}` (`research/common/dqi_source/src/controller_work/after_v3/k24/v5_transpose14/transpose14_window.py`)
4. `final_window_phase_pair.{TRANSPOSE_WINDOWS, emit}` (`research/width_v5/final_window_phase_pair.py`)
5. `transpose14_core.local` (`research/common/dqi_source/src/controller_work/after_v3/k24/v5_transpose14/transpose14_core.py`)
6. `transpose14_core.scalar_slot` (`research/common/dqi_source/src/controller_work/after_v3/k24/v5_transpose14/transpose14_core.py`)
7. `scalar_tail_phase_three.scalar_slot` (`research/width_v5/scalar_tail_phase_three.py`)

Sub-upgrade breakdown (`-1,393` raw / `-1,433` post-pass static `T` `[M]`):
- **`60A + 60B` (`-702` raw `T` on `n = 17, 14`)**: Split-`Step(2)` single-reciprocal evaluation-basis quotient extraction (`pre_evaluated_F=True` eliminating `8` length-`m` Vandermonde transforms and `4` paired reciprocals across `n = 17, 14`) plus zero-witness `G[-1] == 0` conditional swap (`12` `T` vs `24` `T` per RHS/pass in `window_forward_retained_flag.emit`).
- **`60C` (`-468` raw `T` at `n = 11`)**: Extends the 3-step window schedule from `{17, 14}` to `WINDOWS = {17, 14, 11}`, replacing `6` recursive 1-step frames (`n = 11, 10, 9` forward and closing). Carries the same 24-helper single-pass `WTH` within-window `101` rule at `{11, 9}` (`p = 2^-24 = 5.96e-8`, ~`0.006` shots per `102,400`) that stock V12 applies at `{17, 15}` and `{14, 12}`, while passing 100% of single-drop and cross-window/late double-drop chains (`17->16->14->12`, `14->13->11->9`, `8->6->4`, `5->3->1`, `4->2->0`).
- **`60D` (`-223` raw `T` at `n = 1`)**: Single-reciprocal `beta`-cancellation `scalar_slot` (`1,195` vs `1,418` roundtrip static `T`).
- **Post-pass amplification (`-40` additional `T`)**: `retain_pass.py` holds `168` repeated `CCX` products vs `128` in `D56` (`136` vs `96` in the standalone converter), yielding **`-1,433` net post-pass static `T`** (`366,929 -> 365,496` `[M]`).

## 4. Exact Host Rebuild & Verification Commands (`/usr/bin/python3.13 -B`)

Copy the files in `v12_seven_pivot_upgrade/` into `v12/research/v12_new/`, then from `v12/`:

```bash
# 1. Whole-decoder raw .kmb.gz emission (official kickmix, --pivots 3):
/usr/bin/python3.13 -B research/v12_new/build_v12_d42_d50_d53_d56_d60.py \
    --pivots 3 --out work_d60/raw.kmb.gz --receipt work_d60/receipts/raw.build.json

# 2. Unmodified stock finish_with_checkpoint.py -> finish_v12.py post-pass:
/usr/bin/python3.13 -B research/v12_new/finish_with_checkpoint.py \
    --frozen-root . --raw work_d60/raw.kmb.gz \
    --target work_d60/dqi_v12_d42_d50_d53_d56_d60.kmb \
    --work work_d60 --receipt-dir work_d60/receipts

# 3. Official 102,400-shot verifier:
/usr/bin/python3.13 -B pkg/competition/verifiers/dqi/verify_submission_dqi.py \
    work_d60/dqi_v12_d42_d50_d53_d56_d60.kmb

# 4. Standalone Design 60 component & post-pass suite (473 cases across w=0..35, gaps & X^35+c):
V12_ROOT=/path/to/v12 /usr/bin/python3.13 -B src/check_design60_component.py
```
