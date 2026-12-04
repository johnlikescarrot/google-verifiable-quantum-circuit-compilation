# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Colab VM, foreground keep-alive (keeps one client attached). On the first attach only, unpacks /content/s4bundle.tgz
and starts the stack4 pipeline fully detached (marker /content/s4_started). Then prints progress every 60 s until
/content/ALL_DONE4, /content/STOP or /content/s4/FAILED exists. Never stops the session."""
import os, subprocess, time
if not os.path.exists('/content/s4_started'):
    open('/content/s4_started', 'w').write(str(time.time()))
    subprocess.Popen("mkdir -p /content/work /content/s4 && tar xzf /content/s4bundle.tgz -C /content/work && "
                     "nohup setsid bash /content/work/colab/s4/s4_pipeline.sh > /content/s4_nohup.log 2>&1 < /dev/null &",
                     shell=True, executable='/bin/bash')
    print('pipeline launched', flush=True)
END = ('/content/ALL_DONE4', '/content/STOP', '/content/s4/FAILED')
while not any(os.path.exists(f) for f in END):
    print(subprocess.run(
        "date -u +%T; tail -n 4 /content/s4/pipeline.log 2>/dev/null | cut -c1-300; ls /content/p64/READY /content/p64/FAILED "
        "/content/s4/SMOKE_OK /content/stack4/DONE /content/gauge_stack4/DONE 2>/dev/null | tr '\\n' ' '; echo; "
        "uptime; free -g | sed -n 2p",
        shell=True, capture_output=True, text=True, executable='/bin/bash').stdout, flush=True)
    time.sleep(60)
print('keepalive4 end', [f for f in END if os.path.exists(f)], flush=True)
