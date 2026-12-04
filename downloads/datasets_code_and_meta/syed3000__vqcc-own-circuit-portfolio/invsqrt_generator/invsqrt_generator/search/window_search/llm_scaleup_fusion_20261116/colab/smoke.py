# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Colab VM smoke check before the gated run: thinking is on in the chat template, the server splits reasoning
from content, the easy control S01 gets a checker-valid answer (4 samples, 8,192 tokens), a request cut while
thinking gives NO answer, and the exact checker accepts the P01 reference and rejects a window's own text as
not cheaper. Writes OUT/smoke.json with pass true/false."""
import asyncio, json, os, sys, time
import aiohttp
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'src'))
import wcheck  # noqa: E402
from run_scale import body_for, extract, SYSTEM, URL, BYID, REAL  # noqa: E402

OUT = os.environ['OUT']; MODEL_DIR = os.environ['MODEL_DIR']
rep = {}
try:
    from transformers import AutoTokenizer
    tok = AutoTokenizer.from_pretrained(MODEL_DIR)
    msgs = [{'role': 'system', 'content': SYSTEM}, {'role': 'user', 'content': BYID['S01_smoke']['prompt']}]
    s = tok.apply_chat_template(msgs, tokenize=False, add_generation_prompt=True, enable_thinking=True)
    rep['template_tail'] = s[-160:]
    rep['template_think_on'] = '<think>' in s[-60:]
    rep['prompt_tokens_top_window'] = len(tok.apply_chat_template(
        [{'role': 'system', 'content': SYSTEM}, {'role': 'user', 'content': REAL[0]['prompt']}], tokenize=True,
        add_generation_prompt=True, enable_thinking=True))
except Exception as e:  # noqa
    rep['template_error'] = str(e)[:300]
p01 = BYID['P01_row21_control']
rep['checker_p01_ref'] = wcheck.check(p01, p01['ref'])['status']
rep['checker_self_top'] = wcheck.check(REAL[0], REAL[0]['window'])['status']


async def one(sess, t, i, mt):
    t0 = time.time()
    b = body_for(t, i); b['max_tokens'] = mt
    try:
        async with sess.post(URL, json=b, timeout=aiohttp.ClientTimeout(total=900)) as r:
            d = await r.json()
        ch = d['choices'][0]; msg = ch['message']
        rs = msg.get('reasoning_content') or msg.get('reasoning') or ''; ct = msg.get('content') or ''
        kind, ops, note = extract(rs, ct)
        res = wcheck.check(t, ops) if kind == 'window' else {'status': kind}
        return dict(i=i, finish=ch.get('finish_reason'), tokens=d['usage']['completion_tokens'],
                    secs=round(time.time() - t0, 1), reasoning_chars=len(rs), kind=kind, note=note,
                    status=res['status'], content=ct[-300:])
    except Exception as e:  # noqa
        return dict(i=i, error=str(e)[:200], secs=round(time.time() - t0, 1))


async def main():
    async with aiohttp.ClientSession() as sess:
        t = BYID['S01_smoke']
        res = await asyncio.gather(*[one(sess, t, i, 8192) for i in range(4)], one(sess, t, 99, 64))
    rep['s01'] = res[:4]; rep['cut64'] = res[4]
    rep['s01_valid'] = sum(r.get('status') == 'valid' for r in res[:4])
    rep['split_ok'] = any(r.get('reasoning_chars', 0) > 0 for r in res[:4])
    rep['cut_gives_no_answer'] = res[4].get('kind') == 'missing'
    rep['pass'] = bool(rep.get('template_think_on') and rep['s01_valid'] >= 1 and rep['split_ok'] and
                       rep['cut_gives_no_answer'] and rep['checker_p01_ref'] == 'valid' and
                       rep['checker_self_top'] == 'not_cheaper')
    json.dump(rep, open(f'{OUT}/smoke.json', 'w'), indent=1)
    print(json.dumps(rep, indent=1)[:4000])


asyncio.run(main())
