#!/bin/bash
# Mac: (re)start poll.sh in the background if it is not running, then wait up to 170 s for it to exit.
D=/Users/asad.ali/Quantum-Kaggle/research/llm_loop_fusion_20261117; F=$D/logs/poll_last.txt
if ! pgrep -f "colab/poll.sh" > /dev/null; then
  if grep -q "poll exit" $F 2>/dev/null || [ ! -f $F ]; then
    (cd $D; S=fusloop bash colab/poll.sh ${1:-30} > $F 2>&1; echo "poll exit" >> $F) > /dev/null 2>&1 &
    sleep 2
  fi
fi
end=$(( $(date +%s) + 170 ))
until grep -q "poll exit" $F 2>/dev/null || [ $(date +%s) -ge $end ]; do sleep 5; done
date '+%T'; grep -q "poll exit" $F && cut -c1-1200 $F || echo waiting
