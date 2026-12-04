# RESUME: Edge0-145B short test on fusion windows (Colab G4), 2026-11-17 PM PKT

Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.

Folder: /Users/asad.ali/Quantum-Kaggle/research/llm_edge0_fusion_20261117 (NOTES.md = timestamped numbers, [M]/[I]).
Copied (read only) from /Users/asad.ali/Quantum-Kaggle/research/llm_loop_fusion_20261117 (Qwen loop, checker, tasks).

## Layout
- model_card/: HF API listings of the 4 Edge0 builds, 145B q3k/NVFP4 cards + model.json/start.sh, repo_docs/ (EDGE0.md,
  edge0-infer docs, launch template edge0-145b-template.json, serve/server.py, requirements).
- src/: checker copies (wcheck, kmscan, winlib, loopfb), compare_edge0.py (-> results/compare_edge0.json).
- colab/: setup_edge0.sh + dl2.sh (VM download/build), mkcfg.py + server_edge0.sh (vendor server), smoke_edge0.py,
  loop_edge0.py (Qwen loop + push-back rule, no /tokenize), run_loop.sh, watchdog_edge0.sh, poll.sh, finish.sh.
- results/: loop_final.tgz -> vm/out/ (smoke.json, server_p4.log, run_p4.json, loop/ rounds.jsonl windows.jsonl raw/),
  compare_edge0.json, qwen_compare.json (copy of this morning's).

## State 15:36 PKT 17 Nov: COMPLETE, session edge0f STOPPED by hand (15:35:38 PKT, ~9.5 units [I])
- Edge0-145B-q3k on edge0-strata (commit 2843f8a), OpenAI endpoint, parallel 2 used (4 tried first, too slow).
- W03438 r1 and W03456 r1: windows claiming 3.0 vs 3.5, both NOT EQUIVALENT; r2 both cut at HARD_END. 0 push-backs,
  0 valid. Controls and unsolved windows not reached. Nothing running.
