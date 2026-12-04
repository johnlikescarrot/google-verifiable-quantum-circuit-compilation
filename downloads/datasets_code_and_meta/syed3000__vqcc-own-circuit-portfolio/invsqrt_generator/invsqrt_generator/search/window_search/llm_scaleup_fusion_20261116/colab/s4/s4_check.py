# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Colab VM: read prove64.json + kme_{default,1,2,3}.json of one build and apply the unchanged gates: prove64
QUALIFIED_EXACT_ALL_DOMAIN_ALL_HMR64_ROW_PHASE, qualified, all 3,133,452 inputs, 0 failures, exact expected
Toffoli-like == EXPECTED; kme PASS on all 4 salts with Q43 and the same circuit sha. Writes summary.json and exits 0
only if every gate passes.  usage: s4_check.py DIR KMB EXPECTED_FRACTION"""
import hashlib, json, sys
D, KMB, EXP = sys.argv[1], sys.argv[2], sys.argv[3]
sha = hashlib.sha256(open(KMB, 'rb').read()).hexdigest()
p = json.load(open(f'{D}/prove64.json'))
mean = (p.get('exact_native_expectation') or {}).get('mean') or {}
acc = p.get('accuracy') or {}
g = dict(prove64_status=p.get('status'), prove64_qualified=p.get('qualified'), proved_inputs=p.get('proved_inputs'),
         exact_mean=mean, expected=EXP, failures=acc.get('failures'), margin=acc.get('minimum_margin_units64'),
         worst=acc.get('worst_error_over_tolerance'), modelled_cost=(p.get('cost_model') or {}).get('modelled_cost'))
ok = (g['prove64_status'] == 'QUALIFIED_EXACT_ALL_DOMAIN_ALL_HMR64_ROW_PHASE' and g['prove64_qualified'] is True
      and g['proved_inputs'] == 3133452 and acc.get('failures') == 0 and mean.get('toffoli_like') == EXP)
k = {}
for s in ('default', '1', '2', '3'):
    try:
        r = json.load(open(f'{D}/kme_{s}.json'))
    except Exception as e:  # noqa
        r = {'status': 'MISSING', 'why': str(e)[:200]}
    k[s] = {x: r.get(x) for x in ('status', 'score', 'toffoli_count', 'max_toffoli_count', 'rotation_eps',
                                  'worst_error_over_tolerance', 'num_qubits', 'num_ops', 'circuit_sha256')}
    ok = ok and r.get('status') == 'PASS' and r.get('num_qubits') == 43 and r.get('circuit_sha256') == sha
g['kme'] = k
g['kme_worst'] = max((v['score'] for v in k.values() if isinstance(v.get('score'), (int, float))), default=None)
g['kmb_sha256'] = sha
g['ALL_GATES_PASS'] = bool(ok)
json.dump(g, open(f'{D}/summary.json', 'w'), indent=1)
print('SUMMARY', json.dumps(g))
sys.exit(0 if ok else 1)
