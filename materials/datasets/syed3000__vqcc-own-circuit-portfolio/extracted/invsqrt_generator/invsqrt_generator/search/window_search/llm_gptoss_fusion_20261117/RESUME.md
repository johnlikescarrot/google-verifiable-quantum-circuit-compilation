# RESUME: gpt-oss-120b (MXFP4) fusion-window loop + push-back test (Colab G4), 2026-11-17 PKT

Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.

Folder: /Users/asad.ali/Quantum-Kaggle/research/llm_gptoss_fusion_20261117 (NOTES.md = timestamped numbers, [M]/[Mo]/[I]).
Colab: ULTRA only, /Users/asad.ali/Quantum-Kaggle/tools/colab_ultra.sh, session **gptoss** (one G4). Never touch other
sessions (fuspush, ...). Cap 12 units; hard stop 15:50 PKT. No heavy compute on the Mac.
Base folder llm_loop_fusion_20261117 is READ ONLY (copied from).

## Layout
- src/: wcheck.py, kmscan.py, winlib.py, loopfb.py (unchanged copies), compare_qwen.py (vs this morning's Qwen loop).
- colab/: setup.sh (vLLM 0.33.0 + gpt-oss-120b download), pipeline.py (serve -> smoke_gptoss.py -> loop_run.py ->
  tarball -> ALL_DONE), loop_run.py (loop + push-back), mac_driver.sh (keepalive), watchdog.sh (15:34 stop),
  vmcmd.sh (short VM commands via jobrunner upload: a second exec queues behind the keepalive), watch.sh (status).
- windows/tasks_loop.json: same 19 windows and prompts as this morning.

## Control
- Stop generation now: upload any file to /content/ctl/STOP_GEN.
- Stop the session by hand: `colab_ultra.sh stop -s gptoss`, then `touch logs/STOPPED_BY_HAND`, then `sessions` / `usage`.

## State 15:31 PKT 17 Nov: COMPLETE, session gptoss STOPPED by hand (15:30:48 PKT, ~8.75 units [I])
- Results (Mac): results/loop_final.tgz -> results/vm/out/ (kv.json, smoke/, loop/ = rounds.jsonl, windows.jsonl,
  raw/ = all 25 rounds with reasoning + content + messages sent + feedback, valid/, metrics.jsonl, vllm_try1.log).
  results/compare_qwen.json = per-window comparison with this morning's Qwen loop.
- Outcome [M]: 7 windows started, 25 rounds, 0.79M tokens, 0 preemptions. Valid: controls W02975 (r2), W02950 (r5,
  after a push-back). W03438/W03456 NO_CHEAPER after 2 push-backs each. W02898, W02782, W01781 cut at HARD_END.
  0 new finds. Nothing is running.
