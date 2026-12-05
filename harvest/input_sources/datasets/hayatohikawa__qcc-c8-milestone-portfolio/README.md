# QCC C11 milestone portfolio

Verified three-task submission files for the Kaggle competition
[Google Quantum AI - Verifiable Quantum Circuit Compilation](https://www.kaggle.com/competitions/google-verifiable-quantum-circuit-compilation).

This dataset holds the C11 files: the public-best circuit on each of the three tasks as of
2026-11-16 01:00 UTC (Syed Asad Ali / jeff emerson / Leo Tang invsqrt with two AND-merge cuts;
Syed Asad Ali DQI line with our product-retention pass and 暗黑AGI's HW-27 native patch; marculera
chemistry loaders with 暗黑AGI's Schur-nullspace weight refit). Local official-verifier geometric
mean ≈ **28.0908**. The public leaderboard score of the exact files is shown on the competition's
submissions page.

| file | task | official-verifier result |
|---|---|---|
| `invsqrt.kmb` | inverse square root | PASS, cost 75038.75284622009 (44 qubits, sha256 `a0015c5b…`) |
| `dqi.kmb` | DQI syndrome decoding | PASS, cost 347375470571.73334 (890 qubits, sha256 `ccc2ab84…`) |
| `dfthcsos/` | DF-THC-SOS chemistry | PASS, cost 294762732.97757906, λ_eff 46.921618411132954 (427 qubits, T 14712) |

Prior milestone files (C8: LB 28.06404, ref 58397138) remain available in earlier versions of this
dataset.

Companion notebook: **QCC milestone portfolio — public repro** (assembles `submission.zip` and
re-runs the official verifiers).

## Licence

Apache-2.0 for this packaging; every third-party component keeps its own licence and **NOTICE** —
see `CREDITS.md` and `licenses/` (Syed Asad Ali invsqrt and DQI lineages; jeff emerson and Leo Tang
AND-merge cuts; manwithacat / Kirill Tymchishin / Md. Hamid Hosen measure-first identity; boristown
(暗黑AGI) DQI patch and chemistry refit; Lera / marculera chemistry table + loaders). The NOTICE
files must travel with any redistribution.
