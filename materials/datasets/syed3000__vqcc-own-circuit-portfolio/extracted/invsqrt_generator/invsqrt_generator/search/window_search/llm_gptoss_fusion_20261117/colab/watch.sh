#!/bin/bash
# Mac: every 120 s download status.json (+ rounds.jsonl); print one line when rounds_done or valid changes, or on ALL_DONE.
U=/Users/asad.ali/Quantum-Kaggle/tools/colab_ultra.sh; N=/Users/asad.ali/Quantum-Kaggle/research/llm_gptoss_fusion_20261117
cd $N; mkdir -p results/live; last=""
while true; do
  $U download -s gptoss /content/out/loop/status.json results/live/status.json > /dev/null 2>&1
  $U download -s gptoss /content/out/loop/rounds.jsonl results/live/rounds.jsonl > /dev/null 2>&1
  $U download -s gptoss /content/ALL_DONE results/live/ALL_DONE > /dev/null 2>&1
  cur=$(python3 -c "
import json
s=json.load(open('results/live/status.json'))
print(s['rounds_done'], s['valid'], s['stop'])" 2>/dev/null)
  if [ "$cur" != "$last" ]; then
    echo "$(date '+%T') status: $cur"
    python3 -c "
import json
for l in open('results/live/rounds.jsonl'):
    r=json.loads(l); print('  ', r['task'], 'r%d'%r['round'], r.get('finish'), r.get('tokens'), r.get('gen_s'), r.get('answer'), (r.get('result') or {}).get('status'), 'push%d'%(r.get('pushback') or 0))
s=json.load(open('results/live/status.json')); print('   slots', {k:(v.get('task'),v.get('round'),v.get('tokens')) for k,v in s['slots'].items()})" 2>/dev/null | tail -n 25
    last="$cur"
  fi
  [ -f results/live/ALL_DONE ] && { echo "$(date '+%T') ALL_DONE"; exit 0; }
  sleep 120
done
