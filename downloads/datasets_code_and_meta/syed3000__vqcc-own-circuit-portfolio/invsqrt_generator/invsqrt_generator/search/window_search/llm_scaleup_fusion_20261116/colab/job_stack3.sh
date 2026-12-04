#!/bin/bash
# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
# Colab VM job: stack3 = stack2 (W02975 + W02950) + product-reuse hit P000 (CCZ L16882 -> 2 CZ around CCX L16840;
# all its lines precede both windows, so row25 indices hold in the stack2 text); exact XMSim vs row25 (HMRs coupled
# by order), kmb, prove64, kme 4 salts; then the gauge version (job_gauge_stack3w.sh waits for DONE).
O=/content/stack3; mkdir -p $O
cd /content/work/src && python3 - <<'PY'
import json, sys
sys.path.insert(0, '/content/work/src')
from kmscan import parse_kmx
import prod_reuse as PR
H = json.load(open('/content/prod2/prod_hits.json'))['hits']
h = [x for x in H if x['id'] == 'P000'][0]
assert h['ccz'] < 19897 and h['at_after'] < 19897
ops = parse_kmx('/content/stack2/q43_stack2.kmx')
row = parse_kmx('/content/work/circuit/row25.kmx')
assert all(a.line == b.line for a, b in zip(ops[:19897], row[:19897]))
assert ops[h['ccz']].line == h['ccz_line'], (ops[h['ccz']].line, h['ccz_line'])
new = PR.apply_hits(ops, [h])
open('/content/stack3/q43_stack3.kmx', 'w').write(''.join(o.line + '\n' for o in new))
import kickmix as km
c = km.Circuit.from_file('/content/stack3/q43_stack3.kmx'); c.to_file('/content/stack3/q43_stack3.kmb', format='kmb')
print('stack3 written', len(new), c.num_qubits, c.operation_statistics(), json.dumps(h['replacement']))
PY
sha256sum $O/q43_stack3.kmb
python3 xm_pair.py /content/work/circuit/row25.kmx $O/q43_stack3.kmx $O/xm_vs_row25.json > $O/xm.log 2>&1; echo "xm rc=$?"; tail -c 500 $O/xm.log
P=$(find /content/p64/ws -path '*frozen_source/fusion64/prove64.py' | head -1); D=$(dirname $P)
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 /usr/bin/python3.13 -B $P --circuit $O/q43_stack3.kmb \
  --table $D/numeric/lattice_d13_half38sel.json --fit $D/numeric/lattice_d13_half38sel_fit.json --out $O/prove64.json > $O/prove64.log 2>&1; echo "prove64 rc=$?"
export KICKMIX_ENGINE_VERIFIERS=/content/verifiers
for s in default 1 2 3; do if [ $s = default ]; then a=""; else a="--salt $s"; fi
  python3 -m kickmix_engine verify invsqrt $O/q43_stack3.kmb $a --threads 8 > $O/kme_$s.json 2> $O/kme_$s.err; echo "kme $s rc=$?"; done
python3 - <<'PY'
import json
p=json.load(open('/content/stack3/prove64.json'))
print('prove64', p.get('status'), p.get('qualified'), p.get('proved_inputs'), (p.get('exact_native_expectation') or {}).get('mean'), p.get('accuracy'), (p.get('cost_model') or {}).get('modelled_cost'))
for s in ('default','1','2','3'):
    k=json.load(open('/content/stack3/kme_%s.json'%s)); print('kme', s, k['status'], k['score'], k['toffoli_count'], k['max_toffoli_count'], k['worst_error_over_tolerance'], k['num_qubits'], k['circuit_sha256'])
PY
echo /content/stack3/q43_stack3.kmx > /content/jobs/gauge_cand_stack3.txt
touch $O/DONE
