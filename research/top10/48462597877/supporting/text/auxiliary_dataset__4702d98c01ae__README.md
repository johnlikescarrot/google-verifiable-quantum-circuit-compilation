# VQCC Own-Circuit Portfolio v17 · a 28.71 stack

Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0 (see LICENSE and NOTICE).

Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and
Opus 5.5), with Claude Science supporting the research.

Lineage and licence terms (Apache-2.0, Section 4(d)): every redistribution of these files, and of any work derived from
them at any number of steps removed (a fork of a fork of a fork, however many levels down), must carry the NOTICE file
(or its full attribution text) in a readable place and must name Syed Asad Ali as the original builder in its credit or
lineage line, before any later contributors. Improvements by others are welcome; credit them after the original builder.

| File | What it is | Cost | Ratio |
|---|---|---:|---:|
| `invsqrt.kmb` | inverse square root: 43 qubits, 1,436.09 mean Toffolis, 34 rotations | 72,440.35 | 28.669 |
| `dqi.kmb` | DQI decoder: 890 qubits, 356,981 mean Toffolis, 0 failed shots | 336,846,688,159 | 72.554 |
| `dfthcsos__*` | chemistry: 15 loaders (4,028 Toffolis per pass) and `submission.npz` (`__` stands for `/`) | 295,006,518.97 | 11.375 |
| `SHA256SUMS` | SHA-256 of every circuit file | | |

Geometric mean **28.71** (local verifier receipts; the hosted score is the reference).
All three circuits come from our own generators, included here as source archives (`SOURCES.sha256` lists their hashes):

| Archive | Rebuild command | Output |
|---|---|---|
| `invsqrt_generator.zip` | `python -B build.py --out <empty directory>` | `invsqrt.kmb`, SHA-256 70fe5f79..., with `build_receipt.json` recording every stage (Q43 parent 38a1ccdc, Stack-4 fd12a9f4, F13 3671564e, F16+ b9f7d270, final 70fe5f79) |
| `dqi_generator.zip` | `python build.py --profile stack100 --out <empty directory>` | `dqi.kmb`, SHA-256 a31716fa... (official verifier 336,846,688,159.41, 0 value / 0 phase errors) |
| `dfthcsos_generator.zip` | `python rebuild.py --submission submission.npz` | the 15 `angle_k_*.kmb` loaders, byte-identical (`rebuild_verification.json`), from the table and our certified loader plans |

The chemistry table `submission.npz` (SHA-256 07f81f5f...) is our own fitted and 8-bit-rounded table. `dfthcsos_generator/table_chain/` holds the code and inputs that built it, at the paths and hashes listed in `PROVENANCE.md`. `invsqrt_generator/search/` holds the searches that found the fusion generator's selected rewrites and cuts (not needed to rebuild the circuit). Randomised searches cannot be replayed bit for bit, so their selected outputs ship as data next to the code that produced them.
Requirements: Python 3.13 with NumPy, and the kickmix engine and verifiers from the official task data.

The companion notebook *VQCC Own-Circuit Portfolio Notebook* turns these files into `submission.zip`.
