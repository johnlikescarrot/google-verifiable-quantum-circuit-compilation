#!/bin/bash
# Rebuild every loader of cap8s_v3 from the public decompositions and verify byte identity.
# k in {1,4,6,8,10,11}: emit_cap8.py (set-cover planner); others: emit_cap8s.py with the saved phase plan (plans/plan_k*.json).
W=/workspaces/dfthc_work/df_mc; PY=/workspaces/Quantum1/.venv/bin/python; C=$W/candidates/cap8s_v3; O=${1:-$W/exp/v3_rebuild}; mkdir -p $O
for k in $(seq 0 14); do
  if [ $k -ge 11 ]; then f=$W/decomp/public_lower$k.npz; else f=$W/decomp/public_decomp$k.npz; fi
  if [ -f $C/plans/plan_k$k.json ]; then PLAN_IN=$C/plans/plan_k$k.json PLAN_OUT=/dev/null EMITTER=cap8s $PY -I $W/tools/build_one.py $k $f $O/angle_k_$k.kmb >/dev/null 2>&1
  else EMITTER=cap8 PLAN_OUT=/dev/null $PY -I $W/tools/build_one.py $k $f $O/angle_k_$k.kmb >/dev/null 2>&1; fi
  cmp -s $O/angle_k_$k.kmb $C/angle_k_$k.kmb && echo "k=$k identical" || echo "k=$k DIFFERENT"
done
