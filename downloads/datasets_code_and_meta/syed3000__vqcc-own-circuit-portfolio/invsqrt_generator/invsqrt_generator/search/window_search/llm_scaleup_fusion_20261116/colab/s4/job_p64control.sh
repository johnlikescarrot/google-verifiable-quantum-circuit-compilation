#!/bin/bash
# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
# Colab VM control job: after the reproduced prove64 workspace is READY, the unchanged prove64.py on the known stack3
# kmb 11dc2e54 must reproduce the recorded result (QUALIFIED, 11717/8, margin 22,067,537, worst 0.9912046).
while [ ! -f /content/p64/READY ] && [ ! -f /content/p64/FAILED ]; do sleep 5; done
ls -la /content/p64/READY /content/p64/FAILED 2>&1; grep -a -o -E "COMPLETE_SOURCE_BUILD[A-Z_]*|reproduce (PASS|FAIL)[^\n]*" /content/p64/reproduce.log /content/p64_setup2.log | tail -3
P=$(find /content/p64/ws -path '*frozen_source/fusion64/prove64.py' | head -1); D=$(dirname $P)
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 /usr/bin/python3.13 -B $P --circuit /content/work/s3/q43_stack3.kmb \
  --table $D/numeric/lattice_d13_half38sel.json --fit $D/numeric/lattice_d13_half38sel_fit.json --out /content/s4/control_p64_stack3.json > /content/s4/control_p64_stack3.log 2>&1
echo "prove64 rc=$?"
python3 -c "
import json; p=json.load(open('/content/s4/control_p64_stack3.json')); a=p['accuracy']; m=p['exact_native_expectation']['mean']
ok = p['status']=='QUALIFIED_EXACT_ALL_DOMAIN_ALL_HMR64_ROW_PHASE' and p['qualified'] is True and m['toffoli_like']=='11717/8' and a['failures']==0 and a['minimum_margin_units64']==22067537
print('CONTROL_P64_STACK3', 'MATCH' if ok else 'MISMATCH', p['status'], m, a['minimum_margin_units64'], a['worst_error_over_tolerance'])"
