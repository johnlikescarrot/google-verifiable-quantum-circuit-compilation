# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Mac (light): per-window Edge0 (this folder, results/vm/out/loop) vs Qwen this morning (llm_loop_fusion_20261117,
read only). Writes results/compare_edge0.json and prints a table."""
import json, os
E = '/Users/asad.ali/Quantum-Kaggle/research/llm_edge0_fusion_20261117/results/vm/out/loop'
Q = '/Users/asad.ali/Quantum-Kaggle/research/llm_loop_fusion_20261117/results/vm/out/loop'
def load(p):
    return [json.loads(l) for l in open(p)] if os.path.exists(p) else []
qw = {w['task']: w for w in load(f'{Q}/windows.jsonl')}
er = load(f'{E}/rounds.jsonl')
ew = {}
for w in load(f'{E}/windows.jsonl'):
    ew[w['task']] = w
st = json.load(open(f'{E}/status.json')) if os.path.exists(f'{E}/status.json') else {}
rows = []
order = json.load(open(f'{E}/run_config.json'))['queue']
for tid in order:
    rs = [r for r in er if r['task'] == tid]
    if not rs and tid not in ew:
        continue
    w = ew.get(tid, {})
    q = qw.get(tid, {})
    rows.append(dict(task=tid, control=bool(rs[0].get('control')) if rs else None,
                     edge0_rounds=len(rs), edge0_pushbacks=w.get('pushbacks', 0),
                     edge0_final=w.get('final'), edge0_rounds_detail=[dict(round=r['round'], after_pushback=r.get('after_pushback'),
                         tokens=r.get('tokens'), tokens_src=r.get('tokens_src'), gen_s=r.get('gen_s'), finish=r.get('finish'),
                         answer=r.get('answer'), status=(r.get('result') or {}).get('status'),
                         saving=(r.get('result') or {}).get('saving_expected_toffoli'),
                         why=str((r.get('result') or {}).get('why', ''))[:120]) for r in rs],
                     qwen_final=q.get('final'), qwen_rounds=len(q.get('rounds', [])),
                     qwen_tokens=[r.get('tokens') for r in q.get('rounds', [])]))
json.dump(dict(rows=rows, status=st), open('/Users/asad.ali/Quantum-Kaggle/research/llm_edge0_fusion_20261117/results/compare_edge0.json', 'w'), indent=1)
for r in rows:
    print(r['task'], 'ctrl' if r['control'] else 'unsolved', '| Edge0:', r['edge0_final'], 'rounds', r['edge0_rounds'], 'pb', r['edge0_pushbacks'],
          [(d['round'], d['tokens'], d['gen_s'], d['finish'], d['answer'], d['status'], d['saving']) for d in r['edge0_rounds_detail']],
          '| Qwen:', r['qwen_final'], r['qwen_rounds'], r['qwen_tokens'])
