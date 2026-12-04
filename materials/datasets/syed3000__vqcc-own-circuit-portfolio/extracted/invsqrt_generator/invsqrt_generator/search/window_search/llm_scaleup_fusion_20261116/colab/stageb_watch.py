# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Colab VM daemon (detached): for every new line of /content/out/run/NEW_VALID (a real window's first valid
rewrite or a larger saving), run stage (b) automatically: stageb.sh (splice + exact whole-circuit proof, prove64
on the reproduced qualified workspace, kickmix-engine invsqrt on 4 salts). Sequential; index in
/content/stageb/INDEX.jsonl. Exits after /content/ALL_DONE once the queue is empty."""
import json, os, subprocess, time
RUN = os.environ.get('RUN', '/content/out/run'); NV = RUN + '/NEW_VALID'; SB = '/content/stageb'; os.makedirs(SB, exist_ok=True)
DONE_FILE = os.environ.get('DONE_FILE', '/content/ALL_DONE')
done = set()
if os.path.exists(f'{SB}/INDEX.jsonl'):
    for l in open(f'{SB}/INDEX.jsonl'):
        done.add(json.loads(l)['name'])
while True:
    todo = []
    if os.path.exists(NV):
        for l in open(NV):
            try:
                r = json.loads(l)
            except Exception:  # noqa
                continue
            name = 'q43_%s_%d%s' % (r['task'], r['i'], os.environ.get('SUFFIX', ''))
            if name not in done:
                todo.append((r, name))
    if not todo and os.path.exists(DONE_FILE):
        break
    for r, name in todo:
        t0 = time.time()
        while not (os.path.exists('/content/p64/READY') or os.path.exists('/content/p64/FAILED')) and time.time() - t0 < 1800:
            time.sleep(10)
        v = json.load(open(RUN + '/valid/%s_%d.json' % (r['task'], r['i'])))
        prop = f'{SB}/{name}.txt'
        open(prop, 'w').write(v['window'])
        rc = subprocess.run(['bash', '/content/stageb_kit/stageb.sh', r['task'], prop, name]).returncode
        out = dict(name=name, task=r['task'], i=r['i'], saving=r.get('saving'), rc=rc, secs=round(time.time() - t0))
        d = f'{SB}/{name}'
        for f in ('%s.exact_proof.json' % name, 'prove64.json', 'kme_default.json', 'kme_1.json', 'kme_2.json', 'kme_3.json'):
            p = f'{d}/{f}'
            if os.path.exists(p):
                try:
                    j = json.load(open(p))
                    keep = ('exact_equivalent', 'qubits_equal', 'sign_equal', 'zpow_equal', 'patched_kmb_sha256',
                            'expected_toffoli_patched_from_stage_a', 'status', 'qualified', 'score', 'toffoli_count',
                            'worst_error_over_tolerance', 'num_qubits', 'circuit_sha256', 'accuracy')
                    out[f] = {k: j[k] for k in keep if k in j}
                    if f == 'prove64.json':
                        out[f]['exact_native_expectation_mean'] = (j.get('exact_native_expectation') or {}).get('mean')
                        out[f]['cost_model'] = j.get('cost_model')
                except Exception as e:  # noqa
                    out[f] = 'unreadable: ' + str(e)[:100]
        with open(f'{SB}/INDEX.jsonl', 'a') as f:
            f.write(json.dumps(out) + '\n')
        done.add(name)
    time.sleep(20)
