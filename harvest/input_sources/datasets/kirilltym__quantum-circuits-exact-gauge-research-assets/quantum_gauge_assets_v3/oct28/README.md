# Exact Gauge on R8/B143/C60 Chemistry

Current candidate: 344812530.9004197 chemistry cost, full unchanged official verifier PASS, 78080 shots. This is a local result, not a Kaggle Public Score.

Source archive: SomeJoint V16 (363136733), https://www.kaggle.com/code/somejoint/quantum-circuits-22-63-local-gm-full-xor-chem. Only augmented coefficient columns change; U, angle words, tree, and all 17 circuits stay fixed. Full-XOR loader contract retained.

The notebook authenticates the source archive and official inputs, rebuilds all 15 loaders from retained source and frozen plans, applies selected_rotation.npy, checks augmented Gram invariance, re-verifies chemistry, and emits submission.zip. Source factor and compiler are Apache-2.0 as released by SomeJoint; full notices remain in NOTICE.md and upstream/.

Local reproduction on an Apple Silicon Mac: copy this folder to a writable directory with NumPy and PyTorch MPS installed, then run mps_pair_search.py. All search tensor operations use MPS; this script writes gauge_O.npy and mps_gauge_report.json beside itself. The saved result is subsequently projected and polished in float64 on Kaggle CPU, using float64_pair_polish.py and the full official verifier. Set QCC_RESEARCH_WORK to a writable stage containing baseline/dfthcsos/submission.npz and polish_start.npy, and pass the official competition root as its argument.

Research outcomes: exact pair gauge selected; four-column MPS search was weaker; cache cover and phase recalibration yielded no verified gain; offset fit passed but raised complete cost; approximate joint fits not selected. Never search verifier salts or reduce default verification strength.
