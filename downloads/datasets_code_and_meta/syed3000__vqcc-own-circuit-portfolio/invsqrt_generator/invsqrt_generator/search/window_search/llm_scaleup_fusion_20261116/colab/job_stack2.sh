#!/bin/bash
# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
# Colab VM job: stack W02975 + W02950 (disjoint windows) on row25, coupled exact XMSim proof, prove64, kme 4 salts.
O=/content/stack2; mkdir -p $O
cp /content/jobs/stack.py /content/work/src/stack.py
cd /content/work/src && python3 stack.py /content/work/circuit/row25.kmx /content/work/colab/tasks.json \
  /content/out/run/valid/W02975_0.json /content/out/run/valid/W02950_1.json --out $O --name q43_stack2 > $O/stack.log 2>&1; echo "stack rc=$?"; tail -c 1500 $O/stack.log
P=$(find /content/p64/ws -path '*frozen_source/fusion64/prove64.py' | head -1); D=$(dirname $P)
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 /usr/bin/python3.13 -B $P --circuit $O/q43_stack2.kmb \
  --table $D/numeric/lattice_d13_half38sel.json --fit $D/numeric/lattice_d13_half38sel_fit.json --out $O/prove64.json > $O/prove64.log 2>&1; echo "prove64 rc=$?"
export KICKMIX_ENGINE_VERIFIERS=/content/verifiers
for s in default 1 2 3; do if [ $s = default ]; then a=""; else a="--salt $s"; fi
  python3 -m kickmix_engine verify invsqrt $O/q43_stack2.kmb $a --threads 8 > $O/kme_$s.json 2> $O/kme_$s.err; echo "kme $s rc=$?"; done
python3 - <<'PY'
import json
p=json.load(open('/content/stack2/prove64.json'))
print('prove64', p.get('status'), p.get('qualified'), p.get('proved_inputs'), (p.get('exact_native_expectation') or {}).get('mean'), p.get('accuracy'), (p.get('cost_model') or {}).get('modelled_cost'))
for s in ('default','1','2','3'):
    k=json.load(open('/content/stack2/kme_%s.json'%s)); print('kme', s, k['status'], k['score'], k['toffoli_count'], k['max_toffoli_count'], k['worst_error_over_tolerance'], k['num_qubits'], k['circuit_sha256'])
PY
echo /content/stack2/q43_stack2.kmx > /content/jobs/gauge_cand_stack2.txt
touch $O/DONE
