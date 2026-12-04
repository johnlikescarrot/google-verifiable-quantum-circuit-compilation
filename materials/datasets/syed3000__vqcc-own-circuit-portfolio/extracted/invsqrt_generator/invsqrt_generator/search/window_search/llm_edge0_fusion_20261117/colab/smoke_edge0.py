# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""VM smoke for the Edge0 loop: A checker on the 5 control solutions; B one short streamed chat (reasoning split,
usage, tok/s); C push-back text. Writes /content/out/smoke.json."""
import json, os, sys, time, urllib.request
sys.path.insert(0, '/content/work/src'); sys.path.insert(0, '/content/work/colab')
import loopfb
D = json.load(open('/content/work/windows/tasks_loop.json')); BY = {t['id']: t for t in D['tasks']}
out = {}
for tid in ('W02975', 'W02950', 'W02898', 'W03438', 'W03456'):
    t = BY[tid]; res, fb = loopfb.verdict(t, 'window', t['known'])
    out['A_' + tid] = [res.get('status'), res.get('saving_expected_toffoli')]
print('A', {k: v for k, v in out.items()}, flush=True)
models = json.load(urllib.request.urlopen('http://127.0.0.1:8094/v1/models', timeout=10))
out['models'] = models; print('models', json.dumps(models)[:300], flush=True)
body = dict(model=models['data'][0]['id'], stream=True, stream_options={'include_usage': True}, max_tokens=3000,
            temperature=1.0, top_p=0.95, top_k=20, min_p=0.0, seed=1,
            messages=[{'role': 'user', 'content': 'What is 17*23? Reply with just the number.'}])
req = urllib.request.Request('http://127.0.0.1:8094/v1/chat/completions', data=json.dumps(body).encode(),
                             headers={'content-type': 'application/json'})
t0 = time.time(); rs = ct = ''; usage = None; fin = None; frags = 0; first = None
with urllib.request.urlopen(req, timeout=600) as r:
    for raw in r:
        line = raw.decode().strip()
        if not line.startswith('data:') or line[5:].strip() == '[DONE]':
            continue
        d = json.loads(line[5:])
        usage = d.get('usage') or usage
        for ch in d.get('choices') or []:
            dl = ch.get('delta') or {}
            if dl.get('reasoning_content'): rs += dl['reasoning_content']; frags += 1; first = first or time.time()
            if dl.get('content'): ct += dl['content']; frags += 1; first = first or time.time()
            fin = ch.get('finish_reason') or fin
dt = time.time() - t0
out['B'] = dict(secs=round(dt, 1), ttft=round((first or t0) - t0, 2), reasoning_chars=len(rs), content=ct[-200:],
                finish=fin, usage=usage, frags=frags,
                tok_s=round(((usage or {}).get('completion_tokens') or frags) / max(1e-6, dt - ((first or t0) - t0)), 1))
print('B', json.dumps(out['B']), flush=True)
import importlib.util
spec = importlib.util.spec_from_file_location('le', '/content/work/colab/loop_edge0.py')
os.environ.setdefault('TASKS', '/content/work/windows/tasks_loop.json')
le = importlib.util.module_from_spec(spec); spec.loader.exec_module(le)
out['C'] = le.pushback_msg(BY['W03438'], 1); print('C', out['C'], flush=True)
os.makedirs('/content/out', exist_ok=True); json.dump(out, open('/content/out/smoke.json', 'w'), indent=1, default=str)
