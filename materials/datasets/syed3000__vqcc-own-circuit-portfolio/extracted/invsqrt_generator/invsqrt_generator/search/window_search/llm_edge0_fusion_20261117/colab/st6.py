# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
import subprocess, json
st = json.load(open('/content/out/loop/status.json'))
print('el', st['elapsed_s'], 'rounds', st['rounds_done'], 'tok', st['tokens_done'], 'valid', st['valid'], 'done', st['done'], 'stop', st['stop'], st['reason'])
print({k: (v.get('task'), v.get('round'), v.get('tokens'), v.get('secs')) for k, v in st['slots'].items()})
print(subprocess.run("date -u +%T; grep -E 'ROUND|PUSHBACK|VALID|ERROR|FINISHED|Traceback|rc=' /content/loop.log | tail -12 | cut -c1-300; tail -2 /content/server_p4.log | cut -c1-200; grep -v thinking /content/server_p4.log | tail -4 | cut -c1-300", shell=True, capture_output=True, text=True, executable='/bin/bash').stdout[-4000:])
