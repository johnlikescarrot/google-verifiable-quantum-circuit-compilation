# NOTES: gpt-oss-120b (MXFP4) on fusion windows, try-check-fix loop + push-back (Colab G4), 2026-11-17 PKT

Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.

Labels: [M] measured, [Mo] from memory/earlier records, [I] inferred. Times PKT (from `date`).
Colab: ULTRA only (/Users/asad.ali/Quantum-Kaggle/tools/colab_ultra.sh), session **gptoss** (one G4). Not touched:
fuspush and any other session. Cap 12 units; hard stop 15:50 PKT (aim 15:40); under 1 h of G4 time.
Base (read only, nothing edited there): research/llm_loop_fusion_20261117 (this morning's Qwen3.8-27B loop pilot):
src/ (wcheck.py, kmscan.py, winlib.py, loopfb.py unchanged copies), windows/tasks_loop.json (same 19 windows, same
prompts), colab/ helpers copied and adapted.

## 14:36-14:42 PKT design [M unless marked]
- Model: openai/gpt-oss-120b, native MXFP4 checkpoint (config quant_method mxfp4; attention, router, embeddings,
  lm_head unquantized), downloaded without original/ and metal/: 65,276,871,743 bytes in 209 s.
  config max_position_embeddings 131,072 (YaRN factor 32 over 4,096 is built into the checkpoint; alternating
  sliding window 128 / full attention, 36 layers) -> max_model_len 131,072 = the native maximum context.
- Serve = vLLM gpt-oss recipe command (`vllm serve <model>`; plus --async-scheduling, present in this vLLM's help)
  on vLLM 0.33.0 (same install as this morning): --max-model-len 131072 --max-num-seqs 8
  --gpu-memory-utilization 0.92 (as this morning), KV dtype default (bf16; the recipe does not use FP8 KV).
  Documented fallback prepared (VLLM_MXFP4_USE_MARLIN=1, no async) - NOT needed.
- Reasoning effort "high" per request (chat completions `reasoning_effort`, rendered by vLLM's harmony path);
  sampling T 1.0, top_p 1.0 (OpenAI's gpt-oss recommendation [Mo]; the HF README/generation_config give no values
  [M]). Previous assistant turns go back as final content only (harmony drops earlier analysis).
- Per request max_tokens = 131,072 - prompt tokens (/tokenize, which matched the served prompt count exactly in the
  smoke) - 512 margin. No wall-clock timeout per request.
- Loop (colab/loop_run.py, copy of this morning's with only these changes): up to 4 rounds per window; stop at the
  first valid answer. PUSH-BACK rule: a NO_CHEAPER on a window with headroom > 0 (all 19) is answered with the
  exact proven lower bound, the original cost and the headroom and a request for another real attempt; at most 2
  push-backs per window, each adds one round to the limit (so at most 6 answers); a NO_CHEAPER after 2 push-backs
  ends the window. Checker messages otherwise identical to this morning (loopfb.py unchanged). Seeds 13000 +
  100*order + round. Mock-server test on the Mac (light): W03438 NO_CHEAPER x3 -> 2 push-backs then stop; W02975
  not_cheaper -> feedback -> valid in round 2.
- Window order (slots take the next window): W03438, W03456 (known -0.25, Qwen false NO_CHEAPER), W02975, W02950,
  W02898 (easy controls), then the 14 unsolved by refined headroom: W02782 (4.0), W01781, W00900, W02847, W00571
  (3.0), W03876 (2.75), W03862, W03402, W00139, W03868 (2.0), W03873, W02545, W02836, W03207 (1.5).

## 14:38-14:45 PKT session, server, smoke [M]
- Session gptoss (ULTRA, G4) created 14:38:28-14:38:32 PKT. ULTRA balance 750.41 CU just before (rate 10.05/h =
  another agent's fuspush G4). VM: RTX PRO 6000 Blackwell Server Edition 97,887 MiB, compute capability (12, 0),
  48 vCPU, 176 GB RAM, Python 3.13.16; vLLM 0.33.0, torch 2.14.0+cu132, openai_harmony importable.
- Generation HARD_END 15:30:00 PKT; Mac watchdog (colab/watchdog.sh) uploads STOP_GEN and stops the session at
  15:34:00 PKT (+ up to 3 min wait) unless stopped by hand first. Mac: mac_driver.sh keepalive only.
- vLLM gpt-oss WORKS on this Blackwell GPU in try 1: MXFP4 MoE via MarlinExperts (auto-selected), FlashInfer
  attention (decode backend xqa, arch sm120), model 66.14 GiB, engine init 100.8 s (compile 11.4 s); ready
  ~14:44:56 PKT (~6.5 min after session creation). KV 18.93 GiB = 489,548 tokens, "Maximum concurrency for
  131,072 tokens per request: 3.73x" -> CONC = 3 slots (3 x 131,072 = 393,216 <= 489,548: no preemption possible).
- Smoke PASS: A all 5 control solutions valid with the known savings, own text not_cheaper; B S01 at effort low:
  220 tokens, 1.3 s, reasoning/content split, valid; C /tokenize 919 = served 919; D 3-message follow-up accepted.
- Loop started ~14:45:00 PKT: W03438, W03456, W02975. Server: ~335 tok/s total with 3 running (~112 per stream).

## 14:45-15:30 PKT loop [M unless marked]
- 14:46 W02975 r1 bad_resource ("PUSH_CONDITION if q30": qubit used as a condition bit) -> r2 VALID 0.5 -> 0.25
  (20,156 tokens, 198 s; 6 ops).
- 14:50 W03438 r1 and W03456 r1: bare NO_CHEAPER (29,753 / 32,289 tokens) -> push-back 1 each.
- 15:03 W03438 ended NO_CHEAPER after 2 push-backs (3 answers, all NO_CHEAPER; r2/r3 with a 750 / 2,904-char reason).
- 15:17 W02950 VALID in r5, 0.5 -> 0.375 (41,810 tokens, 444 s; 17 ops): r1 not_equivalent, r2 bad_syntax
  ("CCX q21 q7 b9107"), r3 not_equivalent, r4 NO_CHEAPER -> push-back -> r5 valid. The push-back produced this find.
- 15:19 W03456 ended NO_CHEAPER: r1 NC, r2 NC (2 push-backs), r3 a real window (not_equivalent), r4 NC (no push left).
- 15:30:00 HARD_END cut 3 in-flight rounds: W02898 r6 (22,707 tokens), W01781 r2 (17,423), W02782 r3 (26,180).
  RUN_DONE reason HARD_END, 2,715 s; ALL_DONE 15:30:20; results/loop_final.tgz (922,654 bytes, sha256 0926ee6d...)
  downloaded 15:30:36 and unpacked to results/vm/.

## 15:30 PKT END: session gptoss STOPPED BY HAND [M unless marked]
- Stopped 15:30:46-15:30:48 PKT; watchdog disarmed (exited 15:30:56). After the stop `sessions` lists only edge0f
  (another agent's G4); Active assignments 1, rate 10.05/h (= edge0f). Lifetime 14:38:32-15:30:48 = 52 min 16 s =
  ~8.75 units at 10.05/h [I] (cap 12). ULTRA balance 750.41 -> 727.89 (-22.52 account-wide, includes fuspush and
  edge0f). Mac helpers of this run: none left running.
- Server: 0 preemptions, 0 waiting, max 3 running, KV peak 20.6 %, 292 tok/s mean generation over 2,700 s; per-stream
  median 97.1 tok/s (Qwen this morning: 64.9).
- 25 rounds, 793,639 generated tokens (727,329 in 22 finished rounds + 66,310 in 3 cut). Finished rounds all
  finish=stop, none near the cap (max_tokens >= 126,874). Tokens per answer: median 34,677, mean 33,060, min 6,196,
  max 65,014 (50 % of the budget); round time median 341 s, max 671 s.
- Statuses (25): 11 NO_CHEAPER (4 a bare word), 4 not_equivalent, 3 bad_syntax (bit used as a qubit), 2 bad_resource
  (qubit used as a condition bit), 2 valid, 3 cut.
- Push-backs: 9 given (W03438 2, W03456 2, W02898 2, W02950 1, W02782 1, W01781 1). Answers after a push-back:
  1 valid (W02950), 2 not_equivalent, 1 bad_syntax, 1 bad_resource, 3 NO_CHEAPER again, 1 cut.
- Window finals: valid 2 (controls W02975 r2, W02950 r5); NO_CHEAPER 2 (W03438, W03456: known -0.25, false "no" even
  after 2 exact-bound push-backs each); cut at HARD_END 3 (W02898 control in r6 = its last allowed round, W02782,
  W01781); not started 12 (W00900 ... W03207).
- NEW valid finds (non-control): NONE. Nothing for stage a. Valid control texts: results/vm/out/loop/valid/.

## Comparison with Qwen3.8-27B (this morning, same windows, same prompts, same checker) [M unless marked]
src/compare_qwen.py -> results/compare_qwen.json. Not like for like [I]: Qwen 262k context, 5 slots, 6 rounds, no
push-back, ~2.6 h of generation; gpt-oss 131k context, 3 slots, 4 rounds + push-back, 45 min.
| window | gpt-oss-120b | Qwen3.8-27B |
|---|---|---|
| W03438 (known -0.25) | NO_CHEAPER x3 (2 push-backs), 30k/37k/39k | NO_CHEAPER r1, 113k |
| W03456 (known -0.25) | NC, NC, not_eq, NC (2 push-backs), 32k/65k/62k/39k | NO_CHEAPER r1, 137k |
| W02975 (control) | valid r2 (6k + 20k) | valid r1, 25k |
| W02950 (control) | valid r5 after 1 push-back (156k total) | valid r1, 64k |
| W02898 (control) | not solved: 5 answers + r6 cut (2 push-backs) | valid r1, 29k |
| W02782 (4.0) | NC -> push -> bad_resource -> r3 cut | 3 not_eq then NC (4 rounds) |
| W01781 (3.0) | NC -> push -> r2 cut | NC r1 |
- Controls solved: gpt-oss 2 of 5, Qwen 3 of 5. Both refuse W03438/W03456. New finds: 0 for both.
- Tokens per answer, same 7 windows: gpt-oss median 34,677 vs Qwen 95,054; gpt-oss ~1.5x faster per stream.
- Format errors: gpt-oss 5 of 22 finished answers (bit/qubit mix-ups) vs Qwen 2 of 30.

## Verdict [I]
gpt-oss-120b is not worth more runs on this task: cheaper and faster per answer, but it solved fewer controls than
Qwen, still gave a false NO_CHEAPER on both known -0.25 windows after exact-bound push-backs, and made more format
errors. The push-back rule itself did turn one NO_CHEAPER into a valid find (W02950), so it is worth keeping in
any loop.
