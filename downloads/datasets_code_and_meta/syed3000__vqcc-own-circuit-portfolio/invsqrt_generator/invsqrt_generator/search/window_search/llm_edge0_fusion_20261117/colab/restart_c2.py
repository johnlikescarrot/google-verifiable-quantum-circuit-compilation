# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
# VM: 4 slots ran at ~36 tok/s each (too slow to finish a ~97k-token thinking budget before HARD_END): stop the loop
# (server stays up), keep its partial output, restart the loop with 2 slots (W03438, W03456 first).
import subprocess, time
print(subprocess.run("pkill -f run_loop.sh; pkill -f loop_edge0.py; sleep 4; pgrep -af 'loop_edge0|run_loop' ; "
  "mv /content/out/loop /content/out/loop_c4_aborted; mv /content/loop.log /content/out/loop_c4_aborted/loop.log; rm -f /content/ALL_DONE /content/loop_final.tgz; "
  "sleep 3; curl -s -m 5 http://127.0.0.1:8094/v1/status | head -c 600", shell=True, capture_output=True, text=True, executable='/bin/bash').stdout)
subprocess.Popen("nohup setsid bash /content/work/colab/run_loop.sh 2 1794911700 > /content/run_loop.log 2>&1 &", shell=True)
time.sleep(20)
print(subprocess.run("date -u +%T; cat /content/loop.log; tail -4 /content/server_p4.log | cut -c1-300", shell=True, capture_output=True, text=True).stdout)
