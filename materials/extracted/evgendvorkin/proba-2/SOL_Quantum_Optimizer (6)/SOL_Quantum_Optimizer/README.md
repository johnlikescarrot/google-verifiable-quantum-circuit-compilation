# SOL Quantum Optimizer

Three complementary research methods for verifiable quantum circuit compilation.

## Constrained Chemistry refit

With the Givens angle table fixed, optimize W and H2_I using analytic derivatives of the effective normalization. The three constraint gradients define a local tangent space; an SVD pseudoinverse projects the descent direction and restores the prescribed interior margins. Candidate weights are evaluated with the official DF-THC physical accuracy functions. Zero and near-zero coefficients remain fixed.

Requirements: Python, NumPy, SciPy, and the competition's original `dfthcsos` verifier package (including its reference integrals and fixed shifts) on `PYTHONPATH`.

```bash
python chemistry_refit.py submission.npz refined.npz --margin 1e-11 --steps 0 1e-8 1e-7 1e-6 1e-5
```

Use the official circuit verifier before accepting any new factorization. The supplied algorithm was exercised on the new ANGLE table with the earlier refit weights, reducing the effective normalization from 46.91426561164975 to 46.91426561154969. This is a small numerical improvement, not a new circuit architecture. The small margins require care across numerical environments.

## GF(2) special-column synthesis research

A bank is assigned a four-bit label. Each label selects affine offsets of the two factors of a product. With four of the five affine basis points fixed, the fifth point can be solved by incremental binary Gaussian elimination. The search combines whole-bank consistency with partial bit constraints. An independent NumPy implementation evaluates all sixteen possible labels for each bank.

The two small benchmark instances are derived from the historical goodpjw2008 V27 loader 14, targeting removal of its second tail product. They are retained to make the search reproducible, not as replacements for the newer V29 circuit. The supplied best states have 112 and 130 mismatched live bits; neither is a valid circuit. Zero mismatch is necessary but would still require emitter and phase verification. The V29 loader itself is goodpjw2008's work.

```bash
# Linux, C++17 compiler
 g++ -O3 -std=c++17 special_group_search.cpp -o group_search
 g++ -O3 -std=c++17 special_group_repair_v2.cpp -o group_repair
 ./group_search angle_benchmarks/special_14_123_6.txt 1000 8714 groups6.txt
 ./group_repair angle_benchmarks/special_14_123_6.txt 100 9414 trial6.txt angle_benchmarks/group_repair2_6.txt
 python special_check.py angle_benchmarks/special_14_123_6.txt:trial6.txt
```

The optimizer is separate from the competition submission and is not run during submission assembly.

## Temporal phase synthesis

See [phase_synthesis/README.md](phase_synthesis/README.md) for the InVSQRT phase optimizer and the reproducible four-to-three T-gate replacement.

## Adaptive Chemistry refit and exact local product factoring

`adaptive_refit.py` extends the constrained refit with sensitivity-scaled projected gradients, backtracking, nonlinear constraint restoration, sign-support preservation and independent evaluation using the official DF-THC physical functions before accepting a move. The baseline is retained if no feasible improvement is found. The current V40 example used `--iterations 1 --step 1e-7 --margin 1e-11`; the accepted step was 3e-7. The official circuit verifier (seed 42, 78,016 shots per candidate) confirmed a cost change from 249037283.64719585 to 249037282.96374077. This is a numerical gain, not a gate reduction. A margin of 1e-11 is very narrow; cross-platform robustness is not established.

```bash
python adaptive_refit.py submission.npz refined.npz --iterations 1 --step 1e-7 --margin 1e-11
python local_products.py
python local_products.py input.kmx optimized.kmx
```

`local_products.py` factors two unconditional CCX operations with a shared control and target into one CCX conjugated by two CX operations, or cancels identical CCX pairs. It only moves across gates with proven read/write commutation and stops at measurements, resets and classical-control boundaries. Exhaustive local Boolean tests and barrier regressions pass. A scan of the current V40 inverse-square-root and all 15 ANGLE loaders returned zero rewrites. This module is not responsible for the current submission improvement. Always run the task-specific official verifier on emitted circuits. The new DQI is not screened by this module in the current experiment.

## Attribution

Original search/refit code developed for evgendvorkin's Quantum Circuit Atlas. The compact-loader mathematical representation and historical benchmark data are based on goodpjw2008's *QCC | Shorter Chemistry Loaders* and maoxin123's loader architecture; chemistry weight lineage includes zhuangbility and earlier public refits. See the original notebooks and their licenses. The official verifier and reference data are supplied by Google Quantum AI and are not included in this package. Upstream data retain their original terms.

## Exact phase-product factoring

