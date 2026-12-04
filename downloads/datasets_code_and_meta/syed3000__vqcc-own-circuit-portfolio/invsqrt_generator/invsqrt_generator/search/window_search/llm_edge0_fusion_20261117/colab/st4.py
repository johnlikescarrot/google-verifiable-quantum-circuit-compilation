# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
import subprocess, json
st = json.load(open('/content/out/loop/status.json'))
print('el', st['elapsed_s'], 'rounds', st['rounds_done'], 'tok', st['tokens_done'], 'valid', st['valid'], 'done', st['done'])
print({k: (v.get('task'), v.get('round'), v.get('tokens'), v.get('secs')) for k, v in st['slots'].items()})
print(subprocess.run("date -u +%T; grep -E 'ROUND|PUSHBACK|VALID|ERROR|FINISHED|Traceback' /content/loop.log | tail -12; nvidia-smi --query-gpu=memory.used,utilization.gpu,power.draw --format=csv,noheader; tail -3 /content/server_p4.log | cut -c1-300; curl -s -m 5 http://127.0.0.1:8094/v1/status | head -c 1500", shell=True, capture_output=True, text=True, executable='/bin/bash').stdout[-4000:])
