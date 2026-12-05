#!/bin/bash
# Usage: verify_runs.sh <outdir> <label>:<kmb>:<salt|seed=N> ...   (sequential, skips existing outputs)
source ~/vqc/bin/activate
export PYTHONPATH=/home/omen/vqcwork/comp/kickmix:/home/omen/vqcwork/comp/verifiers/dqi
out=$1; shift; mkdir -p "$out"
for spec in "$@"; do
  IFS=: read -r label kmb key <<< "$spec"
  js="$out/verify_${label}.json"
  if [ -s "$js" ] && grep -q '"status"' "$js"; then echo "skip $label"; continue; fi
  if [[ $key == seed=* ]]; then arg="--seed ${key#seed=}"; else arg="--salt $key"; fi
  echo "$(date +%T) start $label $kmb $arg"
  /usr/bin/time -v python ~/vqcwork/comp/verifiers/dqi/verify_submission_dqi.py "$kmb" $arg --max-workers 10 > "$js.tmp" 2> "$out/verify_${label}.err" && mv "$js.tmp" "$js"
  python3 - "$js" << 'PY'
import json,sys
try:
    d=json.load(open(sys.argv[1]))
    print({k:d.get(k) for k in ('status','num_qubits','toffoli_count','max_toffoli_count','value_errors','phase_errors','repetition_factor','score')}, 24439474177519.6/d['score'] if d.get('score') else None)
except Exception as e: print('no result', e)
PY
done
echo "$(date +%T) all done"
