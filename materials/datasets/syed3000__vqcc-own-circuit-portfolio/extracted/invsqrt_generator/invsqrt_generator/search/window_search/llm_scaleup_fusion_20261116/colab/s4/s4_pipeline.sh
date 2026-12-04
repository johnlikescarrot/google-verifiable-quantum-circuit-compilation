#!/bin/bash
# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
# Colab VM (CPU High-RAM, ULTRA): stack4 = stack3 + AG W03438 + AG W03456. Setup + smoke controls, prove64 workspace
# (background), stack4 build + exact XMSim + prove64 + kme 4 salts (job_stack4.sh), then the constant-phase gauge
# exactly as job_gauge_stack3w.sh (job_gauge_stack4.sh). Markers in /content/s4: SMOKE_OK|SMOKE_FAIL, FAILED, and
# /content/ALL_DONE4 at the end. Never stops the session (that is done by hand from the Mac).
L=/content/s4; W=/content/work; mkdir -p $L /content/jobs /content/ctl $W/p64
exec > >(tee -a $L/pipeline.log) 2>&1
ts() { date -u +"%F %T UTC"; }
fail() { echo "$(ts) FAILED: $*"; echo "$*" > $L/FAILED; exit 1; }
echo "$(ts) s4 pipeline start"; nproc; free -g | head -2; python3 -V; df -h /content | tail -1; uname -m
cat /proc/cpuinfo | grep -m1 "model name"
[ -f $W/src/stack4.py ] || fail "bundle not unpacked"
[ -f /content/vqcc_pro_package_20261113.zip ] && mv /content/vqcc_pro_package_20261113.zip $W/p64/
[ -f /content/proof_and_sources.zip ] && mv /content/proof_and_sources.zip $W/p64/
sha256sum $W/p64/*.zip $W/circuit/row25.kmx $W/s3/* $W/ag/tasks.json $W/ag/proposals/* $W/gauge/* $W/kit/*
python3 -c "import kickmix" 2>/dev/null || pip install -q "kickmix==2.5.4" || pip install -q kickmix
python3 -c "import kickmix_engine" 2>/dev/null || pip install -q $W/kit/kickmix_engine-0.5.0-cp312-abi3-manylinux_2_28_x86_64.whl
[ -d /content/verifiers ] || tar xzf $W/kit/verifiers_invsqrt.tgz -C /content/
python3 -c "import numpy, scipy, kickmix, kickmix_engine, importlib.metadata as m; print('numpy', numpy.__version__, 'scipy', scipy.__version__, 'kickmix', m.version('kickmix'), 'kickmix_engine', m.version('kickmix-engine'))" || fail "imports"
nohup setsid python3 $W/colab/jobrunner.py > /content/jobrunner.log 2>&1 < /dev/null &
echo "jobrunner pid $!"
# prove64 workspace in the background (reproduce.py; needed only from the prove64 step on)
( bash $W/colab/p64_setup.sh > /content/p64_setup.log 2>&1; echo "$(ts) p64_setup exit $?" >> $L/pipeline.log ) &
# smoke controls: (1) kickmix recompiles stack3 kmx -> 11dc2e54; row25 kmx -> 38a1ccdc; (2) stage (a) of both
# proposals with the AG checker copy (valid, 0.25 each); (3) stack4.py imports and line map on the pair (no XMSim)
cd $W/src && python3 - <<'PY' || fail "smoke controls"
import hashlib, json, subprocess, sys, tempfile
import kickmix as km
def kmb_sha(kmx):
    t = tempfile.mktemp(suffix='.kmb'); km.Circuit.from_file(kmx).to_file(t, format='kmb')
    return hashlib.sha256(open(t, 'rb').read()).hexdigest()
s3 = kmb_sha('/content/work/s3/q43_stack3.kmx'); r25 = kmb_sha('/content/work/circuit/row25.kmx')
print('control stack3 kmx->kmb', s3); print('control row25 kmx->kmb', r25)
assert s3 == '11dc2e546fe9c09c5c4e82b745cf6a8aba0bbae177aa372be7eaa477cead3717'
assert r25 == '38a1ccdc78e00971f7bf933e47af95a08812c6daac741e9cdafc877c122f782e'
for w in ('W03438', 'W03456'):
    out = subprocess.run([sys.executable, '/content/work/ag/checker/check_one.py', w, f'/content/work/ag/proposals/{w}.txt'],
                         capture_output=True, text=True)
    r = json.loads(out.stdout); print('stage_a', w, json.dumps(r))
    assert r['status'] == 'valid' and abs(r['saving_expected_toffoli'] - 0.25) < 1e-12
print('SMOKE_CONTROLS_OK')
PY
touch $L/SMOKE_OK; echo "$(ts) smoke OK"
bash $W/colab/s4/job_stack4.sh || fail "job_stack4"
bash $W/colab/s4/job_gauge_stack4.sh || fail "job_gauge_stack4"
echo "$(ts) s4 pipeline done"; touch /content/ALL_DONE4
