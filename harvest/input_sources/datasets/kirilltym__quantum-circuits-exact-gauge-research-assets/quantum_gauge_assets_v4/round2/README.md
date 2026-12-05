# Exact Gauge Meets Sign-Copy QROM

We combine Ahmed Berat Özer V10 reproduced coefficient factor (363268935) with Heliosli V12 circuit release (363223215), then apply a small own MPS pair continuation. U, angle_words, tree_edges, brot and fixed-shift arrays match exactly. Only W/H2_I change. Full unchanged chemistry verification: PASS,78080shots,cost341375166.662547. This is not a new official Public Score.

Ten loaders require sign-copy encoded words bit7==bit6. The MPS audit checks all1220addresses, four encoded target patterns and two HMR streams:146400trajectories, correct words/address/clean scratch/phase. It does not certify generic dirty-target XOR. Native full verification traverses encoded batches unchanged.

Arithmetic and DQI remain byte-identical to V17, retaining our exact-hash complete native receipts (200540928/102400shots). Their official SDK file hashes are bound in the manifest.

For MPS reproduction, copy this directory to a writable folder on an Apple Silicon Mac with NumPy/PyTorch and run mps_pair_search.py --batches24 --trials8 --sweeps5, or mps_encoded_check.py for the actual encoded-loader trajectories. The code uses MPS tensor operations. Published numerical checkpoints avoid claiming cross-machine bit-identical optimizer trajectories.

New integration and MPS code: Apache-2.0. Original circuit/data authorship and rights retained in CREDITS.md, LICENSE.md and AHMED_NOTICE.md.
