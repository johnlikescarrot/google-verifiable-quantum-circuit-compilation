# Provenance

Built a clean-workspace family for the public Heliosli/Syed words. Source arrays are read-only; the `submission.npz` in this candidate is a byte copy of the supplied public-best factorization and words. The factorization and all 1,220 angle rows are unchanged.

The compiler starts from the prior exact product decompositions (`public_decomp0.npz` through `public_decomp14.npz`) and the reusable circuit builder in `prev_df-cx/out/tools/bundle/ours/emit.py`. It uses 69 clean y-basis product ancillas and at most eight clean z-monomial ancillas, emits each product directly as XOR into its destination word bit (no payload bit serves as scratch), then erases cached ANDs with `del_and` (HMR plus conditional phase correction). The phase planner chooses monomial dependency DAGs by disjoint address-bit partitions; in particular, loader 7's address mask 15 can be formed from cached masks 3 and 12, avoiding a ninth live cache. All work ancillas are clean at the circuit boundary.

`emit_compliant.py` includes a deterministic exact truth-table check over all 1,220 valid addresses, all 40 output bits, phase safety, and clean workspace. The independent `xor_contract.py` then tested every address on zero, verifier, and random 40-bit payload inputs. Results are in `xor_contract.json` (8 trials, seeds 12345 and 98765). The unmodified official verifier passed at default, `robust-a`, and `robust-b`; the full JSON files are included.

## Toffoli cost

The non-compliant public per-angle counts sum to 4,152 Toffolis per forward family pass. This family uses 4,453, a compliance premium of 301 (+7.25% on ANGLE Toffolis). The official score is 311,726,359.1872; this is a compliant baseline, not a score improvement over the non-compliant public number. The per-loader comparison is in `per_loader_costs.json`.

## SHA-256

Compiler and candidate artifacts:

- `out/tools/emit_compliant.py`: `969f5500205f0b2a3898354cbc81048ff0aee386125c7bc43bc6d8c861d34ae7`
- `out/candidates/public_clean/angle_k_0.kmb`: `4d8955a575d948ab3bceb13addc3c08fe67431badae45d130007276d9623a27d`
- `out/candidates/public_clean/angle_k_1.kmb`: `eb6cfc2112d302afe1119fe4c9cb4a6aa5da4325af8a1b45f431e615f5f19436`
- `out/candidates/public_clean/angle_k_2.kmb`: `9922b0626269f3a4af7d4d6139e1dc3d2033baccca9f630a98c71b21985b5245`
- `out/candidates/public_clean/angle_k_3.kmb`: `4217d434110232677f28a1303e734457a7701e56cb035086d613319a3bfe858a`
- `out/candidates/public_clean/angle_k_4.kmb`: `d41c4d3aeee5ad09da8f74892ca5b6bba08553e371c9c48f51a90970fea6f012`
- `out/candidates/public_clean/angle_k_5.kmb`: `d0ad88f2a351fd3b22b76c96025212a6bb127d76ea3f4d58af734d2022557cfd`
- `out/candidates/public_clean/angle_k_6.kmb`: `d2a19972c20acfae1c3493591d3234ae9b319a38a30a1cf4c11c346b83390ee2`
- `out/candidates/public_clean/angle_k_7.kmb`: `436fd1654d85767f2086950935b56b3645880b352877ab78bfe87445230fe91e`
- `out/candidates/public_clean/angle_k_8.kmb`: `19d432662394964208b217ca1dbdb3c773afa042ba81a32a38d149f8514483ec`
- `out/candidates/public_clean/angle_k_9.kmb`: `28936bb62d218980611870bc7ba249eb882e1e911247e40579f6439daa4c9a04`
- `out/candidates/public_clean/angle_k_10.kmb`: `a5e44343cba56426af8d3feab49238c497417f843a48eba77052910ed840a382`
- `out/candidates/public_clean/angle_k_11.kmb`: `7e76b42cc9daa575180e84ab8488226ca6fae5107f44532f667d009b19d401e1`
- `out/candidates/public_clean/angle_k_12.kmb`: `8905d6e19aebb56670e6226d3e4160a7106cdc147765686ea2f51547ca407d54`
- `out/candidates/public_clean/angle_k_13.kmb`: `c8c3c626365c91ba07013610e93e1233ebd80e7a9d059fbbad71d289fda241bf`
- `out/candidates/public_clean/angle_k_14.kmb`: `9f646aa06fbc14d3e04c2bfc86e8eca22d733fcc676aee871e17fd5748f26afe`
- `out/candidates/public_clean/submission.npz`: `1025cce6767c82dc5804b77e95e5066abfbf783832aa5879ca47b40e7bdfd244`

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
