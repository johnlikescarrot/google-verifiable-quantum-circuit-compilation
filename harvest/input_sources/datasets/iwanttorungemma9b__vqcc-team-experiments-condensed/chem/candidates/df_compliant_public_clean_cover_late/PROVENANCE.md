# Provenance

Best known compliant family for the public Heliosli/Syed angle words. The candidate `submission.npz` is a byte copy of the supplied public-best factorization and words; the factorization, tree, weights, and all 1,220 valid angle rows are unchanged.

The circuit compiler uses exact public product decompositions for loaders 0–10 and saved exact lower-product decompositions for loaders 11–14. Each loader uses 69 clean y-basis AND ancillas and an exact weighted set-cover schedule over the 11 nonlinear z masks; no phase uses more than eight clean z-cache qubits. Products XOR directly into destination payload bits, never into scratch. Cache ANDs are erased by HMR with conditional phase correction. Every angle has 128 qubits.

The emitter checks all 1,220 valid addresses, all 40 delta bits, phase safety, and clean workspace. The independent XOR contract checker ran 8 trials at seeds 12345 and 98765; all 15 loaders pass on zero, verifier, and random 40-bit payloads. The unmodified official verifier passes at default, `robust-a`, and `robust-b`, with 78,080 shots each. Full JSON and raw logs are included.

## Toffoli cost

This family uses 4,374 ANGLE Toffolis per forward pass, 222 above the public non-compliant 4,152 (+5.34%). Official cost is 308,562,640.9992. This is 0.104% lower than the prior set-cover candidate at 308,883,017.5245 and 2.96% above the non-compliant public result. Per-loader costs are in `per_loader_costs.json`.

## SHA-256

Code:

- `out/tools/emit_compliant.py`: `dba67ccd91b25fb8b1793531e2112862121bcbd9a04f22ad2669cab2795ae7ed`
- `out/tools/phase_cover.py`: `733011922c887eb49fe912ec7a26884dac1f1e4f56df62575481f8a3a0782907`
- `out/tools/xor_contract.py`: `55ebc3803374e5f1d94dbc18708bd1ac6c2b74cd61585793643ec3a9f64c4128`
- `out/tools/build_public_cover_late.py`: `ba53e3f50733f813a5a27026f5498e7025006c17ae8e0b9a420eb7fd48c38b98`
- `out/tools/phase_cover_late_results.py`: `ce0b48ab19ee0014f85d60920a7e2219f94e99ebe0a6ea56c8b80658990a17e5`

Candidate/evidence artifacts:

- `angle_k_0.kmb`: `4ad6c369fce5a55c0eee997c0bcc0ca80b2f51691b1bb46ce184ad6a785ccd6f`
- `angle_k_1.kmb`: `75a1b8eb7af4bc6078ce0b08292d522703e3d1f0116f0249a1bafe5febaa98e8`
- `angle_k_10.kmb`: `1cb25b080fd7de88a1b7b177b0e9aeae1f0b76c67a2f27244f3adadc1a650413`
- `angle_k_11.kmb`: `21dde3a17d3dfe6252c7e505627c68c768d4c9940f69dd5557706b1dd55d18a3`
- `angle_k_12.kmb`: `c111b20fa0c002e86d16e70fabc0334ddee207dc064c5f3d6f3e9da895bcffd7`
- `angle_k_13.kmb`: `75c76785df601ec2f1e494b6c915bbc08457e556002f5114f4b77890edd68152`
- `angle_k_14.kmb`: `1178d7f2c1e17f2528cbbdbae707500976d4c5c8897b22f248ca333be1d91e5c`
- `angle_k_2.kmb`: `af07897187eb2ebc26359c373e6f64abd24a266193980f8ee0ac2c41df033a29`
- `angle_k_3.kmb`: `e500f542605ecd429baa7d5e39d813e55389aff36f34a0ba39e4bf6a6917dac9`
- `angle_k_4.kmb`: `1d0463148e13b889b67921b83d3e1ac24706431eccabb412e4f9d5641edbaa5f`
- `angle_k_5.kmb`: `fb2c83cb4e332589046e352667f278f4a2f33989df7f1c75a50e689169425c97`
- `angle_k_6.kmb`: `d55259f2f153d4f83751cba6a16641fef237d12dad30135dfcd52529b5ee70d1`
- `angle_k_7.kmb`: `63e8e41d6fac635d3ad755e25d4acc55cd8b3d9c1c5f9c7436a490f9947648ab`
- `angle_k_8.kmb`: `7f5cdd15c6063a6f0fb5e1c4760f9c2405fa68a4f1480105d04cc94e90d9e3ff`
- `angle_k_9.kmb`: `af4e48d8c879cfef9e05006c64241b5cd337e52920e3e17de50e44aba54064ea`
- `build_stats.json`: `74c88dfa4d1e0eab431e98bdb46d1b277b5cf198b16523f5ab2e996253ecbc8b`
- `official_default.json`: `d2dfb1a671288dd744e5a2442eb917ab872625ef332d0cdd0395493d84f35082`
- `official_default.log`: `d2dfb1a671288dd744e5a2442eb917ab872625ef332d0cdd0395493d84f35082`
- `official_robust-a.json`: `d2dfb1a671288dd744e5a2442eb917ab872625ef332d0cdd0395493d84f35082`
- `official_robust-a.log`: `d2dfb1a671288dd744e5a2442eb917ab872625ef332d0cdd0395493d84f35082`
- `official_robust-b.json`: `d2dfb1a671288dd744e5a2442eb917ab872625ef332d0cdd0395493d84f35082`
- `official_robust-b.log`: `d2dfb1a671288dd744e5a2442eb917ab872625ef332d0cdd0395493d84f35082`
- `per_loader_costs.json`: `043cd4afe9c459f14e61bf36079d2095838fa05ae12ec80dadf7e9bdc1cd80ea`
- `phase_cover_results.json`: `b8ae16dfd043d1a6682fffc6466c2e4f4d5acff1e99a09e87ab5cd0e7f63aae7`
- `submission.npz`: `1025cce6767c82dc5804b77e95e5066abfbf783832aa5879ca47b40e7bdfd244`
- `xor_contract.json`: `3dbd3a60519aab458daa44d4e49b5bbbe9c4463607a9819594fd9161fddff28a`
- `xor_contract_seed12345.json`: `4f22368b21e06b1d1cdb43fc3bd8913e6cca336b8024671a4652063e52c9a2e9`
- `xor_contract_seed12345.log`: `2ad4ee300b6f952315dd3f4b82ea0a30b6961da247301fea269c703163bb9188`
- `xor_contract_seed98765.json`: `1dda9d8d8ae0e38652a58daca65c47a3c7fb8d50c7ebc8445865f3418692856b`
- `xor_contract_seed98765.log`: `36f4dd48d457595bcddc770e30c6551ca14b088c634edb5826e2bf5e3ce1b1a1`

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
- `prev_df-cx/out/public_lower11.npz`: `8fcc91c781ebdc4a18042e12f86073c4a02bbd0c8a637809df7caf575a179a9d`
- `prev_df-cx/out/public_lower12.npz`: `61a47f59ebf292cf9c5fd4d8b4ff7f46ba18ce8c2aef3dab3fbb3218979d2441`
- `prev_df-cx/out/public_lower13.npz`: `9218ea0b462255ff2ff3b34b73f7cb2e591df4fb928ac2ffa79fc2b2b01465f0`
- `prev_df-cx/out/public_lower14.npz`: `2cbcbd0e1844bec1c806558c3ee18b97b42f34f4eba72cbcc8874e1706b4ff91`
