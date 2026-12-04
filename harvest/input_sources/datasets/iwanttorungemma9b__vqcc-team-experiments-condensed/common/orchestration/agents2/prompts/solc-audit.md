## Mission solc-audit (task dqi, HELPER for Sol-C): independent soundness audit of the bit-sliced Kraus proof engine
You are a helper of Sol-C (strong agent on the DQI reverse sections). All inputs are in bundle/pkg_g15/: read
bundle/pkg_g15/SOLC_LEAD_REQUESTS_0503_0517.md first (the 05:17 entry is your exact task). Files:
pkg_g15/solc/out/research/prove_g15_batched.cpp, prove_g15_fixed_denominator.py (scalar), check_g15_free_interface.py;
pkg_g15/solc/out/work/reverse_arch/g15_core_normalizer.kmx (extracted core), g15_proof_config.txt,
g15_core_interface_hypothesis.json, G15_CONTRACT_FINDING.md, universal_proof/MANIFEST.json + zero_high.json,
g15_fixed_denominator_proofs.json, g15_cpp_fault_control.json, g15_python_crosscheck.log.
The engine proves, for 64 fixed 24-bit denominators U at once, that the G15 core meets its value/phase/dirty-wire contract
with every other quantum input, all 325 HMR outcomes and all 24 incoming gauge bits kept as symbolic variables, and that its
89 conditional resets act only on zero. Sol-C is running the full 16,777,215-U census with it; your audit decides whether that
census can be trusted.
Deliverable: a concise soundness audit (out/REPORT.md) covering
- ANF XOR/AND/idempotence (x*x = x), packed monomial union, 64 independent U coefficient lanes;
- conditional HMR / classical-bit semantics (how outcomes become variables, how classically controlled gates are expanded);
- the 89 reset obligations (what "acts only on zero" means and how it is checked);
- the expected field map (GF(2^24) inverse, products, the gamma15/H0 constants) and the phase contract formula;
- any unsound assumption, stated explicitly with a minimal counterexample or a test that would expose it.
Commands (adapt paths; paths in the scripts may be relative to Sol-C's workspace /workspaces/sol_dqi):
  g++ -std=c++17 -O3 pkg_g15/solc/out/research/prove_g15_batched.cpp -o /tmp/g15_audit ; /tmp/g15_audit --self-test ;
  /tmp/g15_audit 4096 4160 out/audit_good ; the same with final argument fault-control MUST fail.
Cross-check selected U values (ordinary, zero-high, zero-low, U=1, U=2^24-1) with the scalar Python checker and with an
independent simulation (kickmix Simulator on random full states incl. dirty wires and random outcomes) of the extracted core.
Also inject 2-3 of your own faults (drop one CZ, flip one CCX control, remove one reset) and confirm each is rejected.
Do NOT rerun the 16M census; this is an audit, not a search. Finish with a one-line verdict at the top: AUDIT PASS / AUDIT FAIL.
