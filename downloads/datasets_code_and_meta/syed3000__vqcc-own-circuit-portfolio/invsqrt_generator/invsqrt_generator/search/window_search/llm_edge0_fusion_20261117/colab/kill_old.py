# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
# VM: the first restart's pkill -f matched its own shell, so the old 4-slot loop (pid 7206 + pool 7254-7269) still runs: kill it by pid.
import os, signal, subprocess, time
for p in [7206] + list(range(7254, 7270)):
    try:
        os.kill(p, signal.SIGKILL)
    except Exception as e:
        print(p, e)
time.sleep(6)
print(subprocess.run("date -u +%T; ps -eo pid,args | grep loop_edge0 | grep -v grep | cut -c1-80 | head -3; tail -6 /content/server_p4.log | cut -c1-300; head -c 600 /content/out/loop/status.json", shell=True, capture_output=True, text=True, executable='/bin/bash').stdout)
