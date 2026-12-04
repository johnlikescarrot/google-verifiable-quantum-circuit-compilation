## Mission dqi-alg (task dqi): alternative decoder ALGORITHMS, priced section by section
WARNING: never load or build the full-size 529 MB circuit here (1 GB RAM). Work from the sources (bundle/dqi_release_source/), the
section streams (bundle/dqi_sections/), small instances and Modal (bundle/vqcc_modal.py) for full-size jobs.
Gate-level surgery on this lineage has saturated: about 20 agent-hours of exact scans found less than 0.01 %. The team needs
large gains.
Facts:
- Team best: Q 892 (840 I/O + 52 work), static T 395,611. Cost = R*Q^2*T, so one work qubit = 887 T.
- Section static T: extract 59.2 k | synthesis 31.6 k | convert 60.7 k | scan (Chien-like, 4,095 positions) 44.3 k |
  unconvert 62.6 k | unsynthesis 40.4 k | unextract 96.9 k.
- Kernels: GF(2^12) mult 42 Toffolis; GF(2^24) mult 99; inverse12 58; inverse24 170.
- Error weight k in 0..35, concentrated at 28-35 (P(k=35) = 2.8 %), so the full capacity is needed.
Mission: write down, from the sources, which decoding algorithm each section implements:
- syndrome -> key equation (BM / Euclid / projective variant);
- locator/evaluator synthesis;
- conversion;
- position scan;
- error-value / phase application.
Then price at least three ALTERNATIVE algorithms per costly section with exact T and qubit counts, in this circuit model
(X-basis MBU, classical control, free Cliffords). Examples:
- inversionless BM vs extended Euclid vs Bernstein-Yang divsteps;
- Chien search with Gray-code / batched evaluation and a different root test;
- Forney vs a syndrome-free error-value formula;
- computing the phase sum_j <e_j, M_j> directly from the key-equation polynomials, with no per-position value extraction (the
  phase is linear in e);
- a different field representation (normal basis, tower GF((2^6)^2) or GF((2^4)^3)) that changes ALL kernel costs.
Look for any section where an alternative is >= 10 % cheaper, or frees qubits. Prototype the best on small instances
(the verifier takes --m/--n/--degree/--r) and deliver a priced full-size plan.
