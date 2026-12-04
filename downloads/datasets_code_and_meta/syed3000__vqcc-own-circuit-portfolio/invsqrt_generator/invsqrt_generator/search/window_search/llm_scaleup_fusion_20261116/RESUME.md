# RESUME: Qwen3.8-27B-FP8 scale-up on the qualified Q43 fusion circuit (Colab G4), 2026-11-16/17 PKT

Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.

Folder: /Users/asad.ali/Quantum-Kaggle/research/llm_scaleup_fusion_20261116 (NOTES.md = timestamped numbers, [M]/[I]).
Colab: ULTRA only, /Users/asad.ali/Quantum-Kaggle/tools/colab_ultra.sh, session **fusq38** (G4). Never touch other sessions
(ntlkimi, rotrefit1, d1fin, ntl*...). Coordinator order 22:40 PKT: NO compute on the Mac (uploads/downloads/logs only);
everything (facts, selection, checking, stage b, kme) runs on the VM.

## Layout
- circuit/row25.kmx: kmx export of research/fresh_round_20261113/row25_q43_1465p25/x/invsqrt.kmb (sha 38a1ccdc..., round trip exact).
- src/: kmscan.py, xmsim.py (scanner copies), winlib.py (windows, exact reachable table, facts), harvest.py, facts_run.py
  (facts + dead bits + exact dead-qubit flip test), wcheck.py (stage-a checker + exact lower bound), select_build.py
  (bounds, ranking, prompts), make_controls.py / add_controls.py (P01 control, S01 smoke), splice.py (stage b part 1).
- colab/: setup.sh, p64_setup.sh (reproduce.py -> prove64 workspace), pipeline.py (VM: Phase 1 -> vLLM -> smoke -> run),
  run_scale.py (gated run), smoke.py, keepalive.py, mac_driver.sh (keepalive + stop at ALL_DONE), poll.sh (wakes on
  NEW_VALID / gate / done), stageb.sh (VM: splice + exact proof + prove64 + kme 4 salts).
- windows/: windows_cand*.json (harvests), controls.json. results/live/: polled status. upload/: bundle + kits.

## VM paths
/content/work (bundle), /content/out (phase1 outputs, tasks.json, run/ = results.jsonl, raw/, valid/, NEW_VALID,
GATE_PASS|GATE_FAIL, RUN_DONE, status.json), /content/p64 (READY when the prove64 workspace is rebuilt),
/content/stageb/<name>/ (stage b outputs), /content/ctl (STOP_GEN, ABORT, smoke.go|smoke.skip).

## Control
- Stop generation now: upload any file to /content/ctl/STOP_GEN (run_scale stops, pipeline tars, writes ALL_DONE, the
  Mac driver downloads and STOPS the session).
- Stage b for a valid proposal: download /content/out/run/valid/<task>_<i>.json, write its "window" to a file, upload to
  /content/stageb/<name>.txt, then exec colab/launch.py with CMD="bash /content/stageb_kit/stageb.sh <task> /content/stageb/<name>.txt <name>".
  (Only uploads + launch.py are safe while keepalive runs? launch.py is a second exec: it returns at once; the rule is no
  long second exec.)

## IMPORTANT: second exec queues behind the keepalive
While mac_driver.sh's keepalive exec is attached, any other `exec` waits behind it. VM jobs are started by UPLOAD
only: put a script at /content/jobs/<name>.sh; colab/jobrunner.py (running on the VM since 23:17) runs it once
(log <name>.sh.log, exit code in <name>.sh.done). Inputs go to /content/jobs/ too (upload cannot create directories).
Stage b for new valid finds runs automatically (stageb_watch.py -> /content/stageb/<name>/, INDEX.jsonl).

## State 23:55 PKT (session fusq38 running; gate PASSED)
- Gate PASS at 3,600 s: W02975 (2 CCZ -> 1, -0.25 expected Toffoli), stage (b) PASS (exact proof, prove64 QUALIFIED
  1465, kme 4 salts PASS). Two delivered versions: A no gauge kmb 18d93ec5 (results/stageb/q43_W02975_0/), B with the
  rotation-refit gauge kmb 37abc49d (results/gauge/; prove64 margin 25,408,911; kme worst 73710.874).
- CCZ merge scanner (exact, +facts): only the W02975 group exists on row25 (results/ccz, results/cczf).
- Run continues to at most 7 h of generation (HARD_END 06:15 PKT) with the 2-empty-hours early stop; at the end the
  pipeline tars results and writes ALL_DONE, mac_driver downloads results/run_final.tgz + run_raw.tgz and STOPS fusq38.
- If a new valid appears: stage b runs on the VM; then restack with W02975 (disjoint lines) and rerun job_gauge.sh
  with /content/jobs/gauge_cand.txt pointing to the new stacked kmx.

## State 03:55 PKT 17 Nov: COMPLETE, session fusq38 STOPPED (03:54:42 PKT, ~53.6 units [I])
- Deliverables (Mac copies): results/stack3/ (no gauge, kmb 11dc2e54..., prove64.json, kme_*.json, xm_vs_row25.json),
  results/gauge_stack3/ (gauge, kmb d5053bca..., gauge_fit.json, prove64.json, xm_vs_agent_gauged.json, kme_*.json);
  earlier stacks: results/stageb/q43_W02975_0, results/stageb/q43_W02950_1, results/stack2, results/gauge_stack2,
  results/gauge (W02975 + gauge). Scanner outputs: results/ccz, results/cczf, results/prod2.
- LLM answers: results/vm/out/run (pass 1) and results/vm/out/run2 (pass 2): results.jsonl, raw/, valid/, metrics.jsonl.
- Nothing is running. Next ideas: CCZs whose product is the DIFFERENCE of a wire across any modification (not only a
  CCX), CCX-as-phase (target later HMR'd), and widening the LLM windows to the CCZ-bearing regions (all 3 savings were
  CCZ phase merges; 176 of 222 finished answers hit the 48k cap).
