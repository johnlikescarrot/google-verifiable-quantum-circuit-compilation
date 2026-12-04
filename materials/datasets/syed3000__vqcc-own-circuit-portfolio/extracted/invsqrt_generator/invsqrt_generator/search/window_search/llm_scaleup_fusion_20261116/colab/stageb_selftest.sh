#!/bin/bash
# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
# Colab VM: self-test of the stage-b kit with a re-parsed (equivalent, not cheaper) copy of a real window that contains
# HMRs: splice --selftest (coupled exact whole-circuit proof; the kmb must equal the incumbent sha) + one kme run.
O=/content/stageb/selftest; mkdir -p $O; exec > $O/selftest.log 2>&1
python3 -c "import kickmix" 2>/dev/null || pip install -q "kickmix==2.5.4" || pip install -q kickmix
python3 -c "import kickmix_engine" 2>/dev/null || pip install -q /content/stageb_kit/kickmix_engine-0.5.0-cp312-abi3-manylinux_2_28_x86_64.whl
[ -d /content/verifiers ] || tar xzf /content/stageb_kit/verifiers_invsqrt.tgz -C /content/
TID=$(python3 -c "
import json; d=json.load(open('/content/work/colab/tasks.json'))
t=[t for t in d['tasks'] if not t.get('control') and 'HMR' in t['window']][0]
open('/content/stageb/selftest/prop.txt','w').write(t['window']); print(t['id'])")
echo "task $TID"
cd /content/work/src && python3 splice.py /content/work/circuit/row25.kmx /content/work/colab/tasks.json $TID $O/prop.txt $O --name selftest --selftest; echo "splice rc=$?"
sha256sum $O/selftest.kmb
KICKMIX_ENGINE_VERIFIERS=/content/verifiers python3 -m kickmix_engine verify invsqrt $O/selftest.kmb --threads 8 > $O/kme_default.json 2> $O/kme_default.err; echo "kme rc=$?"
cat $O/kme_default.json; tail -3 $O/kme_default.err; touch $O/DONE
