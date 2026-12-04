# Terminal V15: attributed AND-merge and angle-refit hybrid

**Syed Asad Ali is the ORIGINAL inverse/DQI builder**, Apache-2.0 portfolio
actual Version14. **Asterios Panoras** supplied the29-angle inverse refinement.
**Jeff Emerson** supplied the two-AND-merge cut, public notebook Version2/run
370006524, Apache-2.0: https://www.kaggle.com/code/jeffemerson/28-071-44-qubit-stack-our-and-merge-cut
The merge changes are his work, not our invention. We safely read his public
PATCH as data, reproduced9339eeccc3b2 exactly, and applied it to credited090.
Our combined inverse is2c125b395e67,44Q/34fine/1T, two fewer Toffoli gates.
Our work here is the independently checked composition plus the retained own
GN881d chemistry refit (117.619714558 cost below BorisV9). Chemistry TABLE
ORIGIN remains Lera/marculera Version6. All original notices and prior credits
follow unchanged. No source notebook Python was executed.

Local diagnostic: all3,133,452 valid inputs at one common native path, and
two fixed-seed1024x64 subsets, exact phase/value/scratch and2Toffoli saving.
These are NOT a full200540928-shot proof. This version MUST freshly run that
original full inverse verifier. Chemistry BOTH78080 proofs reuse ownV13;
DQI BOTH102400 proofs reuse ownV11 with alternate1value/0phase retained.
The separate DQI repair branch is preserved; universal correctness is not claimed.

---

# TerminalV14: original builder and precision-refit attribution

**Syed Asad Ali is the ORIGINAL BUILDER** of the inverse arithmetic/topology
and DQI circuit, public Apache2 dataset actualVersion14/internalV13. Complete
original NOTICE/LICENSE remain byte exact and are emitted by the notebook.

