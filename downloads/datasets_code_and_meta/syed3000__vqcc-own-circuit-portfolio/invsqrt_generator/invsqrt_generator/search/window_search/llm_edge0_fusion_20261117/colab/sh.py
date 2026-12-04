# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Colab VM: run the shell command in env CMD, print the last 8,000 characters (short execs only)."""
import os, subprocess
r = subprocess.run(os.environ['CMD'], shell=True, capture_output=True, text=True, executable='/bin/bash')
print((r.stdout + ('\n[stderr]\n' + r.stderr if r.stderr.strip() else ''))[-8000:])
