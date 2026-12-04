# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Colab VM daemon (detached): runs every uploaded /content/jobs/<name>.sh once (bash, detached), logging to
<name>.sh.log and touching <name>.sh.done with the exit code. Lets the Mac start VM jobs by upload only while the
keepalive exec occupies the kernel (a second exec would queue behind it)."""
import glob, os, subprocess, time
J = '/content/jobs'; os.makedirs(J, exist_ok=True)
while True:
    for f in sorted(glob.glob(f'{J}/*.sh')):
        if os.path.exists(f + '.started'):
            continue
        open(f + '.started', 'w').write(str(time.time()))
        subprocess.Popen(f"bash {f} > {f}.log 2>&1; echo $? > {f}.done", shell=True, preexec_fn=os.setsid,
                         executable='/bin/bash')
    time.sleep(10)
