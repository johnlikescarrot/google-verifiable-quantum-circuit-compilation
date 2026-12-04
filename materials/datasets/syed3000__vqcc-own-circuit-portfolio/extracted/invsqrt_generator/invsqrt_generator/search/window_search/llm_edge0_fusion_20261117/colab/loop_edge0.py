# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Colab VM: try-check-fix loop on fusion windows. EDGE0 COPY (2026-11-17 PM): Edge0-145B-q3k under the vendor's
edge0-strata server (OpenAI endpoint); changes vs the Qwen loop_run.py: no /tokenize and no max_tokens (the server's
unset max_tokens = all context the prompt leaves), no chat_template_kwargs, server status poller instead of vLLM
metrics, token count falls back to streamed fragments, and the PUSH-BACK rule: a NO_CHEAPER on a window with
headroom > 0 gets the exact proven lower bound + headroom and one more try (at most PUSHBACKS per window, on top of
the ROUNDS checker rounds).

Original (Qwen) description:

CONC slots (CONC = floor(KV-cache tokens / max_model_len), so every running sequence fits at full length).
Each slot takes the next window from the queue (tasks with an 'order', ascending) and runs its conversation:
round 1 = last night's one-shot prompt; the exact stage-(a) checker (wcheck, unchanged) judges the final answer;
the verdict (parse error / not_equivalent + exact counterexample / not_cheaper + both costs / no answer) is the
next user message; up to ROUNDS rounds, stop at the first valid answer or at NO_CHEAPER. History keeps only the
final answers (content) and the checker messages: earlier thinking is stripped (preserve_thinking=False, and no
reasoning_content is sent back). Per request max_tokens = MAX_MODEL_LEN - prompt tokens (exact, from /tokenize);
no wall-clock timeout per request. Streaming with continuous usage gives exact token counts even for cut requests.
Stops: /content/ctl/STOP_GEN, HARD_END (epoch), or all windows finished."""
import asyncio, json, os, re, sys, time
from concurrent.futures import ProcessPoolExecutor
import aiohttp

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'src'))
import loopfb  # noqa: E402

SAMPLING = json.loads(os.environ.get('SAMPLING', '{}'))
CONC = int(os.environ.get('CONC', 4)); ROUNDS = int(os.environ.get('ROUNDS', 4))
PUSHBACKS = int(os.environ.get('PUSHBACKS', 2)); MODEL = os.environ.get('MODEL', 'edge0_145b')
MAX_MODEL_LEN = int(os.environ.get('MAX_MODEL_LEN', 262144))
HARD_END = float(os.environ.get('HARD_END', '0')); SEED_BASE = int(os.environ.get('SEED_BASE', 13000))
OUT = os.environ.get('OUT', '/content/out/loop'); TASKS = os.environ['TASKS']
CTL = os.environ.get('CTL', '/content/ctl')
BASE = os.environ.get('BASE', 'http://127.0.0.1:8094')
TEMPLATE_KW = None  # not sent (vendor server); earlier thinking is never sent back anyway
END_MARKS = ['</think>']; START_MARKS = ['<think>']

D = json.load(open(TASKS)); SYSTEM = D['system']
BYID = {t['id']: t for t in D['tasks']}
QUEUE = sorted([t for t in D['tasks'] if t.get('order') is not None], key=lambda t: t['order'])
ONLY = os.environ.get('ONLY')
if ONLY:
    QUEUE = [BYID[x] for x in ONLY.split(',')]


def extract(reasoning, content):
    """Same rule as last night's run_scale.extract: last <window> block of the final content, else NO_CHEAPER."""
    c = content or ''
    note = 'split' if (reasoning or '').strip() else 'nosplit'
    if note == 'nosplit':
        ends = [(c.rfind(m), m) for m in END_MARKS if m in c]
        if ends:
            pos, m = max(ends); c = c[pos + len(m):]
        elif any(m in c for m in START_MARKS):
            return 'missing', None, 'thinking_not_ended'
    if not c.strip():
        return 'missing', None, note + ':empty_content'
    m = re.findall(r'<window>(.*?)</window>', c, flags=re.S)
    if m:
        return 'window', m[-1], note
    if 'NO_CHEAPER' in c:
        return 'none', None, note
    return 'missing', None, note + ':no_answer_tag'


