# Provenance

Best verified clean-product-target family for the public Heliosli/Syed words. Every product is computed into a clean workspace target, fanned to its destination word bits by CX, then erased by MBU. No payload bit is a product target, cache, or scratch wire. The candidate `submission.npz` is a byte copy of the public-best input.

The compiler uses exact saved product decompositions for loaders 0–10 and exact lower-product decompositions for loaders 11–14. Each angle uses 69 clean y-basis AND ancillas and up to seven clean z-monomial caches during product phases, reserving one of eight z slots for the clean output target. Compatible z monomials are retained across adjacent phases when their original AND dependency closure permits it. Randomized exact-cover alternatives for loaders 3, 7, and 8 save five further cache computes; their phase sets are recorded in `phase_cover_overrides.json`. All angles stay within 128 qubits.

The emitter checks all 1,220 valid addresses, all 40 output bits, phase safety, and clean workspace. The independent XOR contract checker passed 8 trials at seeds 12345 and 98765 for all 15 loaders, with zero bad words, phase errors, selection changes, or dirty workspace. The unmodified official verifier passed at default, `robust-a`, and `robust-b`, with 78,080 shots each.

## Cost

This family uses 4,284 ANGLE Toffolis per forward pass, 132 above the public non-compliant 4,152 (+3.18%). It uses 239 z-cache computes over all loaders. Official cost is 304,958,405.0887; angle width is 128. Relative to the prior shared clean-target candidate at 305,158,640.4171, this saves 200,235.33 official-cost units and five ANGLE Toffolis/pass.

Per-loader costs, cache phase order, phase overrides, official evidence, raw logs, contract evidence, and SHA-256 hashes are included.

## SHA-256

Code:

- `out/tools/emit_clean_target_shared_override.py`: `b91aa437a34bd6a562985494b0f9f7699463e3c17eb0616f149ffb397bdcd2b6`
- `out/tools/phase_cover_clean.py`: `61ccd6262fa0bcf1c9ca4e5bf8f89567294c028119881ca5b7415a9e9cf0e7e7`
- `out/tools/phase_cover_explore.py`: `efbd17c2ef9023ffd14dbb10c833041a81de0c7fd888117e0609c7edde68c0ac`
- `out/tools/build_clean_target_shared_alt.py`: `43764857d1cd1d2f2f43c44abe090a4186daa75f55e8cbc69e5eb4a2e6c2f01a`
- `out/tools/search_shared_phase_covers.py`: `3316b766a630394a4819ff691d4e6086d3dc44175bbbd7a2ca47f848be210053`
- `out/tools/package_clean_target_shared_alt.py`: `126f837c2d8246d80a7fafa5ee25958ba54485b3d9cb0a3336c667d6c7b3a3c1`
- `out/tools/xor_contract.py`: `55ebc3803374e5f1d94dbc18708bd1ac6c2b74cd61585793643ec3a9f64c4128`
- `out/tools/loader_spec.py`: `9ea9de64ce67a72bf8f05ced9badee334418a167470c70a6b79a4c50f23ede44`

Candidate/evidence artifacts:

