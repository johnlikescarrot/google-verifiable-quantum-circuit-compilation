# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Foreground keep-alive (keeps one client attached): prints progress every 60 s until /content/ALL_DONE or
/content/STOP exists."""
import os, subprocess, time
while not (os.path.exists('/content/ALL_DONE') or os.path.exists('/content/STOP')):
    print(subprocess.run(
        "date -u +%T; tail -n 3 /content/pipeline.log | cut -c1-300; cat /content/out/run/status.json 2>/dev/null | cut -c1-400; "
        "ls /content/out/run/GATE_* /content/out/run/RUN_DONE /content/p64/READY /content/p64/FAILED 2>/dev/null; "
        "nvidia-smi --query-gpu=utilization.gpu,memory.used,power.draw --format=csv,noheader",
        shell=True, capture_output=True, text=True, executable='/bin/bash').stdout, flush=True)
    time.sleep(60)
print('keepalive end', 'ALL_DONE' if os.path.exists('/content/ALL_DONE') else 'STOP', flush=True)
