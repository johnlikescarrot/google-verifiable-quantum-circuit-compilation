#!/bin/bash
# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
# Colab VM: stage (b) for one stage-(a)-valid proposal. usage: stageb.sh TASK_ID PROPOSAL_FILE NAME
# 1) splice into row25 + exact whole-circuit XMSim equivalence vs the qualified incumbent (src/splice.py);
# 2) prove64.py (unchanged full-domain/all-HMR prover from the reproduced qualified workspace) on the patched kmb;
# 3) official check: kickmix-engine invsqrt on 4 salts (default, 1, 2, 3).
W=/content/work; O=/content/stageb/$3; mkdir -p $O; exec > >(tee -a $O/stageb.log) 2>&1
date -u +"%F %T stage b start $1 $3"
python3 -c "import kickmix" 2>/dev/null || pip install -q "kickmix==2.5.4" || pip install -q kickmix
python3 -c "import kickmix_engine" 2>/dev/null || pip install -q /content/stageb_kit/kickmix_engine-0.5.0-cp312-abi3-manylinux_2_28_x86_64.whl
[ -d /content/verifiers ] || tar xzf /content/stageb_kit/verifiers_invsqrt.tgz -C /content/
cd $W/src && python3 splice.py $W/circuit/row25.kmx $W/colab/tasks.json $1 $2 $O --name $3; echo "splice rc=$?"
K=$O/$3.kmb
[ -f $K ] || { echo "no kmb"; exit 1; }
P=$(find /content/p64/ws -path '*frozen_source/fusion64/prove64.py' | head -1)
if [ -f /content/p64/READY ] && [ -n "$P" ]; then
  D=$(dirname $P)
  OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 /usr/bin/python3.13 -B $P --circuit $K \
    --table $D/numeric/lattice_d13_half38sel.json --fit $D/numeric/lattice_d13_half38sel_fit.json --out $O/prove64.json \
    > $O/prove64.log 2>&1; echo "prove64 rc=$?"; tail -c 3000 $O/prove64.log
else
  echo "prove64 workspace not ready (READY=$(ls /content/p64/READY 2>/dev/null)), skipped for now"
fi
export KICKMIX_ENGINE_VERIFIERS=/content/verifiers
python3 -m kickmix_engine verify invsqrt $K --threads 12 > $O/kme_default.json 2> $O/kme_default.err; echo "kme default rc=$?"
for s in 1 2 3; do python3 -m kickmix_engine verify invsqrt $K --salt $s --threads 12 > $O/kme_$s.json 2> $O/kme_$s.err; echo "kme salt $s rc=$?"; done
for f in $O/kme_*.json; do echo "$f $(tr -d '\n' < $f | cut -c1-400)"; done
date -u +"%F %T stage b done"; touch $O/DONE
