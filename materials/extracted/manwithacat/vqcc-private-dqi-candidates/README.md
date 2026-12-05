# VQCC Quantum Voodoo (QV2, 22 Nov 2026)

Our build line aimed at prize-eligible submissions: every circuit comes from generator code we can run, not from a
public compiled circuit taken as input and optimised (the hosts' rule, as clarified by Tanuj Khattar:
https://www.kaggle.com/competitions/google-verifiable-quantum-circuit-compilation/discussion/756131#3557120).

- **invsqrt** `50f0140e0b6f`: Team ThemBones' generator (https://www.kaggle.com/datasets/danishlynxthembones/vqcc-thembones-milestone-generators), rebuilt by us, with one generator change
  (the guard-wire lend at block 29; idea credited to Almond Labs). Matt Liston's kit also rebuilds these bytes.
- **DQI** `3c03fa53dd86` (new in QV2): Matt Liston's generator (https://www.kaggle.com/datasets/mliston/vqcc-milestone-generators-32-30740), his compiler on Syed Asad Ali's v12
  decoder source, rebuilt by us byte for byte. 889 qubits.
- **chemistry**: Team ThemBones' 7-bit table and 15 loaders, with weights refitted and gauged by our own refit tool.

**Our interpretation, stated plainly.** Team ThemBones' chemistry table and loaders are pinned results of searches
whose seeds are not all published. We treat these pinned files as outputs of their published tools
(COMPLIANCE.json, "pinned_generator_outputs", each with its SHA-256). Whether the hosts agree is for them to decide.
Credits: Team ThemBones (Danish Ali), Matt Liston, Syed Asad Ali, Almond Labs, and the authors their NOTICE files
name.


## Built in the notebook (from 23 November 2026)

The Quantum Voodoo 2 notebook now builds all three circuits in its own Kaggle run from generator source: Matt Liston's kit (`mliston/vqcc-milestone-generators-32-30740`, Apache-2.0), which carries team ThemBones' generator release v2 unchanged and Matt Liston's DQI compiler, followed by our chemistry refit. The circuit files in this dataset are the earlier builds from the same generators, kept for comparison; `COMPLIANCE.json` lists every input.

## Chemistry loaders rebuilt (25 November 2026)

Ten of the fifteen chemistry angle loaders (`angle_k_2, 3, 4, 6, 8, 9, 10, 12, 13, 14`) are now rebuilt by our own tool,
`h8-loaders` (folder `generator_changes/h8-loaders`, embedded in the notebook). It keeps ThemBones' 68 + 6 cached
address functions, adds 8 cached bank functions read only on low columns 7 and 14, and re-solves the products around
them: 221-223 -> 219 Toffolis on the 24-output loaders and 217 -> 215 on the 23-output ones, all at 128 qubits
(3,468 -> 3,444 angle Toffolis per pass). The idea of cached bank functions on two low columns was first shown in
goodpjw2008's and maoxin123's public loaders; our code and plans are built from QV2's own target and read no public
loader. The plans are pinned outputs of the tool's own search (`h8_loaders.py search`), listed with hashes in
`plans/MANIFEST.json`; the notebook replays them. Folder `chemistry/ab58f03091f1` holds the family built locally from the same tools (local official verifier PASS
254,426,992.61); the notebook rebuilds it on Kaggle, where its own refit run lands at the score below.

Notebook run (manwithacat/qv2-generator-build-private v4 (25 Nov)): chemistry official verifier PASS at 254,428,823.45 (was 255,340,760.33,
-0.357%); default-salt GM 32.21919 (was 32.18078).

## Unused angle words as free cells (1 December 2026)

The last chemistry loader, `angle_k_14`, is rebuilt once more. The official reconstruction never reads 2,400 of the
table's angle words (the same cells in every loader), so their values are free. Our tool now treats those cells as
don't-cares when it solves loader k14's readout, and the table takes whatever the loader writes there (102 unused words
change; every word the reconstruction reads is unchanged). k14 drops 215 -> 213 Toffolis at 128 qubits (3,444 -> 3,442
angle Toffolis per pass). The idea of re-choosing unused words comes from goodpjw2008's public loaders (v18-v20); our
plan is built from QV2's own table and reads no public loader. Only k14 is changed: on the other loaders the re-chosen
words feed the next loader in the chain and break its plan. The plan, the unused-cell mask and the loader map are
pinned in `generator_changes/h8-loaders/plans` (`k14_h9.json`, `qv2_dead_mask.npy`, `H9.json`). Folder
`chemistry/b37d41fa3b44` holds the family built locally from the same tools (local official verifier PASS 254,350,976.18,
-0.030% against the H8 family's 254,426,992.61).
