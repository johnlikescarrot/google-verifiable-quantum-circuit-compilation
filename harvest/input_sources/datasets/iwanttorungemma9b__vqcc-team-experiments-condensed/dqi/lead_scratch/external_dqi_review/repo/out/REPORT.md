NO CANDIDATE YET: no correct self-contained kernel reaches the 121,000 bar — the stock 117,474 T kernel fails 0.45%/0.37% of forward/reverse shots on Euclid degree gaps, the bundle one-gap repair (171,876 T) still fails ~1.2e-4, and the production look-ahead source (138,227 T) is correct but far above budget; the strongest lead is an exactly verified Hankel factorization that would cost ~20k–30k T per direction but needs ~30 words more than the 4 spare words available.

Status 2026-11-08 17:40 UTC. All work is private and stays in `out/`.

## 1. Reproduction (baseline entries)

| Check | Result | Label |
|---|---|---|
| `convert_harness.py --stock --shots 8192 --seed 11` | forward 58,737 T, reverse 58,737 T, total **117,474 T**, 866 qubits (26 work), Q=866 | harness |
| same, failures | forward 37 value (0.45%), reverse 30 value (0.37%), 0 dirty, 0 phase, 0 modulus; roundtrip_any_B 8192/8192 | harness |
| `dqi_reference_circuit.py --m 63 --n 10 --degree 6` | wrote 93,623 Toffolis, 229 qubits | official |
| `verify_submission_dqi.py ... --r 28 --salt repro` | **status PASS**, value_errors 0, phase_errors 0, empirical_error_rate 0.0 | official-verify |

Artifacts: `out/baselines/stock_d35w12_seed11.json`, `out/baselines/ref63_build.txt`,
`out/baselines/ref63_verify.json`. The stock FAIL is expected and matches section 3
of the mission (it does not handle Euclid degree gaps).

## 2. What was measured (three structurally different kernels, all at d=35, w=12)

| Kernel | forward T | reverse T | total T | work qubits | correct? | Label |
|---|---|---|---|---|---|---|
| stock fixed-generic-chart half-degree Bezout + Hankel | 58,737 | 58,737 | **117,474** | 26 | no: 37/30 value fails in 8,192 | harness |
| bundle one-gap Barnett repair around the above | 85,938 | 85,938 | 171,876 | 45 | no: 1 value fail in 8,192 (seed 11) | harness |
| production look-ahead (`safe_scalar/converter.py` as shipped) | 69,621 | 70,845 | 140,466 | 39 | yes on construction (token-carrying) | harness |
| production look-ahead (`final_decoder/conversion.py` as shipped) | 68,555 | 69,672 | 138,227 | 47 | yes on construction (token-carrying) | harness |

Notes:
- The mission quotes 60,687 + 62,558 = 123,245 for "the production circuits". That is the
  *native-rebuilt* decoder after the six pinned rewrite plans of
  `lean_v3_source/rebuild_native.py`. The source files shipped in the bundle measure
  138,227–140,466 T, so 123,245 cannot be reproduced without doing the rebuild.
- The repair kernel passes 8,192 shots on seeds 3 and 4 and 32,768 shots on seed 101, but
  fails one forward value on seed 11 (`out/analysis/controls/bundle_gap_repair/harness_seed11.json`).
  Its docstring already warns that gaps with f(0)=0 decode incorrectly. It is therefore a
  control, not a candidate; it was moved to `out/analysis/controls/`.
- Both production converters need a classical `phase_token` from a forward run, so they are
  not standalone kernels under the harness contract (the harness builds reverse alone).

Control cost decomposition of the stock kernel (measured, `out/tools/measure.py`):
`bez_solve` 51,135 T (87%), `hankel` 6,174 T, two 17-word triangular products 1,428 T;
exactly 58,737. Primitive costs: GF(12) product `mul_xor`/`mul_xor0` 42 T, out-of-place
inverse 66 T, `HMR`/`del_and`/phase products 0 T, `CCX`/`CCZ` 1 T.

## 3. Two exact structural results (the useful output of this session)

Notation: B monic of degree d (d odd), roots β_i, E(y),O(y) the even/odd coefficient
halves so that `B(x)=E(x²)+x·O(x²)`, and `B'=O(x²)` (characteristic 2). Split
`C(x)=c_e(x²)+x·c_o(x²)`.

**R1. Even/odd product identity (exact-proof; verified on 3 random split B):**
```
C·B' ≡ c_e·O + c_o·E   (mod B)
```
So the product step needs only two half-degree convolutions. Verified in
`out/analysis/evenodd.py` and `out/analysis/verify_hankel_factor.py`.

