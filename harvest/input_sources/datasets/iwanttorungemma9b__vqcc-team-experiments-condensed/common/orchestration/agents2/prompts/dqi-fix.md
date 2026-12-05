## Task: FIX the DQI lineage's inherent rare failure (exact circuit repair)
You continue dqi-a's work. dqi-a's full previous output is in W/prev_dqi-a/out; read its REPORT.md first.

### Why this matters
- Every circuit of our DQI lineage fails the verifier contract on roughly 5e-6 of shots. The lead measured this on 2026-11-07:
  - the team best 36da4d7c and the new best 34695cf9 fail IDENTICALLY (1 value + 1 phase error) on the same seed;
  - other salts show 0-1 errors per 102,400 shots.
- Score = R(eps+) * Q^2 * T. With 0 errors R = 1.19126; ONE error gives 1.19673 (+0.46 % DQI cost), and ten give 1.229.
- At ~0.5 expected errors per graded run, the expected penalty is ~0.25 % of DQI cost, larger than most of today's T gains.
  Removing the failure mode makes the score deterministic at the 0-error value.

### What dqi-a found (pristine public b4bbf86d)
- The value failure is deterministic for its input across 8,192 fresh measurement branches: one 415-bit residual, zero work
  ancillas.
- extract -> unsynthesis is the first failing inverse pair. Rows 32-37 acquire [1432,3980,0,0,1432,3980] at unsynthesis exit and
  return to zero in a passing one-symbol neighbor with the same 78,970-event HMR transcript.
- The last visible transition is after `CX q453 q442` at line 51,053,687, but that gate is not faulty. The row-37 transition is
  bracketed to lines 51,051,500-51,051,800.
- Its pending command (trace_branch_extended.py, size m) was blocked only by Modal budget. The budget is AVAILABLE again:
  Modal profile modal-profile-2, client bundle/vqcc_modal.py (agent name dqi-fix).

### Steps
1. Re-locate the failure on the CURRENT team best /vol/inputs/team/dqi_yoyo_merge_34695cf9.kmb (sha 34695cf9). Collect failing
   shots there from verifier-style sampling: input syndrome plus mask M, both value and phase failures.
2. Find the ROOT CAUSE as a mathematical statement, for example:
   - a degenerate case of the projective/confluent RS decoder (a zero leading coefficient, a fold whose "head" is zero, a
     normalization by a zero element, an error at a special position);
   - an off-by-one in a chain length;
   - a flag that is not reset.
   Characterize EXACTLY which valid inputs (error patterns of weight <= 35 and masks) fail. Estimate the failing fraction
   analytically and compare it with the sampled rate.
3. Design the cheapest EXACT fix (a guard, a conditional correction, a different normalization) that makes the circuit correct
   on ALL valid inputs, priced in T and Q. Q must stay 892 (one qubit = 887 T). A fix costing up to a few hundred T is worth it.
4. Build it, check it on the known failing inputs (they must now pass) and on random inputs, then run the official verifier
   full-size at >= 3 salts (target: 0 errors everywhere).
5. Deliver out/candidates/<name>/ with:
   - KMB on Modal plus its sha;
   - the patch script;
   - the failing-input set before and after the fix;
   - verifier JSONs;
   - PROVENANCE.md crediting the lineage (Syed Asad Ali, Atakan Aldemir, MAIDANG/daifanhao, SomeJoint/Agniv Banerjee,
     Ali Haydar Ozdag, jday96314, yoyobar).
   Put `CANDIDATE READY: <path> cost <c> (errors 0 at salts ...)` at the top of REPORT.md.

### Rules
- Exactness on all valid inputs; never modify verifiers or reference data; never exploit verifier weaknesses. A fix must handle
  the failing class mathematically, not by input-specific patching.
- At most 2 concurrent Modal jobs; sizes s/m/l only; log every job in the REPORT.md resource log.
