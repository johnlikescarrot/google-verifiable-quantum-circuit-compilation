## Mission solc-audit2 (task dqi, HELPER for Sol-C): audit the generalized 14-group proof adapter + live-out interfaces
You audited Sol-C's G15 bit-sliced Kraus engine before (AUDIT PASS; your earlier report is in prev_solc-audit/out/REPORT.md).
Sol-C generalized it to all 14 reverse normalization cores. Inputs in bundle/pkg_current_groups/: read SOLC_0921_REQUEST.md
(the exact task, "HELPER TASK: audit the generalized14-group proof adapter and live-out interface") and
out/work/reverse_arch/current_groups/README.md first. Files: out/research/prove_current_groups_batched.cpp (includes the
unchanged, already-audited prove_g15_batched.cpp), out/work/reverse_arch/g15_proof_config.txt (fixed field tables),
current_groups/gNN/{core.kmx,frame_config.txt,interface.json,pole_swaps.kmx,full.kmx}, interfaces.json,
check_current_group_contracts.py, prepare_current_group_interfaces.py, clean certificates (g10/extra_clean_certificate.json etc.),
classical_first_outside_reads.jsonl, zero_denominator_proofs.json, batched_crosschecks/.
Deliver (out/REPORT.md, verdict line first: AUDIT PASS / AUDIT FAIL / AUDIT PASS WITH GAPS):
- frame loading and initialization in the adapter (Frame(dir) parsing of frame_config.txt, physical R/U/A/B/H wires, which wires
  are symbolic vs clean, U.high complemented at input / uncomplemented at output);
- the gamma-dependent expected field and phase maps (gamma = 2*node+beta; H(gamma)); reset-count / HMR-count / variable-count
  invariants per group (G15 had 325 HMR, 89 resets, 1344 variables; state what each other group has and why);
- cross-checks in BOTH interface classes (nodes 3-9 at 1325 T without pole swaps; nodes 10-16 at 1336/1337 T with 24 pole swaps):
  the C++ engine vs Sol-C's scalar Python vs an independent kickmix Simulator run on random full states + random outcomes;
- each core's classical live-outs: G15 had exactly 24 exposed outcomes read outside the core; check every group, and look for any
  additional read-before-write of classical bits after a corrected core end (use classical_first_outside_reads.jsonl and the
  section streams if needed);
- inject your own faults (drop a CZ, flip a control, remove a reset, perturb one frame wire) in two different groups and confirm
  rejection.
Build with: g++ -std=c++17 -O3 out/research/prove_current_groups_batched.cpp -I out/research -o /tmp/pcg ; run from
bundle/pkg_current_groups (the engine reads out/work/reverse_arch/g15_proof_config.txt relative to cwd):
/tmp/pcg out/work/reverse_arch/current_groups/gNN START END /tmp/out_prefix [fault-control].
Do NOT run full 16.7M censuses (the lead is running groups 03..13 on its own machine; Sol-C runs 01 and 14). Small ranges only.
