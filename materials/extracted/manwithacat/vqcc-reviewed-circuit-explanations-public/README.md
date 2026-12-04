# Reviewed VQCC circuit explanations

This dataset supplies optional prose to the Friends notebook. Each JSONL row is keyed by the full SHA-256 of one public circuit and a reviewed comparison circuit. The explanation is a reviewer-approved summary of a Kaggle Benchmarks model response, with source attribution and an evidence hash. It does not choose circuits or change verifier scores.

Version 1 contains two inverse-square-root cases: Akmal Xodarev (busyaprime), [notebook v10](https://www.kaggle.com/code/busyaprime/lb-22-72431-22x-cheaper-than-google-s-circuits), and Ahmed Berat Özer, [notebook v15](https://www.kaggle.com/code/ahmedberatozer/quantum-ai-df-thc-group-compression). The source circuits and comparisons are distributed separately in the Apache public circuits dataset. Byte and exact-window analyses are recorded in the project workbench; the reviewed prose states their limits.

The model was Gemini 3.8 Flash on a private development benchmark. Codex reviewed the source evidence and corrected the display prose. A 10/10 score means the response met this pilot rubric on the available packet, not that it discovered a new circuit or that the benchmark generalizes. Seven other pilot cases remain unaccepted.

Copyright 2026 James Barlow for the compilation and reviewer prose; original circuit authors retain credit as named. Apache-2.0.
