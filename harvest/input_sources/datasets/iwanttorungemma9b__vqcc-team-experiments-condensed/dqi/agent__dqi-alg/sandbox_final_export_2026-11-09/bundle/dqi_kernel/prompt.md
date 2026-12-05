# Mission: a cheaper polynomial-conversion kernel for a Reed-Solomon DQI decoder

You are working alone on one self-contained problem in reversible finite-field arithmetic. Local gate edits have stopped
helping here; what is needed is a better algorithm. A pricing table alone is not a result: the aim is a kernel that runs and passes.

Work in the directory containing this file. Inputs are in `bundle/` (read-only). Everything you create goes in `out/`.

## 1. The problem

Over GF(2^12) (`km.GF2Field(12)`, modulus 0x1053, polynomial basis, little-endian bits), with `d = 35`:

- `A[0..34]` and `B[0..34]` are quantum registers of 12 qubits each, 840 qubits in total.
- `B` is monic of degree 35; `B[35] = 1` is implicit.

Build a [kickmix](https://pypi.org/project/kickmix/) circuit for both directions of this map:

    forward:  A -> C   where   C * B' == A (mod B)      B restored
    reverse:  C -> A   where   A == C * B' (mod B)      B restored

Every other qubit must return to |0>, and the sign must not change, for every measurement outcome. Here `B'` is the formal
derivative. Measurement-based uncomputation (`HMR`, `R`) and classically conditioned gates are allowed, as long as the map and
the sign come out right for every outcome. `bundle/tools/convert_harness.py` is the exact test, including the sign.

**Why it exists.** It sits inside the decoder circuit defined by `bundle/verifiers/dqi/verify_submission_dqi.py`. At a root `beta`
of the error locator `B`, `C(beta) = A(beta) / B'(beta)`, which is the Forney error value. Once the error values are coefficients of
a polynomial `C`, a scan over all 4,095 field points can evaluate `C` using only CNOTs, and the required phase needs no division
per point. Then the kernel runs backwards to restore the data.

The three sections together are 42% of all non-Clifford gates in the decoder:

| Section | Toffoli-like gates | Note |
|---|---|---|
| Forward conversion | 60,687 | Best known circuit, degree gaps handled |
| Scan | 44,275 | 4,025 points x 11-AND zero test |
| Reverse conversion | 62,558 | Best known circuit, degree gaps handled |
| **Total** | **167,520** | Out of about 394,700 for the whole decoder |

## 2. Targets

The decoder's cost is `R * Q^2 * T`. `Q` is 892 (840 data + 52 work qubits) and `T` is the mean Toffoli-like count per shot.

The conversion budget is **forward + reverse = 123,245**, using at most **52 work qubits**. Only a design that also handles rare inputs
(below) competes with this number.

| Result | Forward + reverse | Saving | Meaning |
|---|---|---|---|
| Any gain | <= 121,000 | >= 2,245 | Useful; report it at once and keep going |
| Strong | <= 108,000 | >= 15,245 | A real algorithmic win |
| **Goal** | **<= 90,000** | **>= 33,245** | Enough on its own to reach the overall project target |

Replacing or fusing the scan is in scope. A different design for the whole 167,520 block counts by the same saving.

Exchange rates: 1% of cost is about 3,944 T. Every qubit above 52 costs about 887 T, because `Q` enters squared. Going below 52 gives
nothing unless the rest of the decoder shrinks too, so treat 52 as a free budget. The plain kernel below uses only 26.

**Rare inputs.** The decoder is scored on sampled shots, and each failed shot among 102,400 raises the cost by about 0.46% (about 1,800 T).
So a true failure rate at or below 1e-6 per shot is effectively free, and anything above about 1e-5 has to pay for itself. A failure
rate must be a real property of the kernel, derived and measured over the input distribution. Never tune a design to particular seeds.

## 3. What is in the bundle

**Test harness.** `python bundle/tools/convert_harness.py --stock` measures the public kernel. Your kernel is a module defining
`convert(builder, A, B, field, reverse=False)`; run it with `--candidate FILE --d D --w W --shots N`. Use it at small sizes as well as
at `d=35, w=12`. It tests random split square-free `B` in both directions, then a forward+reverse round trip on arbitrary `B`.

**Plain public kernel**, measured here with that harness (`bundle/public_source/.../playbook/kit/decoder/exp/convert/convert.py`):

- 58,737 Toffoli-like gates in each direction (117,474 in total), Q = 866, 26 work qubits.
- Over 8,192 shots: 37 forward and 30 reverse value failures (0.45% and 0.37%), no dirty-qubit or sign failures. The round trip passed 8,192/8,192
  on arbitrary `B`. **So `--stock` prints FAIL, and that is expected.** It does not handle Euclid degree gaps, as its docstring says. Handling them is
  what the production circuits pay for, and an algorithm that has no such exceptional cases would save that cost as well.
- Method: even/odd split of `B`, coefficient square roots (Clifford), a guarded half-degree Bezout solve with payloads, then a Hankel map.

**Official verifier and reference circuit** in `bundle/verifiers/dqi/`. Both accept reduced sizes, which run in seconds.

**Public decoder sources** in `bundle/public_source/lean_v3_source/` (full builder, credits in `CREDITS.md` and `parent/`) and
`bundle/public_source/narrow_877q/` (read `DQI_NOTICE.md`). `README.md` in the first explains the rebuild. The scan is `exp/scan/scan.py` next to the
convert folder. Check there how low-weight inputs are padded so that your rare-input analysis covers the real distribution of `B`.

**Facts for pricing.**

- Any GF(2)-linear map with fixed coefficients is free (CNOTs only): multiplying by a constant, Frobenius and its inverse, basis changes,
  evaluation at fixed points and interpolation from fixed points.
- A product of two quantum GF(2^12) words costs 42 Toffoli-like gates. Out-of-place inversion costs about 200.
- Uncomputing an AND by measurement is free in Toffolis.
- `B'` contains only even powers in characteristic 2, so `B' = S^2` for a polynomial `S` whose coefficients are linear in those of `B`.

## 4. What has already been tried

Do not repeat these without a concrete reason why your version differs. Prices are T counts at `d=35, w=12`, and most are paper estimates.

| Route | Best price | Why it was rejected |
|---|---|---|
| Direct Forney division at every point | 350,175 | Far over budget |
| Trace-splitting root finding | about 803,000 | Far over budget |
| Gao decoding, half-GCD or EEA variants | no gain | Overlap the existing solver |
| Dense 18 x 18 linear solve | 120,204 | Also needs 3,888 qubits |
| Fast Toeplitz or Pade solvers | no gain | They reduce to the same Euclid recurrence |
| Reverse by Horner, quotient-ring operator, or even/odd split | 74,970 to 76,440 | Above budget, and need a separate 35-word accumulator |
| Reverse by evaluation/interpolation plus long division | 52,794 | Needs a 67-word accumulator with the inputs live |
| Inverse of `B'` by quotient-ring powering | 230,916 | Above budget |
| Complementary-factor identity `(x^4096-x)/B` | about 5.8M | Dynamic quotient of degree 4,061 |
| Root-by-root Lagrange fused with the scan | 5.85M | Every point is coherent; also 35 extra words |
| Reverse by measurement, keeping the source polynomial | about 372,500 equivalent | 35 extra words of width |
| Split `B' = S^2` with `H = A/S` | about 350,000 | Reintroduces a division at each point |
| Continued-fraction Wronskian shortcut | no gain | Still needs a dynamic reciprocal |
| Published constant-space modular products (Dumas-Grenet 2024) | no direct use | The accumulator must differ from the source operands |
| Sharing AND gates across scan points | none | All 44,275 products are distinct |
| Gate-level peephole, window and tensor-rank scans of this kernel | saturated | Exact negatives; do not rerun |

**The most promising unresolved route.** Evaluation/interpolation products plus a fixed-unit Newton reciprocal of the reversed `B` compute `C * B' mod B` in
475 field products (19,950 T), or about 39,900 T with clean compute-copy-uncompute. That is 22,658 T below today's reverse conversion, but as written it needs a
34-word reciprocal, large product arrays and a separate 35-word output, against the 4 spare words (52 qubits) available. Two exact partial results exist:

1. The quotient-high coefficients can alias the `C` bank (272 products to form them, then a 561-product triangular reciprocal convolution). The final
   remainder still needs information held in both `C` and the quotient.
2. With `F = t^35 B(1/t)`, `H = F + tF'` and `u = F/H`, one has `A_rev = (floor(Q_rev * u / t^34) + c_0) * H mod t^35`. The final multiply by the sparse even `H`
   is an in-place triangular map (289 products), but the Hankel step and the construction of `u` have no in-place schedule yet.

## 5. Directions that look underexplored (hypotheses, not findings)

Use your own judgment. These are starting points only.

1. **An in-place schedule for the fast reverse map**, within 52 work qubits. The binding constraint is storage, not multiplications.
2. **Trade storage for fixed-point evaluation.** Fixed evaluation and interpolation are free, so registers can move between coefficient and value form at no T cost
   at any moment. Look for a schedule that exploits this to avoid holding products.
3. **An algorithm with no exceptional branches.** Euclid has degree gaps at about 0.4% per shot, and guarding them costs both Toffolis and qubits. Newton iteration
   or a fixed-structure solve has none, if it can be made to fit.
4. **Different forward and reverse algorithms.** The two directions are not equally hard: reverse only multiplies, forward divides. A kernel does not need
   to be its own mirror image, provided the two are exact inverses on the inputs that matter.
5. **Use that `B` splits.** Every valid `B` divides `x^4095 - 1`, with distinct roots. Generic polynomial algorithms ignore this.
6. **Change what the scan reads.** Any representation in which the error value at each root is a fixed linear function of the registers, updated with Cliffords from
   point to point, is acceptable. It need not be the polynomial `C`.
7. **Fuse with a neighbouring section.** Reverse conversion exists only to restore `A` for the next stage of the decoder. If that stage could consume `C`, or some
   other form, directly, part of the map would disappear. This needs reading the full decoder source.

## 6. How to work

1. **Set up and reproduce first.** Python 3.13 is known to work: `pip install kickmix==1.0.0 numpy scipy numba`. Then run

       python bundle/tools/convert_harness.py --stock --shots 8192 --seed 11

   and expect the numbers in section 3. Then check the official tools at a reduced size (a few seconds; run from `bundle/verifiers`):

       python dqi/dqi_reference_circuit.py /tmp/ref63.kmb --m 63 --n 10 --degree 6
       python dqi/verify_submission_dqi.py /tmp/ref63.kmb --m 63 --n 10 --degree 6 --r 28 --salt repro

   Record both as the first entries of `out/REPORT.md`.
2. **Do the algebra and the storage ledger before coding.** For each design, write the exact identity, and step by step what is held in which words, the peak work
   qubits and the Toffoli count. Storage is what has blocked every prior route, so a design without a storage ledger is not yet a design.
3. **Screen on small parameters.** Write generators parameterised by `(d, w)`. Build and pass the harness at, for example, `(5,6)`, `(10,8)`, `(18,10)`, then `(35,12)`. Compare
   measured counts with your ledger. Build at least three structurally different designs before concluding that a family fails.
4. **Handle rare inputs.** Derive the failure rate over the real distribution of `B`, confirm it by simulation, and include guards in the price.
5. **Full-size checks.** At `(35,12)`: at least 8,192 shots on at least 4 seeds, with zero dirty and sign failures.
6. **Optional, strongly valued: integrate.** Replace the conversion in the public decoder (`README.md` in `lean_v3_source`; the rebuild took about 10 minutes here) and run the official
   verifier at full size: `python dqi/verify_submission_dqi.py FILE --salt S --max-workers 2`. That takes about 2 to 3 minutes on 4 cores. Each worker needs about 6 GB of RAM.
   The public build is an older generation (about 459k T), so report the saving in the conversion sections as well as the total.

Keep `out/REPORT.md`, `out/EXPERIMENT_LOG.md` and `out/STATE.md` current after every result, because your session may be cut off without warning.

## 7. Rules

- Never modify the verifier, the harness or anything in `bundle/`. To test extra properties, write your own checks in `out/`.
- Never exploit a verifier weakness, and do not search for variants that merely pass a particular seed. If you find a weakness, report it and do not use it.
- Label every claim as `official-verify`, `harness` (measured here), `exact-proof`, or `paper estimate`, and never present an estimate as a result.
- Do not submit to Kaggle or touch any account. The person who launched you handles submissions.
- **Keep this work private.** Do not push the bundle, this prompt or your results to a public repository or any public location. The bundle holds public source whose upstream licence
  terms vary, and it may be used here for private research only. Keep all credits and notices with any code you derive from it.
- If this machine is shared: do not read `~/.ssh`, `~/.kaggle`, `~/.config`, `~/.codex`, `~/.modal.toml` or any directory named `.secrets`. Do not print or copy credentials. Do not delete
  anything outside `out/`.

## 8. Deliverables

`out/REPORT.md`, newest status first. Its first line must always be exactly one of:

    CANDIDATE READY: out/candidates/<name>/kernel.py forward+reverse <T> work_qubits <W> failure_per_shot <f>
    NO CANDIDATE YET: <one sentence on the current best design and its priced or measured cost>

Below that: claims with their evidence labels, what failed and why, and the next step.

`out/candidates/<name>/` for each candidate that passes section 6 step 5: `kernel.py` and its generator, the harness JSON for each seed, the failure-rate derivation, and a short design note
with the storage ledger and credits. Never overwrite a saved candidate.

`out/EXPERIMENT_LOG.md`: timestamped hypotheses, ledgers, measured counts, failures and run times.

## 9. Stop conditions

Stop only when one of these holds:

- A candidate with forward + reverse at or below 90,000 passes section 6 step 5.
- You have run out of budget or quota. Leave `out/STATE.md` current so that someone else can continue from it.
- You have **built and measured** at least three structurally different kernels with the harness, at least one of them at `d >= 18`, and can show from those measurements why none can reach the "any gain" row.
  A table of estimated prices does not meet this condition. Section 4 already contains that table.

If you beat 121,000 by any margin, update the report at once and keep working toward the goal.
