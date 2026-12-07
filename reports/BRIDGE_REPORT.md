# Evidence bridge report

- Generated: `2026-12-07T14:38:07.310750+00:00`
- Python: `3.13.18 (main, Oct 26 2026, 14:19:33) [GCC 15.2.0]`
- numpy: `2.5.5` / scipy: `1.18.1`
- kickmix module: `None`
- competition download: `{'files': 34, 'ok': True}`

## Competition files

| path | bytes |
| :--- | ---: |
| `kickmix/LICENSE.txt` | 11358 |
| `kickmix/kickmix.so` | 3220392 |
| `sample_submission/dfthcsos/angle_k_0.kmb` | 1671932 |
| `sample_submission/dfthcsos/angle_k_1.kmb` | 1662896 |
| `sample_submission/dfthcsos/angle_k_2.kmb` | 1665821 |
| `sample_submission/dfthcsos/angle_k_3.kmb` | 1666802 |
| `sample_submission/dfthcsos/angle_k_4.kmb` | 1954082 |
| `sample_submission/dfthcsos/angle_k_5.kmb` | 1948583 |
| `sample_submission/dfthcsos/angle_k_6.kmb` | 1947980 |
| `sample_submission/dfthcsos/angle_k_7.kmb` | 1968527 |
| `sample_submission/dfthcsos/angle_k_8.kmb` | 1957124 |
| `sample_submission/dfthcsos/angle_k_9.kmb` | 1953830 |
| `sample_submission/dfthcsos/submission.npz` | 4537436 |
| `sample_submission/dqi.kmb` | 886118180 |
| `sample_submission/invsqrt.kmb` | 579721 |
| `verifiable_circuit_compilation.pdf` | 1092999 |
| `verifiers/LICENSE.txt` | 11358 |
| `verifiers/dfthcsos/FeMoCo76o113e.fcidump` | 128128348 |
| `verifiers/dfthcsos/FeMoCo76o113e.fixed_shifts.npz` | 61028 |
| `verifiers/dfthcsos/SCORING_README.md` | 22477 |
| `verifiers/dfthcsos/__init__.py` | 326 |
| `verifiers/dfthcsos/example_submission/angle_k_reference_circuit.py` | 10258 |
| `verifiers/dfthcsos/scoreinfra/__init__.py` | 280 |
| `verifiers/dfthcsos/scoreinfra/circuits.py` | 24418 |
| `verifiers/dfthcsos/scoreinfra/costs_prepare.py` | 8335 |
| `verifiers/dfthcsos/scoreinfra/dfthc_math.py` | 17608 |
| `verifiers/dfthcsos/scoreinfra/reference.py` | 13180 |
| `verifiers/dfthcsos/verify.py` | 31752 |
| `verifiers/dqi/__init__.py` | 87 |
| `verifiers/dqi/dqi_reference_circuit.py` | 30450 |
| `verifiers/dqi/verify_submission_dqi.py` | 20959 |
| `verifiers/invsqrt/__init__.py` | 84 |
| `verifiers/invsqrt/nr_reference_circuit.py` | 18862 |
| `verifiers/invsqrt/verify_submission_invsqrt.py` | 17210 |

## Copied verifier sources

| path | bytes |
| :--- | ---: |
| `LICENSE.txt` | 11358 |
| `dfthcsos/FeMoCo76o113e.fcidump` | skipped: binary |
| `dfthcsos/FeMoCo76o113e.fixed_shifts.npz` | skipped: binary |
| `dfthcsos/SCORING_README.md` | 22477 |
| `dfthcsos/__init__.py` | 326 |
| `dfthcsos/example_submission/angle_k_reference_circuit.py` | 10258 |
| `dfthcsos/scoreinfra/__init__.py` | 280 |
| `dfthcsos/scoreinfra/circuits.py` | 24418 |
| `dfthcsos/scoreinfra/costs_prepare.py` | 8335 |
| `dfthcsos/scoreinfra/dfthc_math.py` | 17608 |
| `dfthcsos/scoreinfra/reference.py` | 13180 |
| `dfthcsos/verify.py` | 31752 |
| `dqi/__init__.py` | 87 |
| `dqi/dqi_reference_circuit.py` | 30450 |
| `dqi/verify_submission_dqi.py` | 20959 |
| `invsqrt/__init__.py` | 84 |
| `invsqrt/nr_reference_circuit.py` | 18862 |
| `invsqrt/verify_submission_invsqrt.py` | 17210 |

## Verifier CLI help

### `invsqrt`

