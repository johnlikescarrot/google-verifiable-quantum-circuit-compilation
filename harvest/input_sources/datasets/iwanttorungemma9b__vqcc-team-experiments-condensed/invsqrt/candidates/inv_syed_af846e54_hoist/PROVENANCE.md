# inv_syed_af846e54_hoist — invsqrt, Q62
Base: PUBLIC Syed Asad Ali (syed3000) invsqrt af846e54422c303c1c2269d8bd14214868e130269c21303218390de81116e440 from
kaggle.com/code/syed3000/vqcc-own-circuit-portfolio-notebook (output 2026-11-07 06:42 UTC; dataset syed3000/vqcc-own-circuit-portfolio,
Apache-2.0, "please keep the credit chain": mrmeows/team selenium -> busyaprime (Akmal Xodarev) -> yoyobar -> Syed Asad Ali rewrites).
Base official cost (harvest verify, full domain 1 shot/x): 96,957.62 / 96,957.74; mean Toffoli 1268.74.
OUR rewrite: Sol-B's terminal-measurement tail retiming (exact Kraus identity <m_X| X^F = (-1)^(mF) <m_X|), applied by hoist.py
(pi's generalization of Sol-B tools/build_hmr_tail_hoist.py; every structural assertion kept): 542 unconditional HMRs moved before
their target-only X/CX/CCX tails, 4 CCX -> classically conditioned CZ. Rotations/angles unchanged.
Result sha256 9eecd2fb17b3fc0b198340ee9eb321cc8b8991ea26f98ea2e7d48b9d2c478483, 47,866 ops, max Toffoli 1414.
Lead official verify (unmodified verifier), full domain 3,133,452 x, 1 shot/x: salt lead-syedhoist-a PASS 96,709.87532;
salt lead-syedhoist-b PASS 96,709.48337. Default 200M-shot run: verify_lead-syedhoist-200m.json (when finished).
