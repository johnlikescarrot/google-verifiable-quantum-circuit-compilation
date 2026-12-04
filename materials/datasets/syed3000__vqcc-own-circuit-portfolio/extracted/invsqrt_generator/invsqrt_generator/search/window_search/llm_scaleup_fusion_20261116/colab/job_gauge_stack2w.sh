while [ ! -f /content/stack2/DONE ]; do sleep 10; done
# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
# Colab VM job: gauge version of our final candidate. Native text = release header + our kmx (control: header + row25
# must give the qualified physical text 5246fc93...). Rerun the rotation-refit agent's fit (features.py +
# make_gauge_fit.py, flip all sites but 1, T flipped) on the reproduced workspace, apply gauge_stage.py, compile with
# the unchanged kmx_to_kmb.py, prove with the unchanged prove64.py and the new gauge fit, exact XMSim comparison with
# the agent's gauged incumbent (ae52892c...), kme 4 salts.  usage: job_gauge.sh (CAND read from /content/jobs/gauge_cand.txt)
set -x
CAND=$(cat /content/jobs/gauge_cand_stack2.txt); O=/content/gauge_stack2; mkdir -p $O/scripts
cp /content/jobs/features.py /content/jobs/make_gauge_fit.py /content/jobs/lp.py /content/jobs/gauge_stage.py $O/scripts/
cp /content/jobs/xm_pair.py /content/work/src/
WS=/content/p64/ws; FZ=$WS/incumbent_sources/frozen_source; FIT=$FZ/fusion64/numeric/lattice_d13_half38sel_fit.json
HDR=$(head -1 /content/p64/src/q43_metadata_s2_late_four_and_1465p25_proof_and_sources/release/candidate_text.kmx)
{ echo "$HDR"; cat /content/work/circuit/row25.kmx; } > $O/control_native.kmx
sha256sum $O/control_native.kmx /content/p64/src/q43_metadata_s2_late_four_and_1465p25_proof_and_sources/release/candidate_text.kmx
cmp $O/control_native.kmx /content/p64/src/q43_metadata_s2_late_four_and_1465p25_proof_and_sources/release/candidate_text.kmx && echo CONTROL_NATIVE_MATCH
{ echo "$HDR"; cat $CAND; } > $O/native.kmx
NS=$(sha256sum $O/native.kmx | cut -d' ' -f1)
P=/usr/bin/python3.13
cd $O/scripts && OMP_NUM_THREADS=4 OPENBLAS_NUM_THREADS=4 $P -B features.py --frozen $FZ --out $O/feat.npz > $O/features.log 2>&1; echo "features rc=$?"; tail -3 $O/features.log
OMP_NUM_THREADS=4 OPENBLAS_NUM_THREADS=4 $P -B make_gauge_fit.py --npz $O/feat.npz --fit $FIT --flip 0,2,3,4,5,6,7,8,9,10,11,12,13,14,15,16,17,18,19,20,21,22,23,24,25,26,27,28,29,30,31,32,33 --t-flip 1 --out $O/gauge_fit.json > $O/fit.log 2>&1; echo "fit rc=$?"; tail -2 $O/fit.log
$P - <<'PY'
import json
a=json.load(open('/content/gauge_stack2/gauge_fit.json')); b=json.load(open('/content/jobs/gauge_fit_agent.json'))
print('FIT_COMPARE angles_equal', a['new_angles_units50']==b['new_angles_units50'], 'digest_equal', a['phase50_sha256']==b['phase50_sha256'], 'margin', a['refit'].get('minimum_margin_units64'), b['refit'].get('minimum_margin_units64'))
PY
$P -B gauge_stage.py --native $O/native.kmx --native-sha256 $NS --frozen-fit $FIT --gauge-fit $O/gauge_fit.json --out $O/gauged.kmx; echo "stage rc=$?"
COMP=$FZ/fusion/runtime/tools/kmx_to_kmb.py
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 $P -B $COMP $O/gauged.kmx --out $O/gauged.kmb > $O/compile.log 2>&1; echo "compile rc=$?"; tail -2 $O/compile.log; sha256sum $O/gauged.kmb
D=$FZ/fusion64
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 $P -B $D/prove64.py --circuit $O/gauged.kmb --table $D/numeric/lattice_d13_half38sel.json --fit $O/gauge_fit.json --out $O/prove64.json > $O/prove64.log 2>&1; echo "prove64 rc=$?"
cd /content/work/src && python3 xm_pair.py $O/gauged.kmb /content/jobs/agent_gauged_invsqrt.kmb $O/xm_vs_agent_gauged.json > $O/xm.log 2>&1; echo "xm rc=$?"; tail -c 600 $O/xm.log
export KICKMIX_ENGINE_VERIFIERS=/content/verifiers
python3 -m kickmix_engine verify invsqrt $O/gauged.kmb --threads 12 > $O/kme_default.json 2> $O/kme_default.err; echo "kme default rc=$?"
for s in 1 2 3; do python3 -m kickmix_engine verify invsqrt $O/gauged.kmb --salt $s --threads 12 > $O/kme_$s.json 2> $O/kme_$s.err; echo "kme $s rc=$?"; done
$P - <<'PY'
import json
p=json.load(open('/content/gauge_stack2/prove64.json'))
print('prove64', p.get('status'), p.get('qualified'), p.get('proved_inputs'), (p.get('exact_native_expectation') or {}).get('mean'), p.get('accuracy'), p.get('cost_model'))
for s in ('default','1','2','3'):
    k=json.load(open('/content/gauge_stack2/kme_%s.json'%s)); print('kme', s, k['status'], k['score'], k['toffoli_count'], k['max_toffoli_count'], k['rotation_eps'], k['worst_error_over_tolerance'], k['num_qubits'], k['num_ops'], k['circuit_sha256'])
PY
touch $O/DONE