**R2. Hankel factorization of the whole map (exact-proof; verified on 3 random split B):**
Let M be the 35×35 matrix of `C ↦ C·B' mod B` in the coefficient basis, `Hh_B[i][j]=B_{i+j+1}`
(with B_35=1, zero when i+j+1>35), and `T_p[i][j]=p_{i+j}` where `p_k=Σβ_i^k`. Then
```
M = Hh_B · T_p .
```
`Hh_B` is exactly the matrix computed by the bundle's `hankel`/`tri` primitive in
**147 products = 6,174 T** (measured). `T_p` is a *full* Hankel. The power sums satisfy
`p_0 = d mod 2 = 1`, `p_{2m}=p_m²` (free Frobenius square), and for odd k
`p_k = e_k + Σ_{i=1}^{k-1} e_{k-i} p_i` with `e_j = B[d-j]` (Newton, char 2).
Equivalently `Σ p_k y^k = F'/F` with `F(y)=y^d B(1/y)`.

Derivation of R2: `Hh_B v` is the polynomial part of `B(x)·v(1/x)/x`, and the negative
part of `C·B'/B` is `Σ_k p_k x^{-k-1}·C(x)`, whose coefficients are `(T_p C)_i`; combining
gives `M = Hh_B T_p`. Verified exactly in `out/analysis/verify_hankel_factor.py` (3/3).

## 4. Storage ledger for the promising route (the blocker)

`out/analysis/HANKEL_ROUTE.md` has the full ledger. Summary:

- `Hh_B` needs `q = reversed(B[1:])`, which is a view of the B bank: **0 extra words**.
- `T_p` needs `q = reversed(p[1:])`: **34 words** (or 17 independent odd values, with the
  even values regenerated for free by squaring).
- Both must be live while C (35 words) and B (35 words) are live, because B is unchanged
  input and C is destroyed only at the very end: peak **35+35+34 = 104 words = 1,248 qubits**.
- Budget: 2·d·w = 840 data + 52 work = **74 words = 888 qubits**. Gap: **30 words**.
- B cannot be parked: it is not recoverable from p (the Frobenius twist
  `B_i ↦ B_i²` preserves every p_k, so B→p has a ≥1-dimensional kernel; in fact only the 17
  odd p_k carry information). HMR is X-basis only, so there is no free classical spill.

Paper estimate if the storage gap were closed: `Hh_B` 147 products (measured), `T_p` as one
middle product or two triangular Hankels ≈ 100–300 products, odd power sums ≈ 272 products
naive (fewer with the `tri` recursion) ⇒ roughly **20k–30k T per direction, 40k–60k T total**,
i.e. inside the 90,000 goal. This is a paper estimate, not a result; no circuit was built.

## 5. What failed and why

- **One-gap repair as a candidate:** 171,876 T and still fails 1/8,192. Degree-gap
  statistics over 200,000 random split square-free B (`out/analysis/gap_stats.py`):
  `P(≥1 gap)=0.00403`, `P(≥2 gaps)=1.0e-5`. One gap explains the stock's 0.45%; the residual
  seed-11 failure is a single-gap case repair does not cover (f(0)=0), so repair's true rate
  is ~1e-4, above the ~1e-5 threshold that would pay for itself.
- **Direct schoolbook multiplication** (`C·B'` then monic long division) is 630+561+595 ≈
  1,786 products ≈ 75,000 T per direction, matching the mission's rejected 74,970–76,440 row.
- **Even/odd identity alone does not lower the reduction:** it splits the 630-product
  multiplication into 324+306, but the even lift `G(y) ↦ G(x²) mod B` still costs a
  full-degree triangular reduction; iterating it gives the same 596-product reduction.
- **The map is not itself Hankel/Toeplitz** (`out/analysis/matrix_struct.py`,
  `matrix_inv.py`): only the *factorization* R2 is structured.
- **A 35-coefficient product window needs a third bank.** `convolution_xor`/`tri` cost
  O(N) / O(N log N) products only when the output window is a disjoint register; with two
  banks and 4 words a 35-word window cannot be formed, which is exactly why the stock's
  51,135-T payload recursion exists.

## 6. Next step

The single highest-value move is an in-place schedule for `T_p·C` that never materialises
all 34 power-sum words — for example generating `p_k` by Newton inside the `tri` recursion
on demand, or using `Σ p_k y^k = F'/F` so that `T_p C` becomes a middle product against the
recurrence of `1/F`. That is the only route found here whose arithmetic cost is comfortably
inside the goal; the algebra is settled, the schedule is not. Secondary: rebuild the native
production decoder so its true 123,245 T number is available for comparison.

## 7. Credits / notices

Everything derived here reuses the public `lean_v3_source` decoder primitives
(`exp/arithmetic`, `exp/convert`, `exp/scan`); all upstream authors, credits and licence
notices in `bundle/public_source/lean_v3_source/CREDITS.md` and `parent/` are retained.
`out/tools/loader.py` only adds the harness's own `circ`→`kickmix` shim.
