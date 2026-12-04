# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Colab VM, run detached (ULTRA session gptoss): openai/gpt-oss-120b (native MXFP4 weights) under vLLM 0.33.0 at the
model's native maximum context (config max_position_embeddings), provider sampling (T 1.0, top_p 1.0), reasoning
effort "high" per request; then smoke (smoke_gptoss.py) -> try-check-fix loop (loop_run.py) -> tarball -> ALL_DONE.
CONC = floor(vLLM 'Maximum concurrency for MAXLEN tokens per request'): every running sequence fits at full length,
so no preemption. Server try 1 = vLLM gpt-oss recipe command; try 2 (only if try 1 fails) = the documented
alternative MXFP4 MoE path (Marlin kernels, VLLM_MXFP4_USE_MARLIN=1), no async scheduling.
Control files in /content/ctl: ABORT, STOP_GEN (read by loop_run.py)."""
import json, math, os, re, signal, subprocess, sys, time

W = '/content/work'; OUT = '/content/out'; CTL = '/content/ctl'
MODEL_DIR = '/content/models/gptoss'
SAMPLING = dict(temperature=1.0, top_p=1.0)
os.makedirs(OUT, exist_ok=True); os.makedirs(CTL, exist_ok=True)
HARD_END = float(os.environ.get('HARD_END', '0'))
MAXSEQS = 8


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


def serve(tryno, maxlen):
    helptxt = subprocess.run('vllm serve --help=all 2>/dev/null || vllm serve --help', shell=True,
                             capture_output=True, text=True).stdout
    has_async = '--async-scheduling' in helptxt
    cmd = (f"vllm serve {MODEL_DIR} --served-model-name m --max-model-len {maxlen} --max-num-seqs {MAXSEQS} "
           f"--gpu-memory-utilization 0.92 ")
    env = ''
    if tryno == 1:
        if has_async:
            cmd += "--async-scheduling "
    else:
        env = 'VLLM_MXFP4_USE_MARLIN=1 '
    cmd = env + cmd + "--host 127.0.0.1 --port 8000"
    tag = 'try%d' % tryno
    open(f'{OUT}/serve_cmd_{tag}.txt', 'w').write(cmd + f'\n# async flag in help: {has_async}\n')
    log('SERVE', tag, cmd)
    ts = time.time()
    proc = subprocess.Popen(cmd, shell=True, stdout=open(f'{OUT}/vllm_{tag}.log', 'w'), stderr=subprocess.STDOUT,
                            preexec_fn=os.setsid, executable='/bin/bash')
    ready = False
    while time.time() - ts < 15 * 60:
        if proc.poll() is not None or os.path.exists(f'{CTL}/ABORT'):
            break
        r = subprocess.run('curl -s -m 2 http://127.0.0.1:8000/v1/models', shell=True, capture_output=True,
                           text=True).stdout
        if '"m"' in r:
            ready = True; break
        time.sleep(3)
    log('READY' if ready else 'SERVER FAILED', tag, 'load_s', round(time.time() - ts, 1))
    sh(f"grep -iE 'model loading took|Loading weights took|KV cache|Maximum concurrency|init engine|mxfp4|marlin|"
       f"backend|harmony|Error|Traceback' {OUT}/vllm_{tag}.log | tail -n 30")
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
    sh(f"cat /content/pip_status.log /content/dl_status.log; ls -la {MODEL_DIR}; sync")
    cfg = json.load(open(f'{MODEL_DIR}/config.json'))
    maxlen = int(cfg['max_position_embeddings'])
    json.dump(dict(max_position_embeddings=maxlen, rope_scaling=cfg.get('rope_scaling'),
                   quantization_config=cfg.get('quantization_config'), sliding_window=cfg.get('sliding_window'),
                   layer_types=cfg.get('layer_types'), num_hidden_layers=cfg.get('num_hidden_layers')),
              open(f'{OUT}/model_config_extract.json', 'w'), indent=1)
    log('MAXLEN', maxlen)
    proc, tag = serve(1, maxlen)
    if proc is None:
        proc, tag = serve(2, maxlen)
    if proc is None:
        done('server failed (both tries)')
    vlog = open(f'{OUT}/vllm_{tag}.log').read()
    m = re.findall(r'GPU KV cache size: ([\d,]+) tokens', vlog)
    mc = re.findall(r'Maximum concurrency for ([\d,]+) tokens per request: ([\d.]+)x', vlog)
    kv = int(m[-1].replace(',', '')) if m else 0
    mcx = float(mc[-1][1]) if mc else (kv / maxlen if kv else 1.0)
    conc = max(1, min(MAXSEQS, int(math.floor(mcx))))
    kvinfo = dict(kv_tokens=kv, max_concurrency_line=mc[-1] if mc else None, max_model_len=maxlen, conc=conc,
                  server=tag)
    json.dump(kvinfo, open(f'{OUT}/kv.json', 'w'), indent=1)
    log('KV', kvinfo)
    env = {'SAMPLING': json.dumps(SAMPLING), 'OUT': f'{OUT}/smoke', 'MAX_MODEL_LEN': str(maxlen),
           'TASKS': f'{W}/windows/tasks_loop.json'}
    sh(f"cd {W}/colab && timeout 300 python3 smoke_gptoss.py", env=env, out=f'{OUT}/smoke.txt')
    smoke = json.load(open(f'{OUT}/smoke/smoke.json')) if os.path.exists(f'{OUT}/smoke/smoke.json') else {'pass': False}
    log('SMOKE', 'PASS' if smoke.get('pass') else 'FAIL', json.dumps(smoke)[:1500])
    if not smoke.get('pass'):
        os.killpg(proc.pid, signal.SIGKILL)
        done('smoke failed')
    if HARD_END and time.time() > HARD_END - 300:
        done('no time left for the loop')
    env = {'SAMPLING': json.dumps(SAMPLING), 'OUT': f'{OUT}/loop', 'TASKS': f'{W}/windows/tasks_loop.json',
           'CONC': str(conc), 'ROUNDS': '4', 'PUSHBACKS': '2', 'MAX_MODEL_LEN': str(maxlen),
           'HARD_END': str(HARD_END), 'CPUS': '24', 'SEED_BASE': '13000', 'REASONING_EFFORT': 'high',
           'ONLY': os.environ.get('ONLY', '')}
    sh(f"cd {W}/colab && python3 loop_run.py", env=env, out=f'{OUT}/loop.txt')
    try:
        os.killpg(proc.pid, signal.SIGTERM); time.sleep(5); os.killpg(proc.pid, signal.SIGKILL)
    except Exception:  # noqa
        pass
    done('loop finished')


if __name__ == '__main__':
    main()
