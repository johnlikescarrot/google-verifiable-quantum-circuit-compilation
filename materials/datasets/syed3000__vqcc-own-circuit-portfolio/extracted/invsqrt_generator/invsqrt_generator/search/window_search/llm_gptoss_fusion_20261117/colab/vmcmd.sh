#!/bin/bash
# Mac: run a short shell command on the VM via jobrunner (upload /content/jobs/<name>.sh, wait, download its log).
# Needed because a second exec queues behind the keepalive exec.
U=/Users/asad.ali/Quantum-Kaggle/tools/colab_ultra.sh; N=/Users/asad.ali/Quantum-Kaggle/research/llm_gptoss_fusion_20261117
S=${S:-gptoss}; name=j$(date +%H%M%S)$RANDOM; mkdir -p $N/logs/jobs
echo "$1" > $N/logs/jobs/$name.sh
$U upload -s $S $N/logs/jobs/$name.sh /content/jobs/$name.sh > /dev/null 2>&1
for i in $(seq 1 12); do
  sleep ${2:-6}
  $U download -s $S /content/jobs/$name.sh.done $N/logs/jobs/$name.done > /dev/null 2>&1
  [ -f $N/logs/jobs/$name.done ] && break
done
$U download -s $S /content/jobs/$name.sh.log $N/logs/jobs/$name.log > /dev/null 2>&1
cat $N/logs/jobs/$name.log