```text
usage: verify_submission_invsqrt.py [-h] [--format {auto,kmb,kmx}] [--n-p N_P]
                                    [--beta BETA]
                                    [--precision-bits PRECISION_BITS]
                                    [--shots-per-x SHOTS_PER_X] [--eta ETA]
                                    [--width WIDTH] [--max-x MAX_X]
                                    [--system-qubits SYSTEM_QUBITS]
                                    [--salt SALT] [--seed SEED]
                                    [--batch-size BATCH_SIZE]
                                    [--max-workers MAX_WORKERS]
                                    circuit_file

Verifier for Benchmark I: phasing by `beta / sqrt(x)` (arXiv:2308.12352).

A submission is a kickmix circuit implementing, for every `x` in `[1, max_x]`,

    |x>|0...0>  ->  exp(2 pi i beta / sqrt(x)) |x>|0...0>

The benchmark instance has `n_p = 10` bits per momentum component: `x = |nu - nu'|^2` with
`max_x = 3 (2^n_p - 2)^2 = 3,133,452`, `width = 2 n_p + 2 = 22`, and `beta = 1`.

Registers:
    x               `width` qubits, little-endian. Must be restored.
`x` must consist of distinct qubits (not classical bits). All other qubits are scratch and
must return to |0>. No other registers are allowed.

Check: each shot is simulated from a basis state `|x>|0>`. `x` must be restored, scratch must
return to |0>, and the tracked phase `theta` (in turns) must be within
`tol(x) = 2^-24 * beta / sqrt(x)` of `beta / sqrt(x)` (mod 1). Phases are compared in 64-bit
fixed point (units of 2^-64 turns): rounding the tracked phase and the target moves the
pass/fail boundary by less than 2^-63 turns, a negligible fraction of `tol(max_x)` (which must
be at least 2^-48 turns).

Every `x` in `[1, max_x]` is run `shots_per_x` times (64 by default, 200M shots for the
benchmark instance), in passes over `x = 1..max_x`. Repeated shots of each `x` probe the seeded
outcomes of measurement-based uncomputation (`HMR` and `R`). `HMR` and `R` outcomes in
`km.Simulator` are seeded with the SHA-256 of the circuit's `.kmb` binary representation
(merged with `--salt` when given). Shots are simulated across CPU cores in batches of
`batch_size`.

Cost (counted across simulated shots in `km.Simulator`):
    Toffolis     Mean Toffoli-like (`CCX`, `CCZ`, `CSWAP`) gates executed per shot.
    Z_POW        Clifford angles are free, T angles cost 1 T, other angles cost
                 `0.56 log2(1/eps) + 5.3` T each (mixed fallback synthesis,
                 arXiv:2203.10064), with `eps` the synthesis error in operator norm up
                 to global phase. That allows a relative phase error of up to `2 eps`
                 radians per rotation. Synthesis error isn't simulated, so the
                 worst case `n_rot * 2 eps` must fit in the tolerance left over by the
                 simulated error, `2 pi min_x (tol(x) - |error(x)|)` radians. The
                 verifier uses the largest `eps` that fits, split evenly.
    C            Toffolis + T / 4.
    Q            `circuit.num_qubits`.
    score        Q * C.

Usage:
    python invsqrt/verify_submission_invsqrt.py submission.kmb [--shots-per-x N] [--salt STR] [--seed N]

positional arguments:
  circuit_file          Path to a submitted .kmb or .kmx circuit file.

options:
  -h, --help            show this help message and exit
  --format {auto,kmb,kmx}
                        Input circuit file format (default: 'auto', auto-
                        detects .kmb or .kmx).
  --n-p N_P             Bits per momentum component (default: 10).
  --beta BETA           Phase scaling factor beta (default: 1).
  --precision-bits PRECISION_BITS
                        Relative precision bits (default: 24).
  --shots-per-x SHOTS_PER_X
                        Shots per input value x (default: 64).
  --eta ETA             Number of electrons for system size (default: 218).
  --width WIDTH         Register width in bits (default: 2*n_p + 2).
  --max-x MAX_X         Maximum input value (default: 3*(2^n_p - 2)^2).
  --system-qubits SYSTEM_QUBITS
                        Accompanying system qubits (default: 3*eta*n_p).
  --salt SALT           Optional salt merged with circuit_sha256 to derive the
                        initial seed (default: empty).
  --seed SEED           Explicit RNG seed overriding circuit_sha256 and
                        --salt.
  --batch-size BATCH_SIZE
                        Simulator batch size (default: 256).
  --max-workers MAX_WORKERS
                        Maximum worker processes (default: all available CPU
                        cores).

```

### `dqi`

```text
usage: verify_submission_dqi.py [-h] [--format {auto,kmb,kmx}] [--m M] [--n N]
                                [--degree DEGREE] [--r R]
                                [--num-shots NUM_SHOTS]
                                [--batch-size BATCH_SIZE]
                                [--log2-delta LOG2_DELTA] [--salt SALT]
                                [--seed SEED] [--max-workers MAX_WORKERS]
                                circuit_file

Verifier for Benchmark II: DQI Reed-Solomon MBUC syndrome decoder (arXiv:2408.08292, arXiv:2510.10967).

