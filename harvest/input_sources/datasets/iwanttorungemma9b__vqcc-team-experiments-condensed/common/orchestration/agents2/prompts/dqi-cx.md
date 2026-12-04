## Mission dqi-cx (task dqi): cut the DQI decoder's Toffoli count (T 395,393 mean) at ≤ 892 qubits
Read the dqi verifier docstring (/home/user/quantum-competition/verifiers/dqi/verify_submission_dqi.py) and the task PDF: RS
syndrome decoder over GF(2^12), m = 4095, n = 70 syndromes, l = 35 correctable errors, score R(eps_plus)·Q²·T. Get the public
best's sources: Kaggle dataset heliosli/qcc-circuits-live (portfolio v76_y33_ay3), dataset
atakanaldemir/qcc-c44-five-helper-release-sources (dqi_chain_cache_v4.py, dqi_chain_cache_emit_v4.py), notebook
atakanaldemir/qcc-17-product-dqi-reuse-at-892-qubits, and the dqi reference circuit in the verifiers dir. Use `kaggle datasets
files` first and download only source files (the 529 MB .kmb does not fit in 1 GB RAM). Profile where the 395 k Toffolis go
(Berlekamp–Massey / Euclid, Chien search over 4,095 positions ≈ 96.5 Toffolis/position on average, Forney / error values,
phase kickback), then cut: cheaper GF(2^12) multiplications (tower fields, Karatsuba, constant-multiplication by linear maps),
shared products, cheaper zero tests, measurement-based uncomputation, skipping work for impossible branches. 0.71 % of T =
2,800 Toffolis is enough for the overall goal; more is better. Work at reduced instance sizes in the sandbox (the verifier takes
--m/--n/--degree/--r) and with a builder that can emit the full instance; give the lead the exact build command for the full
instance (the lead builds + verifies full size on a bigger machine). Another agent (dqi-cl) works on qubit reduction.
