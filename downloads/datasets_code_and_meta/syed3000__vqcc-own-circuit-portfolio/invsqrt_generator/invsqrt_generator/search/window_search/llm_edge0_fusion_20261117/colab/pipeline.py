# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Colab VM, run detached (ULTRA session): Qwen3.8-27B-FP8 under vLLM 0.33.0 at the model's full native context
(262,144 = config max_position_embeddings; vLLM recipe command for the FP8 build: --max-model-len 262144
--kv-cache-dtype fp8 --reasoning-parser qwen3, plus the in-checkpoint MTP drafter), then
smoke (smoke.py) -> try-check-fix loop (loop_run.py) -> tarball -> /content/ALL_DONE.
CONC = floor(KV-cache tokens / 262,144): every running sequence fits at full length, so no preemption.
Control files in /content/ctl: ABORT, smoke.go / smoke.skip, STOP_GEN (read by loop_run.py)."""
import json, os, re, signal, subprocess, sys, time

W = '/content/work'; OUT = '/content/out'; CTL = '/content/ctl'
MODEL_DIR = '/content/models/qwen38'
MAXLEN = 262144
SAMPLING = dict(temperature=1.0, top_p=0.95, top_k=20, min_p=0.0, presence_penalty=0.0, repetition_penalty=1.0)
os.makedirs(OUT, exist_ok=True); os.makedirs(CTL, exist_ok=True)
HARD_END = float(os.environ.get('HARD_END', '0'))


def log(*a):
    print(time.strftime('%H:%M:%S', time.gmtime()), *a, flush=True)


def sh(cmd, env=None, out=None):
    p = subprocess.Popen(cmd, shell=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                         env={**os.environ, **(env or {})}, executable='/bin/bash')
    f = open(out, 'a') if out else None
    for line in p.stdout:
        print(line, end='', flush=True)
        if f:
            f.write(line); f.flush()
    return p.wait()


def done(msg):
    sh(f"cp /content/gpu.csv {OUT}/gpu.csv 2>/dev/null; cp /content/pipeline.log {OUT}/ 2>/dev/null; "
       f"cd /content && tar czf /content/loop_final.tgz out && ls -la /content/loop_final.tgz")
    open('/content/ALL_DONE', 'w').write(json.dumps(dict(t=time.time(), msg=msg)))
    log('ALL_DONE', msg)
    sys.exit(0)


def serve(mtp):
    cmd = (f"vllm serve {MODEL_DIR} --served-model-name m --dtype auto --max-model-len {MAXLEN} --max-num-seqs 6 "
           f"--gpu-memory-utilization 0.92 --kv-cache-dtype fp8 --language-model-only --reasoning-parser qwen3 ")
    if mtp:
        cmd += "--speculative-config '{\"method\":\"mtp\",\"num_speculative_tokens\":3}' "
    cmd += "--host 127.0.0.1 --port 8000"
    tag = 'mtp' if mtp else 'nomtp'
    open(f'{OUT}/serve_cmd_{tag}.txt', 'w').write(cmd + '\n')
    ts = time.time()
    proc = subprocess.Popen(cmd, shell=True, stdout=open(f'{OUT}/vllm_{tag}.log', 'w'), stderr=subprocess.STDOUT,
                            preexec_fn=os.setsid, executable='/bin/bash')
    ready = False
    while time.time() - ts < 20 * 60:
        if proc.poll() is not None or os.path.exists(f'{CTL}/ABORT'):
            break
        r = subprocess.run('curl -s -m 2 http://127.0.0.1:8000/v1/models', shell=True, capture_output=True,
                           text=True).stdout
        if '"m"' in r:
            ready = True; break
        time.sleep(3)
    log('READY' if ready else 'SERVER FAILED', tag, 'load_s', round(time.time() - ts, 1))
    sh(f"grep -iE 'model loading took|Loading weights took|KV cache|Maximum concurrency|init engine|speculat|"
       f"prefix|Error|Traceback' {OUT}/vllm_{tag}.log | tail -n 25")
    if not ready:
        try:
            os.killpg(proc.pid, signal.SIGKILL)
        except Exception:  # noqa
            pass
        time.sleep(10)
    return proc if ready else None, tag


def main():
    subprocess.Popen("nvidia-smi --query-gpu=timestamp,utilization.gpu,memory.used,power.draw --format=csv,noheader -l 10 "
                     "> /content/gpu.csv 2>&1", shell=True, preexec_fn=os.setsid)
    while not (os.path.exists('/content/PIP_READY') and os.path.exists(MODEL_DIR + '.READY')):
        if os.path.exists(f'{CTL}/ABORT'):
            done('ABORT before serve')
        time.sleep(5)
    sh(f"cat /content/pip_status.log /content/dl_status.log; sync; cat {MODEL_DIR}/*.safetensors > /dev/null")
    proc, tag = serve(mtp=os.environ.get('MTP', '1') == '1')
    if proc is None and tag == 'mtp':
        proc, tag = serve(mtp=False)
    if proc is None:
        done('server failed')
    vlog = open(f'{OUT}/vllm_{tag}.log').read()
    m = re.findall(r'GPU KV cache size: ([\d,]+) tokens', vlog)
    mc = re.findall(r'Maximum concurrency for ([\d,]+) tokens per request: ([\d.]+)x', vlog)
    kv = int(m[-1].replace(',', '')) if m else 0
    conc = max(1, min(6, kv // MAXLEN))
    kvinfo = dict(kv_tokens=kv, max_concurrency_line=mc[-1] if mc else None, max_model_len=MAXLEN, conc=conc,
                  server=tag)
    json.dump(kvinfo, open(f'{OUT}/kv.json', 'w'), indent=1)
    log('KV', kvinfo)
    env = {'SAMPLING': json.dumps(SAMPLING), 'MODEL_DIR': MODEL_DIR, 'OUT': f'{OUT}/smoke', 'MAX_MODEL_LEN': str(MAXLEN),
           'TASKS': f'{W}/windows/tasks_loop.json'}
    sh(f"cd {W}/colab && python3 smoke.py", env=env, out=f'{OUT}/smoke.txt')
    smoke = json.load(open(f'{OUT}/smoke/smoke.json')) if os.path.exists(f'{OUT}/smoke/smoke.json') else {'pass': False}
    if not smoke.get('pass'):
        log('SMOKE FAILED: waiting up to 10 min for /content/ctl/smoke.go or smoke.skip')
        t1 = time.time(); go = False
        while time.time() - t1 < 600:
            if os.path.exists(f'{CTL}/smoke.go'):
                go = True; break
            if os.path.exists(f'{CTL}/smoke.skip') or os.path.exists(f'{CTL}/ABORT'):
                break
            time.sleep(10)
        if not go:
            os.killpg(proc.pid, signal.SIGKILL)
            done('smoke failed')
    if HARD_END and time.time() > HARD_END - 600:
        done('no time left for the loop')
    env = {'SAMPLING': json.dumps(SAMPLING), 'OUT': f'{OUT}/loop', 'TASKS': f'{W}/windows/tasks_loop.json',
           'CONC': str(conc), 'ROUNDS': '6', 'MAX_MODEL_LEN': str(MAXLEN), 'HARD_END': str(HARD_END), 'CPUS': '24',
           'SEED_BASE': '11000'}
    sh(f"cd {W}/colab && python3 loop_run.py", env=env, out=f'{OUT}/loop.txt')
    try:
        os.killpg(proc.pid, signal.SIGTERM); time.sleep(5); os.killpg(proc.pid, signal.SIGKILL)
    except Exception:  # noqa
        pass
    done('loop finished')


if __name__ == '__main__':
    main()
