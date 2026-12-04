#!/bin/bash
# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
# Colab VM job: exact CCZ phase-polynomial merge scan of row25 -> per-hit coupled XMSim proofs -> stacked candidate
# -> kmb -> prove64 (reproduced qualified workspace) -> kickmix-engine invsqrt on 4 salts.
set -x
O=/content/ccz; mkdir -p $O
cp /content/jobs/ccz_merge.py /content/work/src/ccz_merge.py
cd /content/work/src && python3 ccz_merge.py /content/work/circuit/row25.kmx $O --workers 20 > $O/scan.log 2>&1; echo "scan rc=$?"
tail -60 $O/scan.log
[ -f $O/q43_ccz_stack.kmx ] || exit 1
python3 -c "import kickmix as km; c=km.Circuit.from_file('$O/q43_ccz_stack.kmx'); c.to_file('$O/q43_ccz_stack.kmb', format='kmb'); s=c.operation_statistics(); print('stack kmb', c.num_qubits, len(c), s)"
sha256sum $O/q43_ccz_stack.kmb
P=$(find /content/p64/ws -path '*frozen_source/fusion64/prove64.py' | head -1); D=$(dirname $P)
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 /usr/bin/python3.13 -B $P --circuit $O/q43_ccz_stack.kmb \
  --table $D/numeric/lattice_d13_half38sel.json --fit $D/numeric/lattice_d13_half38sel_fit.json --out $O/prove64.json > $O/prove64.log 2>&1; echo "prove64 rc=$?"
export KICKMIX_ENGINE_VERIFIERS=/content/verifiers
python3 -m kickmix_engine verify invsqrt $O/q43_ccz_stack.kmb --threads 12 > $O/kme_default.json 2> $O/kme_default.err; echo "kme default rc=$?"
for s in 1 2 3; do python3 -m kickmix_engine verify invsqrt $O/q43_ccz_stack.kmb --salt $s --threads 12 > $O/kme_$s.json 2> $O/kme_$s.err; echo "kme $s rc=$?"; done
python3 - <<'PY'
import json
p=json.load(open('/content/ccz/prove64.json'))
print('prove64', p.get('status'), p.get('qualified'), p.get('proved_inputs'), (p.get('exact_native_expectation') or {}).get('mean'), p.get('accuracy'), (p.get('cost_model') or {}).get('modelled_cost'))
for s in ('default','1','2','3'):
    k=json.load(open('/content/ccz/kme_%s.json'%s)); print('kme', s, k['status'], k['score'], k['toffoli_count'], k['max_toffoli_count'], k['worst_error_over_tolerance'], k['num_qubits'], k['circuit_sha256'])
PY
touch $O/DONE
