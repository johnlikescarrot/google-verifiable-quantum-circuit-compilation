# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
# VM: start the loop (4 slots), generation HARD_END = 15:35:00 PKT (epoch 1794911700), detached.
import subprocess, time
subprocess.Popen("nohup setsid bash /content/work/colab/run_loop.sh 4 1794911700 > /content/run_loop.log 2>&1 &", shell=True)
time.sleep(25)
print(subprocess.run("date -u +%T; cat /content/loop.log; cat /content/out/loop/status.json 2>/dev/null | head -c 1500", shell=True, capture_output=True, text=True).stdout)