- `angle_k_0.kmb`: `de5c48ed19f0c7c1ed0b3c40681d55cca9a51f4546782b38904554da5ae1b617`
- `angle_k_1.kmb`: `f789916f537e23f86e2b0ce5d613208620f1749aad3ee4f0706da4477db31a54`
- `angle_k_10.kmb`: `638d3e75db1fd0a70e2c594c0bc674e33b3c768899b3f9854c01ac21a23ab2c8`
- `angle_k_11.kmb`: `991205a47c3fd80f914bf9f14c75d75e659597a557366172f252093be6f3cfbf`
- `angle_k_12.kmb`: `374e6ab62fc2beec26190025532a940b79562a20cbe6d4e127c3705e7bd443da`
- `angle_k_13.kmb`: `534413aae3f6536e4a85425775619adbd7a3aecca356c4ec57770905f338e05a`
- `angle_k_14.kmb`: `c236c9e16eb096effe54742e0daac88450c6848cc6699c4e1d394dbb5f026ddb`
- `angle_k_2.kmb`: `0c9237119f08bb582c63df90fc35f49a336849b5be69cc50443b19628a2b0df0`
- `angle_k_3.kmb`: `ecafeaa32a7b27a5d4294cd9fc09fcd69bbd21611abb028f3d6188d8ddfb25c3`
- `angle_k_4.kmb`: `89b5c351cba68285e9bf981c4cab7b953c1366724f82d6a2ea6c17fc24e6adc2`
- `angle_k_5.kmb`: `c1e144cae8d9433ccdb8df00a3c7c60b5708e18dbb67e89a8f2d780acbd69ab5`
- `angle_k_6.kmb`: `054c6b5cdb54e6e2274377e5548b20134dada1ffed8cefe53c498a78fd02938a`
- `angle_k_7.kmb`: `986e88f41e340936b69921ad9b449a916bd0abbe86815cb04211edef897fc9ca`
- `angle_k_8.kmb`: `3aa7cbe48043e06bfb6dbb10f2ab9e04411dacc3bc407de170a9e50799eaaa7a`
- `angle_k_9.kmb`: `0b1ccde1692adcce02530b2572feb66c34cea609802dfaadadae024258912dc9`
- `build_stats.json`: `ec84573e6c6f91c3fcaf17e3c2ce1cb1c46b2ce6fd9d33355dd6e7a29b95baf0`
- `official_default.json`: `431ca2c1e56f394eec3a9a2b48facb18573c5a55faf0e5c1d2eff25d1b557cf1`
- `official_default.log`: `431ca2c1e56f394eec3a9a2b48facb18573c5a55faf0e5c1d2eff25d1b557cf1`
- `official_robust-a.json`: `431ca2c1e56f394eec3a9a2b48facb18573c5a55faf0e5c1d2eff25d1b557cf1`
- `official_robust-a.log`: `431ca2c1e56f394eec3a9a2b48facb18573c5a55faf0e5c1d2eff25d1b557cf1`
- `official_robust-b.json`: `431ca2c1e56f394eec3a9a2b48facb18573c5a55faf0e5c1d2eff25d1b557cf1`
- `official_robust-b.log`: `431ca2c1e56f394eec3a9a2b48facb18573c5a55faf0e5c1d2eff25d1b557cf1`
- `per_loader_costs.json`: `aa20577f588cb4d97a93b73f06d1210cb794d4791372da1f4d6e00b38d67a055`
- `phase_cover_overrides.json`: `383f89bd35ea0920da9349cbce43b5c36af3cb13d6cbf447951b11a415b8942c`
- `submission.npz`: `1025cce6767c82dc5804b77e95e5066abfbf783832aa5879ca47b40e7bdfd244`
- `xor_contract.json`: `e11f93b3e7c90135267d20dfe576f8d32c61502f0c59847a99621bc18528fb53`
- `xor_contract_seed12345.json`: `a7e472e41b8fed18a46652db1b28b36c5c2c46e2b3d24e7992cc05b8b0567458`
- `xor_contract_seed12345.log`: `67ad5266596a977b4ad2d4cbf75871db8fd90cfadfd8b1cfd4395f391d636f5c`
- `xor_contract_seed98765.json`: `5c27a4e7e1ecdf937ba811ef34ee3fe8317d291165e51b7778017bd1ef2094aa`
- `xor_contract_seed98765.log`: `eba8a1ed1a371714fb6a88e33d7395ea8965af23abd1146dd48c842217aade4c`

Source inputs:

- `bundle/public_best/dfthcsos/submission.npz`: `1025cce6767c82dc5804b77e95e5066abfbf783832aa5879ca47b40e7bdfd244`
- `prev_df-cx/out/public_decomp0.npz`: `8de5352d2d616e2e6398888e25d8a2f19068729f69b6e780cf00b31d2132223f`
- `prev_df-cx/out/public_decomp1.npz`: `f086d2e1afaf93de11038c6f5a8cf9c04fec910e8f68b1fbc8235c3dae338842`
- `prev_df-cx/out/public_decomp2.npz`: `24311ec19e4a869340f581703c0c42edfedaf9c7fcf46c03bc34521fbf9a6b31`
- `prev_df-cx/out/public_decomp3.npz`: `95db1f70ba283f7de99d72c4d515300b8e025c8242206a0016b3c65010e76f30`
- `prev_df-cx/out/public_decomp4.npz`: `d9c38b00590b999235be913ffda794b0d9f565dd8b123551a51d4ab1aef334f6`
- `prev_df-cx/out/public_decomp5.npz`: `da3afd74878c95d56a8c9c86da85d6722aff0f7dc408737ebc33295dc344419d`
- `prev_df-cx/out/public_decomp6.npz`: `c2e8c21cc6b92e1ca961f0519367c04f7a0fd0dc9566410320904c3a07f657d0`
- `prev_df-cx/out/public_decomp7.npz`: `4996c0d782800e0cacaaa13e82c634661fe1abd032b91e06985b8d344d3a122b`
- `prev_df-cx/out/public_decomp8.npz`: `0e4bec5c9935942a91fae5430d0d31655036d6a15b1cfcbd6341cded2bab0e62`
- `prev_df-cx/out/public_decomp9.npz`: `f898390b6a7ca8f678448c7d422fe4721b55ea233da4b399fffeca977323f2d4`
- `prev_df-cx/out/public_decomp10.npz`: `4ea7a3681513a9b98f17faa87c4066cc971b2dacfc3a58440ba8199e76ca351d`
- `prev_df-cx/out/public_lower11.npz`: `8fcc91c781ebdc4a18042e12f86073c4a02bbd0c8a637809df7caf575a179a9d`
- `prev_df-cx/out/public_lower12.npz`: `61a47f59ebf292cf9c5fd4d8b4ff7f46ba18ce8c2aef3dab3fbb3218979d2441`
- `prev_df-cx/out/public_lower13.npz`: `9218ea0b462255ff2ff3b34b73f7cb2e591df4fb928ac2ffa79fc2b2b01465f0`
- `prev_df-cx/out/public_lower14.npz`: `2cbcbd0e1844bec1c806558c3ee18b97b42f34f4eba72cbcc8874e1706b4ff91`
- `out/shared_phase_cover_search.json`: `9edf10414270a28aa4aca2b17501a6acc615ef2c63d073257ac0e24271cc1529`
