# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Put control tasks (P01 known reference, S01 smoke) in front of the window tasks.
usage: add_controls.py tasks_windows.json controls.json out_tasks.json"""
import json, sys
D = json.load(open(sys.argv[1])); C = json.load(open(sys.argv[2]))
D['tasks'] = C + D['tasks']
json.dump(D, open(sys.argv[3], 'w'))
print('tasks', len(D['tasks']), 'controls', len(C))
