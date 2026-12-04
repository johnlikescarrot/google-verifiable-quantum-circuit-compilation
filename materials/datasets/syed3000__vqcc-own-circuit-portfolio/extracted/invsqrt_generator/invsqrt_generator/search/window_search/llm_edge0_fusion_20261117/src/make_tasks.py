# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Mac (light JSON only): build windows/tasks_loop.json for the try-check-fix pilot.
Windows: the 5 controls + 14 unsolved windows with the largest exact headroom, chosen from
llm_scaleup_fusion_20261116/windows/tasks_pre2.json, one per structural class (Antigravity isomorphism notes),
all of which got no finished answer or only capped/invalid answers last night. Task content (T, W, facts, prompt)
is taken from last night's VM tasks.json (same facts as tasks_pre2 plus the flip-test 'all qubits live' line),
so the prompts are identical to last night's one-shot prompts. Known control solutions go in 'known'."""
import json
OLD = '/Users/asad.ali/Quantum-Kaggle/research/llm_scaleup_fusion_20261116'
pre2 = {t['id']: t for t in json.load(open(f'{OLD}/windows/tasks_pre2.json'))['tasks']}
V = json.load(open(f'{OLD}/results/vm/out/tasks.json'))
vm = {t['id']: t for t in V['tasks']}
CONTROLS = {'W02975': 0.25, 'W02950': 0.125, 'W02898': 0.25, 'W03438': 0.25, 'W03456': 0.25}
# unsolved: the 14 largest REFINED headrooms (VM lower_bound), one per structural class (W03505 and W02794 have
# refined headroom 1.0 only, so they are not in the set)
ORDER = ['W02975', 'W02782', 'W03438', 'W02950', 'W03876', 'W02898', 'W01781', 'W03456', 'W00900', 'W02847',
         'W00571', 'W03862', 'W03402', 'W00139', 'W03868', 'W03873', 'W02545', 'W02836', 'W03207']
out = []
for k, w in enumerate(ORDER):
    t = dict(vm[w])
    for f in ('T', 'W', 'window', 'wires_q', 'wires_b', 'fresh_bits', 'dead_bits', 'denom', 'facts'):
        assert t[f] == pre2[w][f], (w, f)
    t['order'] = k
    t['control'] = w in CONTROLS
    if w in CONTROLS:
        t['known_saving'] = CONTROLS[w]
        t['known'] = open(f'windows/known/{w}.txt').read()
    out.append(t)
for w in ('S01_smoke', 'P01_row21_control'):
    t = dict(vm[w]); t['order'] = None; t['control'] = True; t['smoke_only'] = True
    out.append(t)
json.dump(dict(system=V['system'], tasks=out), open('windows/tasks_loop.json', 'w'))
for t in out:
    print(t['id'], t.get('order'), t['control'], t['exp_cost'], t['lower_bound'], t['headroom'], t['n_ops'], t['rows'], len(t['prompt']))
