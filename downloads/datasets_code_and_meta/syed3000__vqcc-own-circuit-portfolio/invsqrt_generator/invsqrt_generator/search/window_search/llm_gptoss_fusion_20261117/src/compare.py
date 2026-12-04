# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Mac (light JSON only): compare the loop pilot (results/vm/out/loop) with last night's one-shot run on the same
windows (llm_scaleup_fusion_20261116/results/vm/out/run + run2). Prints a per-window table and totals; writes
results/compare.json."""
import json, os, statistics, sys

OLD = '/Users/asad.ali/Quantum-Kaggle/research/llm_scaleup_fusion_20261116/results/vm/out'
NEW = sys.argv[1] if len(sys.argv) > 1 else 'results/vm/out/loop'
tasks = {t['id']: t for t in json.load(open('windows/tasks_loop.json'))['tasks'] if t.get('order') is not None}
order = sorted(tasks, key=lambda k: tasks[k]['order'])

old = []
for p in ('run', 'run2'):
    for l in open(f'{OLD}/{p}/results.jsonl'):
        r = json.loads(l); r['pass'] = p; old.append(r)
rounds = [json.loads(l) for l in open(f'{NEW}/rounds.jsonl')] if os.path.exists(f'{NEW}/rounds.jsonl') else []
wins = {}
if os.path.exists(f'{NEW}/windows.jsonl'):
    for l in open(f'{NEW}/windows.jsonl'):
        w = json.loads(l); wins[w['task']] = w


def med(x):
    return round(statistics.median(x)) if x else None


rows = []
for k in order:
    t = tasks[k]
    o = [r for r in old if r['task'] == k]
    of = [r for r in o if r.get('finish') not in ('cut',)]
    o_cap = sum(r.get('finish') == 'length' for r in of)
    o_valid = [r for r in of if r['result'].get('status') == 'valid']
    n = [r for r in rounds if r['task'] == k]
    nf = [r for r in n if r.get('finish') not in ('cut',) and not str(r.get('finish', '')).startswith('error')]
    n_cap = sum(r.get('finish') == 'length' for r in nf)
    w = wins.get(k, {})
    rows.append(dict(
        task=k, control=t['control'], headroom=t['headroom'],
        old_answers=len(of), old_capped=o_cap, old_cut=len(o) - len(of), old_valid=len(o_valid),
        old_tokens_med=med([r['tokens'] for r in of if r.get('tokens')]),
        old_status=sorted({r['result'].get('status') for r in of}),
        new_rounds=len(nf), new_capped=n_cap, new_cut=len(n) - len(nf),
        new_cut_tokens=[r.get('tokens') for r in n if r.get('finish') == 'cut'],
        new_tokens=[r.get('tokens') for r in nf], new_tokens_med=med([r['tokens'] for r in nf if r.get('tokens')]),
        new_status=[r['result'].get('status') for r in nf], new_final=w.get('final', 'not_started'),
        new_valid_round=w.get('valid_round'), new_saving=w.get('saving'),
        new_gen_s=[r.get('gen_s') for r in nf]))
for r in rows:
    print(r['task'], 'C' if r['control'] else 'U', r['headroom'], '| old', r['old_answers'], 'ans', r['old_capped'], 'cap',
          r['old_valid'], 'valid', r['old_tokens_med'], r['old_status'], '| new', r['new_rounds'], 'rounds',
          r['new_capped'], 'cap', r['new_cut'], 'cut', r['new_tokens'], r['new_status'], r['new_final'],
          r['new_valid_round'], r['new_cut_tokens'])
json.dump(rows, open('results/compare.json', 'w'), indent=1)
nf_all = [r for r in rounds if r.get('finish') not in ('cut',) and not str(r.get('finish', '')).startswith('error')]
print('NEW totals: rounds finished', len(nf_all), 'capped', sum(r.get('finish') == 'length' for r in nf_all),
      'cut', sum(r.get('finish') == 'cut' for r in rounds),
      'tokens finished', sum(r.get('tokens') or 0 for r in nf_all),
      'tokens incl cut', sum(r.get('tokens') or 0 for r in rounds),
      'median tokens finished', med([r['tokens'] for r in nf_all if r.get('tokens')]),
      'max', max([r['tokens'] for r in nf_all if r.get('tokens')] or [0]))
o19 = [r for r in old if r['task'] in tasks and r.get('finish') != 'cut']
print('OLD on these 19: answers', len(o19), 'capped', sum(r.get('finish') == 'length' for r in o19),
      'valid', sum(r['result'].get('status') == 'valid' for r in o19),
      'tokens finished', sum(r.get('tokens') or 0 for r in o19))
