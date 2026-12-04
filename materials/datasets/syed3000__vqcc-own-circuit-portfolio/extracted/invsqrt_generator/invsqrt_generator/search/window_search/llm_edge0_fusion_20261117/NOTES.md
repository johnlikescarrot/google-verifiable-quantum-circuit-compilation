# NOTES: Edge0-145B short test on fusion windows (Colab G4), 2026-11-17 PM PKT

Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.

Labels: [M] measured, [I] inferred. Times PKT (from `date`).
Colab: ULTRA only (/Users/asad.ali/Quantum-Kaggle/tools/colab_ultra.sh), session **edge0f** (G4). Not touched: fuspush,
gptoss (other agents). Cap 12 units; hard stop 15:50 PKT (aim 15:40). Mac: uploads/downloads/logs + watchdog only.
Base (read only, copied from): research/llm_loop_fusion_20261117 (Qwen loop, checker, 19-window task set).

## 14:37-14:44 fit check [M unless marked]
- HF org Edge0 (API, model_card/*.api.json): 4 LLM builds, all library "edge0", base_model Qwen/Qwen3.8-Flash-Next,
  license edge0-community-model-1.0 (not gated): Edge0-145B-q3k (repo 106.3 GB), Edge0-145B-NVFP4 (113.8 GB),
  Edge0-120B-q3k (93.2 GB), Edge0-120B-NVFP4 (98.5 GB). No FP8 or plain 4-bit HF build.
- 145B card: latent sparse MoE, 48 layers, 512 experts, 10 routed + 1 shared, "145B · 10.12 B active per token"
  (model.json says active_params "6.6 B"; the two numbers differ on the vendor's own pages), context 256K;
  weights Q3_K 40.81 GiB, NVFP4 47.79 GiB; plus a 51.2 GB FP8 per-layer-embedding table (ple-fp8.gguf, memory-mapped /
  read from disk, not VRAM) and a 6.0 GB skeleton gguf. Card speed (RTX 5090 D 24 GB, Q3_K): 121.2 tok/s agent decode,
  99.7 chat decode; Q3_K faster than NVFP4 on that card.
- Engine: the vendor's own **edge0-strata** (fork of Strata, MIT; CUDA 13 build from source, GitHub Edge0-AI/Edge0,
  Apache-2.0) + its Python server serve/server.py with OpenAI /v1/chat/completions (stream). No vLLM / SGLang /
  llama.cpp path is documented; the card's only routes are edge0-infer serve (which starts edge0-strata) or the model
  folder's start.sh (= serve/server.py --engine strata). No Linux prebuilt in GitHub releases (Windows/macOS/Android only).
- Server: one request at a time by default; opt-in "parallel": N (engine --batch N, 2..8 slots).
- Repo note (EDGE0.md, commit 2843f8a 2026-11-17 08:16 UTC): the all-resident verify path hung "on a 96 GB RTX PRO
  6000 Blackwell under Linux"; that commit makes it opt-in. We pin this commit.
- Choice: **Edge0-145B-q3k** (40.81 GiB weights, fits 96 GB VRAM with room for int8 KV; vendor's default build),
  revision a19f88cc07d78047c273cdb88f3250f36c143999; engine commit 2843f8a881fc583b257e83649113c9b00fb60c97; launch args =
  the vendor's edge0-infer template edge0-strata/edge0/models/edge0-145b.json (du=q8, ple-io direct, --expert-cache auto,
  --spec 4 --mtp, --max-context 131072, --kv int8) + "parallel": 4. Untrusted vendor code runs on the VM only.

## 14:38-14:47 session, build, download [M]
- Session edge0f (ULTRA, G4) created 14:38:56 PKT. ULTRA balance 749.56 just before, rate 20.10/h (2 other G4s).
- VM: RTX PRO 6000 Blackwell Server Edition 97,887 MiB (cc 12.0), driver 580.82.07, 48 vCPU, 176 GB RAM, 236 GB disk,
  CUDA 13.0 nvcc, cmake 3.31.10, gcc 13.3, Python 3.13.16.
- strata build (sm_120, -j48): 183 s incl. clone + llama.cpp pin, rc 0; server venv (uv) rc 0.
- Model download: first try fetched only 2 files (hf CLI read the extra --exclude values as file names); redo with one
  --exclude per pattern: 103,385,437,415 bytes in 298 s (~347 MB/s), excluding assets/, mmproj, latent_dense_q4.
- Server start (parallel=4) 14:46:27 PKT.
- Server ready 14:48:37 PKT: 130 s from start [M]. Engine 0.1.55: experts 37.32 GiB read at 0.43 GiB/s; "every expert is in
  the GPU cache (24576 of 24576)"; --batch 4 slot sessions 7.54 GiB; MTP draft loaded; 37,479 MiB VRAM free with
  everything loaded; context 131072; conversation cache 8 GiB RAM. /health loaded true; model id "edge0-145b-q3k".
- The server applies its own default thinking budget per request: "budget ~96.9k (max ~129k) tokens" = ~75 % of the
  room the prompt leaves [M, server log]; thinking is closed there so an answer always follows.

## 14:49 smoke PASS [M]
- A: checker on the 5 known control solutions: all valid, savings 0.25 / 0.125 / 0.25 / 0.25 / 0.25.
- B: streamed chat "17*23": content "391", reasoning split (139 chars reasoning_content), usage present
  (51 completion tokens), finish stop, ttft 0.67 s, ~97 tok/s.
- C: push-back text rendered (W03438: lower bound 3, original 3.5, headroom 0.5).

## Loop settings [M]
- Same task file, prompts, system text, checker (wcheck via loopfb, unchanged) and history rule as the Qwen loop
  (final answers only, earlier thinking never sent back). Sampling = this morning's: T 1.0, top_p 0.95, top_k 20,
  min_p 0 (no Edge0 sampling advice on its card [M]). Seeds 13000 + 100*order + round.
- Up to 4 checker rounds per window + push-back rule: a NO_CHEAPER on a window with headroom > 0 gets the exact
  proven lower bound + headroom + a request for another real attempt (at most 2 push-backs per window, counted on top
  of the 4 rounds). No max_tokens sent (server: whole remaining context, with its ~97k thinking budget).
- Queue: W03438, W03456, W02975, W02950, W02898, then unsolved by headroom (W02782 4.0, W01781, W00900, W02847,
  W00571 3.0, W03876 2.75, W03862, W03402, W00139, W03868 2.0, W03873, W02545, W02836, W03207 1.5).
- Generation HARD_END 15:35:00 PKT (loop cuts in-flight rounds, then tar). Mac watchdog armed for 15:42 PKT
  (STOP_GEN, download, stop session) unless stopped by hand first.

## 14:49-14:54 4-slot start, replaced by 2 slots [M]
- 4 slots (W03438, W03456, W02975, W02950) from 14:49:50: 36.1-36.9 tok/s per stream (~145 tok/s total), 10.9k tokens
  each at 300 s, all still thinking. At that rate the ~97k thinking budget takes ~45 min per answer = past HARD_END,
  so no answer (and no push-back test) would finish on the two priority windows [I].
- 14:54 PKT: loop restarted with 2 slots (W03438, W03456 first; server kept up). The 4-slot rounds were discarded
  (cut, no answers; the first kill missed: pkill -f matched its own shell, so the old loop ran ~40 s alongside, then
  killed by pid). 2 slots: 65.1-65.5 tok/s per stream (~130 tok/s total) [M].
- Progress [M]: at 855 s (15:08 PKT) W03438 and W03456 round 1 both still thinking, 47.6k tokens each, 58-60 tok/s per
  stream. Two Colab exec polls failed with "Connection was lost" (14:51, 15:06), the next poll worked; the VM loop and
  server were not affected.
- 15:22:19-15:22:23 PKT round 1 done [M]: W03456 97,020 tokens -> window, not_equivalent (differs q27, q29, sign);
  W03438 97,379 tokens -> window, not_equivalent (differs: sign only). Both reached the server's ~97k thinking budget
  (the server closed the thinking; both then wrote a window; finish=stop). Engine: 97,379 tokens in 1,716 s = 62.6 tok/s.
  Round 2 (exact counterexample feedback) started on both at ~15:22:25; ~12 min left before HARD_END [I: will be cut].

## 15:35 END: HARD_END, results downloaded, session edge0f STOPPED BY HAND [M unless marked]
- Loop stopped at HARD_END (RUN_DONE reason HARD_END, 2,475 s of 2-slot generation, 14:54-15:35); ALL_DONE 15:35:02;
  results/loop_final.tgz (297,449 bytes, sha256 a5c48111...) downloaded 15:35:32, unpacked to results/vm/.
- Session edge0f stopped by hand 15:35:35-15:35:38 PKT (stop rc 0); STOPPED_BY_HAND touched, watchdog exited 15:35:52.
  Lifetime 14:38:56-15:35:38 = 56 min 42 s = ~9.5 units at ~10.05/h [I] (cap 12). ULTRA balance 749.56 -> 727.04
  (-22.52 account-wide, includes the other agents' fuspush G4 until its stop ~15:08 and gptoss G4 until ~15:30, both
  stopped by their own agents, not by us). After our stop: no sessions listed, 0 active assignments, 0.00/h.
- Rounds (results/vm/out/loop/rounds.jsonl, raw/):
  | window | round | tokens | secs | how it ended | answer | checker |
  |---|---|---|---|---|---|---|
  | W03438 (control, known -0.25) | 1 | 97,379 | 1,716 | server thinking budget (96,874) wrap-up, then answer | window, claims 3.0 vs 3.5 (62 ops, 3 static) | NOT EQUIVALENT: sign only, 112,640 of 1,646,592 cases (p 0.058) |
  | W03438 | 2 (counterexample feedback) | 45,627 | 759 | cut at HARD_END, still thinking | - | - |
  | W03456 (control, known -0.25) | 1 | 97,020 | 1,712 | server thinking budget (96,709) wrap-up, then answer | window, claims 3.0 vs 3.5 (24 ops, 3 static) | NOT EQUIVALENT: q27, q29, sign; 65,536 of 262,144 cases (p 0.284) |
  | W03456 | 2 (counterexample feedback) | 45,832 | 764 | cut at HARD_END, still thinking | - | - |
- Push-backs: 0 sent (Edge0 never answered NO_CHEAPER). Valid: 0. Not started: controls W02975, W02950, W02898 and
  all 14 unsolved windows (no time).
- Both round-1 thinking passes ran to the server's ~97k budget; the server inserted its wrap-up text
  ("I have thought about this long enough; time to give my answer." + </think>, serve/server.py REASONING_WRAP_UP) and
  the model then wrote a window. Both claimed windows hit exactly the proven lower bound 3.0 (saving 0.5, twice the
  known 0.25 saving), so both over-claimed [M for costs; I that the forced wrap-up shaped the answers].
- Speed: 2 slots 56.8-62.6 tok/s per stream (engine "done" lines), ~120 tok/s total; 4 slots 36.5 per stream
  (~146 total); 1 request 92-97 tok/s on a 51-token reply. 100 % expert-cache hits, all 24,576 experts on the GPU.

## Comparison with Qwen3.8-27B-FP8 this morning (same windows, prompts, checker) [M unless marked]
| measure | Qwen (vLLM, 5 slots, 262k ctx) | Edge0-145B-q3k (edge0-strata, 2 slots, 131k ctx) |
|---|---|---|
| W03438 round 1 | NO_CHEAPER (bare word), 112,520 tokens, 1,641 s | window (cost 3.0 claimed), not equivalent (sign), 97,379 tokens (budget wrap-up), 1,716 s |
| W03456 round 1 | NO_CHEAPER (bare word), 137,079 tokens, 2,127 s | window (cost 3.0 claimed), not equivalent (q27, q29, sign), 97,020 tokens (budget wrap-up), 1,712 s |
| round 2 | none (stopped at NO_CHEAPER) | both cut at ~45.7k tokens (HARD_END) |
| valid finds on these 2 | 0 | 0 |
| easy controls W02975/W02950/W02898 | all 3 valid in round 1 (24.6k / 63.7k / 29.0k tokens) | not reached |
| tok/s per stream | median 64.9 (5 streams, ~323 total) | ~60 (2 streams, ~120 total) |
- Edge0 attempted a real rewrite where Qwen refused, but neither attempt was correct; with only 2 answers, this says
  nothing about Edge0's hit rate [I].

## Verdict [I]
Edge0-145B loads and serves on one G4 (vendor engine, ~10 min from session to ready), but at ~60 tok/s per stream and
~97k thinking tokens per answer it produced only 2 answers in ~41 min, both wrong (one off only by a phase sign), and
no find. Not worth more G4 time on this task unless the owner wants a longer run of the round-2 feedback on
W03438 (closest: phase sign only).
