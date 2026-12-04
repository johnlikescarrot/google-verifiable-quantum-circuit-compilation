# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Colab VM, detached: second pass with an FP8 KV cache. Waits for pass 1 (/content/ALL_DONE), builds tasks2.json,
restarts vLLM (same flags + --kv-cache-dtype fp8; FP8 weights unchanged), smoke (same checks as pass 1), stage-b
watcher for run2, run_scale2 (no gate; stop after 2 empty hours, HARD_END, or STOP_GEN), tarballs, /content/ALL_DONE2."""
import json, os, signal, subprocess, sys, time
W = '/content/work'; OUT = '/content/out2'; CTL = '/content/ctl'; MODEL_DIR = '/content/models/qwen38'
SAMPLING = dict(temperature=1.0, top_p=0.95, top_k=20, min_p=0.0, presence_penalty=0.0, repetition_penalty=1.0)
os.makedirs(OUT, exist_ok=True)


def log(*a):
    print(time.strftime('%H:%M:%S', time.gmtime()), *a, flush=True)


def sh(cmd, env=None):
    return subprocess.run(cmd, shell=True, env={**os.environ, **(env or {})}, executable='/bin/bash').returncode


def done(msg):
    open('/content/ALL_DONE2', 'w').write(json.dumps(dict(t=time.time(), msg=msg))); log('ALL_DONE2', msg); sys.exit(0)


while not os.path.exists('/content/ALL_DONE'):
    time.sleep(10)
log('pass 1 done:', open('/content/ALL_DONE').read())
sh("pkill -9 -f 'vllm serve'; pkill -9 -f 'VLLM::EngineCore'; sleep 3; nvidia-smi --query-gpu=memory.used --format=csv,noheader")
rc = sh(f"cd {W}/colab && python3 make_pass2.py {W}/colab/tasks.json /content/out/run/results.jsonl {W}/colab/tasks2.json "
        f"> {OUT}/pass2_tasks.txt 2>&1; cat {OUT}/pass2_tasks.txt")
if rc:
    done('make_pass2 failed')
cmd = (f"vllm serve {MODEL_DIR} --served-model-name m --dtype auto --max-model-len 53248 --max-num-seqs 64 "
       f"--gpu-memory-utilization 0.92 --enable-prefix-caching --language-model-only --reasoning-parser qwen3 "
       f"--kv-cache-dtype fp8 --host 127.0.0.1 --port 8000")
open(f'{OUT}/serve_cmd.txt', 'w').write(cmd + '\n')
ts = time.time()
proc = subprocess.Popen(cmd, shell=True, stdout=open(f'{OUT}/vllm.log', 'w'), stderr=subprocess.STDOUT,
                        preexec_fn=os.setsid, executable='/bin/bash')
ready = False
while time.time() - ts < 25 * 60:
    if proc.poll() is not None:
        break
    if '"m"' in subprocess.run('curl -s -m 2 http://127.0.0.1:8000/v1/models', shell=True, capture_output=True, text=True).stdout:
        ready = True; break
    time.sleep(3)
log('READY' if ready else 'SERVER FAILED', 'load_s', round(time.time() - ts, 1))
sh(f"grep -iE 'kv cache|Maximum concurrency|kv_cache_dtype|fp8|init engine|Error|Traceback' {OUT}/vllm.log | tail -n 20 "
   f"> {OUT}/kv_lines.txt; cat {OUT}/kv_lines.txt")
if not ready:
    done('fp8 server failed')
rc = sh(f"cd {W}/colab && python3 smoke.py > {OUT}/smoke.txt 2>&1",
        env={'SAMPLING': json.dumps(SAMPLING), 'MODEL_DIR': MODEL_DIR, 'OUT': OUT, 'TASKS': f'{W}/colab/tasks2.json'})
smoke = json.load(open(f'{OUT}/smoke.json')) if os.path.exists(f'{OUT}/smoke.json') else {'pass': False}
log('SMOKE2', json.dumps({k: v for k, v in smoke.items() if k not in ('s01', 'cut64', 'template_tail')}))
if not smoke.get('pass'):
    log('SMOKE2 FAILED: waiting up to 12 min for /content/ctl/smoke2.go or smoke2.skip')
    t1 = time.time(); go = False
    while time.time() - t1 < 720:
        if os.path.exists(f'{CTL}/smoke2.go'):
            go = True; break
        if os.path.exists(f'{CTL}/smoke2.skip'):
            break
        time.sleep(10)
    if not go:
        os.killpg(proc.pid, signal.SIGKILL); done('smoke2 failed')
subprocess.Popen("nohup python3 /content/stageb_kit/stageb_watch2.py > /content/stageb/watch2.log 2>&1", shell=True,
                 preexec_fn=os.setsid, executable='/bin/bash',
                 env={**os.environ, 'RUN': '/content/out/run2', 'DONE_FILE': '/content/ALL_DONE2', 'SUFFIX': '_p2'})
env = {'SAMPLING': json.dumps(SAMPLING), 'OUT': '/content/out/run2', 'TASKS': f'{W}/colab/tasks2.json', 'K': '1', 'GATE_N': '0',
       'MAXTOK': '49152', 'CONC': '64', 'NO_GATE': '1', 'SEED_BASE': '9000', 'MAX_S': '36000',
       'HARD_END': os.environ.get('HARD_END', '0'), 'CPUS': '40', 'CTL': '/content/ctl2'}
os.makedirs('/content/ctl2', exist_ok=True)
sh(f"cd {W}/colab && python3 run_scale2.py > {OUT}/run2.txt 2>&1", env=env)
try:
    os.killpg(proc.pid, signal.SIGTERM); time.sleep(5); os.killpg(proc.pid, signal.SIGKILL)
except Exception:  # noqa
    pass
sh("cd /content && tar czf /content/run2_final.tgz out/run2 out2 --exclude=out/run2/raw && tar czf /content/run2_raw.tgz out/run2/raw && ls -la /content/*.tgz")
done('pass 2 finished')