_TT = {}


def _init(path):
    global _TT
    _TT = {t['id']: t for t in json.load(open(path))['tasks']}


def check_job(tid, kind, text):
    res, fb = loopfb.verdict(_TT[tid], kind, text)
    return res, fb


def pushback_msg(t, k):
    lb = float(t['lower_bound']); ex = float(t['exp_cost']); hr = float(t['headroom'])
    return ("Checker note (push-back %d of %d): you answered NO_CHEAPER, but a cheaper window is NOT ruled out. "
            "The exact proven lower bound on the expected Toffoli-like cost of any exactly equivalent replacement of "
            "this window is %.6g; the original costs %.6g, so the headroom is %.6g. Please make another real attempt "
            "to find an exactly equivalent window with expected cost strictly below %.6g. End your reply with the "
            "complete replacement window inside <window> and </window>, or with the single word NO_CHEAPER (after a "
            "short reason) if you are confident that no cheaper exactly equivalent window exists."
            % (k, PUSHBACKS, lb, ex, hr, ex))


class State:
    def __init__(self):
        self.t0 = time.time(); self.stop = False; self.reason = ''
        self.queue = list(QUEUE); self.slots = {}; self.done = {}
        self.n_rounds = 0; self.tok = 0; self.valid = []


def now_s(st):
    return round(time.time() - st.t0, 1)


def write_status(st):
    slots = {k: dict(task=v.get('task'), round=v.get('round'), tokens=v.get('tokens'),
                     secs=round(time.time() - v['t'], 0) if v.get('t') else None) for k, v in st.slots.items()}
    json.dump(dict(elapsed_s=now_s(st), rounds_done=st.n_rounds, tokens_done=st.tok, valid=st.valid,
                   queue_left=[t['id'] for t in st.queue], slots=slots,
                   done={k: v['final'] for k, v in st.done.items()}, stop=st.stop, reason=st.reason),
              open(f'{OUT}/status.json', 'w'), indent=0)


async def tokenize_count(sess, messages):
    body = dict(model='m', messages=messages, add_generation_prompt=True, chat_template_kwargs=TEMPLATE_KW)
    async with sess.post(BASE + '/tokenize', json=body, timeout=aiohttp.ClientTimeout(total=60)) as r:
        d = await r.json()
    return int(d['count'])


async def stream_chat(sess, body, live):
    live['rs'] = []; live['ct'] = []; live['finish'] = None; live['usage'] = None; live['frags'] = 0
    async with sess.post(BASE + '/v1/chat/completions', json=body,
                         timeout=aiohttp.ClientTimeout(total=None, sock_read=None, sock_connect=60)) as r:
        if r.status != 200:
            raise RuntimeError('HTTP %d: %s' % (r.status, (await r.text())[:400]))
        async for raw in r.content:
            line = raw.decode('utf-8', 'replace').strip()
            if not line.startswith('data:'):
                continue
            data = line[5:].strip()
            if data == '[DONE]':
                break
            d = json.loads(data)
            u = d.get('usage')
            if u:
                live['usage'] = u; live['tokens'] = u.get('completion_tokens')
            for ch in d.get('choices') or []:
                delta = ch.get('delta') or {}
                x = delta.get('reasoning_content') or delta.get('reasoning')
                if x:
                    live['rs'].append(x); live['frags'] = live.get('frags', 0) + 1
                y = delta.get('content')
                if y:
                    live['ct'].append(y); live['frags'] = live.get('frags', 0) + 1
                if not live.get('usage'):
                    live['tokens'] = live.get('frags', 0)
                if ch.get('finish_reason'):
                    live['finish'] = ch['finish_reason']
    return ''.join(live['rs']), ''.join(live['ct']), live['finish'], live['usage']


