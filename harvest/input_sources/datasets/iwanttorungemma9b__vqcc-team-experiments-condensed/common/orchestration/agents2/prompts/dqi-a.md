## Mission dqi-a (task dqi): cut the DQI decoder Toffolis (public best: Q 892, T 395,393 mean / 395,675 static); keep Q ≤ 892
WARNING: an earlier agent hung its sandbox by loading the full 529 MB dqi.kmb (1 GB RAM). NEVER load or build the
full-size circuit here. Work on the builder SOURCE and on small instances (the verifier takes --m/--n/--degree/--r); ask the lead for
full-size measurements by writing `LEAD REQUEST: <exact command / question>` at the top of REPORT.md (the lead has 15 GB RAM).
Lead's measured profile of the public best circuit (sections are INFO_TAGs in the circuit; static Toffolis = CCX+CCZ+CSWAP):
| section | instructions | Toffolis | peak live work qubits |
|---|---|---|---|
| mask_projection | 2.39 M | 0 | 0 |
| initial | 0.26 M | 0 | 0 |
| extract | 3.89 M | 59,169 | 52 |
| synthesis | 5.42 M | 31,635 | 52 |
| convert | 5.69 M | 60,687 | 52 |
| scan (Chien, 4,095 positions) | 23.54 M | 44,275 | 51 |
| unconvert | 5.24 M | 62,558 | 52 |
| unsynthesis | 5.70 M | 40,448 | 52 |
| unextract | 5.79 M | 96,903 | 52 |
| uninitial / restore_masks | 0.35 M | 0 | 13 |
840 qubits are the syndrome I/O; work peak 52 (live = touched since last R/HMR) is reached in 6 of 7 arithmetic phases, so a
qubit cut must lower the peak in all of them (each qubit = 0.224 % ≈ 886 Toffolis of T). Inner tags: gf_iadd ×8190,
inverseN (norm/products/scalar) ×186, aligned_route ×52, head_pivot ×24, full_head_product/multiply v ×6, head_phase ×3.
**Toffoli targets: unextract (96.9 k) costs 37.7 k more than extract (59.2 k), unsynthesis 8.8 k more than synthesis — find out why
and whether the uncompute can be made as cheap as the compute (measurement-based uncomputation, reusing values, different
ordering); 2,800 Toffolis (0.71 %) alone reaches the overall goal.**
Sources (ALREADY EXTRACTED for you at /home/user/work/bundle/dqi_release_source/; see bundle/LEAD_NOTES.md): Kaggle dataset atakanaldemir/qcc-c44-five-helper-release-sources (release_source.xz = zip: datasets/
qcc-dqi-nonempty-projective-lean-source-v3/ has rebuild_native.py, parent/rebuild_moving.py, tools/*.py, plans/ with liveness data;
tools/dqi_chain_cache_v4.py + dqi_chain_cache_emit_v4.py = the product-reuse post-pass used for the public best). The decoder is
syed3000's "C1 lineage" (Kaggle notebook syed3000/vqcc-own-circuit-portfolio-notebook, dataset syed3000/vqcc-own-circuit-portfolio).
Read the task PDF and the dqi verifier docstring first. Deliver: builder changes + small-instance verification + the exact full-size
build command (the lead builds and verifies full size). Also consider qubit reductions (see numbers above).
Another agent (dqi-b) works on qubit reduction of the same decoder; coordinate through REPORT.md. Your priority is Toffolis.
