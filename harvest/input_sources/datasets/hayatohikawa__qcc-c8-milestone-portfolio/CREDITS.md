# QCC C11 milestone portfolio — credits and licences

Submission files for [Google Quantum AI - Verifiable Quantum Circuit Compilation](https://www.kaggle.com/competitions/google-verifiable-quantum-circuit-compilation), assembled and verified by Hayato Hikawa (team "Hayato Hikawa"). Local official-verifier geometric mean 28.0908. Public leaderboard: see the competition submissions for the exact files in this dataset.

All third-party components are Apache-2.0 (or compatible) and keep their original notices. **The NOTICE and LICENSE files in `licenses/` must accompany any redistribution.**

## Components

### `invsqrt.kmb` (official verifier score 75038.75284622009, 44 qubits, sha256 `a0015c5b3a0cbc8203373f855903de2aefc093d2043b6251bdc779e51814271d`)
- Origin: Syed Asad Ali v13 44-qubit inverse-square-root generator line (Apache-2.0) — `licenses/SYED_LICENSE.txt`, `licenses/SYED_NOTICE.txt`.
- AND-merge cut #1: jeff emerson (`jeffemerson/28-071-44-qubit-stack-our-and-merge-cut`), two AND merges on wire `q28` (-2 Toffoli).
- AND-merge cut #2: Leo Tang (`leotang09/vqcc-t7421-submission`), one further AND merge of the same kind on wire `q27` found by his scanner; his patch applied to jeff's file. Apache-2.0 notebook; see `licenses/LEO_TANG_NOTICE.txt`.
- Re-verified by us with the competition's unchanged verifier at the default salt: PASS, worst error/tolerance 0.9912.

### `dqi.kmb` (official verifier score 347375470571.73334, 890 qubits, sha256 `ccc2ab84ed713901c5642c58890fc664a16a4842c1ebdc80edb56b11c96d6c8d`)
- Origin: Syed Asad Ali v12/v13 890-qubit decoder line (Apache-2.0) — `licenses/DQI_SYED_ASAD_ALI_LICENSE`, `licenses/DQI_SYED_ASAD_ALI_NOTICE`.
- Product-retention pass: Hayato Hikawa (`hayatohikawa/qcc-c8-milestone-portfolio`), producing `4b350932`.
- Measurement-based uncomputation (HW-27 style, "measure-first") and `cmerge` native patch: **boristown** (team 暗黑AGI, `boristown/qcc-gap-3-residue-repair-and-c43-native-compiler`), `patch_dqi_ccc2ab84.py`, producing `ccc2ab84`. The measure-first identity is credited by that work to **Kirill Tymchishin** (CCX case proof) and **Md. Hamid Hosen** (write-only-run rewrite); the public tooling is by **manwithacat**. See `licenses/BORISTOWN_NOTICE.txt`.
- Re-verified by us with the competition's unchanged verifier at the default salt: PASS, 890 qubits.

### `dfthcsos/` (official verifier score 294762732.97757906, λ_eff 46.921618411132954, 427 qubits, T 14712, sha256 of `submission.npz` `f6e12f023a20f7aa44b7e981bc399d535c3920a2bc579bcea0aa713a6337367d`)
- Loaders `angle_k_0..14.kmb` and table origin: Lera (marculera), dataset `marculera/dfthc-c44-build` — `licenses/MARCULERA_LICENSE.txt`, `licenses/MARCULERA_NOTICE.txt`, `licenses/CHEM_SOURCE_NOTICE`.
- Weights `submission.npz`: Stage A/B Schur-nullspace reduced-gradient L-BFGS refit (continuous, fixed words/loaders) by **boristown** (team 暗黑AGI) with `refit_dfthc_v2.py`; λ_eff 46.921618411.
- Re-verified by us with the competition's unchanged verifier at the default salt: PASS, `angles_within_cap` true, error_1/error_2 = 20.0 mHa.

## Assembly
The three tasks are packaged exactly as verified: zip root contains `invsqrt.kmb`, `dqi.kmb`, `dfthcsos/`.
