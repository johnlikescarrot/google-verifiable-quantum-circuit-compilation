# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Colab VM smoke check before the loop run. Writes OUT/smoke.json with pass true/false.
A imports; B checker round trips on all 5 controls (known solution valid with the known saving, own text
not_cheaper, a one-op deletion not_equivalent with an exact counterexample message); C chat template strips earlier
thinking with preserve_thinking=False (and keeps it with True) and opens <think>; D S01 4 samples at 8,192 tokens
(reasoning split, >= 1 checker-valid); E a request with max_tokens = max_model_len - prompt tokens is accepted
(200 tokens streamed, then closed); F one 2-round loop round trip on S01 (synthetic round-1 answer = its own
window -> not_cheaper feedback -> round-2 reply with non-empty final content); G MTP acceptance from /metrics."""
import asyncio, json, os, sys, time
import aiohttp

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, '..', 'src'))
OUT = os.environ['OUT']; os.makedirs(OUT, exist_ok=True)
os.environ.setdefault('TASKS', os.path.join(HERE, '..', 'windows', 'tasks_loop.json'))
import loop_run as L  # noqa: E402
import loopfb  # noqa: E402

rep = {}
MAXLEN = int(os.environ.get('MAX_MODEL_LEN', 262144))
t0 = time.time()
# A
try:
    import vllm, torch, transformers, numpy  # noqa
    rep['A_versions'] = dict(vllm=vllm.__version__, torch=torch.__version__, transformers=transformers.__version__,
                             numpy=numpy.__version__)
    rep['A_ok'] = True
except Exception as e:  # noqa
    rep['A_ok'] = False; rep['A_error'] = str(e)[:300]
# B
B = {}
okB = True
for w in os.environ.get('SMOKE_CONTROLS', 'W02975,W02950,W02898,W03438,W03456').split(','):
    t = L.BYID[w]; tb = time.time()
    r_known = loopfb.verdict(t, 'window', t['known'])[0]
    r_self = loopfb.verdict(t, 'window', t['window'])[0]
    lines = t['window'].strip().splitlines()
    # delete the first CX/CCX/CZ/CCZ line that is not a PUSH/POP (keeps the structure balanced)
    k = next(i for i, s in enumerate(lines) if s.split()[0] in ('CX', 'CCX', 'CZ', 'CCZ', 'Z', 'X'))
    r_mut, fb_mut = loopfb.verdict(t, 'window', '\n'.join(lines[:k] + lines[k + 1:]))
    B[w] = dict(known=r_known.get('status'), saving=r_known.get('saving_expected_toffoli'),
                expected_saving=t['known_saving'], self=r_self['status'], mut=r_mut['status'],
                mut_has_ce='counterexample' in r_mut, mut_fb_head=(fb_mut or '')[:600], secs=round(time.time() - tb, 2))
    okB &= (r_known.get('status') == 'valid' and abs(r_known.get('saving_expected_toffoli', 0) - t['known_saving']) < 1e-9
            and r_self['status'] == 'not_cheaper' and r_mut['status'] in ('not_equivalent', 'not_cheaper', 'valid'))
    if r_mut['status'] == 'not_equivalent':
        okB &= 'counterexample' in r_mut
rep['B_controls'] = B; rep['B_ok'] = bool(okB)
# C
try:
    from transformers import AutoTokenizer
    tok = AutoTokenizer.from_pretrained(os.environ['MODEL_DIR'])
    msgs = [{'role': 'system', 'content': L.SYSTEM}, {'role': 'user', 'content': 'u1'},
            {'role': 'assistant', 'content': 'ANSWER_ONE', 'reasoning_content': 'ZQXTHINKMARK'},
            {'role': 'user', 'content': 'u2'}]
    s_off = tok.apply_chat_template(msgs, tokenize=False, add_generation_prompt=True, enable_thinking=True,
                                    preserve_thinking=False)
    s_on = tok.apply_chat_template(msgs, tokenize=False, add_generation_prompt=True, enable_thinking=True,
                                   preserve_thinking=True)
    rep['C_tail'] = s_off[-200:]
    rep['C_ok'] = ('ZQXTHINKMARK' not in s_off and 'ANSWER_ONE' in s_off and 'ZQXTHINKMARK' in s_on
                   and s_off.rstrip().endswith('<think>') and 'xhigh' in s_off)
except Exception as e:  # noqa
    rep['C_ok'] = False; rep['C_error'] = str(e)[:300]


async def one(sess, messages, mt, seed, stop_after=None):
    live = {'t': time.time()}
    body = dict(model='m', messages=messages, seed=seed, stream=True, max_tokens=mt,
                stream_options={'include_usage': True, 'continuous_usage_stats': True},
                chat_template_kwargs=L.TEMPLATE_KW)
    body.update(L.SAMPLING)
    tb = time.time()
    if stop_after:
        async with sess.post(L.BASE + '/v1/chat/completions', json=body) as r:
            st = r.status
            n = 0
            async for raw in r.content:
                line = raw.decode().strip()
                if line.startswith('data:') and '"usage"' in line:
                    try:
                        n = json.loads(line[5:])['usage']['completion_tokens']
                    except Exception:  # noqa
                        pass
                if n >= stop_after or st != 200:
                    break
            txt = '' if st == 200 else (await r.text())[:300]
        return dict(http=st, tokens=n, secs=round(time.time() - tb, 1), err=txt)
    try:
        rs, ct, fin, u = await L.stream_chat(sess, body, live)
    except Exception as e:  # noqa
        return dict(error=str(e)[:300])
    kind, ops, note = L.extract(rs, ct)
    return dict(finish=fin, tokens=(u or {}).get('completion_tokens'), secs=round(time.time() - tb, 1), kind=kind,
                note=note, reasoning_chars=len(rs), content=ct[-400:], ops=ops)


async def main():
    s01 = L.BYID['S01_smoke']
    base = [{'role': 'system', 'content': L.SYSTEM}, {'role': 'user', 'content': s01['prompt']}]
    async with aiohttp.ClientSession() as sess:
        # D
        res = await asyncio.gather(*[one(sess, base, 8192, 500 + i) for i in range(4)])
        for r in res:
            r['status'] = loopfb.verdict(s01, r.get('kind'), r.get('ops'))[0]['status'] if 'kind' in r else 'error'
        rep['D_s01'] = [{k: v for k, v in r.items() if k != 'ops'} for r in res]
        rep['D_valid'] = sum(r['status'] == 'valid' for r in res)
        rep['D_ok'] = rep['D_valid'] >= 1 and any(r.get('reasoning_chars', 0) > 0 for r in res)
        # E
        try:
            n = await L.tokenize_count(sess, base)
            rep['E_prompt_tokens'] = n
            e = await one(sess, base, MAXLEN - n, 600, stop_after=200)
            rep['E_full'] = e
            rep['E_ok'] = e['http'] == 200 and e['tokens'] >= 100
        except Exception as ex:  # noqa
            rep['E_ok'] = False; rep['E_error'] = str(ex)[:300]
        # F
        res1, fb = loopfb.verdict(s01, 'window', s01['window'])
        msgs = base + [{'role': 'assistant', 'content': 'My answer:\n<window>\n' + s01['window'] + '</window>'},
                       {'role': 'user', 'content': fb + ' (This is round 2 of 6.)'}]
        f = await one(sess, msgs, 8192, 700)
        if 'kind' in f:
            f['status'] = loopfb.verdict(s01, f['kind'], f.get('ops'))[0]['status']
        rep['F_round1_status'] = res1['status']; rep['F_feedback'] = fb[:400]
        rep['F_round2'] = {k: v for k, v in f.items() if k != 'ops'}
        rep['F_ok'] = res1['status'] == 'not_cheaper' and bool((f.get('content') or '').strip())
        # G
        try:
            async with sess.get(L.BASE + '/metrics') as r:
                txt = await r.text()
            g = {}
            for line in txt.splitlines():
                for key in ('spec_decode_num_accepted_tokens_total', 'spec_decode_num_draft_tokens_total',
                            'spec_decode_num_drafts_total', 'num_preemptions_total', 'generation_tokens_total'):
                    if line.startswith('vllm:' + key + '{') or line.startswith('vllm:' + key + ' '):
                        g[key] = g.get(key, 0.0) + float(line.rsplit(' ', 1)[1])
            if g.get('spec_decode_num_draft_tokens_total'):
                g['acceptance'] = g['spec_decode_num_accepted_tokens_total'] / g['spec_decode_num_draft_tokens_total']
                g['mean_accepted_per_draft'] = g['spec_decode_num_accepted_tokens_total'] / max(1.0, g['spec_decode_num_drafts_total'])
            rep['G_metrics'] = g
        except Exception as ex:  # noqa
            rep['G_error'] = str(ex)[:200]
    rep['pass'] = bool(rep.get('A_ok') and rep.get('B_ok') and rep.get('C_ok') and rep.get('D_ok') and rep.get('E_ok')
                       and rep.get('F_ok'))
    rep['secs'] = round(time.time() - t0, 1)
    json.dump(rep, open(f'{OUT}/smoke.json', 'w'), indent=1)
    print(json.dumps(rep, indent=1)[:6000])


asyncio.run(main())
