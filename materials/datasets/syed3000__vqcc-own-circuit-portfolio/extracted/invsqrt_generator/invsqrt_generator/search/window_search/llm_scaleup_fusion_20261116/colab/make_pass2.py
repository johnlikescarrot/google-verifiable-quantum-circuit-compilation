# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Colab VM: second-pass task list. Group A = real windows with no finished answer in pass 1, then group B = windows
whose finished answers all hit the token cap while still thinking; both in rank order. W02975 (solved) and the P01
control are excluded (P01 and S01 kept only as smoke/checker controls).
usage: make_pass2.py tasks.json pass1_results.jsonl out_tasks2.json"""
import json, sys
D = json.load(open(sys.argv[1]))
R = [json.loads(l) for l in open(sys.argv[2])]
fin = {}
for r in R:
    if r.get('finish') in (None, 'cut') or str(r.get('finish', '')).startswith('error'):
        continue
    fin.setdefault(r['task'], []).append(r)
A, Bl, other = [], [], []
for t in D['tasks']:
    if t.get('control') or t['id'] == 'W02975':
        continue
    f = fin.get(t['id'], [])
    if not f:
        A.append(t)
    elif all(r.get('finish') == 'length' and r['result'].get('status') == 'missing' for r in f):
        Bl.append(t)
    else:
        other.append(t['id'])
ctrl = []
for t in D['tasks']:
    if t['id'] in ('S01_smoke', 'P01_row21_control'):
        c = dict(t); c['smoke'] = True; c['control'] = True; ctrl.append(c)
for k, t in enumerate(A + Bl):
    t['pass2_group'] = 'A_unfinished' if k < len(A) else 'B_capped'
json.dump(dict(system=D['system'], tasks=ctrl + A + Bl), open(sys.argv[3], 'w'))
print(json.dumps(dict(pass1_records=len(R), group_A_unfinished=len(A), group_B_capped=len(Bl),
                      excluded_with_answers=len(other), excluded_ids=other)))
