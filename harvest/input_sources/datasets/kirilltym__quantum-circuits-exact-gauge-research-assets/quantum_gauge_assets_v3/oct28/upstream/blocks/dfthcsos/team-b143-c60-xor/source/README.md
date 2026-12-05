# Our team's chemistry submission, B143 C60 with full-XOR lookups: build source

`build.py OUTPUT` writes the 15 angle circuits `OUTPUT/angle_k_K.kmb` and copies `OUTPUT/submission.npz` in about three seconds, with Kickmix importable and the official verifier's `dfthcsos` package beside it (`data/comp/verifiers`). It also runs every circuit on all 1,220 addresses with 64 random words per address in the five word registers, twice: the words must become z XOR delta and then z again, with the selection, the phase and the workspace clean.

Kickmix writes each circuit through the C library's `tmpfile()`, which always uses `/tmp`, so `/tmp` must be writable: in a sandbox with a read-only `/tmp`, `to_file` ends in a segmentation fault. Kaggle's `/tmp` is writable.

- `exp/full_xor/emitter.py` and `playbook/exp/staged_b154/{paired_anf,planio,scheduler,validation_helpers}.py`: the research team's circuit emitter for full-XOR lookups and the helpers it uses, unchanged from its folder at 09:24 UTC on 28 October 2026 (`/home/jo/research/qcc/dfthcsos-1027`), in the same layout. The three helpers other than `planio.py` are byte for byte those of the block `team-b143-c60`. These five files are every module the build imports from the team's code; a build with the team's folder hidden gives every circuit byte for byte.
- `data/BUILD.json`: the team's frozen build record `exp/c60_full_xor/BUILD.json` (the same file as `exp/new_full_xor/multi.json`): each circuit's plan, schedule, Toffolis, qubits and SHA-256, with the team's own random-word audit of each circuit.
- `data/submission.npz`: the team's `exp/c60_full_xor/submission.npz` (SHA-256 `6b5bb0ad…`, the same file as `exp/c60_relation53/submission.npz`) without its `batch` record (5, int64), which the verifier does not read and its digest does not cover; the metric is known to accept integer arrays only under a few names (`tree_edges`, `angle_words`, `brot`, `kept_indices`), and `batch` is not one of them. Every other array is unchanged, written with a fixed timestamp. Not in Git: it is in the dataset below.
- `build.py`: written by Claude (Opus 5.5) after the team's `exp/new_full_xor/build.py` and its `exp/full_xor/build.py` audit. Every circuit must have its recorded SHA-256 and pass the random-word check, the circuits must load exactly the submitted words, and the submission must have its digest `07dfbd32…`.

`data/submission.npz` and `data/BUILD.json` are also published, byte for byte, as the Kaggle dataset `somejoint/qcc-our-chemistry-b143-c60-xor`. Kaggle refuses a notebook source of 1 MB or more, so the notebook takes these two files from that dataset by SHA-256 instead of embedding them.

`source_sha256.json` pins every file but this README.
