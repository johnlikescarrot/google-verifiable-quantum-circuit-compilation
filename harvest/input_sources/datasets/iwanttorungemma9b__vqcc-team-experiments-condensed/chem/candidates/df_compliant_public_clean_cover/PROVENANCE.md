# Provenance

Best known compliant family for the public Heliosli/Syed angle words. The candidate `submission.npz` is a byte copy of the supplied public-best factorization and words; the factorization, tree, weights, and all 1,220 valid angle rows are unchanged.

The circuit compiler starts from the exact public product decompositions (`public_decomp0.npz` through `public_decomp14.npz`) and uses 69 clean y-basis product ancillas plus a schedule of at most eight clean z-monomial ancillas. Each product is XORed directly into its destination payload bit; payload bits never serve as cache or scratch. Cache ANDs are erased with `del_and` (HMR plus conditional phase correction). The cache-phase planner solves an exact weighted set-cover instance over the 11 nonlinear z masks, then chooses valid disjoint-bit parent decompositions for the cache DAGs. Every output angle has 128 qubits.

The deterministic emitter checks all valid addresses, all 40 delta bits, phase safety and clean workspace before writing. The independent XOR contract checker ran 8 trials at seeds 12345 and 98765; each seed covers all 1,220 addresses with zero payload, the verifier payload, and random 40-bit payloads. All 15 loaders pass in both runs. The unmodified official verifier passes at default, `robust-a`, and `robust-b`, 78,080 shots each. The JSON and raw logs are included.

## Toffoli cost

This family uses 4,382 ANGLE Toffolis per forward pass, 230 above the public non-compliant 4,152 (+5.54%). The official cost is 308,883,017.5245. It is 0.91% cheaper than the first compliant clean-phase family at 311,726,359.1872, but remains 3.07% above the non-compliant public result. Per-loader costs are in `per_loader_costs.json`.

## SHA-256

Code:

- `out/tools/emit_compliant.py`: `dba67ccd91b25fb8b1793531e2112862121bcbd9a04f22ad2669cab2795ae7ed`
- `out/tools/phase_cover.py`: `cbccc8341b7e97977694ee14d8018b157a38f640f259101ead50d919cf80793a`
- `out/tools/xor_contract.py`: `55ebc3803374e5f1d94dbc18708bd1ac6c2b74cd61585793643ec3a9f64c4128`
- `out/tools/build_public_cover.py`: `0e2a3bd76b97ca20106dff2ecce8c4e70a374a53be7508d8b32cb3b585153596`

Candidate/evidence artifacts:

- `angle_k_0.kmb`: `4ad6c369fce5a55c0eee997c0bcc0ca80b2f51691b1bb46ce184ad6a785ccd6f`
- `angle_k_1.kmb`: `75a1b8eb7af4bc6078ce0b08292d522703e3d1f0116f0249a1bafe5febaa98e8`
- `angle_k_10.kmb`: `1cb25b080fd7de88a1b7b177b0e9aeae1f0b76c67a2f27244f3adadc1a650413`
- `angle_k_11.kmb`: `70837898093be2b28730f690a61b74310cd6fbc0cf2570408e4150bebf931154`
- `angle_k_12.kmb`: `355d3e5837efb22a5c36865c074615e7db2997ec08b4c6c84760a143d94b71e4`
- `angle_k_13.kmb`: `87c5c0a96aa64f7035b7567d6e0c86a577dd2c216efd413d39e838a317f943fd`
- `angle_k_14.kmb`: `977b7e44534a3498a140459bd50d9521333850fa8e620a94ba4386268dc9b71c`
- `angle_k_2.kmb`: `af07897187eb2ebc26359c373e6f64abd24a266193980f8ee0ac2c41df033a29`
- `angle_k_3.kmb`: `e500f542605ecd429baa7d5e39d813e55389aff36f34a0ba39e4bf6a6917dac9`
- `angle_k_4.kmb`: `1d0463148e13b889b67921b83d3e1ac24706431eccabb412e4f9d5641edbaa5f`
- `angle_k_5.kmb`: `fb2c83cb4e332589046e352667f278f4a2f33989df7f1c75a50e689169425c97`
- `angle_k_6.kmb`: `d55259f2f153d4f83751cba6a16641fef237d12dad30135dfcd52529b5ee70d1`
- `angle_k_7.kmb`: `63e8e41d6fac635d3ad755e25d4acc55cd8b3d9c1c5f9c7436a490f9947648ab`
- `angle_k_8.kmb`: `7f5cdd15c6063a6f0fb5e1c4760f9c2405fa68a4f1480105d04cc94e90d9e3ff`
- `angle_k_9.kmb`: `af4e48d8c879cfef9e05006c64241b5cd337e52920e3e17de50e44aba54064ea`
- `build_stats.json`: `311f557da165e090a3ab1f81f864348a493a0ee423bd73a29b1b9949bbd4c1b9`
- `official_default.json`: `788e50a42d7bc00ccf360854a965016d3faedccae6a2dd465ba07c60e9279de0`
- `official_default.log`: `788e50a42d7bc00ccf360854a965016d3faedccae6a2dd465ba07c60e9279de0`
- `official_robust-a.json`: `788e50a42d7bc00ccf360854a965016d3faedccae6a2dd465ba07c60e9279de0`
- `official_robust-a.log`: `788e50a42d7bc00ccf360854a965016d3faedccae6a2dd465ba07c60e9279de0`
- `official_robust-b.json`: `788e50a42d7bc00ccf360854a965016d3faedccae6a2dd465ba07c60e9279de0`
- `official_robust-b.log`: `788e50a42d7bc00ccf360854a965016d3faedccae6a2dd465ba07c60e9279de0`
- `per_loader_costs.json`: `51a3883738cc69ed2940f1a655ad09092a2193ce29aab61dfeeb761624c461c3`
- `phase_cover_results.json`: `e2d6c2cbef7db3e2b05ab7d16eaba94b977f97cfcfd9b1601688adad9e1d871f`
- `submission.npz`: `1025cce6767c82dc5804b77e95e5066abfbf783832aa5879ca47b40e7bdfd244`
- `xor_contract.json`: `35a944a9d72b1406a9beb1f7a9499f5babf6a9b168ecda63238345702778136b`
- `xor_contract_seed12345.json`: `3c3bf39328b7313236e6da44bf053d565576edb03030943a5af2a04094dc3316`
- `xor_contract_seed12345.log`: `65c4baa5439ae560ebd1ba3d7753dae7c90f0c6590f93a1444a186e85bb43b7f`
- `xor_contract_seed98765.json`: `7007b48fecddde260e67200e3ade940c44da7c160e77c935de60e97d18026248`
- `xor_contract_seed98765.log`: `f34da6ec6f54b7db7801ab51dc3e8ee70bb5c290ac5f72c146f6a221cc6ee445`

Source input hashes:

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
- `prev_df-cx/out/public_decomp11.npz`: `1d0817e71bb5fd561a129dbac3fa46dac5f4d6e9eb0133ce61cc8cc173659aa7`
- `prev_df-cx/out/public_decomp12.npz`: `d1929ea37267ab8c955df760801706bf7484a5b1c64db29f1782050e57375e91`
- `prev_df-cx/out/public_decomp13.npz`: `f728d051503823ae04038ca3f3690dd39b343f55ce03de326749d6e543ce1b78`
- `prev_df-cx/out/public_decomp14.npz`: `5abb1a48d0d776bc52a8419f024335e05e98bbac0f5493b76f6486472037a287`