For parameters `(m, n, b)` (`m` codeword positions, `n` syndromes correcting up to
`l = n // 2` errors over `GF(2^b)` using `km.GF2Field(b)` with primitive element
`alpha = km.GF2Field(b).primitive_element`):

Registers (little-endian, width `b`, pairwise disjoint, no other registers allowed):
    S0..S{n-1}  Quantum syndrome registers (`km.q`). Hold `S_i = sum_j e_j alpha^{(i+1) j}`.
    E0..E{m-1}  Classical MBUC outcome registers (`km.b`). Hold `M_0..M_{m-1}` on input.

Contract: on each shot, `S0..S{n-1}` must be restored, all other qubits must return to |0>,
and the global phase must be multiplied by `(-1) ** sum_j popcount(e_j & M_j)`. `Z_POW` gates
are not allowed. With `k = value_errors + phase_errors` failed shots out of `N = num_shots`,
the one-sided Clopper-Pearson upper bound `eps_plus` at confidence `1 - 2^log2_delta`
(default `log2_delta = -128`, i.e. `delta = 2^{-128}`) must satisfy `eps_plus < 1/16`,
and the score is `R(eps_plus) * Q^2 * T` where `R(eps) = ln(2) / -ln(1/2 + 2 * sqrt(eps))`.

Test distribution: each shot draws error weight `k in {0, ..., l}` with probability `w_k^2`,
where `w` is the principal eigenvector of the `(l + 1) x (l + 1)` DQI matrix `A` with
`A[k, k] = k (q - 2r) / sqrt(r (q - r))` and `A[k - 1, k] = sqrt(k (m - k + 1))` for `q = 2^b`
and `r = |F_i|` (`default_num_accepted_values(b)`), then picks `k` uniform positions in `0..m-1`
with uniform nonzero values in `GF(2^b)` and uniform independent `M_j in GF(2^b)`.

Shots are drawn `batch_size` at a time from `numpy.random.default_rng(seed)`, where `seed` is
derived from the SHA-256 of the circuit's `.kmb` binary representation (merged with `--salt` when
given) unless `--seed` is passed. The same `seed` also seeds `HMR` and `R` outcomes in
`km.Simulator`, so verification and per-shot operation counts (`T` = mean Toffoli-like gates per
shot) are deterministic. `num_shots` must be a multiple of `batch_size`.

Usage:
    python dqi/verify_submission_dqi.py submission.kmb [--m 4095] [--n 70] [--degree 12] [--r 2016] [--log2-delta -128] [--salt STR]

positional arguments:
  circuit_file          Path to a submitted .kmb or .kmx circuit file.

options:
  -h, --help            show this help message and exit
  --format {auto,kmb,kmx}
                        Input circuit file format (default: 'auto', auto-
                        detects .kmb or .kmx).
  --m M                 Codeword length (default: 4095).
  --n N                 Number of syndromes (default: 70).
  --degree DEGREE       Field degree b for GF(2^b) (default: 12).
  --r R                 Accepted values per constraint |F_i| (default: 2016).
  --num-shots NUM_SHOTS
                        Number of verification shots; must be a multiple of
                        --batch-size (default: 102400).
  --batch-size BATCH_SIZE
                        Simulator batch size (default: 256).
  --log2-delta LOG2_DELTA
                        Base-2 log of Clopper-Pearson delta (confidence 1 -
                        2^log2_delta; default: -128.0).
  --salt SALT           Optional salt merged with circuit_sha256 to derive the
                        initial seed (default: empty).
  --seed SEED           Explicit RNG seed overriding circuit_sha256 and
                        --salt.
  --max-workers MAX_WORKERS
                        Maximum worker processes (default: 4, matching 4-core
                        / 30 GB Kaggle notebooks; each worker needs ~6 GB of
                        RAM for the reference decoder).

```

### `dfthcsos`

```text
usage: verify.py [-h] [--tree-edges TREE_EDGES] [--format {auto,kmb,kmx}]
                 [--shots-per-address SHOTS_PER_ADDRESS] [--salt SALT]
                 [--seed SEED]
                 inputs [inputs ...]

Verify FeMoCo76o113e ANGLE_k kickmix circuits and print the competition score
as JSON.

positional arguments:
  inputs                a submission directory (submission.npz and angle_k_*),
                        or a factorization .npz followed by a directory with
                        angle_k_*.kmb/.kmx or the circuit files in order

options:
  -h, --help            show this help message and exit
  --tree-edges TREE_EDGES
                        .npy or .npz with the Givens tree (default:
                        submission.npz in the directory)
  --format {auto,kmb,kmx}
                        circuit file format (default: auto-detect .kmb or
                        .kmx)
  --shots-per-address SHOTS_PER_ADDRESS
                        shots simulated per address (default: 64)
  --salt SALT           optional salt merged with submission_sha256 to derive
                        the seed (default: empty)
  --seed SEED           explicit simulator seed overriding submission_sha256
                        and --salt

```
