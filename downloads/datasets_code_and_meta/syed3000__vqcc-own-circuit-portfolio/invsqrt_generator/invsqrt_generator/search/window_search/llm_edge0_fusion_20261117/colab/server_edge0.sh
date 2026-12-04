#!/bin/bash
# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
# VM: start the vendor server (edge0-strata serve/server.py, OpenAI endpoint on :8094) with "parallel" $1 (1 = off),
# wait for /health ok (max $2 s). Writes /content/SERVER_UP (with the seconds) or /content/SERVER_FAIL.
PAR=${1:-4}; MAXW=${2:-900}; S=/content/edge0/edge0-strata
rm -f /content/SERVER_UP /content/SERVER_FAIL
pkill -f "serve/server.py" 2>/dev/null; pkill -f "build/strata" 2>/dev/null; sleep 3
python3 /content/work/colab/mkcfg.py $PAR /content/run_p$PAR.json
export PATH=$S/build:/usr/local/cuda-13.0/bin:$PATH
t0=$(date +%s); date -u +"%F %T server start parallel=$PAR"
cd $S && nohup setsid $S/.venv/bin/python $S/serve/server.py --engine strata --config /content/run_p$PAR.json --port 8094 \
   > /content/server_p$PAR.log 2>&1 &
PID=$!; echo "pid $PID"
while true; do
  sleep 5; el=$(( $(date +%s) - t0 ))
  if curl -s -m 3 http://127.0.0.1:8094/health | grep -q -E '"loaded": *true'; then
     echo "UP after $el s"; curl -s -m 5 http://127.0.0.1:8094/health | head -c 600; echo; curl -s -m 5 http://127.0.0.1:8094/v1/models | head -c 400; echo
     echo $el > /content/SERVER_UP; break; fi
  if ! kill -0 $PID 2>/dev/null; then echo "server process died after $el s"; tail -40 /content/server_p$PAR.log; echo died > /content/SERVER_FAIL; break; fi
  if [ $el -gt $MAXW ]; then echo "timeout $el s"; tail -40 /content/server_p$PAR.log; echo timeout > /content/SERVER_FAIL; break; fi
done
nvidia-smi --query-gpu=memory.used,utilization.gpu --format=csv,noheader
