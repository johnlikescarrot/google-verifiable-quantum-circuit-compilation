## Mission inv-q61 (task invsqrt): remove ONE qubit from the public invsqrt circuit (62 → 61)
Circuit: /home/user/work/bundle/public_best/invsqrt.kmb (cost 97,746.90 = 62 qubits × 1,576.56 Toffoli-eq). One qubit less at the same
Toffoli-eq gives 96,170 (−1.61 %), which alone reaches the team goal; it stays worthwhile while the extra cost is < 25.4 Toffoli-eq.
A previous agent's heuristic liveness (live from first use after R/HMR until next R/HMR) said all 62 qubits are live throughout — but
that heuristic is pessimistic: a qubit returned to |0> by uncomputation (not by R/HMR) is clean and reusable. Do it exactly:
1. Dump the circuit to text (kickmix `Circuit.from_file(p).to_file(out, format='kmx')`; ~47 k instructions, 22 x-qubits q0..q21 + 40 scratch).
2. Simulate all 3,133,452 inputs (1 shot per x is a full sweep in ~30 s with kickmix.Simulator batch 256; repeat with 2–3 seeds because
   HMR outcomes are random) and record, for every scratch qubit and every instruction index, whether it is |0> on ALL shots. Also track
   phase-relevance: a qubit that is |0> on all shots at time t and not touched until t' is free on [t, t'].
3. Build the interval graph of busy periods and test whether 61 registers suffice (greedy interval colouring after relabeling); if not,
   find the cheapest change that makes it so: re-ordering commuting gates, recomputing a short-lived value later instead of holding it,
   uncomputing a value earlier and recomputing it (count the Toffoli cost), or turning a held value into a measured/recomputed one.
4. Emit the relabeled circuit (keep the 'x' register = the same 22 qubits, all others scratch), check it on all x with several salts with
   the official verifier (`invsqrt/verify_submission_invsqrt.py FILE --shots-per-x 1 --salt S`; verifiers in /home/user/quantum-competition/
   verifiers), and report exact cost. Note: rotation angles are max-min optimal already; if your change alters phases, the lead will refit them.
