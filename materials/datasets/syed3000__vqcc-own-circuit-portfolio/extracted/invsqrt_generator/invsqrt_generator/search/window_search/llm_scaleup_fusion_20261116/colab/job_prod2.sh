#!/bin/bash
# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
# Colab VM job: exact CCZ -> 2 CZ around an existing CCX (product reuse) scan of row25 + XMSim proofs (v2).
O=/content/prod2; mkdir -p $O
cp /content/jobs/prod_reuse2.py /content/work/src/prod_reuse.py
cd /content/work/src && python3 prod_reuse.py /content/work/circuit/row25.kmx $O --workers 16 > $O/scan.log 2>&1; echo "rc=$?"
tail -60 $O/scan.log; touch $O/DONE
