# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Check one proposed rewrite of one window, exactly (stage a).
Usage: python3 checker/check_one.py WINDOW_ID proposals/WINDOW_ID.txt
Prints the checker's verdict as JSON. Light: one process, typically milliseconds to a few seconds."""
import json, sys, pathlib
here = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(here))
import wcheck
wid, prop = sys.argv[1], pathlib.Path(sys.argv[2]).read_text()
tasks = json.loads((here.parent / 'tasks.json').read_text())['tasks']
task = next(t for t in tasks if t['id'] == wid)
res = wcheck.check(task, prop)
print(json.dumps(res, indent=2, default=str))
