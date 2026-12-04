# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Colab VM smoke for gpt-oss-120b (short): A checker on the 5 control solutions (valid, known saving), own text
not_cheaper; B one S01 request at reasoning_effort low (API check only; the loop uses high) with max_tokens = MAX_MODEL_LEN - prompt - 256 (reasoning /
content split, tokens, tok/s, verdict); C /tokenize count vs served prompt_tokens; D a 3-message follow-up request
(assistant content + user feedback) is accepted. Writes OUT/smoke.json with pass = A and B-split and C and D."""
import json, os, sys, time, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'src'))
import loopfb  # noqa: E402

OUT = os.environ['OUT']; os.makedirs(OUT, exist_ok=True)
MAXLEN = int(os.environ['MAX_MODEL_LEN']); SAMPLING = json.loads(os.environ['SAMPLING'])
D = json.load(open(os.environ['TASKS'])); SYSTEM = D['system']; BY = {t['id']: t for t in D['tasks']}
BASE = 'http://127.0.0.1:8000'
res = {}


def post(path, body, timeout=600):
    req = urllib.request.Request(BASE + path, data=json.dumps(body).encode(), headers={'Content-Type': 'application/json'})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read())


# A
a = {}
for t in D['tasks']:
    if t.get('known'):
        r, _ = loopfb.verdict(t, 'window', t['known'])
        a[t['id']] = (r['status'], r.get('saving_expected_toffoli'), t.get('known_saving'))
r_own, _ = loopfb.verdict(BY['W02975'], 'window', BY['W02975']['window'])
res['A'] = dict(controls=a, own_text=r_own['status'],
                ok=all(v[0] == 'valid' and abs((v[1] or 0) - (v[2] or 0)) < 1e-9 for v in a.values() if v[2])
                and r_own['status'] == 'not_cheaper')
print('A', res['A'], flush=True)

# B + C
t = BY['S01_smoke']
msgs = [{'role': 'system', 'content': SYSTEM}, {'role': 'user', 'content': t['prompt']}]
n_tok = post('/tokenize', dict(model='m', messages=msgs, add_generation_prompt=True))['count']
body = dict(model='m', messages=msgs, max_tokens=MAXLEN - n_tok - 256, reasoning_effort='low', seed=1, **SAMPLING)
t0 = time.time()
try:
    d = post('/v1/chat/completions', body)
    msg = d['choices'][0]['message']; u = d.get('usage') or {}
    rs = msg.get('reasoning_content') or msg.get('reasoning') or ''
    ct = msg.get('content') or ''
    import re
    m = re.findall(r'<window>(.*?)</window>', ct, flags=re.S)
    kind = 'window' if m else ('none' if 'NO_CHEAPER' in ct else 'missing')
    v, _ = loopfb.verdict(t, kind, m[-1] if m else None)
    dt = time.time() - t0
    res['B'] = dict(http=200, secs=round(dt, 1), completion_tokens=u.get('completion_tokens'),
                    prompt_tokens=u.get('prompt_tokens'), tok_s=round((u.get('completion_tokens') or 0) / dt, 1),
                    reasoning_chars=len(rs), content_chars=len(ct), finish=d['choices'][0].get('finish_reason'),
                    kind=kind, status=v.get('status'), content_tail=ct[-600:], reasoning_head=rs[:400],
                    ok=bool(rs.strip()) and bool(ct.strip()))
    res['C'] = dict(tokenize=n_tok, served_prompt_tokens=u.get('prompt_tokens'),
                    diff=(u.get('prompt_tokens') or 0) - n_tok, ok=abs((u.get('prompt_tokens') or 0) - n_tok) <= 1000)
    # D
    msgs2 = msgs + [{'role': 'assistant', 'content': ct or '(no final answer)'},
                    {'role': 'user', 'content': 'Checker result: test message. Reply with the single word OK.'}]
    n2 = post('/tokenize', dict(model='m', messages=msgs2, add_generation_prompt=True))['count']
    d2 = post('/v1/chat/completions', dict(model='m', messages=msgs2, max_tokens=MAXLEN - n2 - 256,
                                           reasoning_effort='low', seed=2, **SAMPLING))
    u2 = d2.get('usage') or {}
    res['D'] = dict(tokenize=n2, served_prompt_tokens=u2.get('prompt_tokens'),
                    content=(d2['choices'][0]['message'].get('content') or '')[:200],
                    completion_tokens=u2.get('completion_tokens'), ok=True)
except Exception as e:  # noqa
    res['error'] = str(e)[:500]
res['pass'] = bool(res.get('A', {}).get('ok') and res.get('B', {}).get('ok') and res.get('C', {}).get('ok')
                   and res.get('D', {}).get('ok'))
json.dump(res, open(f'{OUT}/smoke.json', 'w'), indent=1)
print('SMOKE', json.dumps(res)[:3000], flush=True)
