# Provenance

Best verified clean-product-target family for the public Heliosli/Syed words. Every product is computed into a clean workspace target, fanned to its destination word bits by CX, then erased by MBU. No payload bit is a product target, cache, or scratch wire. The candidate `submission.npz` is a byte copy of the public-best input.

The compiler uses the exact saved product decompositions for loaders 0–10 and exact lower-product decompositions for loaders 11–14. Each angle uses 69 clean y-basis AND ancillas and an exact weighted set-cover plan for nonlinear z masks. Product-bearing phases leave at least one of eight z slots for the clean target. Compatible z monomials are retained across adjacent phases when their original AND dependency closure allows it; expired caches are MBU-erased and slots reused. All angles stay within 128 qubits.

The emitter checks all 1,220 valid addresses, all 40 output bits, phase safety, and clean workspace. The independent XOR contract checker passed 8 trials at seeds 12345 and 98765 for all 15 loaders, with zero bad words, phase errors, selection changes, or dirty workspace. The unmodified official verifier passed at default, `robust-a`, and `robust-b`, with 78,080 shots each.

## Cost

This family uses 4,289 ANGLE Toffolis per forward pass, 137 above the public non-compliant 4,152 (+3.30%). Official cost is 305,158,640.4171; angle width is 128 qubits. Shared z-cache lifetimes reduce cache computes from 389 in the independently erased clean-target phases to 244 for this schedule. It is 85 Toffolis/pass and 3,404,000.58 official-cost units below `public_clean_cover_late`.

Per-loader costs, exact phase order, official evidence, raw logs, contract evidence, and all SHA-256 hashes are included.

## SHA-256

Code:

- `out/tools/emit_clean_target_shared.py`: `e077ac9843f47c5e76a0c79b29ad2369e941bde084f162653646d7d120f19047`
- `out/tools/phase_cover_clean.py`: `61ccd6262fa0bcf1c9ca4e5bf8f89567294c028119881ca5b7415a9e9cf0e7e7`
- `out/tools/build_clean_target_shared.py`: `0c4c252c4eafc765c9ddc0dd8a66fa863183c15cd9c8bf8645d9a2a6e2e41b62`
- `out/tools/package_clean_target_shared.py`: `3dd90294b6fa9b536c43c6fb1bb3b611bb82902278a36b08767431906baae848`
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
- `angle_k_3.kmb`: `47c1b3a702843483f203d59279b63f8476ad11969954ef2d5bd79464191168a0`
- `angle_k_4.kmb`: `89b5c351cba68285e9bf981c4cab7b953c1366724f82d6a2ea6c17fc24e6adc2`
- `angle_k_5.kmb`: `c1e144cae8d9433ccdb8df00a3c7c60b5708e18dbb67e89a8f2d780acbd69ab5`
- `angle_k_6.kmb`: `054c6b5cdb54e6e2274377e5548b20134dada1ffed8cefe53c498a78fd02938a`
- `angle_k_7.kmb`: `7fbea6b315c6329bfdf1328721495f4029cef6174cde26cde978e156beaf128d`
- `angle_k_8.kmb`: `ba8ab4455ba5d7c4a9c8188168da666b4500f5a6adf1dbbda01e700936080411`
- `angle_k_9.kmb`: `0b1ccde1692adcce02530b2572feb66c34cea609802dfaadadae024258912dc9`
- `build_stats.json`: `fad0efa880fa6b7d0257c83efe0cae543b7edd782851880e66422f1267750fce`
- `official_default.json`: `9ba4a54d16d9a331f29f6128f39614d3e5f1b40339a0b343b81baa70a150863f`
- `official_default.log`: `9ba4a54d16d9a331f29f6128f39614d3e5f1b40339a0b343b81baa70a150863f`
- `official_robust-a.json`: `9ba4a54d16d9a331f29f6128f39614d3e5f1b40339a0b343b81baa70a150863f`
- `official_robust-a.log`: `9ba4a54d16d9a331f29f6128f39614d3e5f1b40339a0b343b81baa70a150863f`
- `official_robust-b.json`: `9ba4a54d16d9a331f29f6128f39614d3e5f1b40339a0b343b81baa70a150863f`
- `official_robust-b.log`: `9ba4a54d16d9a331f29f6128f39614d3e5f1b40339a0b343b81baa70a150863f`
- `per_loader_costs.json`: `d64f9ec814fe9ed01e0c5908a5f41cf09db5e4136211f6a2f041e42aa97d0e17`
- `submission.npz`: `1025cce6767c82dc5804b77e95e5066abfbf783832aa5879ca47b40e7bdfd244`
- `xor_contract.json`: `30b6f187fe34cd40e3ef4679713309037d9b248b7070d31767e335a6d70ed5db`
- `xor_contract_seed12345.json`: `f2d49fa72993e8e09e9000ca6c66cab9a88b48b516061e25e48c329798df6239`
- `xor_contract_seed12345.log`: `24b1363956cb439abf5c0c221e52f7bb36d6fb7e4038e9b02537bc6b5a534ca4`
- `xor_contract_seed98765.json`: `ffb7219ae1471681873362aca9dca78b69e60f826053cb6ff7a51fdc3bced701`
- `xor_contract_seed98765.log`: `0cbd0bf17600d43f0461fd8a283eb148bc93642081deb7a37327d7f7b39f1467`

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
