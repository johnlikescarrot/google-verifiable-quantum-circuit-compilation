#!/bin/bash
source ~/vqc/bin/activate
export PYTHONPATH=/mnt/c/Users/omen/Desktop/quantumAI/paradigm/dqi/bez:/home/omen/vqcwork/comp/kickmix:/home/omen/vqcwork/comp/verifiers/dqi
cd /tmp
for spec in "$@"; do
  IFS=: read -r label kmb seed <<< "$spec"
  out=/home/omen/vqcwork/bez/verify/fail_${label}.npz
  [ -s $out ] && { echo skip $label; continue; }
  echo "$(date +%T) $label"
  python /mnt/c/Users/omen/Desktop/quantumAI/paradigm/dqi/bez/find_failures_seed.py $kmb $out --seed $seed --workers 10 > /home/omen/vqcwork/bez/verify/fail_${label}.txt 2>&1
  cat /home/omen/vqcwork/bez/verify/fail_${label}.txt | tail -12
done
