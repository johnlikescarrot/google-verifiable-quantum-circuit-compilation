#!/bin/bash
# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
# Colab VM job: stack4a = stack3 (11dc2e54) + AG W03438 + AG W03456 (row25 lines mapped onto stack3 by the proved
# pure shift, src/stack4.py); exact XMSim vs row25 (HMRs coupled by order), kmb, prove64 (unchanged, reproduced
# workspace, frozen fit), kme 4 salts; gates by s4_check.py (expected 11713/8). If the pair fails any gate, each window
# alone (expected 11715/8) is tried and the passing build is kept. Writes /content/stack4/CHOSEN (name).
O=/content/stack4; W=/content/work; mkdir -p $O; NT=$(nproc)
ts() { date -u +"%F %T UTC"; }
P38="--prop W03438:$W/ag/proposals/W03438.txt"; P56="--prop W03456:$W/ag/proposals/W03456.txt"
build() {  # name, expected, props...
  local n=$1 ex=$2; shift 2; mkdir -p $O/$n
  echo "$(ts) build $n"
  ( cd $W/src && python3 stack4.py build --base $W/circuit/row25.kmx --stack $W/s3/q43_stack3.kmx --tasks $W/ag/tasks.json \
      "$@" --out $O/$n --name q43_$n > $O/$n/build.log 2>&1 ); local rc=$?
  echo "$(ts) build $n rc=$rc"; tail -c 1500 $O/$n/build.log; echo
  [ $rc = 0 ] || return 1
  local K=$O/$n/q43_$n.kmb; sha256sum $K
  while [ ! -f /content/p64/READY ] && [ ! -f /content/p64/FAILED ]; do sleep 10; done
  [ -f /content/p64/READY ] || { echo "p64 workspace FAILED"; return 2; }
  local P=$(find /content/p64/ws -path '*frozen_source/fusion64/prove64.py' | head -1); local D=$(dirname $P)
  echo "$(ts) prove64 $n"
  OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 /usr/bin/python3.13 -B $P --circuit $K \
    --table $D/numeric/lattice_d13_half38sel.json --fit $D/numeric/lattice_d13_half38sel_fit.json --out $O/$n/prove64.json \
    > $O/$n/prove64.log 2>&1; echo "$(ts) prove64 rc=$?"
  export KICKMIX_ENGINE_VERIFIERS=/content/verifiers
  for s in default 1 2 3; do if [ $s = default ]; then a=""; else a="--salt $s"; fi
    python3 -m kickmix_engine verify invsqrt $K $a --threads $NT > $O/$n/kme_$s.json 2> $O/$n/kme_$s.err; echo "$(ts) kme $s rc=$?"; done
  python3 $W/colab/s4/s4_check.py $O/$n $K $ex; local c=$?
  echo "$(ts) gates $n rc=$c"; return $c
}
CH=""
if build stack4a 11713/8 $P38 $P56; then CH=stack4a
else
  echo "$(ts) pair failed a gate: trying each window alone"
  build stack4_W03438 11715/8 $P38 && CH=stack4_W03438
  build stack4_W03456 11715/8 $P56 && { [ -z "$CH" ] && CH=stack4_W03456 || echo "both alone pass, pair fails: keeping $CH"; }
fi
[ -n "$CH" ] || { echo "$(ts) no stack4 build passes"; exit 1; }
echo $CH > $O/CHOSEN; echo "$(ts) CHOSEN $CH"
cp $O/$CH/q43_$CH.kmx $O/chosen.kmx
touch $O/DONE