`phase_products.py` reduces two unconditional CCZ phase products with two shared controls to one CCZ surrounded by two CNOT gates. It uses only conservative read/write commutation and treats measurement, reset and conditional instructions as barriers. The exhaustive Boolean identity and six regression cases pass; screening the current 36-qubit InVSQRT and fifteen ANGLE loaders yielded no rewrite. DQI was not screened. This module is a research tool, not a claimed new gate saving.

```bash
python phase_products.py
python phase_products.py circuit.kmx candidate.kmx
```

## Circuit lineage

Syed Asad Ali (original generator lines, Apache-2.0; see SYED_ASAD_ALI_NOTICE), maoxin123 (36-qubit inverse square root), konradbhopenottaken / The Loose Goose (six-anchor DQI), Tony Li and Team ThemBones (DQI decoder lineage), goodpjw2008 (V42 chemistry words and loaders), Atakan Aldemir (weight refit lineage), Evgeny Dvorkin (historical phase and DQI rewrites, new adaptive refit). See the companion verification JSON for sources and measured evidence.

## Shared-control CCX fanout factoring

`shared_control.py` implements an exact local identity for CCX gates with the same two controls and distinct targets. It also supports identical stable classical guards. Measurement, classical state changes and condition-stack operations are barriers. The identity passes exhaustive checks on 32 assignments and eight regression cases. A scan of the current inverse square root and fifteen ANGLE loaders found no applicable rewrite; no gate saving is claimed. DQI was not scanned.

```bash
python shared_control.py
python shared_control.py circuit.kmx candidate.kmx
```

The current inverse-square-root circuit uses Deferred Phase-Repair via Clifford Repayment by Elias T.-H. Shieh (b05204047elias) and team, derived from maoxin123 and the original Syed Asad Ali generator lineage. See `CIRCUIT_LINEAGE_NOTICE.txt` and `CIRCUIT_LINEAGE_LICENSE.txt` for the complete upstream attribution and Apache 2.0 license. The current Chemistry coefficients were refined using two accepted adaptive steps with fixed angle words and paired official validation.

## Affine-window CCX / CSWAP resynthesis

`affine_window.py` transports the target direction through an intervening X/CX/SWAP network. It merges common Boolean products up to affine corrections, or resynthesizes same-target rank-two quadratic forms using a single Toffoli. CSWAP is expanded virtually only inside candidate windows; identical stable single-bit guards are supported. Each emitted replacement is checked by exact Boolean ANF equality on arbitrary inputs. Measurement, phase, classical writes and condition-stack boundaries stop the search.

```bash
python affine_window.py
python affine_window.py circuit.kmx candidate.kmx
```

Tests: 1,500 deterministic random windows, 201 accepted test windows, 13,056 exhaustive assignments and four barrier cases. Screening the current inverse-square-root and all fifteen ANGLE loaders examined 3,569 adjacent nonlinear windows and found no saving. No production circuit change is claimed for this module. The current coefficient refit accepted four steps, with paired official chemistry checks at seeds 42 and 777. The stronger coefficient baseline comes from Ozertuu and goodpjw2008 V48; the inverse-square-root circuit remains Elias T.-H. Shieh's earlier verified Deferred Phase-Repair implementation. See V48_SOURCE_NOTICE.txt for the source attribution, and the existing lineage license/notice for the original builder.

## Orthogonal column gauge optimization

`column_gauge.py` generalizes the earlier exploratory two-column gauge search into a reusable CLI. For a concatenated matrix M = [W; H2_I] in each factor group, an orthogonal two-column rotation preserves M M^T, hence the quadratic contractions and the exact-arithmetic Hamiltonian, while changing the sum of squared column L1 norms. All sign breakpoints and stationary candidates in each interval are evaluated. The module checks the Gram residual and includes 100 deterministic tests against a dense angle grid. The emitted NPZ is a candidate: always independently verify it with the original ANGLE loaders and official Chemistry verifier.

```bash
python column_gauge.py input.npz candidate.npz --sweeps 3
```

On the supplied 45-channel Chemistry baseline, 17,820 pair visits (two sweeps) accept 26 rotations, with maximum Gram residual 1.11e-16. The exact source coefficients and gauge candidate both pass official Chemistry checks at seeds 42 and 777, 78,016 shots each. Cost 244298424.4168454 -> 244298424.30497563 at unchanged 405 qubits / 12872 Toffolis. This preserves the source's physical error margins, unlike the slightly cheaper tight-refit alternative. No new gate reduction is attributed to the gauge. Source archive: https://drive.google.com/file/d/1VCZiL-PefwuJf0IK-EZA8HqrXOedlg6V/view ; exact latest upstream publication/individual contributor identity not supplied. Original builder Syed Asad Ali, Apache-2.0 NOTICE retained.
