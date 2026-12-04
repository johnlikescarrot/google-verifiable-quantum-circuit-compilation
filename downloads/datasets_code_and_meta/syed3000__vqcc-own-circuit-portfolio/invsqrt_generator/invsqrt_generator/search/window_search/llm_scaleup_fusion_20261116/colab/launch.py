# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Colab VM: start the shell command in env CMD fully detached (nohup setsid), log to env LOG."""
import os, shlex, subprocess
subprocess.Popen("nohup setsid bash -c %s > %s 2>&1 &" % (shlex.quote(os.environ["CMD"]), os.environ.get('LOG', '/content/launch.log')),
                 shell=True)
print('launched:', os.environ['CMD'])