**Asterios Panoras** supplied the later29 phase-angle refinements in
[QCC | Atlas Toolkit + In-Notebook Chemistry Refit](https://www.kaggle.com/code/asteriospanoras/qcc-atlas-toolkit-in-notebook-chemistry-refit?scriptVersionId=369972761),
Version11/run369972761, Apache2 as stated in the full visible source credits.
Inverse09000960 has the same44Q/34-fine topology and changes29 angle literals.
Full visible code is archived as TEXT and was never executed. The source
reported full200540928 proof is SOURCE evidence, never our own fresh proof.

Our common47-seed diagnostics compare identical inputs/counters. All3133452
inputs, one path each, improved observed minimum margin22067537 to22102971;
that is not all measurement transcripts or the original64-shot/full metric.
**This notebook MUST freshly run original inverse200540928 before acceptance.**
No inverse LP/angle-method or paid-gate saving is claimed as ours.

Our own chemistry remains GN881d: independently and hosted-verified saving
117.619714558125 below credited BorisV9
canonical198. Chemistry TABLE ORIGIN is Lera/marculera,
marculera/dfthc-c44-build Version6, Apache2. Complete3408-byte original NOTICE
and LICENSE remain intact, including all prior lineage. Our chemistry is not
re-run here: exact16 chemistry payloads/19SDK reuse OWN V13/run369984453's
two full78080 proofs. DQI464 uses BOTH OWN V11/run369922298102400 proofs;
alternate1value/0phase error and its original penalty are retained.

Same notebook URL/title/votes: https://www.kaggle.com/code/atakanaldemir/qcc-terminal-readout-and-phase-folds. Running creates no competition entry.

## Complete predecessor credits, retained verbatim

# Original builder and verified4025 continuation for TerminalV13

Syed Asad Ali is the ORIGINAL BUILDER of the unchanged47b31838 inverse and
46446af1 DQI circuits, publicApache2 dataset actualVersion14/internalV13.
Original builder attribution precedes all later contributors. Complete NOTICE
and LICENSE remain in the predecessor archive and readable notebook Outputs.

## New source attribution, pinned by root before export

**Chemistry TABLE ORIGIN: Lera (marculera), [marculera/dfthc-c44-build Version6](https://www.kaggle.com/datasets/marculera/dfthc-c44-build/versions/6), Apache-2.0.** The actual words, table and all15 loaders are from that family. The complete original3408byte NOTICE and full Apache2 LICENSE are retained byte exact in the source archive and emitted separately as CHEM_SOURCE_NOTICE.txt/CHEM_SOURCE_LICENSE.txt; all prior lineage in that NOTICE remains intact.

The immediate credited weight continuation is **Boristown V9/run369943913**, [QCC: Gap-3 Residue Repair and C43 Native Compiler](https://www.kaggle.com/code/boristown/qcc-gap-3-residue-repair-and-c43-native-compiler?scriptVersionId=369943913), Apache-2.0. Visible B6 factor b6c198e9 has independently measured cost294763643.3002353. Canonical198ebac6 only reconstructs its decoded U cache for exact local/native consistency; its equal physical cost is not our improvement. Full650679-character visible source is preserved as public reference TEXT and was never executed.

**Syed Asad Ali is the original inverse/DQI builder**: public syed3000/vqcc-own-circuit-portfolio actualVersion14/internalV13. Inverse47b31838 and DQI46446af1 stay byte exact with our ownV11; original200540928 inverse and BOTH102400 DQI full receipts are reused exactly, including alternate1value/0phase error and its penalty. All historical sources and full original notices remain preserved. Our separate DQI repair branch is unchanged.

**CHEMISTRY TABLE ORIGIN: Lera (marculera), marculera/dfthc-c44-build Version6.**
Apache2; the complete original NOTICE follows verbatim and is emitted separately.

```text
DF-THC 11.38x: (8, 143, 44) table and loaders
Copyright 2026 marculera (Kaggle)

Licensed under the Apache License, Version 2.0 (see LICENSE). The weights and words in submission.npz were trained and
rounded by us from the competition's FeMoCo Hamiltonian, with no public weights or tables. The arrays H1_I and
Hsym_lower are the hosts' fixed shifts, as published in the starter kit
(sohier/verifiable-circuit-compilation-starter-kit). No file here is copied from another dataset.

Lineage. If you publish or redistribute this table, its words or its loaders, or anything derived from them (a refit
of the weights, re-coded words, new loaders on these words), name this dataset, marculera/dfthc-c44-build, as the origin
and keep this NOTICE with the files, as section 4 of the Apache License requires. The notebook that checks these
files is https://www.kaggle.com/code/marculera/df-thc-11-38x-codes-on-the-xor-of-five-words

The build rests on public work, credited below as ideas; no code or data of the people named ships here. Each source
keeps its own terms (some Apache-2.0, some CC0, some "other").

The table
- Staged progressive rounding, the sign-mixing measure D(w) and the exact gauge refinement of the offsets:
  ahmedberatozer, who credits kozykappa's column rotations and anazemcev's effective-norm method.
- L-BFGS stages: michaelrustad. One-body refresh from the decoded two-body part: mrmeows.
- Rounding of an (8, 143, 44) table: the public notes of Syed Asad Ali (syed3000) on his own table
  (vqcc-own-circuit-portfolio).
- Weight refit at fixed words: phucthaiv02 (joint refit), heliosli and busyaprime (up to the gates), James Barlow
  (manwithacat; constrained refit and gauge rotations), maoxin123 (zero-weight active sets).

The words
- Coded low bits, one affine pattern per block of 16 addresses, on bit 0 of every word and in some circuits on bit 1
  too: somejoint (qcc-our-chemistry-b143-c60-xor2, Apache-2.0).
- Codes on the XOR of the five words of a batch, at bits 1 and 2: ours. Placing them on every batch from 3 on: as in
  maoxin123's re-coded tables (QCC v25 to v27).

The loaders
- Signed Givens gauge (a word's top bit equals the bit below) and the banked QROM that loads ANF deltas: kozykappa,
  Kozykorpesh and Sumit Chongder.
- Exact lookup emitter design: mrmeows (qcc-1375-open-circuits). Borrowed top bit: heliosli. Five words per circuit:
  heliosli, lightningv08. Padding rows as don't-cares: James Barlow (manwithacat).
- pi-gauge helper encoding (a word's top bit holds a low address monomial): Atakan Aldemir.
- Five-block low-monomial plans and exact matroid-parity pair selection: Syed Asad Ali (syed3000), from his published
  circuits and notes. The parity count uses Lovasz's rank formula (L. Lovasz, Matroid matching and some applications,
  J. Combin. Theory Ser. B 28, 1980).
- The four exact word forms (theta, theta + pi, -theta, pi - theta), the low-block partition and the product pattern
  that fits five dirty words in 128 qubits: gengsr (vqcc-25-2268-portfolio, Apache-2.0).
- A free padding row in the plans, and the first two loaders, which are based on his published ones: maoxin123
  (qcc-chemistry-4030-toffoli-loaders, CC0).
- Kernel-relation search in an earlier loader family: qwertykeypadapple.

Our planner and circuit builder are our own code, run on our own words.

The hosts: the official verifier, kickmix and the starter kit.

```


## Our measured contribution and exact proof scope

Own matrix-free column-preconditioned constrained GN W/H2 continuation, using our existing P217/P222 residual/bilinear/complete-Schur machinery with actual4025 words fixed. Independently measured incremental chemistry-cost saving below the canonical BorisV9 source is 117.619714558125; selected cost 294763525.680520713329. Complete actual zero eigenspace, original stock acceptance and1.5nHa inner target retained. Standard numerical methods are not claimed invented or globally optimal. Neither Marculera's new4025 loader/table saving nor BorisV9 source refit nor B6-to-canonical U cache normalization is counted as our contribution. Local independent exact-pair physics and two fresh candidate-hash salts156160 shots PASS; original hosted chemistry still pending. No new observed public score or universal DQI claim.
Candidate factorSHA 881d9daed46e7eaa80b3525e59808d787fb20d9aee01fcbd47159f85a1a6939a; pinned immediate upstream factorSHA
198ebac65b0cee6120e62cf9a3da625efa761a266d7b3021ae824f09e4e89446 has cost294763643.300235271454.
The candidate cost is294763525.680520713329; incremental saving below THAT
upstream is117.619714558125. This is separate from the total
37056.762438893318 saving relative to the original credited MarculeraV6 raw source.
No upstream refit gain is silently attributed to our optimizer.

Only W/H2_I changes relative to the pinned4025 source. The new15 loaders
are credited to MarculeraV6; inverse/DQI payloads and19official SDK hashes are EXACT
with ownV11/run369922298, which freshly completed inverse200540928 and two
DQI102400 checks. Those original complete proofs are explicitly REUSED here.
The DQI default salt had zero errors; its alternate salt had ONE VALUE and
zero phase errors and still passed the original metric, with penalty retained.
No all-salts-zero or universalDQI claim is made. Our DQI repair branch remains.
Changed chemistry MUST run two fresh ORIGINAL78080 checks in this notebook.
Fresh-all-tasks=False/all-task-full-evidence=True only after those complete.

Publication continues athttps://www.kaggle.com/code/atakanaldemir/qcc-terminal-readout-and-phase-folds. No competition submission is made by this
exporter or by running the notebook. Full predecessor credits follow verbatim.

## Complete previous source/NOTICE chain, retained verbatim

# Original builder and verified4028 continuation for TerminalV12

Syed Asad Ali is the ORIGINAL BUILDER of the unchanged47b31838 inverse and
46446af1 DQI circuits, publicApache2 dataset actualVersion14/internalV13.
Original builder attribution precedes all later contributors. Complete NOTICE
and LICENSE remain in the predecessor archive and readable notebook Outputs.

## New source attribution, pinned by root before export

**Original inverse and DQI circuit builder: Syed Asad Ali.** Their complete original NOTICE and Apache licence texts are retained below, together with all earlier contributor credits. The 15 coded-word chemistry loaders and original word table come from Maoxin123's CC0 [QCC Chemistry 4028 Toffoli Loaders, Version1](https://www.kaggle.com/datasets/maoxin123/qcc-chemistry-4028-toffoli-loaders/versions/1).

The immediate weight seed is **Boristown / team 暗黑AGI, V8/run369911921**, [pinned notebook](https://www.kaggle.com/code/boristown/qcc-gap-3-residue-repair-and-c43-native-compiler?scriptVersionId=369911921), source factor SHA256 `c49b0636c02ff3525eecaa035bd489df56f48741cc6706a8e5ed543fbb10e299`, Apache2. The public Stage A/B strategy motivated batched inward-zero support opening. Its source was inspected as untrusted text; no public Python was imported or executed. Our continuation uses our existing spectral-Schur, bounded L-BFGS and column-preconditioned curvature implementations. Upstream and own gains are reported separately.


## Our measured contribution and exact proof scope

Our selected change is a two-stage, fixed-word weight/offset continuation: numerical L1 reduced-gradient support opening followed by two bounded matrix-free Gauss-Newton runs in our existing spectral-Schur model. It reduces the independently measured immediate upstream chemistry cost from 294823194.36059505 to 294822754.41233784, an additional 439.94825721. All 15 loaders, the complete word table, tree, 14718 Toffoli and 427-qubit resources stay fixed. The original accuracy rules are unchanged; the optimizer uses an inward 1.5 nHa target and measures the complete actual near-zero eigenspace. Independent pair physics and two fresh hash-derived native salts (156160 shots) passed. The new chemistry is checked fresh again below using the original hosted full driver; inverse and both DQI proofs are explicitly reused from our own V11 by exact payload and SDK identity. This is a local candidate result, not an observed public score; the alternate DQI value error remains recorded and the separate repair branch remains preserved.
Candidate factorSHA e23b8b2340b75487448ee039dc8f931979044bb9364dadaabe68abd312ba80a8; pinned immediate upstream factorSHA
c49b0636c02ff3525eecaa035bd489df56f48741cc6706a8e5ed543fbb10e299 has cost294823194.360595047474.
The candidate cost is294822754.412337839603; incremental saving below THAT
upstream is439.948257207870. This is separate from the total
13006.361385822296 saving relative to the original credited Maoxin4028 source.
No upstream refit gain is silently attributed to our optimizer.

Only W/H2_I changes. The other17 payloads and19official SDK hashes are EXACT
with ownV11/run369922298, which freshly completed inverse200540928 and two
DQI102400 checks. Those original complete proofs are explicitly REUSED here.
The DQI default salt had zero errors; its alternate salt had ONE VALUE and
zero phase errors and still passed the original metric, with penalty retained.
No all-salts-zero or universalDQI claim is made. Our DQI repair branch remains.
Changed chemistry MUST run two fresh ORIGINAL78080 checks in this notebook.
Fresh-all-tasks=False/all-task-full-evidence=True only after those complete.

Publication continues athttps://www.kaggle.com/code/atakanaldemir/qcc-terminal-readout-and-phase-folds. No competition submission is made by this
exporter or by running the notebook. Full predecessor credits follow verbatim.

## Complete previous source/NOTICE chain, retained verbatim

# Original circuit builder and current compatible4028 continuation

Syed Asad Ali is the ORIGINAL BUILDER of the inverse-square-root and DQI
circuits from syed3000/vqcc-own-circuit-portfolio. Apache-2.0 dataset ACTUAL
version14 contains the internal v13 portfolio used by notebookV13/run369893243.
Original builder attribution precedes later contributors. Full dataset NOTICE
and LICENSE bytes are reproduced in readable Output files and the archive.

## Original Syed dataset NOTICE (complete, verbatim)

VQCC own-circuit portfolio
Copyright 2026 Syed Asad Ali. Licensed under the Apache License, Version 2.0.

Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon,
Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.

Lineage notice (Apache-2.0, Section 4(d): this NOTICE must be carried by every redistribution):
- The 46-qubit inverse-square-root generator, the 889-qubit DQI decoder generator (v12 and
  later), and all circuits built from them are the original work of Syed Asad Ali
  (Kaggle: syed3000; dataset syed3000/vqcc-own-circuit-portfolio).
- This version contains: invsqrt.kmb (44-qubit inverse square root, from that generator line),
  dqi.kmb (890-qubit DQI decoder, from that decoder line), and the chemistry files
  dfthcsos__angle_k_0..14.kmb and dfthcsos__submission.npz (our own loader compiler and word tables).
- Any redistribution of these files, or of works derived from them at any number of steps
  removed, must include this NOTICE (or its full attribution text) in a readable place, and
  must name "Syed Asad Ali" as the original builder in its credit or lineage line, before
  any later contributors.
- Improvements by others are welcome; please credit them after the original builder.


## Current chemistry compiler and our own numerical continuation

Maoxin123V4/run369889489 and CC0 dataset maoxin123/qcc-chemistry-4028-toffoli-loaders/versions/1 supply the matched4028
loader/table family. Raw factor SHA is 0e26f057670bd20ad0d6175ca57aebbf39d9c36263ef6c114e0aca550f8f433c. Native recovery found ZERO
word-cache mismatches; U cache alone was reconstructed. Our factor 44eceffec26ac5590301b16f468c67cb025b21f6c3b4deed1cff9ec00ab7c2d0
continues compatible W/H2_I with our standard spectral-Schur/matrix-free column
curvature implementation, reducing chemistry cost by 8230.474178075790 from the
credited source 294835760.773723661900 to 294827530.299545586109.
The new4028 words, all15 loaders and tree stay fixed during our refit. Standard
numerical methods are not claimed invented or globally optimal.

Independent exact-pair physics, two fresh hash-salt native chemistry checks
and exact complete loader-phase binding passed. NEW inverse47b31838 and DQI46446af1
are credited public Syed components, also matching the public hashes reported
by OzertuuV1/run369899466; no private Ozertuu dataset is needed or accessed.
Neither changed circuit inherits our oldV9 proofs. ALL THREE tasks must run
fresh ORIGINAL full checks in this notebook: chemistry2x78080, inverse200540928,
DQI2x102400. Finite sampled PASS is not universal DQI correctness. Historical821
counterexamples and the separate DQI repair/own133/45Q research are preserved.

No local rawDQI download or independent full localDQI proof is claimed. The
large DQI is selected from attached publicSyed dataset14 by exactSHA256SUMS and
payloadSHA, then freshly verified in Kaggle. No new observed public result or
leadership is claimed at preparation. The existing publication target remains
https://www.kaggle.com/code/atakanaldemir/qcc-terminal-readout-and-phase-folds and title QCC: Terminal Readout and Phase Folds.

## Complete historical source/NOTICE chain (all predecessor bytes retained)

# Current verification and provenance

The exact18 scientific files in this notebook completed full verification
in our V9/run369860728: original chemistry2x78080 and inverse200540928 PASS,
with unchangedDQI2x102400 evidence reused by exact payload/19SDK identity.
The measured verifier GM is27.315420368881824, not a new
competition score. The latest completed competition submission recorded
here is V8/public27.31541. V9 was not a competition entry.

Default RECHECK_FULL=False rebuilds the same18payloads, checks all hashes
and reuses the completedV9 full evidence. It claims zero fresh shots in
this run. RECHECK_FULL=True runs the two original chemistry checks and
full inverse again; DQI remains explicitly reused. Complete inherited
notices below are kept verbatim, including historical preparation-time notes.

## Historical source and NOTICE text, retained verbatim

# Current strong Terminal research candidate

LOCAL candidate, hosted checks pending at preparation. Current factor
6f85dc86abe7f4638ee7d3725f80ce703a6f497402001e953d0b78136fcf8042 is our column_preconditioner_pilot continuation from Boristown V7
run369825840 factor56885f79 (Apache-2.0). Its independently checked cost is
294878475.054263770580, 24.922644078732 below that exact public seed. Maoxin123
supplies the matched4030loader family (datasetV1, CC0); all earlier notices
and compiler/factor lineage remain below, verbatim. Standard reduced-gradient,
matrix-free curvature/preconditioner/Schur methods are not claimed invented.

Boristown V7's a4d46b17 inverse is a credited portfolio component. On two
common seeds, all3133452legal inputs x4shots passed for both old1BA and A4D,
50135232total shots. Their same-seed costs were EXACTLY EQUAL. Its14fewer
instructions are not a new paid-gate saving. The source author default-hash
cost is used only for a conditional estimate; no seed-dependent cost delta
is represented as our genuine optimization. Fresh ORIGINAL200540928inverse
and TWO ORIGINAL chemistry78080shot checks must run in this notebook.

Only unchanged821DQI2x102400 original evidence is reused from our ownV8,
with exactpayload/19SDK pins. Known fastDQIweight16/17 failures remain open;
the separate repair/own133/45Q research is preserved, not silently integrated.
Previous V8 completed with actualpublic27.31541. This new candidate has no
observed public result or claimed leadership. Archived RUNNING snapshots
belong to checkpoint/interruption history, not an assertion that jobs remain
active. The pilot-stop receipt defines the column-frontier interruption.

## Complete predecessor source/NOTICE text, retained verbatim

# Terminal4030 hybrid release verification

The current selected factor is our curvature continuation of credited
Heliosli V57/dataset110 f1888d7a. The following earlier reserve notes describe
the research state before this hosted run. This notebook freshly runs TWO
unmodified ORIGINAL full N4 chemistry checks (78080shots per salt). Only
unchanged inverse1BA and DQI821 evidence is reused from our own TerminalV7
by exact18payload/19SDK identities. It does not claim fresh all3 tasks.
V7original inverse200540928 and DQI2x102400 receipts are embedded below.
Known targeted fast821DQI failures remain open; separate repair preserved.

# Heliosli V57 / dataset110 and our curvature continuation

The public factor f1888d7a is Heliosli's data, Apache-2.0, obtained as one
1,847,940-byte file from pinned dataset version110. Its latest V57/run369826448
is distinct from the scored V56/run369813314 (official27.31540). Do not
identify the latest factor with scored V56 without a separate pinned audit.
Heliosli credits prvsiyan refit code and boristown weights/refinement; the
earlier chemistry and circuit lineage remains in the notices below.
We never executed their Python. Our independently implemented projected
residual/bilinear/Schur curvature proposal code refits W/H2_I only, with
actual original acceptance functions; no novel-mathematics claim.
The initial independent comparison was too strict about an optional brot8
NPZ scalar. It was corrected in a separate run; no verifier relaxation.
The public source, failed helper and corrected helper/receipts are retained.
All15circuits, inverse1BA and DQI821 remain exact. DQI targeted failures
are still open in fast821, and the separate repair/own133/45Q branch survives.
The156160native checks are fresh; original full hosted changed chemistry
is still pending. The GM below is conditional local, never a public result.

## Earlier full source lineage and notices

# Local continuation reserve after submitted Terminal V7

This reserve is not a Kaggle version or a competition submission. It
continues our own fa81aa32 V7 weights with residual/bilinear/Schur curvature
proposals, up to0.03scaled norm and400CG iterations. Standard mathematics
is not claimed invented. It accepted28finite steps.
Independent cost294879064.757498264313, an extra90.604416310787
below submitted V7. Conditional GM27.315398946209 is NOT public;
at5digits it still displays27.31540. Two fresh native hash salts and exact
physics pass156160shots. Original full hosted chemistry remains pending.
The exact1ba inverse now has our original200540928 V7 PASS, reusable only
with identical payload and19SDK pins. DQI821 prior full evidence is reused
exactly, known targeted cases remain open; repair/own133/45Q are preserved.

## Previous complete attribution and notices
# Further own4030 refit: matrix-free curvature and finite gauge search

Continuation of our independently validated4030 bank. Maoxin123 supplies
the CC0 loader family. Boristown V6/run369733872 supplies the Apache2
warm-start weights. Our spectral-Schur model and earlier continuation are
preserved. This round adds projected matrix-free Gauss-Newton proposals,
more accurate CG solves, and an independently implemented exact piecewise
two-column gauge search. The standard column-gauge idea is credited to
kozykappa and subsequent public DF/SOS refitters; it is not our invention.
The gauge search scanned7568pairs and found zero gain. Six repaired old-f4
warm starts also found no better accepted point. Negative results are kept.

The selected branch iscoupled-curvature. Independent physical cost:
294879155.361914575100; extra saving this round180.920918822289;
total own saving beyond Boristown253.703158438206.
Original tolerances and cost are unchanged. Only W/H2_I change; words,
15loaders, inverse and DQI are exact. Two fresh hash-salt native checks PASS
156160shots, while the exhaustive circuit/word phase proof is explicitly
reused by identical hashes. Conditional GM27.315396148570 is NOT
public. The displayed estimate is27.31540.
Original full hosted inverse/chemistry checks remain mandatory. No universal
DQI repair claim: the separate repair/own133/45Q branches are preserved.

## Complete preceding lineage and notices
# Terminal4030: independent word recovery and further weight continuation

Maoxin123:4030AND/pass coded-word table and15loaders, datasetV1 CC0:
https://www.kaggle.com/datasets/maoxin123/qcc-chemistry-4030-toffoli-loaders
Source NPZ4df35abd contains an offline angle table differing in473positions
from the circuit outputs. We independently recovered the actual words with
the stock native reader, and certified every1220address, both reachable
endpoints,32LSB assignments and independent measurement-phase symbols using
our existing checker. We also rebuilt U. The official verifier itself reads
the circuit words: this is not a claim that Maoxin's raw entry is invalid.

Boristown V6/run369733872, public27.31539, Apache2:
https://www.kaggle.com/code/boristown/qcc-gap-3-residue-repair-and-c43-native-compiler?scriptVersionId=369733872
The44cdc factor was reconstructed byte-exact from its publicly rendered
data-only XOR patch against Maoxin4df35abd. No public Python was run. This
factor, already using the correct words, is the credited warm start.

Our contribution: further W/H2_I continuation with our established exact
spectral-Schur/reduced-gradient L-BFGS optimizer;20curvature pairs followed
by40pairs with an analytically derived error2Gauss-Newton diagonal scaling.
Standard Schur/L-BFGS/Gauss-Newton mathematics is not claimed invented.
The independent checked cost is294879336.282833397388, an additional
72.782239615917 below the source44cdc factor and
8995.821429312229 below the matched Maoxin source.
All15loaders, actual words/tree/precision and HW26inverse/DQI821 remain exact.
The initial stricter-margin attempt, finite face-release diagnostic, finer
active-set attempt and full4030-gate affine screen are recorded honestly.
None of those negative experiments is a global lower bound.

Local physics and two fresh hash-salt native checks pass156160shots. The
conditional GM27.31539056219 is NOT a new public score; at5digits
it remains27.31539. No Code leadership is
claimed. Original hosted full inverse200540928 and two full-N4 chemistry
checks remain required before any later release. Only unchanged821DQI full
evidence is reusable. No new Kaggle version or competition entry this round.

The separate DQI repair/own133/45Q branch is preserved. The fast821decoder
still has targeted weight16/17 errors; random PASS is not universal repair.

## Preserved inverse, decoder and chemistry lineage and licences
# Terminal local HW26 hybrid — no publication or competition entry

James Barlow (manwithacat), HW26 / Hedge Wizardry dataset V28, notebook
https://www.kaggle.com/code/manwithacat/vqcc-hedge-wizardry-notebook/version/28
publishes two measurement rewrites of our dcde7078 inverse. The first saving
was already present in Asterios Panoras V5's e46 measured-CZ circuit; only
one additional Toffoli is credited here. We independently reimplemented
the transformation, reproduced the complete binary hash, proved the local
Kraus identities and arbitrary-state Boolean control-product restoration,
and ran stock native acceptance over every legal x under two common seeds.
HW26 is James Barlow's contribution, not a new invention by us.
HW dataset Apache-2.0 LICENSE/NOTICE are retained in the source snapshot.

Leader portfolio V138/run369635457, public27.31216:
https://www.kaggle.com/code/manwithacat/the-real-150k-was-the-friends-we-made
Its Asterios Panoras V4 chemistry54bc was independently compared with our
already-published V6 f4 using the exact same Maoxin4033 words/tree/loaders.
We retain our cheaper f4 weights and the unchanged821 DQI.

The local paired check has4shots per x per seed, not64. This prepared
notebook runs a fresh ORIGINAL200540928-shot inverse verification and two
fresh ORIGINAL full-N4 chemistry verifications before producing an audit.
Only unchanged821DQI full V14 evidence is reused by exact payload/SDK hash.
No new hosted run or public score has been obtained for this reserve.
The public821 DQI still has known targeted weight16/17 errors. Our separate
repair/own133/45Q research remains unchanged; no universal repair claim.

## Earlier lineage and licences
# Current Terminal4033 continuation; original chemistry is checked below

This is our further W/H2_I-only spectral-Schur reduced-gradient L-BFGS
continuation of our published Gap3 V15/run369542379 factor e52b7cdd.
The fixed 4033-AND/pass table and all15 loaders remain Maoxin123's credited
CC0 contribution; the inherited inverse and fast DQI are unchanged.
Standard Schur and L-BFGS methods are not claimed as inventions.

Incremental own chemistry cost reduction: 1469.0271149873734, from
294984413.83643746 to294982944.8093225. Only W/H2_I change; words, tree,
precision,14728T and427Q are exact. Independent physics and two fresh
hash-salt native checks pass156160shots. Loader phase certificates are
reused by exact unchanged hashes, not newly rerun all32 certificates.

The candidate passed local independent physics and two native checks.
This notebook runs two fresh ORIGINAL full-N4 chemistry checks below.
Conditional GM27.30687575207525 is NOT an observed public score.
Unchanged inverse/DQI complete original evidence is explicitly reused by
exact payload and19official SDK hashes from V14/run369497905.

Known targeted weight16/17 failures in fast public DQI821 remain open.
The separate repaired DQI/own133/45Q source and proof branches are retained.
All inherited authors, licences and notices remain in the canonical file:
artifacts/leader-recapture-20261114-p210-001/SOURCE_CREDITS.md

## Preserved lineage and licences
# Current4033 release and own continuation

Maoxin123's QCC v27 |4033-Toffoli coded-word chemistry V2/run369523744,
public27.30661, supplies source table3f864a7a and15matched4033AND/pass
loaders in dataset qcc-chemistry-4033-toffoli-loaders V1 (CC0). The5AND/pass
saving, new coded words and source factor are the author's contribution.
https://www.kaggle.com/code/maoxin123/qcc-v27-4033-toffoli-coded-word-chemistry
https://www.kaggle.com/datasets/maoxin123/qcc-chemistry-4033-toffoli-loaders

Our contribution: further fixed-word constrained joint W/H2_I refit with our
data-adaptive spectral-Schur reduced-gradient L-BFGS. Only W/H2_I change
against the source. Standard L-BFGS/Schur methods are not claimed invented.
Source cost 294991455.819054663181; own cost 294984413.836437463760;
extra saving 7041.982617199421.15loaders, words, tree and precision
stay exact. The two blind old/new weight crosses failed original acceptance
and were rejected. No source Python was blindly executed.

All15source loaders received fresh all1220addresses/both endpoints/all32LSB/
all-independent-HMR phase certificates. Our changed weights received
independent exact symmetric-pair physics and two fresh hash-salt native
checks,156160shots, with128loaderQ/14728T/427taskQ. Those local checks are
distinct from the two fresh ORIGINAL full N4 chemistry runs below.

Inverse e46d90c3 and DQI821bf8d1 remain exact V14 bytes. Their original full
200540928 and2x102400 results are explicitly reused from our V14 receipt by
exact2payload+19official SDK hashes; only chemistry is fresh in this run.
The inverse lineage is Syed/Ali Haydar Ozdag and our prior angle continuation,
with Asterios Panoras's credited measured-CZ edit. Known targeted DQI weight16/
17 failures remain open; independent repair/own133/45Q branches are preserved.
No universal decoder, new observed score, silver medal or finaltop10 claim.

Maoxin credits ozertuu's quantum-sim-linalg-cache, prvsiyan refit, Syed,
Lera/marculera, Ahmed Berat Ozer, Atakan Aldemir pi-gauge, manwithacat,
busyaprime and Heliosli. All earlier licence notices below retain their
original authors and scope; they describe historical versions where noted.

## Historical V14 and earlier notices


# Current release: measured-CZ inverse and retained own weights

The one-Toffoli dead-write saving is Asterios Panoras's published V5/run369466340 transformation, reproduced independently from our prior local dcde7078. It replaces op3292 CCX q16 q20 q21 and the later op3403 HMR q21 b61 by HMR q21 b61 plus CZ q16 q20 if b61 at the original CCX position. The intervening program touches neither q21 nor b61. The Kraus identity <m_X|X^(ab)=(-1)^(mab)<m_X| covers dirty/entangled targets, so this is not a claim that correct values alone prove phase. Our guard rejects target/classical-record uses and a missing-CZ negative control. There is no claim that we invented this saving or the identity.
https://www.kaggle.com/code/asteriospanoras/qcc-27-30-public-frontier-free-cz-fix-in-invsq?scriptVersionId=369466340
The regenerated file is byte-exact to their visible full SHA256 e46d90c36d1beb3ce7731a3e0b5c3659b3cda7f5f290b73c6c34513d96c005b6. Their receipt uses Heliosli V52 factor2f0cb894. We retain our independently verified V13 factor dfb563f2, reducing chemistry cost by a further502.827085733 against that source. That earlier weight gain is retained, not a new refit in this release. Maoxin123's15loaders and DQI821 stay exact; prior full notices and the inherited inverse lineage remain below.
Fresh local comparison: both original and new inverse, all3133452inputs x4,25067616native shots, original reference/tolerance/cost unchanged, one private480MiBjob. No classical address rename. This is not the original64-shot check. Here the new inverse runs freshly through the ORIGINAL200540928-shot verifier; unchanged chemistry2x78080/V13 and DQI2x102400/V16->V20->V13 are reused by exact17payload+19official hashes. The fast public DQI still has targeted weight16/17 failures; separate repair/own133/45Q research is preserved.

## Historical V13 notices


# Current V52-factor continuation (14 November2026)

Only W and H2_I change against Heliosli V52/run369455649, factor2f0cb894.
https://www.kaggle.com/code/heliosli/the-dataset-is-public-now-enjoy?scriptVersionId=369455649
Its 15 Maoxin123 V27/version1 loaders, words, tree, fixed shifts, inverse dcde7078 and DQI821bf8d1 are retained exactly. Heliosli credits prvsiyan's Apache2 refit code for the source weights. Our own constrained spectral/Schur reduced-gradient L-BFGS continuation accepted 2475 steps; standard mathematical methods are not claimed invented. Its additional chemistry saving is 502.827085733. Source public Python was not executed.
Current factor dfb563f2881ca4d88cd92385ac16c9edaaed5e765ab56d9b2ace876dab24ddfd. Current local conditional GM 27.297106146192 is not an observed public score. The prior V12 actual score is27.29708 and the observed Heliosli V52 score is27.29709.
Original V20 full inverse200540928 and DQI2x102400 evidence is reused by exact payload+19SDK hashes. Only two original full chemistry checks run freshly here. The public fast DQI still has known targeted weight16/17 failures. The independent repair/own133 and45Q research branches remain preserved. The old C43 findings and preceding V12 release notes are historical. All source notices below retain their authors and terms.

## Historical V12 provenance and upstream notices


# Current4038 release and historical scope

This version continues QCC: Gap-3 Residue Repair and C43 Native Compiler at the user's existing voted URL. Its V11/run366078270 C43/C44 loader and repaired-decoder experiments are historical and remain pinned there. The current15loader family is Maoxin123 V27, 4038AND/pass, not the old C43 family.
New source: Heliosli, The dataset is public now. Enjoy!, V51/run369369959 and QCC circuits live v119_acx_ay3. Maoxin123's V27/version1 supplies the new words/table/loaders; Heliosli's W/H2_I continuation uses prvsiyan's Apache2 refit. Our further joint W/H2_I refit uses our adaptive spectral-chart/Schur constrained reduced-gradient L-BFGS; the mathematical methods are standard, not claimed invented. Only W/H2_I changes relative to this credited source. The source generator was not blindly executed.
https://www.kaggle.com/code/heliosli/the-dataset-is-public-now-enjoy?scriptVersionId=369369959
https://www.kaggle.com/code/maoxin123/qcc-v27-4038-toffoli-coded-word-chemistry
Our inverse phase-slack refit dcde7078 was already present in V20/run369290241 and is now also used by the leader; no second new inverse gain is claimed. Its arithmetic is credited to Ali Haydar Ozdag/Syed Asad Ali and the inherited lineage. Public821DQI is unchanged and still fails known weight16/17 targeted cases; the separate repair/own133 branch remains preserved. Full stock random checks are not a universal decoder proof.
All inherited source notices below keep their original authors and terms. They describe historical files where noted; current18pins, receipts and the text above define this release.

# Sources and credits

- **invsqrt** — the file dcde7078, byte for byte, as shipped in alexchilton's notebook https://www.kaggle.com/code/alexchilton/24-94-lb-verified-three-task-portfolio (version 151);
  its authors and the invsqrt lineage are credited there.

- **dqi** — the 889-qubit file 821bf8d1, byte for byte, as shipped in areebbb's (Areeb Ali) notebook https://www.kaggle.com/code/areebbb/qai-fewer-toffolis-same-qubits-lb-27-11042
  (version 8; Apache-2.0): Syed Asad Ali's (syed3000) v12 DQI decoder from https://www.kaggle.com/code/syed3000/vqcc-own-circuit-portfolio-notebook (Apache-2.0) rebuilt at
  extractor cutoff 18 (Ertuğrul Özer's (ozertuu) cutoff idea, https://www.kaggle.com/code/ozertuu/quantum-ai-27-083-vqcc-dqi-cutoff-17) with areebbb's 241 retained
  products, as credited there; the earlier DQI lineage is credited in those notebooks.

- **dfthcsos** — maoxin123's (8, 143, 44) DF-THC table, its angle words and its 4,038-Toffoli angle
  circuits k = 0-14, byte for byte, from their notebook https://www.kaggle.com/code/maoxin123/qcc-v27-4038-toffoli-coded-word-chemistry (version 1). The table weights
  (W, H2_I) in this version are our update of maoxin123's weights, made with prvsiyan's refit code
  (code/refit_grg.py and code/chemlib.py in their dataset https://www.kaggle.com/datasets/prvsiyan/vqcc-verified-best-of-circuits-1106a, Apache-2.0).
  The chemistry lineage is credited in their notebook and the notebooks it names.
  Lera's NOTICE (Apache-2.0), as carried in her dataset:

  > DF-THC 11.2x: (8, 143, 44) table and loaders
  > Copyright 2026 marculera (Kaggle)
  > 
  > Licensed under the Apache License, Version 2.0 (see LICENSE). The weights and words in submission.npz were trained and
  > rounded by us from the competition's FeMoCo Hamiltonian, with no public weights or tables. The arrays H1_I and
  > Hsym_lower are the hosts' fixed shifts, as published in the starter kit
  > (sohier/verifiable-circuit-compilation-starter-kit). No file here is copied from another dataset.
  > 
  > The build rests on public work, credited below as ideas; no code or data of the people named ships here. Each source
  > keeps its own terms (some Apache-2.0, some "other"). The public code our pipeline adapts is Apache-2.0:
  > ahmedberatozer's group-compression notebook code, and the kernel-relation search in qwertykeypadapple's src/
  > (Apache-2.0 per its NOTICE.md).
  > 
  > The table
  > - Seed: the clustered (8, 143, 45) seed of marculera/dfthc-compact-pipeline, built from the Hamiltonian; its NOTICE
  >   lists the public work it adapts. Everything after the seed is new here.
  > - Exact gauge refinement of the offsets W: adapted from chemistry_refine.py of ahmedberatozer's group-compression
  >   notebook (Apache-2.0), which credits kozykappa's column rotations and anazemcev's effective-norm method.
  > - One-body rows refreshed from the decoded two-body part: the role of mrmeows' refresh_one_body8.py (own code).
  > - Staged progressive rounding: ahmedberatozer (vqcc-v8-components); L-BFGS stages: michaelrustad.
  > - Sign mixing D(w) as the quantity that sets the one-norm: ahmedberatozer (group compression).
  > - Rounding: syed3000's public notes on his own (8, 143, 44) table (vqcc-own-circuit-portfolio); our implementation is
  >   independent.
  > - Joint (w, W) refit at fixed words: phucthaiv02 (qcc-verified-portfolio-df-thc-retraining-study); refit up to the
  >   gates: heliosli, busyaprime; a constrained refit at fixed words developed independently the same week and the
  >   alternating gauge rotations of his refit tool: James Barlow (manwithacat, Hedge Wizardry HW-03); zero-weight active
  >   sets: maoxin123.
  > 
  > The words
  > - Coded low bits, one affine pattern per block of 16 addresses, on bit 0 of every word and in some circuits on bit 1
  >   too: somejoint (qcc-our-chemistry-b143-c60-xor2, Apache-2.0).
  > - Codes on XOR directions of the five words of a batch, at bits 1 and 2: ours.
  > 
  > The loaders
  > - Signed Givens gauge (a word's top bit equals the bit below): kozykappa, Kozykorpesh and Sumit Chongder.
  > - Exact lookup emitter design: mrmeows (qcc-1375-open-circuits). ANF loading of the batch deltas: the banked QROM of
  >   kozykappa, Kozykorpesh and Sumit Chongder (via ahmedberatozer's banked_lab.py). Borrowed top bit: heliosli. Padding
  >   rows as don't-cares: James Barlow (manwithacat, HW-18/19). Five words per circuit: heliosli, lightningv08.
  > - pi-gauge helper encoding (a word's top bit holds a low address monomial): Atakan Aldemir.
  > - Five-block low-monomial plans: syed3000, read from his published circuits; his notes describe exact matroid-parity
  >   pair selection. The parity count here uses Lovasz's rank formula (L. Lovasz, Matroid matching and some applications,
  >   J. Combin. Theory Ser. B 28, 1980).
  > - From gengsr's published loaders (vqcc-25-2268-portfolio, Apache-2.0), read from the circuits: the
  >   four exact word forms (theta, theta + pi, -theta, pi - theta), the low-block partition used here, the product
  >   pattern that lets a loader with five dirty words fit in 128 qubits, and the class count that showed our plans had
  >   room. Our layout program, cache scheduling and planner are our own code.
  > - Kernel-relation search in an earlier loader family: qwertykeypadapple.
  > 
  > The hosts: the official verifier, kickmix and the starter kit.

- **Organizers** — task definitions, verifiers and kickmix (Google Quantum AI / Qualtran, competition data).

# Licence and provenance

Files in this dataset that are our own work are released under the Apache License 2.0
(https://www.apache.org/licenses/LICENSE-2.0). Every other component keeps its upstream terms; CREDITS.md lists each
component's authors and source. In particular, the DQI decoder design comes from jday96314's QuantumAI repository,
which states no licence: only the compiled circuit, as already published in public Kaggle notebook outputs, is included
here, with credit; please contact its author before reusing that code.
