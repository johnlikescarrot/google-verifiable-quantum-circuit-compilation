# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Mac (light): per-window comparison gpt-oss-120b (this run) vs Qwen3.8-27B-FP8 (this morning's loop) on the
same windows. Usage: python3 compare_qwen.py <gptoss out/loop dir> <qwen out/loop dir> <out json>."""
import json, statistics, sys

G, Q, OUTP = sys.argv[1], sys.argv[2], sys.argv[3]


def load_windows(d):
    w = {}
    for line in open(f'{d}/windows.jsonl'):
        x = json.loads(line); w[x['task']] = x
    return w


def load_rounds(d):
    rs = {}
    for line in open(f'{d}/rounds.jsonl'):
        x = json.loads(line); rs.setdefault(x['task'], []).append(x)
    return rs


gw, gr, qw = load_windows(G), load_rounds(G), load_windows(Q)
order = json.load(open(f'{G}/run_config.json'))['queue']
rows = []
for tid in order:
    g = gw.get(tid); q = qw.get(tid)
    grs = sorted(gr.get(tid, []), key=lambda r: r['round'])
    row = dict(task=tid, control=bool((g or q or {}).get('control')),
               g_final=(g or {}).get('final', 'not_started' if not grs else 'running'),
               g_rounds=len(grs), g_pushbacks=sum(1 for r in grs if r.get('pushback')),
               g_status=[(r.get('result') or {}).get('status') for r in grs],
               g_tokens=[r.get('tokens') for r in grs], g_finish=[r.get('finish') for r in grs],
               g_gen_s=[r.get('gen_s') for r in grs], g_valid_round=(g or {}).get('valid_round'),
               g_saving=(g or {}).get('saving'),
               q_final=(q or {}).get('final'), q_rounds=len((q or {}).get('rounds', [])),
               q_status=[(r.get('result') or {}).get('status') for r in (q or {}).get('rounds', [])],
               q_tokens=[r.get('tokens') for r in (q or {}).get('rounds', [])])
    rows.append(row)
gt = [t for r in rows for t, f in zip(r['g_tokens'], r['g_finish']) if t and f != 'cut']
qt = [t for r in rows if r['g_rounds'] for t in r['q_tokens'] if t]
summ = dict(g_answers_finished=len(gt), g_tokens_median=statistics.median(gt) if gt else None,
            g_tokens_max=max(gt) if gt else None, g_tokens_min=min(gt) if gt else None,
            q_tokens_median_same_windows=statistics.median(qt) if qt else None,
            g_valid=[r['task'] for r in rows if r['g_final'] == 'valid'],
            q_valid_same_windows=[r['task'] for r in rows if r['g_rounds'] and r['q_final'] == 'valid'])
json.dump(dict(summary=summ, rows=rows), open(OUTP, 'w'), indent=1)
print(json.dumps(summ))
print('%-7s %-4s | %-12s %2s %2s %-60s | %-11s %2s %s' % ('window', 'ctl', 'gptoss', 'r', 'pb', 'statuses (tokens)',
                                                          'qwen', 'r', 'statuses (tokens)'))
for r in rows:
    gs = ' '.join('%s(%s)' % ((s or 'cut')[:9], t) for s, t in zip(r['g_status'], r['g_tokens']))
    qs = ' '.join('%s(%s)' % ((s or '')[:9], t) for s, t in zip(r['q_status'], r['q_tokens']))
    print('%-7s %-4s | %-12s %2d %2d %-60s | %-11s %2d %s' % (r['task'], 'yes' if r['control'] else '', r['g_final'],
                                                            r['g_rounds'], r['g_pushbacks'], gs[:60], r['q_final'],
                                                            r['q_rounds'], qs[:70]))
