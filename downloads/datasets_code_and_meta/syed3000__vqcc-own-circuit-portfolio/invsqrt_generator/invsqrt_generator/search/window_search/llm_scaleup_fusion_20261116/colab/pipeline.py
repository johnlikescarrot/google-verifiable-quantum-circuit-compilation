# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Colab VM, run detached (ULTRA session): Phase 1 on the VM CPUs (exact dead-qubit flip tests for the
selected windows -> final tasks.json), prove64 workspace build in the background, then Qwen3.8-27B-FP8
under vLLM 0.33.0: smoke -> gated generation run (run_scale.py) -> tarball -> /content/ALL_DONE.
Control files in /content/ctl: ABORT, smoke.go / smoke.skip, STOP_GEN (read by run_scale.py)."""
import json, os, signal, subprocess, sys, time

W = '/content/work'; OUT = '/content/out'; CTL = '/content/ctl'
MODEL_DIR = '/content/models/qwen38'
SAMPLING = dict(temperature=1.0, top_p=0.95, top_k=20, min_p=0.0, presence_penalty=0.0, repetition_penalty=1.0)
os.makedirs(OUT, exist_ok=True); os.makedirs(CTL, exist_ok=True)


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
    open('/content/ALL_DONE', 'w').write(json.dumps(dict(t=time.time(), msg=msg)))
    log('ALL_DONE', msg)
    sys.exit(0)


def main():
    subprocess.Popen("nvidia-smi --query-gpu=timestamp,utilization.gpu,memory.used,power.draw --format=csv,noheader -l 10 "
                     "> /content/gpu.csv 2>&1", shell=True, preexec_fn=os.setsid)
    # ---- Phase 1 on the VM CPUs (all compute here, none on the Mac):
    # (1) exact facts for all harvested windows, (2) exact lower bounds + ranking + selection,
    # (3) exact dead-qubit flip tests for the selected windows, (4) final tasks.json.
    t0 = time.time()
    SB = f"python3 select_build.py {W}/circuit/row25.kmx {W}/windows/windows_cand2.json"
    rc = sh(f"cd {W}/src && python3 facts_run.py {W}/circuit/row25.kmx {W}/windows/windows_cand2.json "
            f"{OUT}/facts_all2.jsonl --workers 44", out=f'{OUT}/phase1.txt')
    log('phase1 step1 facts(all) rc', rc, 'secs', round(time.time() - t0))
    if not rc:
        rc = sh(f"cd {W}/src && {SB} {OUT}/facts_all2.jsonl {OUT}/tasks_pre.json --n 1000 --max-ops 80 --max-hmr 8 "
                f"--jaccard 0.6 --workers 44 --ids-out {OUT}/ids_pre.txt", out=f'{OUT}/phase1.txt')
        log('phase1 step2 bounds+selection rc', rc, 'secs', round(time.time() - t0))
    if not rc:
        rc = sh(f"cd {W}/src && python3 facts_run.py {W}/circuit/row25.kmx {W}/windows/windows_cand2.json "
                f"{OUT}/facts_sel.jsonl --ids $(cat {OUT}/ids_pre.txt) --ztest --workers 44", out=f'{OUT}/phase1.txt')
        log('phase1 step3 flip tests rc', rc, 'secs', round(time.time() - t0))
    rc2 = 1
    if not rc:
        rc2 = sh(f"cd {W}/src && {SB} {OUT}/facts_sel.jsonl {OUT}/tasks_windows.json --n 100000 --jaccard 1.01 "
                 f"--max-ops 80 --max-hmr 8 --workers 44 && "
                 f"python3 add_controls.py {OUT}/tasks_windows.json {W}/windows/controls.json {W}/colab/tasks.json",
                 out=f'{OUT}/phase1.txt')
        log('phase1 step4 tasks built rc', rc2, 'secs', round(time.time() - t0))
    open(f'{OUT}/PHASE1_DONE', 'w').write(json.dumps(dict(rc=rc, rc2=rc2, secs=time.time() - t0)))
    if rc or rc2 or not os.path.exists(f'{W}/colab/tasks.json'):
        done('phase1 failed')
    sh(f"cp {W}/colab/tasks.json {OUT}/tasks.json; python3 -c \"import json;d=json.load(open('{OUT}/tasks.json'));"
       f"print(len(d['tasks']),'tasks; dead qubits:',sum(len(t['dead_qubits']) for t in d['tasks']))\"")
    # ---- prove64 workspace: launched separately at session start (/content/p64_setup.sh -> /content/p64/READY)
    # ---- model + server
    while not (os.path.exists('/content/PIP_READY') and os.path.exists(MODEL_DIR + '.READY')):
        if os.path.exists(f'{CTL}/ABORT'):
            done('ABORT before serve')
        time.sleep(5)
    sh(f"sync; cat {MODEL_DIR}/*.safetensors > /dev/null")
    cmd = (f"vllm serve {MODEL_DIR} --served-model-name m --dtype auto --max-model-len 53248 --max-num-seqs 64 "
           f"--gpu-memory-utilization 0.92 --enable-prefix-caching --language-model-only --reasoning-parser qwen3 "
           f"--host 127.0.0.1 --port 8000")
    open(f'{OUT}/serve_cmd.txt', 'w').write(cmd + '\n')
    ts = time.time()
    proc = subprocess.Popen(cmd, shell=True, stdout=open(f'{OUT}/vllm.log', 'w'), stderr=subprocess.STDOUT,
                            preexec_fn=os.setsid, executable='/bin/bash')
    ready = False
    while time.time() - ts < 25 * 60:
        if proc.poll() is not None:
            break
        r = subprocess.run('curl -s -m 2 http://127.0.0.1:8000/v1/models', shell=True, capture_output=True, text=True).stdout
        if '"m"' in r:
            ready = True; break
        time.sleep(3)
    log('READY' if ready else 'SERVER FAILED', 'load_s', round(time.time() - ts, 1))
    sh(f"grep -iE 'model loading took|Loading weights took|KV cache|Maximum concurrency|init engine|Error|Traceback' {OUT}/vllm.log | tail -n 20")
    if not ready:
        done('server failed')
    # ---- smoke
    rc = sh(f"cd {W}/colab && python3 smoke.py", env={'SAMPLING': json.dumps(SAMPLING), 'MODEL_DIR': MODEL_DIR,
                                                       'OUT': OUT, 'TASKS': f'{W}/colab/tasks.json'}, out=f'{OUT}/smoke.txt')
    smoke = json.load(open(f'{OUT}/smoke.json')) if os.path.exists(f'{OUT}/smoke.json') else {'pass': False}
    if not smoke.get('pass'):
        log('SMOKE FAILED: waiting up to 12 min for /content/ctl/smoke.go or smoke.skip')
        t1 = time.time(); go = False
        while time.time() - t1 < 720:
            if os.path.exists(f'{CTL}/smoke.go'):
                go = True; break
            if os.path.exists(f'{CTL}/smoke.skip') or os.path.exists(f'{CTL}/ABORT'):
                break
            time.sleep(10)
        if not go:
            os.killpg(proc.pid, signal.SIGKILL)
            done('smoke failed')
    # ---- gated run
    env = {'SAMPLING': json.dumps(SAMPLING), 'OUT': f'{OUT}/run', 'TASKS': f'{W}/colab/tasks.json',
           'K': os.environ.get('K', '4'), 'GATE_N': os.environ.get('GATE_N', '48'), 'MAXTOK': '49152', 'CONC': '64',
           'GATE_S': '3600', 'MAX_S': os.environ.get('MAX_S', str(7 * 3600)), 'HARD_END': os.environ.get('HARD_END', '0'),
           'CPUS': '40'}
    sh(f"cd {W}/colab && python3 run_scale.py", env=env, out=f'{OUT}/run.txt')
    try:
        os.killpg(proc.pid, signal.SIGTERM); time.sleep(5); os.killpg(proc.pid, signal.SIGKILL)
    except Exception:  # noqa
        pass
    sh(f"cp /content/gpu.csv {OUT}/gpu.csv; cd /content && tar czf /content/run_final.tgz out --exclude=out/run/raw && "
       f"tar czf /content/run_raw.tgz out/run/raw && ls -la /content/*.tgz")
    done('run finished')


if __name__ == '__main__':
    main()
