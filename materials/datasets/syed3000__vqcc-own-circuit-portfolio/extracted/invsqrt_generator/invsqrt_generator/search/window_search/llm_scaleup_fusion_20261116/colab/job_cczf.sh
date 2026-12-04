#!/bin/bash
# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
# Colab VM job: CCZ phase-polynomial merge with exact reachable facts over row25 (+ per-hit and stacked XMSim proofs).
O=/content/cczf; mkdir -p $O
cp /content/jobs/ccz_facts.py /content/work/src/ccz_facts.py; cp /content/jobs/ccz_merge.py /content/work/src/ccz_merge.py
cd /content/work/src && python3 ccz_facts.py /content/work/circuit/row25.kmx $O --workers 20 > $O/scan.log 2>&1; echo "rc=$?"
tail -40 $O/scan.log; touch $O/DONE