def save_raw(t, r, rec, rs, ct, messages, fb):
    with open(f"{OUT}/raw/{t['id']}_r{r}.json", 'w') as f:
        json.dump(dict(rec=rec, reasoning=rs, content=ct, messages_sent=messages[1:], feedback=fb), f)


async def run_window(slot, t, sess, pool, st, f_rounds, f_windows):
    messages = [{'role': 'system', 'content': SYSTEM}, {'role': 'user', 'content': t['prompt']}]
    w = dict(task=t['id'], control=bool(t.get('control')), order=t.get('order'), slot=slot, start_s=now_s(st),
             rounds=[], final=None)
    live = st.slots[slot]
    live['w'] = w
    r = 0; pb = 0; nxt_pb = False
    while r < ROUNDS or nxt_pb:
        r += 1; this_pb = nxt_pb; nxt_pb = False
        seed = SEED_BASE + 100 * (t.get('order') or 0) + r
        rec = dict(task=t['id'], round=r, slot=slot, seed=seed, control=bool(t.get('control')), start_s=now_s(st),
                   after_pushback=this_pb)
        live.update(task=t['id'], round=r, tokens=0, t=time.time(), rs=[], ct=[])
        try:
            n_prompt, mt = None, None   # vendor server: unset max_tokens = whatever the prompt leaves of the context
            body = dict(model=MODEL, messages=messages, seed=seed, stream=True,
                        stream_options={'include_usage': True})
            if mt is not None:
                body['max_tokens'] = mt
            body.update(SAMPLING)
            rec.update(prompt_tokens_tok=n_prompt, max_tokens=mt)
            t0 = time.time()
            try:
                rs, ct, finish, usage = await stream_chat(sess, body, live)
            except RuntimeError as e:
                if mt is not None and 'HTTP 400' in str(e):
                    rec['retry_400'] = str(e)[:300]
                    body['max_tokens'] = mt - 16; rec['max_tokens'] = mt - 16
                    rs, ct, finish, usage = await stream_chat(sess, body, live)
                else:
                    raise
            rec.update(finish=finish, tokens=(usage or {}).get('completion_tokens') or live.get('frags'),
                       tokens_src='usage' if (usage or {}).get('completion_tokens') else 'fragments', frags=live.get('frags'),
                       prompt_tokens=(usage or {}).get('prompt_tokens'), gen_s=round(time.time() - t0, 1))
        except asyncio.CancelledError:
            rs = ''.join(live.get('rs') or []); ct = ''.join(live.get('ct') or [])
            rec.update(finish='cut', tokens=live.get('tokens'), gen_s=round(time.time() - live['t'], 1),
                       answer='cut', result={'status': 'cut'}, reasoning_chars=len(rs), content_chars=len(ct),
                       done_s=now_s(st))
            save_raw(t, r, rec, rs, ct, messages, None)
            f_rounds.write(json.dumps(rec) + '\n'); f_rounds.flush()
            w['rounds'].append(rec); w['final'] = 'cut'; w['end_s'] = now_s(st)
            f_windows.write(json.dumps(w) + '\n'); f_windows.flush()
            st.done[t['id']] = w
            raise
        except Exception as e:  # noqa
            rs = ''.join(live.get('rs') or []); ct = ''.join(live.get('ct') or [])
            rec.update(finish='error:' + str(e)[:200], tokens=live.get('tokens'), gen_s=round(time.time() - live['t'], 1))
            save_raw(t, r, rec, rs, ct, messages, None)
            f_rounds.write(json.dumps(rec) + '\n'); f_rounds.flush()
            print(time.strftime('%H:%M:%S'), 'ERROR', t['id'], r, rec['finish'], flush=True)
            w.setdefault('errors', []).append(rec)
            if len(w['errors']) >= 3:
                w['final'] = 'error'
                break
            await asyncio.sleep(30)
            r -= 1
            continue
        kind, ops, note = extract(rs, ct)
        res, fb = await asyncio.get_running_loop().run_in_executor(pool, check_job, t['id'], kind, ops)
        if r >= ROUNDS:
            fb_next = None
        else:
            fb_next = fb
        rec.update(answer=kind, parse_note=note, result={k: v for k, v in res.items() if k != 'counterexample'},
                   has_counterexample='counterexample' in res, reasoning_chars=len(rs), content_chars=len(ct),
                   done_s=now_s(st))
        save_raw(t, r, rec, rs, ct, messages, fb)
        f_rounds.write(json.dumps(rec) + '\n'); f_rounds.flush()
        w['rounds'].append(rec)
        st.n_rounds += 1; st.tok += rec.get('tokens') or 0
        print(time.strftime('%H:%M:%S'), 'ROUND', t['id'], r, rec.get('finish'), rec.get('tokens'), kind,
              res.get('status'), res.get('why', '')[:80], flush=True)
        if res.get('status') == 'valid':
            w['final'] = 'valid'; w['valid_round'] = r; w['saving'] = res.get('saving_expected_toffoli')
            vrec = dict(task=t['id'], round=r, control=bool(t.get('control')), saving=res.get('saving_expected_toffoli'),
                        result=res, window=ops, line_first=t.get('line_first'), line_last=t.get('line_last'),
                        t=now_s(st), tokens=rec.get('tokens'))
            json.dump(vrec, open(f"{OUT}/valid/{t['id']}_r{r}.json", 'w'), indent=1)
            st.valid.append([t['id'], r, res.get('saving_expected_toffoli')])
            if not t.get('control'):
                open(f'{OUT}/NEW_VALID', 'a').write(json.dumps(dict(task=t['id'], round=r,
                                                                     saving=res.get('saving_expected_toffoli'),
                                                                     t=now_s(st))) + '\n')
            else:
                open(f'{OUT}/CONTROL_VALID', 'a').write(json.dumps(dict(task=t['id'], round=r, t=now_s(st))) + '\n')
            print(time.strftime('%H:%M:%S'), 'VALID', t['id'], r, res, flush=True)
            break
        if kind == 'none':
            hr = float(t.get('headroom') or 0)
            if hr > 1e-9 and pb < PUSHBACKS and not st.stop:
                pb += 1; nxt_pb = True; w['pushbacks'] = pb
                msg = pushback_msg(t, pb)
                rec['pushback_sent'] = pb
                messages = messages + [{'role': 'assistant', 'content': ct if ct.strip() else 'NO_CHEAPER'},
                                       {'role': 'user', 'content': msg}]
                print(time.strftime('%H:%M:%S'), 'PUSHBACK', t['id'], r, pb, flush=True)
                continue
            w['final'] = 'no_cheaper'; w['no_cheaper_round'] = r
            w['no_cheaper_reason'] = ct[-1500:]
            break
        if fb_next is None:
            w['final'] = 'exhausted'
            break
        messages = messages + [
            {'role': 'assistant', 'content': ct if ct.strip() else '(no final answer: the reply ended while still thinking)'},
            {'role': 'user', 'content': fb_next + ' (This is round %d of %d.)' % (r + 1, ROUNDS)}]
    w['end_s'] = now_s(st)
    f_windows.write(json.dumps(w) + '\n'); f_windows.flush()
    st.done[t['id']] = w


