#!/bin/bash
# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
# Colab VM job: gauge version of the chosen stack4, exactly as job_gauge_stack3w.sh: native text = release header + our
# kmx (control: header + row25 must give the qualified physical text 5246fc93...); rerun the rotation-refit agent's fit
# (features.py + make_gauge_fit.py, flip all sites but 1, T flipped) on the reproduced workspace and compare it with the
# agent's fit; gauge_stage.py; unchanged kmx_to_kmb.py; extra control: the same stage + compiler on stack3 must give the
# known gauged stack3 d5053bca...; unchanged prove64.py with the new gauge fit; exact XMSim vs the agent's gauged
# incumbent ae52892c... (stack4.py pair: qubits, sign, Z_POW, bits on the base); kme 4 salts; gates by s4_check.py.
set -x
CH=$(cat /content/stack4/CHOSEN); CAND=/content/stack4/chosen.kmx; O=/content/gauge_stack4; mkdir -p $O/scripts
EXP=$(python3 -c "import json;print(json.load(open('/content/stack4/$CH/q43_$CH.exact_proof.json'))['expected_toffoli'])")
G=/content/work/gauge
cp $G/features.py $G/make_gauge_fit.py $G/lp.py $G/gauge_stage.py $O/scripts/
WS=/content/p64/ws; FZ=$WS/incumbent_sources/frozen_source; FIT=$FZ/fusion64/numeric/lattice_d13_half38sel_fit.json
REL=/content/p64/src/q43_metadata_s2_late_four_and_1465p25_proof_and_sources/release/candidate_text.kmx
HDR=$(head -1 $REL)
{ echo "$HDR"; cat /content/work/circuit/row25.kmx; } > $O/control_native.kmx
sha256sum $O/control_native.kmx $REL
cmp $O/control_native.kmx $REL && echo CONTROL_NATIVE_MATCH || exit 11
{ echo "$HDR"; cat $CAND; } > $O/native.kmx
NS=$(sha256sum $O/native.kmx | cut -d' ' -f1)
{ echo "$HDR"; cat /content/work/s3/q43_stack3.kmx; } > $O/control_s3_native.kmx
NS3=$(sha256sum $O/control_s3_native.kmx | cut -d' ' -f1)
P=/usr/bin/python3.13
cd $O/scripts && OMP_NUM_THREADS=4 OPENBLAS_NUM_THREADS=4 $P -B features.py --frozen $FZ --out $O/feat.npz > $O/features.log 2>&1; echo "features rc=$?"; tail -3 $O/features.log
OMP_NUM_THREADS=4 OPENBLAS_NUM_THREADS=4 $P -B make_gauge_fit.py --npz $O/feat.npz --fit $FIT --flip 0,2,3,4,5,6,7,8,9,10,11,12,13,14,15,16,17,18,19,20,21,22,23,24,25,26,27,28,29,30,31,32,33 --t-flip 1 --out $O/gauge_fit.json > $O/fit.log 2>&1; echo "fit rc=$?"; tail -2 $O/fit.log
$P - <<'PY'
import json
a=json.load(open('/content/gauge_stack4/gauge_fit.json')); b=json.load(open('/content/work/gauge/gauge_fit_agent.json'))
eq = a['new_angles_units50']==b['new_angles_units50'] and a['phase50_sha256']==b['phase50_sha256']
print('FIT_COMPARE angles_equal', a['new_angles_units50']==b['new_angles_units50'], 'digest_equal', a['phase50_sha256']==b['phase50_sha256'], 'margin', a['refit'].get('minimum_margin_units64'), b['refit'].get('minimum_margin_units64'))
raise SystemExit(0 if eq else 12)
PY
[ $? = 0 ] || exit 12
COMP=$FZ/fusion/runtime/tools/kmx_to_kmb.py
# control: stack3 through the same stage + compiler must reproduce the gauged stack3 d5053bca
$P -B gauge_stage.py --native $O/control_s3_native.kmx --native-sha256 $NS3 --frozen-fit $FIT --gauge-fit $O/gauge_fit.json --out $O/control_s3_gauged.kmx; echo "control stage rc=$?"
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 $P -B $COMP $O/control_s3_gauged.kmx --out $O/control_s3_gauged.kmb > $O/control_compile.log 2>&1; echo "control compile rc=$?"
C3=$(sha256sum $O/control_s3_gauged.kmb | cut -d' ' -f1); echo "control gauged stack3 $C3"
[ "$C3" = d5053bca2d958bf2fcf21a97e1c726d1bef5fdd47876e057bd13e977cac12bf3 ] && echo CONTROL_GAUGED_STACK3_MATCH || exit 13
$P -B gauge_stage.py --native $O/native.kmx --native-sha256 $NS --frozen-fit $FIT --gauge-fit $O/gauge_fit.json --out $O/gauged.kmx; echo "stage rc=$?"
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 $P -B $COMP $O/gauged.kmx --out $O/gauged.kmb > $O/compile.log 2>&1; echo "compile rc=$?"; tail -2 $O/compile.log; sha256sum $O/gauged.kmb
D=$FZ/fusion64
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 $P -B $D/prove64.py --circuit $O/gauged.kmb --table $D/numeric/lattice_d13_half38sel.json --fit $O/gauge_fit.json --out $O/prove64.json > $O/prove64.log 2>&1; echo "prove64 rc=$?"
cd /content/work/src && python3 stack4.py pair $O/gauged.kmb /content/work/gauge/agent_gauged_invsqrt.kmb $O/xm_vs_agent_gauged.json > $O/xm.log 2>&1; XR=$?; echo "xm rc=$XR"; tail -c 900 $O/xm.log
export KICKMIX_ENGINE_VERIFIERS=/content/verifiers; NT=$(nproc)
python3 -m kickmix_engine verify invsqrt $O/gauged.kmb --threads $NT > $O/kme_default.json 2> $O/kme_default.err; echo "kme default rc=$?"
for s in 1 2 3; do python3 -m kickmix_engine verify invsqrt $O/gauged.kmb --salt $s --threads $NT > $O/kme_$s.json 2> $O/kme_$s.err; echo "kme $s rc=$?"; done
python3 /content/work/colab/s4/s4_check.py $O $O/gauged.kmb $EXP; GR=$?
echo "gauge gates rc=$GR xm rc=$XR"
touch $O/DONE
[ $GR = 0 ] && [ $XR = 0 ]
