# Optimized submissions — three kickmix benchmarks

Layout mirrors `sample_submission/`: `invsqrt.kmb`, `dqi.kmb`, and
`dfthcsos/` (`angle_k_0..6.kmb` + `submission.npz`).

Scores below are from the unchanged verifiers in `verifiers/`
(lower is better). Baselines are the shipped `sample_submission/` circuits.

| Benchmark | Baseline score | This submission | Change | Verification |
|---|---:|---:|---:|---|
| I. invsqrt (`beta/sqrt(x)` phase) | 2,076,774.23 | 684,969.09 | −67.0% | Official verifier, 8 shots/x: 25,067,616 shots, salt `final-v2-8shot`, PASS (also PASS at 1 shot/x, salt `test-v2-3`, identical circuit hash); worst error 0.661× tolerance |
| II. DQI RS syndrome decoder | 24,439,463,583,672.93 | 17,673,729,048,937.30 | −27.7% | Official verifier, full 102,400 shots, salt `dqi-v6-full`: 0 value errors, 0 phase errors (second salt at 10,240 shots and adversarial max-weight full-size shots also PASS, 0 errors) |
| III. DFTHC-SOS FeMoCo block encoding | 3,355,599,588.32 | 2,309,230,123.93 | −31.2% | Official verifier, fresh salt `final-fresh-check`: PASS, 254,464 address-shots |

## Methods

### I. invsqrt — `work/build_invsqrt2.py`
Direct piecewise-cubic evaluation of `1/sqrt(M)` (no Newton iteration),
inspired by the semi-log table + product-decode lookup ideas in the
public portfolio notebooks:
- `M in [1, 4)` is split into 128 semi-log intervals (64 per octave).
  Per interval, `y = c0 - c1 d + c2 d^2 - c3 d^3` with `d = M - base`,
  coefficients fitted by reweighted NNLS. Coefficient load is a
  Clifford XOR (Möbius) network over the monomials of the 7 case bits
  (6 muxed mantissa bits + the octave bit), with a shared AND ladder
  for size-2 monomials.
- Mixed-precision Horner: register widths `(c0/y, c1, c2, c3)` =
  (29, 23, 18, 12); early-step errors are damped by powers of
  `d <= 1/16`. The 10 thermometer normalization flags are compressed
  to a 4-bit binary `s` (Clifford parities + comparators) before the
  Horner peak, and de-normalization is a binary barrel shift
  (stages 1, 2, 4, 8) instead of 10 unary rotates.
- Exhaustive classical model (`work/model_direct.py`) over all
  3,133,452 inputs: max relative error 2^-24.60 against the 2^-24
  tolerance. Final circuit: 171 qubits (baseline 260), 3,757 Toffolis
  (baseline 7,735), worst simulated error/tolerance 0.661.
- The previous Newton–Raphson design (240 qubits, 7,422 Toffolis,
  score 1,840,306.98) is retained in `work/build_invsqrt.py`.

### II. DQI — `work/build_dqi.py`, `work/gf_inv12.py`
Reference Proos–Zalka EEA decoder with the GF(2^12) inverse replaced by
a composite-field inverse:
- GF(2^12) is viewed as GF(2^6)[y]/(y^2 + y + nu), `nu = 32` (trace 1).
  Inverse of `b + a*y` is `d + c*y` with
  `Delta = nu*a^2 + a*b + b^2` (the norm), `d = (a+b)/Delta`,
  `c = a/Delta`; 0 maps to 0, matching kickmix's convention.
  Basis changes are GF(2)-linear (Clifford) networks; the scaffolding
  `del` path uses only `del_*` primitives and Clifford gates, so it is
  Toffoli-free.
- Forward cost 79 Toffoli-like gates (v1: 126) vs 315 for the built-in
  Itoh–Tsujii inverse. Used in the Chien/Forney loop (4,095x) and in the
  EEA quotient division (888x, reimplemented as inverse + multiply).
- Refinements adapting the measurement-cleanup / shared-product ideas
  of the public portfolio notebooks to this decoder:
  the GF(2^6) sub-inverse is itself a GF((2^3)^2) tower (`init_inv6`);
  generated bilinear multiplies throughout (`work/gf_mul12.py`:
  GF(2^12) in 54 products, GF(2^6) in 18, GF(2^3) in 6 via a
  Chudnovsky evaluation, erased with the Toffoli-free `del_gf2_mul`
  where a pair is needed); the EEA sweep and quotient products use
  the controlled 66-Toffoli form; tower basis changes in the inverses
  are applied in place (Clifford CNOT/SWAP networks) to cut peak
  qubits; the Chien sigma zero-test is an 11-Toffoli AND tree erased
  measurement-style instead of two 12-Toffoli `flip_if_equal` passes;
  and the EEA degree counters use `m.bit_length()` bits.
- Verified exhaustively at the primitive level (all 4,096 field
  elements: value, cleanliness, and phase; `work/test_gf_primitives.py`),
  then with the official verifier at (m=63, n=10), (m=255, n=20), and
  the full (m=4095, n=70) instance, plus adversarial max-weight shots
  at full size. Final circuit: 1,884 qubits, 4,179,942 Toffolis
  (baseline 5,725,461; v1 submission 4,783,674).

### III. DFTHC-SOS — `experiments/coordinator_verified/merged_C28_b10_30/`
Frozen result of the chemistry optimization documented in
`experiments/coordinator_verified/merged_C28_b10_30/BEST.md`
(canonical digest
`7b79a311bfb66d9e9573cb8b12023ad1b852ed07ae7dae75f79037fde98171ea`):
R=65, B=60, C=28, brot=10, J=11, K=7; whitened coefficient fits with
coupled integer angle moves, C28 copy compression, exact coefficient-copy
rotations, and a high-bit Möbius/ANF QROM with merged measurement-phase
cleanup. error_1 = 12.94 mHa, error_2 = 19.31 mHa (gates: 20 mHa).

## Reproduction

```bash
# invsqrt (build + test); python 3.13 with kickmix on PYTHONPATH
./work/py.sh work/build_invsqrt2.py
./work/py.sh verifiers/invsqrt/verify_submission_invsqrt.py submission/invsqrt.kmb --shots-per-x 8 --batch-size 84 --salt final-v2-8shot

# DQI (build + verify)
./work/py.sh -c "import sys; sys.path.insert(0,'work'); sys.path.insert(0,'verifiers'); from build_dqi import build_reference_circuit; build_reference_circuit(4095, 70, 12).to_file('submission/dqi.kmb', format='kmb')"
./work/py.sh verifiers/dqi/verify_submission_dqi.py submission/dqi.kmb

# DFTHC-SOS
./work/py.sh verifiers/dfthcsos/verify.py submission/dfthcsos
```

Raw verifier outputs: `work/inv_verify_v2.json` (invsqrt 8-shot run;
the earlier 64-shot run of the superseded circuit is in
`work/inv_verify_full.json`), `work/dqi_verify_full.json`,
`work/dfthc_verify.json`.
