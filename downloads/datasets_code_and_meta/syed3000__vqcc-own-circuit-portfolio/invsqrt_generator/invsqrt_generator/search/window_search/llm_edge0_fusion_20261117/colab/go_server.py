# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
# VM: wait for the model download, then start the server with parallel=4 (detached).
import subprocess
subprocess.Popen("nohup setsid bash -c 'while [ ! -f /content/models/e145.READY ]; do sleep 3; done; bash /content/work/colab/server_edge0.sh 4 900' > /content/server_start.log 2>&1 &", shell=True)
print('server launcher started')