async def slot_worker(slot, sess, pool, st, f_rounds, f_windows):
    st.slots[slot] = {}
    while not st.stop and st.queue:
        t = st.queue.pop(0)
        try:
            await run_window(slot, t, sess, pool, st, f_rounds, f_windows)
        except asyncio.CancelledError:
            if t['id'] not in st.done:
                w = st.slots[slot].get('w') or dict(task=t['id'], rounds=[])
                w['final'] = 'cut'; w['end_s'] = now_s(st)
                f_windows.write(json.dumps(w) + '\n'); f_windows.flush()
                st.done[t['id']] = w
            raise
    st.slots[slot] = {'task': None}


async def metrics_poller(sess, st, fout):
    keys = ('num_requests_running', 'num_requests_waiting', 'kv_cache_usage_perc', 'generation_tokens_total',
            'num_preemptions_total', 'prompt_tokens_total', 'spec_decode_num_accepted_tokens_total',
            'spec_decode_num_draft_tokens_total', 'spec_decode_num_drafts_total')
    while not st.stop:
        try:
            async with sess.get(BASE + '/v1/status', timeout=aiohttp.ClientTimeout(total=10)) as r:
                txt = await r.text()
            row = {'t': time.time(), 'el': now_s(st), 'status': txt[:3000]}
            row['slot_tokens'] = {k: v.get('tokens') for k, v in st.slots.items()}
            fout.write(json.dumps(row) + '\n'); fout.flush()
        except Exception as e:  # noqa
            fout.write(json.dumps({'t': time.time(), 'err': str(e)[:80]}) + '\n'); fout.flush()
        await asyncio.sleep(30)


