#!/bin/bash
# same-budget from-scratch EY+Adam fits for shape comparison
STEPS=${STEPS:-6000}
for s in "$@"; do
  set -- $(echo $s | tr ',' ' ')
  /root/venv_gpu/bin/python thcfit.py $1 $2 $3 $STEPS cmp_${1}_${2}_${3}_${STEPS}.npz ey 3e-3 2>&1 | grep FINAL
done
