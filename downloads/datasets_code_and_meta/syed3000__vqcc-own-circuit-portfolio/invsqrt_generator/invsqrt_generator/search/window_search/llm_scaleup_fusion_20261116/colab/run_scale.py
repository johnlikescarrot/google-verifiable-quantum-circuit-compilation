# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Colab VM: gated generation run on harvested Q43 fusion windows (Qwen3.8-27B-FP8 under vLLM).

CONC workers pull (task, sample) jobs: gate set first (first GATE_N tasks, K samples each, round-robin by
sample index), then the remaining tasks K each, then extra samples by rank. Every answer is checked at
once by the exact stage-(a) checker (wcheck.py) on the VM CPUs. Gate at GATE_S seconds of generation:
no stage-(a)-valid rewrite on a real window -> stop (in-flight requests cut). Otherwise continue until
MAX_S, stopping early after 2 consecutive full hours without a new improvement (a window's first valid
rewrite or a strictly larger saving). /content/ctl/STOP_GEN stops at once; HARD_END (epoch) caps it."""
import asyncio, json, os, re, sys, time
from concurrent.futures import ProcessPoolExecutor
import aiohttp

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', 'src'))
import wcheck  # noqa: E402

SAMPLING = json.loads(os.environ.get('SAMPLING', '{}'))
K = int(os.environ.get('K', 4)); GATE_N = int(os.environ.get('GATE_N', 48))
MAXTOK = int(os.environ.get('MAXTOK', 49152)); CONC = int(os.environ.get('CONC', 64))
GATE_S = float(os.environ.get('GATE_S', 3600)); MAX_S = float(os.environ.get('MAX_S', 7 * 3600))
HARD_END = float(os.environ.get('HARD_END', '0')); HOUR = float(os.environ.get('HOUR', 3600))
NO_GATE = os.environ.get('NO_GATE') == '1'; SEED_BASE = int(os.environ.get('SEED_BASE', 7000))
OUT = os.environ.get('OUT', '/content/out/run'); TASKS = os.environ.get('TASKS', HERE + '/tasks.json')
CTL = os.environ.get('CTL', '/content/ctl')
URL = 'http://127.0.0.1:8000/v1/chat/completions'
END_MARKS = ['</think>']; START_MARKS = ['<think>']

D = json.load(open(TASKS)); SYSTEM = D['system']; TASKL = D['tasks']
BYID = {t['id']: t for t in TASKL}


def extract(reasoning, content):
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


def body_for(t, i):
    b = dict(model='m', messages=[{'role': 'system', 'content': SYSTEM}, {'role': 'user', 'content': t['prompt']}],
             max_tokens=t.get('max_tokens', MAXTOK), seed=SEED_BASE + i, chat_template_kwargs={'enable_thinking': True})
    b.update(SAMPLING)
    return b


REAL = [t for t in TASKL if not t.get('control')]
CTRL = [t for t in TASKL if t.get('control') and not t.get('smoke')]


def jobs():
    gate = CTRL + REAL[:GATE_N]; rest = REAL[GATE_N:]
    for i in range(K):
        for t in gate:
            yield t, i
    for i in range(K):
        for t in rest:
            yield t, i
    i = K
    while True:  # extra samples, best-ranked first, every real window gets one more per pass
        for t in REAL:
            yield t, i
        i += 1


def check_job(task_id, text):
    return wcheck.check(BYID[task_id], text)


class State:
    def __init__(self):
        self.t0 = time.time(); self.stop = False; self.reason = ''
        self.n = 0; self.tok = 0; self.valid = 0
        self.best = {}  # task id -> best saving
        self.improve_t = []  # times of improvements (real windows only)
        self.gate = None


async def metrics_poller(sess, st, fout):
    while not st.stop:
        try:
            async with sess.get('http://127.0.0.1:8000/metrics', timeout=aiohttp.ClientTimeout(total=10)) as r:
                txt = await r.text()
            row = {'t': time.time()}
            for line in txt.splitlines():
                if line.startswith('#'):
                    continue
                for key in ('num_requests_running', 'num_requests_waiting', 'kv_cache_usage_perc',
                            'generation_tokens_total', 'num_preemptions_total', 'prompt_tokens_total'):
                    if line.startswith('vllm:' + key):
                        row[key] = float(line.rsplit(' ', 1)[1])
            fout.write(json.dumps(row) + '\n'); fout.flush()
        except Exception as e:  # noqa
            fout.write(json.dumps({'t': time.time(), 'err': str(e)[:80]}) + '\n'); fout.flush()
        await asyncio.sleep(30)


def write_status(st):
    el = time.time() - st.t0
    json.dump(dict(elapsed_s=round(el), n=st.n, tokens=st.tok, valid=st.valid, best=st.best, gate=st.gate,
                   stop=st.stop, reason=st.reason, improvements=[round(x - st.t0) for x in st.improve_t]),
              open(f'{OUT}/status.json', 'w'))


async def controller(st, tasks_ref):
    while True:
        await asyncio.sleep(min(15, HOUR / 20))
        el = time.time() - st.t0
        write_status(st)
        if os.path.exists(f'{CTL}/STOP_GEN'):
            st.reason = 'manual STOP_GEN'; break
        if HARD_END and time.time() >= HARD_END:
            st.reason = 'HARD_END budget cap'; break
        if st.gate is None and el >= GATE_S:
            real_valid = [k for k in st.best if not BYID[k].get('control')]
            st.gate = 'PASS' if real_valid else 'FAIL'
            open(f'{OUT}/GATE_{st.gate}', 'w').write(json.dumps(dict(t=el, valid_windows=real_valid)))
            print(time.strftime('%H:%M:%S'), 'GATE', st.gate, real_valid, flush=True)
            if st.gate == 'FAIL':
                st.reason = 'gate failed at %.0f s' % el; break
        if el >= MAX_S:
            st.reason = 'MAX_S reached'; break
        if st.gate == 'PASS':
            # stop after 2 consecutive completed hours (after the gate hour; from the start when NO_GATE) with no
            # new improvement
            H = int(el // HOUR)
            imp_hours = {int((x - st.t0) // HOUR) for x in st.improve_t}
            if H >= (2 if NO_GATE else 3) and (H - 1) not in imp_hours and (H - 2) not in imp_hours:
                st.reason = '2 consecutive hours without a new improvement'; break
    st.stop = True
    write_status(st)
    for tk in tasks_ref:
        tk.cancel()


async def worker(sess, gen, pool, fout, st):
    while not st.stop:
        t, i = next(gen)
        t0 = time.time()
        rec = dict(task=t['id'], i=i, rank=t.get('rank'), control=bool(t.get('control')), start_s=round(t0 - st.t0, 1))
        rs = ct = ''
        try:
            async with sess.post(URL, json=body_for(t, i), timeout=aiohttp.ClientTimeout(total=6 * 3600)) as r:
                d = await r.json()
            ch = d['choices'][0]; msg = ch['message']
            rs = msg.get('reasoning_content') or msg.get('reasoning') or ''
            ct = msg.get('content') or ''
            rec.update(finish=ch.get('finish_reason'), tokens=d['usage']['completion_tokens'],
                       prompt_tokens=d['usage']['prompt_tokens'])
        except asyncio.CancelledError:
            rec.update(finish='cut', tokens=None, gen_s=round(time.time() - t0, 1), answer='cut', result={'status': 'cut'})
            fout.write(json.dumps(rec) + '\n'); fout.flush()
            raise
        except Exception as e:  # noqa
            rec.update(finish='error:' + str(e)[:100], tokens=0)
        rec['gen_s'] = round(time.time() - t0, 1)
        kind, ops, note = extract(rs, ct)
        if kind == 'window':
            res = await asyncio.get_running_loop().run_in_executor(pool, check_job, t['id'], ops)
        else:
            res = {'status': kind}
        rec.update(answer=kind, parse_note=note, result=res, reasoning_chars=len(rs), content_chars=len(ct))
        with open(f"{OUT}/raw/{t['id']}_{i}.json", 'w') as f:
            json.dump(dict(reasoning=rs, content=ct, finish=rec.get('finish'), tokens=rec.get('tokens'),
                           result=res, window=ops), f)
        rec['done_s'] = round(time.time() - st.t0, 1)
        fout.write(json.dumps(rec) + '\n'); fout.flush()
        st.n += 1
        st.tok += rec.get('tokens') or 0
        if res.get('status') == 'valid':
            st.valid += 1
            sav = res.get('saving_expected_toffoli', 0)
            json.dump(dict(rec=rec, window=ops, task=t['id'], line_first=t.get('line_first'),
                           line_last=t.get('line_last')), open(f"{OUT}/valid/{t['id']}_{i}.json", 'w'), indent=1)
            if sav > st.best.get(t['id'], 0) + 1e-9:
                st.best[t['id']] = sav
                if not t.get('control'):
                    st.improve_t.append(time.time())
                    open(f'{OUT}/NEW_VALID', 'a').write(json.dumps(dict(task=t['id'], i=i, saving=sav,
                                                                         t=rec['done_s'])) + '\n')
            print(time.strftime('%H:%M:%S'), 'VALID', t['id'], i, res, flush=True)
        if st.n % 8 == 0:
            print(time.strftime('%H:%M:%S'), 'done', st.n, 'tokens', st.tok, 'valid', st.valid,
                  'best', st.best, flush=True)
            write_status(st)


async def main():
    os.makedirs(OUT + '/raw', exist_ok=True); os.makedirs(OUT + '/valid', exist_ok=True); os.makedirs(CTL, exist_ok=True)
    pool = ProcessPoolExecutor(int(os.environ.get('CPUS', 40)))
    pool.submit(check_job, TASKL[0]['id'], TASKL[0]['window']).result()
    st = State(); gen = jobs()
    if NO_GATE:
        st.gate = 'PASS'  # second pass: no gate, only the empty-hours / HARD_END / manual stop rules
    json.dump(dict(sampling=SAMPLING, K=K, GATE_N=GATE_N, NO_GATE=NO_GATE, SEED_BASE=SEED_BASE, MAXTOK=MAXTOK, CONC=CONC, GATE_S=GATE_S, MAX_S=MAX_S,
                   HARD_END=HARD_END, t_start=st.t0, n_tasks=len(TASKL), system=SYSTEM),
              open(f'{OUT}/run_config.json', 'w'), indent=1)
    conn = aiohttp.TCPConnector(limit=CONC + 8)
    with open(f'{OUT}/results.jsonl', 'a') as fout, open(f'{OUT}/metrics.jsonl', 'a') as fm:
        async with aiohttp.ClientSession(connector=conn) as sess:
            mp_ = asyncio.create_task(metrics_poller(sess, st, fm))
            ws = [asyncio.create_task(worker(sess, gen, pool, fout, st)) for _ in range(CONC)]
            ctl = asyncio.create_task(controller(st, ws))
            await asyncio.gather(*ws, return_exceptions=True)
            await ctl
            mp_.cancel()
    write_status(st)
    open(f'{OUT}/RUN_DONE', 'w').write(json.dumps(dict(reason=st.reason, elapsed_s=time.time() - st.t0)))
    print('FINISHED', st.reason, 'elapsed %.0f s, %d records, %d tokens, %d valid' %
          (time.time() - st.t0, st.n, st.tok, st.valid), flush=True)


if __name__ == '__main__':
    asyncio.run(main())