async def controller(st, ws):
    while True:
        await asyncio.sleep(15)
        write_status(st)
        if all(x.done() for x in ws):
            st.reason = 'all windows finished'; break
        if os.path.exists(f'{CTL}/STOP_GEN'):
            st.reason = 'manual STOP_GEN'; break
        if HARD_END and time.time() >= HARD_END:
            st.reason = 'HARD_END'; break
    st.stop = True
    for x in ws:
        x.cancel()
    write_status(st)


async def main():
    for d in ('raw', 'valid'):
        os.makedirs(f'{OUT}/{d}', exist_ok=True)
    os.makedirs(CTL, exist_ok=True)
    pool = ProcessPoolExecutor(int(os.environ.get('CPUS', 24)), initializer=_init, initargs=(TASKS,))
    # warm every worker's task cache is not needed; one round trip proves the pool works
    print('pool check', pool.submit(check_job, QUEUE[0]['id'], 'window', QUEUE[0]['window']).result()[0]['status'],
          flush=True)
    st = State()
    json.dump(dict(sampling=SAMPLING, CONC=CONC, ROUNDS=ROUNDS, PUSHBACKS=PUSHBACKS, MODEL=MODEL, BASE=BASE, MAX_MODEL_LEN=MAX_MODEL_LEN, HARD_END=HARD_END,
                   SEED_BASE=SEED_BASE, template_kwargs=TEMPLATE_KW, queue=[t['id'] for t in QUEUE],
                   t_start=st.t0, system=SYSTEM), open(f'{OUT}/run_config.json', 'w'), indent=1)
    conn = aiohttp.TCPConnector(limit=CONC + 8)
    with open(f'{OUT}/rounds.jsonl', 'a') as fr, open(f'{OUT}/windows.jsonl', 'a') as fw, \
            open(f'{OUT}/metrics.jsonl', 'a') as fm:
        async with aiohttp.ClientSession(connector=conn) as sess:
            mp_ = asyncio.create_task(metrics_poller(sess, st, fm))
            ws = [asyncio.create_task(slot_worker(k, sess, pool, st, fr, fw)) for k in range(CONC)]
            ctl = asyncio.create_task(controller(st, ws))
            await asyncio.gather(*ws, return_exceptions=True)
            await ctl
            mp_.cancel()
    for t in st.queue:
        st.done.setdefault(t['id'], dict(task=t['id'], final='not_started'))
    write_status(st)
    open(f'{OUT}/RUN_DONE', 'w').write(json.dumps(dict(reason=st.reason, elapsed_s=time.time() - st.t0,
                                                       rounds=st.n_rounds, tokens=st.tok, valid=st.valid)))
    print('FINISHED', st.reason, 'elapsed %.0f s, %d rounds, %d tokens, valid %s' %
          (time.time() - st.t0, st.n_rounds, st.tok, st.valid), flush=True)


if __name__ == '__main__':
    asyncio.run(main())
