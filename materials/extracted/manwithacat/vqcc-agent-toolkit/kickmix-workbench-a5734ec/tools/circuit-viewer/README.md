# Circuit viewer

An in-browser viewer that runs a kickmix circuit for one basis-state input and shows what happens:
qubit values over every operation, stages, Toffoli-class gates, measurement-based clean-ups, branches
skipped, qubit occupancy and lifetimes, and the phase building up to its target. It ships with four
invsqrt circuits from the Google Quantum AI Verifiable Quantum Circuit Compilation competition, chosen with the
"Circuit" selector, and can load any `.kmx` circuit you give it:

- `321aff836362` (default, 46 qubits): the current best public invsqrt circuit, by Syed Asad Ali, working with a team of
  AI agents, from the Kaggle notebook
  [*vqcc-own-circuit-portfolio-notebook*](https://www.kaggle.com/code/syed3000/vqcc-own-circuit-portfolio-notebook)
  (version 12) and dataset [*vqcc-own-circuit-portfolio*](https://www.kaggle.com/datasets/syed3000/vqcc-own-circuit-portfolio)
  (version 12), Apache-2.0; `.kmb` SHA-256 `321aff83636214196daa9cbc9dcc9c5e12a155bcff8d9989e98b8cee40935177`.
  34,789 ops, 1,599 Toffoli-class gates, many of them in measurement-conditioned blocks (about 1,512 Toffoli-class gates run per input on average in the
  300-input sample; 1,511.57 in the official run). Our local run of the official invsqrt verifier passes it on all
  3,133,452 inputs: cost 80,162.73, 46 qubits, 1,511.57 mean Toffolis, worst error 0.97358 of tolerance at x = 54,566
  (the viewer's error curve, recomputed for every x with kickmix, gives the same worst input). Its 24 stages are the
  circuit generator's own cut list; the four divider sub-stages are approximate (see "Stage names" on the page). The
  qubit groups come from the generator's own register-to-wire map (x, the exponent flags, the square-root bits v, the residual h, and the first table's coefficient D and metadata H); because registers move between wires, each stage note lists the generator's owner map at the end of that stage.
- `67482db6c538` (62 qubits, `?circuit=67482db6c538`): the previous default and earlier public frontier. yoyobar's Kaggle notebook
  [*LB 22.99 | invsqrt 101 - 62 qubits*](https://www.kaggle.com/code/yoyobar/lb-22-99-invsqrt-101-62-qubits) (version 8) published the first public
  62-qubit invsqrt circuit, `a568bc793481`; this file combines yoyobar's own candidate with Ahmed Berat Özer's
  patch from `6dbb98b34c3b`, which removes one controlled swap's AND. It is built on busyaprime's `9a8627`, on
  mrmeows' 63-qubit design. 47,248 ops, 1,497 Toffoli-class gates, many of them in measurement-conditioned
  blocks (1,327.5 run per input on average). Our local run of the official invsqrt verifier passes it on all
  3,133,452 inputs: cost 100,692.58, 62 qubits, 1,327.48 mean Toffolis, worst error 0.99932 of tolerance at x = 161.
- `9a8627c8…` (63 qubits, `?circuit=9a8627`): busyaprime's build, which is mrmeows' design with two regions
  re-synthesised by busyaprime, the coefficient lookup (186 → 172 AND gates) and window S1 in the front decoder
  (30 → 25). 45,576 ops, 1,397 Toffoli-class gates (1,329.5 run per input on average). The official invsqrt
  verifier passes it on all 3,133,452 inputs, worst error 0.99932 of tolerance at x = 161.
- `0766a111…` (63 qubits, `?circuit=0766a111`): mrmeows' earlier file, 46,610 ops and 1,416 Toffoli-class gates.

Hosted copy: https://manwithacat.github.io/kickmix-macos/viewer/

## Run locally

The page fetches its data files, so serve the folder rather than opening `index.html` directly:

```sh
cd tools/circuit-viewer
python -m http.server 8000      # then open http://localhost:8000
```

Everything runs in your browser; a circuit you load is never uploaded anywhere.

To view your own circuit, convert it to text first (needs kickmix):

```sh
python kmb_to_kmx.py my_circuit.kmb    # writes my_circuit.kmx
```

then use "Load your own .kmx" on the page. Uploaded circuits get equal-width slices instead of named
stages. Circuits much larger than invsqrt (about 50,000 ops) will be slow in this gate-level browser view.

## Large-circuit workbench (agent-first)

Agents: read the fork's [`AGENTS.md`](../../AGENTS.md) first. One launcher covers every verb:
`tools/circuit-viewer/workbench <verb>`, run from the fork root. It uses the fork's `.venv`
(NumPy) automatically, or the interpreter in `WORKBENCH_PYTHON`. `workbench --help` lists every verb
by question; `workbench <verb> --help` gives its flags. The older `bilinear-*` launchers are aliases for
the matching `workbench bilinear-*` verbs, and the bare `bilinear_*.py` scripts remain as standalone entry
points for staged benchmark packages that copy them.

Every verb prints one JSON object on stdout. A successful summary carries a short `next` list of commands
that work on its output. A bad input (wrong modulus, missing file, bad range, unknown verb) prints
`{"error": ..., "hint": ...}` and exits non-zero, never a Python traceback. Report files are never
overwritten.

`summarize` indexes a `.kmb` file without expanding its operations to text or running public source code.
It produces bounded CLI answers and a machine-readable JSON report with stable half-open operation ranges,
nested tag paths, resource counts, source attribution, and SHA-256. For example:

```sh
tools/circuit-viewer/workbench summarize circuit.kmb --out report.json --context context.json \
  --author 'Circuit author' --source 'https://www.kaggle.com/code/author/notebook' \
  --version 1 --licence Apache-2.0
tools/circuit-viewer/workbench query report.json --depth 0 --sort toffoli
tools/circuit-viewer/workbench query report.json --match '^scan/' --group path
tools/circuit-viewer/workbench boundary report.json reverse_entry
tools/circuit-viewer/workbench cut circuit.kmb 3 --radius 4
tools/circuit-viewer/workbench compare older.json newer.json --out diff.json
tools/circuit-viewer/workbench query diff.json --sort toffoli --limit 10
tools/circuit-viewer/workbench trace-diff pinned-trace-manifest.json --out trace.json
tools/circuit-viewer/workbench trace-query trace.json --cut reverse_entry --seed 777
tools/circuit-viewer/workbench trace-plan trace.json host.json donor.json \
  --cohort fixed_weight --seed 777
tools/circuit-viewer/workbench prefix 9094.kmb 42582636 \
  --out diagnostic-prefix.kmb
tools/circuit-viewer/workbench sample-dqi 9094.kmb diagnostic-prefix.kmb inputs.npz \
  --seeds 777 778 --engine-package /path/to/compatible/engine-package --out diagnostic-dump.npz
tools/circuit-viewer/workbench state-map pinned-trace-manifest.json \
  --cut scan_exit --out coordinate-screen.json
tools/circuit-viewer/workbench state-map-query coordinate-screen.json --word 6
tools/circuit-viewer/workbench state-map-compare before-map.json before-manifest.json \
  after-map.json after-manifest.json --out map-change.json
tools/circuit-viewer/workbench stage-contract pinned-trace-manifest.json \
  scan-entry.json scan-exit.json --out scan-contract.json
tools/circuit-viewer/workbench wire-transport 9094.kmb static.json --out transport.json
tools/circuit-viewer/workbench transport-compare host-transport.json \
  donor-transport.json coordinate-screen.json --out transport-check.json
tools/circuit-viewer/workbench bilinear-cert gf16.kmb \
  --a a --b b --target t --modulus 0x13 --out multiplier-certificate.json
tools/circuit-viewer/workbench bilinear-project multiplier-certificate.json \
  --output-mask 0x1 --out scalar-projection.json
```

Never print a large report: the frontier DQI report is about 2.8 MB. Use `query`, which is bounded.
Query `--depth` is tag nesting: 0 selects top-level stages (`unextract`, `scan`, ...), 1 their children,
and so on; omit it to search every level. `--match` is a case-insensitive regular expression on the
region id (`path#occurrence`). `--group path` sums every instance of a tag path into one row with an
`instances` count, so the 8,050 `scan/gf_iadd` instances of the frontier DQI become one row. A query that
matches nothing reports the depths present and a hint. Circuits without INFO_TAGs (the invsqrt frontier)
have no regions: `summarize` says so and suggests `cut` instead.

The `query` command returns at most 20 regions by default (maximum 100); its `matched` count shows what was
omitted. `cut` prints op addresses and operands around one position. `compare` subtracts static stage counts;
it does not measure per-shot cost or certify an interface. Open `workbench.html` and select a report or diff
for a searchable visual table. This page reads only the selected JSON and never loads the huge circuit.

The report's `conditional_toffoli` includes gates under a `PUSH_CONDITION` stack as well as `_IF` gates.
All reports are static evidence; use the official verifier for correctness and scored cost. Region ids use
tag path plus occurrence number, so compare only circuits with compatible tag layouts.
Optional context JSON can pin a circuit SHA and supply `regions` keyed by tag path or region id; these
annotations travel with query results and are marked as contextual notes rather than computed counts.
It can also carry `boundaries` keyed by name with an operation index, evidence tier, source card and a
bounded state/phase summary. The `boundary` verb returns these imported findings; it does not run the
simulator or promote a sampled observation to proof. The report viewer exposes them as buttons.

`trace-diff` is the semantic companion to the static index. A pinned manifest names the input metadata,
sampled host/donor cut dumps, their circuit hashes, cut operation indices, seeds, and SHA-256 checksums.
The verb compares syndrome words by input cohort and weight, identifies the first divergent cut, checks
scratch cleanliness and basis-state seed stability, and gives small witnesses. It **consumes** dumps from
a separate sampler; it does not generate them or assert full circuit equivalence. Intermediate raw phase
differences are reported with an explicit warning because measurement records can differ. `trace-query`
returns a bounded view of one cut and seed. `workbench.html` can open this trace report too.
`trace-plan` locates the interval between the last sampled cohort match and first mismatch, then suggests
aligned top-level tag cuts near its midpoint for a separately registered follow-up sampler. It only
plans a diagnostic and does not assume those cuts have equal quantum or phase states. If raw differences
resolve at a later cut, the tool reports `raw_state_nonmonotonic` and refuses further bisection: the two
circuits may use different temporary representations. The trace also reports cohort-specific differing
syndrome words and the GF(2) rank of their sampled XOR columns; rank is descriptive, not an adapter cost.
Use `prefix` to write an unchanged diagnostic KMB prefix at a depth-zero cut, then `sample-dqi` with a
compatible `kickmix_engine` package to generate a trace dump from fixed DQI inputs and seeds. The source,
prefix, input and engine hashes are recorded. This samples only a prefix and is never a verifier pass.
The sampler currently expects exactly 256 shots with 70 12-bit syndrome words and 4095 12-bit mask words;
the engine package must expose `compile_kmb`, `run_batches` and `kickmix_engine.dqi.pack_rows`.
Inspect `sample-dqi --help` and the output metadata before adding a dump to a SHA-pinned trace manifest.

`state-map` tests one narrow canonicalization model on a pinned cut: each varying donor syndrome bit equals
one host syndrome bit, optionally complemented. It fits on even-weight fixed fixtures and evaluates the
frozen choice separately on odd-weight, natural and known-failure holdouts. It refuses missing hashes and
seed-dependent syndrome basis states. `state-map-query` returns only one 12-bit donor word, including its
candidate host bits and holdout errors. The report viewer groups the mapping by word. A fit on sampled
states is a diagnostic hint; it is not an algebraic identity or a valid splice contract. Constant fit bits
are excluded because they cannot identify a coordinate.
`state-map-compare` checks that both reports use the same SHA-pinned inputs and metadata, then compares
complete 12-bit word matches on their regular-input holdouts. It reports added, removed and changed mappings;
it does not infer that raw syndrome differences are monotonic between cuts.

`stage-contract` checks two sampled cuts of **one** circuit. It validates the dump hashes, fixed inputs,
engine identity and seeds, requires the exit dump to be pinned by the trace manifest, and counts full-qubit
and syndrome mismatches by cohort. Raw phase differences are descriptive only. Use it to test whether a
stage preserves basis state on the fixed cohort; a sampled match does not prove an algebraic identity or
phase compatibility.

`wire-transport` is a deliberately restricted static screen: it follows unconditional SWAP opcodes through
synthesis and convert and reports which original S qubits occupy each final S register. It ignores value
changes, conditional CSWAPs, phase and measurement. `transport-compare` says `no_testable_words` with an
unavailable agreement count when no complete word origin survives; this is a coverage limit, not evidence
against a sampled coordinate map.

`bilinear-cert` recovers a multiplication tensor directly from KMB gate bytes, ignoring all INFO_TAG labels.
Give it three equal-width qubit registers by name, or half-open ranges such as `--a 0:4 --b 4:8
--target 8:12`, and the binary polynomial modulus. Without register flags it uses KMB registers named
`a`, `b`, `t`. With `--challenge manifest.json --id gf16-06` it reads the modulus, any explicit
`basis_products`, the register layout (a row's `registers`, else the benchmark contract: `a`, `b`, `t`
contiguous) and the KMB itself from the bilinear benchmark manifest, so nothing needs guessing:

```sh
tools/circuit-viewer/workbench bilinear-cert --challenge challenge/manifest.json --id gf16-06 \
  --out challenge-cert.json --tensor-out field-tensor.json
```

`--tensor-out` writes the certified target as `{width, modulus, basis_products}`, the input that
`bilinear-structure`, `bilinear-isotopy`, `bilinear-carrier` and `bilinear-transport` take. Every bilinear
verb accepts `--modulus`, `--tensor-json` and `--challenge/--id` with the same meaning; the tensor-only
verbs synthesise the standard field tensor from `--modulus` when no tensor file is given. It follows affine wire forms and each CCX product
through CX/SWAP, reports the input parity masks and final output mask of every product, and checks all
input-bit-pair products against independent shift-and-reduce multiplication. It also requires the final
linear map to restore both operands and an arbitrary dirty target. Its `physical_gates` excludes INFO_TAGs.
The command fails closed on conditions, measurements, phases, ancilla, affine or nonlinear CCX controls,
nonidentity linear outputs and tensor mismatches. A passing report proves this **restricted bilinear
component contract**, with no qubit-basis phases because only permutation gates are accepted. It does not
prove the product count is optimal: `decomposition_length` counts the circuit's CCX terms, while
`bilinear_rank_upper_bound` merges repeated input-parity pairs and cancels zero outputs; neither is a
lower-bound proof, and `lower_bound_proved` is false. A multiplier certificate also does not establish that the
component is useful at a particular DQI site. The field
polynomial should be independently checked for irreducibility when field semantics are required.

`bilinear-project` takes a validated certificate and one nonzero parity mask on the target word. It
identifies the existing CCX products that affect that scalar output, computes its full GF(2) coefficient
matrix, and constructs a verified rank factorization. Matrix rank is the **exact bilinear minimum for
that single output bit or parity**, unlike the full multi-output tensor's upper bound. Its factors can
drive a new scalar circuit, but the report does not prove that a real caller needs only this output or
that the scalar circuit improves DQI's scored `Q²T`.

For an explicitly transformed bilinear target, `bilinear-cert --tensor-json target.json`
checks the row-major `basis_products` table instead of standard field multiplication.
The Python `analyze` API accepts the same table as `expected_basis_products`.
This remains a restricted exact tensor contract; the table must be pinned as
part of the benchmark input.
`workbench bilinear-isotopy target.json --out witness.json` (formerly `bilinear_basis_explorer.py`) recovers a verified
field-isotopy witness `F(a,b)=H(A(a)*B(b))` when one exists. It exhaustively
checks every input pair for widths up to eight. For widths nine through twelve,
it checks every input basis pair, which is exact for bilinear maps, and labels
that verification mode in the report. It does not emit a rank-one decomposition
or KMB candidate.
`bilinear-transport` applies that witness to a certified standard-field
multiplication core, synthesizes an ancilla-free KMB, and byte-certifies it
against the explicit target tensor:

```sh
tools/circuit-viewer/workbench bilinear-isotopy target.json --out witness.json
tools/circuit-viewer/workbench bilinear-transport target.json --core core.kmb \
  --candidate-out transported.kmb --out transport-report.json
```

The report retains the witness, transported terms, source hashes, and gate
counts. It requires an invertible field isotope and a core for the target's
modulus; it does not solve general non-field tensors.

`bilinear-mechanisms` exposes exact same-parity compression opportunities. It
groups rank-one terms by a common left or right input parity, factors the
remaining input-to-output binary matrix at GF(2) rank, and reports each
term-saving replacement with source indices and masks. With `--candidate-out`,
it repeatedly takes the largest saving, synthesizes a KMB, and byte-certifies
the result against the pinned tensor:

```sh
tools/circuit-viewer/workbench bilinear-mechanisms transported.kmb --modulus 0x13 \
  --tensor-json target.json --out mechanisms.json
```

The report retains the initial alternatives and exact move history for an
agent to inspect. The greedy choice is a search heuristic, not a minimum-rank
proof; a smaller term count can also increase CX cost.

`bilinear-corner` finds a complementary exact three-term pattern: two terms
share a left parity, two share a right parity, and the pivot output mask is
the XOR of the two arm masks. It lists every initial move with source indices
and replacement terms, then applies the first strict saving repeatedly. The
optional KMB is checked against the explicit tensor after synthesis:

```sh
tools/circuit-viewer/workbench bilinear-corner gf16.kmb --modulus 0x13 \
  --out corners.json --candidate-out reduced.kmb
tools/circuit-viewer/workbench bilinear-corner --challenge challenge/manifest.json --id gf16-06 \
  --out challenge-corners.json
```

This mechanism was identified in a private agent benchmark on two fresh
six-bit tensors. It is a local exact rewrite; the report makes no optimality
or competition-score claim.

`bilinear-structure` reads an explicit tensor JSON (or, with `--modulus` alone, the standard field
tensor) and reports the exact
rank of every nonzero left and right multiplication map, its rank histogram,
small minimum-rank witnesses with kernel and image bases, the number of
nonzero annihilating input pairs, the three tensor flattening ranks, and
cross-products and common annihilators of rank-one input directions:

```sh
tools/circuit-viewer/workbench bilinear-structure target.json --out structure.json
tools/circuit-viewer/workbench bilinear-structure --modulus 0x13 --out field-structure.json
```

This gives an agent a bounded way to distinguish a division-like field
product from a tensor with zero divisors or low-rank operand directions.
The report describes invariants and witnesses; it does not recover a hidden
formula or a rank-one decomposition.
When a small set of rank-one directions complements a common annihilator,
`split_witness` additionally checks whether the interaction block and
remaining core occupy independent output spaces. It includes exact basis
products for each block and explicit zero-mixed-product checks. This is a
verified coordinate split, not an algorithm for the core.

`bilinear-carrier` reports and applies an exact carrier-extension identity.
It finds a pivot and compensating term with one shared input parity, plus
one or two carrier terms on the XOR of their other input parities whose
output masks XOR to the pivot's output. Extending the carriers' shared-side
input masks and changing the compensator's output mask removes the pivot.
Both input-axis orientations are searched. Every move is checked against
the full tensor, and `--candidate-out` emits a byte-certified KMB:

```sh
tools/circuit-viewer/workbench bilinear-carrier reduced.kmb --tensor-json field-tensor.json \
  --out carriers.json
tools/circuit-viewer/workbench bilinear-carrier gf16.kmb --modulus 0x13 --out field-carriers.json
```

The report lists source indices, replacement terms and each exact move.
This is a local rewrite heuristic, not a tensor-rank lower bound.

`bilinear-sieve` reduces a directory of candidate KMBs in two stages:

```sh
tools/circuit-viewer/workbench bilinear-sieve scan --manifest challenge/manifest.json \
  --id gf16-06 --pool candidates/ --review-size 6 --out scan/
# Give scan/review_packet.json to an agent. Its decisions JSON contains one
# {"id": ..., "disposition": "keep|discard|needs_evidence", "reason": ...}
# per review candidate.
tools/circuit-viewer/workbench bilinear-sieve finalize --audit scan/audit.json \
  --packet scan/review_packet.json --decisions decisions.json \
  --max-shortlist 4 --out shortlist/
```

The scan checks KMB bytes against the challenge tensor, quarantines invalid
files in its audit, collapses repeated normalized term sets and keeps distinct
best-count decompositions in a bounded review packet. Finalization verifies
the agent's decisions and source hashes, copies the selected KMBs and always
retains the best exact CCX candidate. It does not call a model or infer an
algebraic derivation from successful equivalence. The caller can supply any
agent reviewer through the JSON handoff and inspect the full audit when needed.

`workbench bilinear-synth` (also the standalone `bilinear_synth.py`) accepts a JSON list of rank-one terms, each with
`a_mask`, `b_mask` and `output_mask`, plus `width` and `modulus`. Optional
`basis_products` selects an explicit transformed target. It checks the
complete field multiplication tensor, then writes an ancilla-free KMB using
temporary CX parities around each CCX. For example:

```sh
tools/circuit-viewer/workbench bilinear-synth multiplier-certificate.json --out candidate.kmb
tools/circuit-viewer/workbench bilinear-cert candidate.kmb --modulus 0x13 --out candidate-cert.json
```

The input may also be a `bilinear-cert` JSON report, since it contains the
same fields; `--modulus` supplies one when the terms file lacks it. The synthesizer refuses a tensor mismatch and will not overwrite
an existing output. It does not find decompositions or minimize CX counts;
the agent must supply a valid multi-output term list. Its tensor precheck is
not a byte certificate: run `bilinear-cert` on the written KMB.

## Playhead and snapshot

Play runs the playhead through the circuit and Pause stops it where it is; Play again resumes from there, and only
Stop goes back to the start. Move it with the scrubber under the width profile, the buttons, or the keys:
<kbd>Space</kbd> play or pause, <kbd>←</kbd>/<kbd>→</kbd> one op, <kbd>Shift</kbd>+<kbd>←</kbd>/<kbd>→</kbd> the
previous or next Toffoli, <kbd>[</kbd>/<kbd>]</kbd> stage boundaries, <kbd>M</kbd> the next measurement (HMR). The
address bar keeps the stop point, so `?circuit=9a8627&op=14000&x=161` opens exactly there (`seed` and `kick=0` too).

While paused, the "At the playhead" panel shows the state after that op has run: the gate (type, operands,
condition; its wires are marked in the raster while paused), width now and its peaks, cost so far and still to come, the phase
against the target, register values with the bits the gate changed, wires that are live but idle for the next
1,000 ops, and the ledger at that cut (open values, open phase debts, the trial-balance line, the longest-held
value). The tracer keeps a checkpoint every 1,000 ops, so stepping backwards replays at most 1,000 ops.

**Phase without kickback.** The phase track jumps by half a turn mid-circuit, and sweeping x makes the coefficient
lookup's phase flash. That is measurement kickback: an HMR that reads 1 on a qubit holding 1 adds half a turn, and a
later Z or CZ conditioned on that reading pays it back. The toggle replays the same x with every HMR outcome forced
to 0: no kickback, no fix-ups, the same final phase (checked on x = 1, 161 and the maximum for all four circuits).
The band along the bottom of the phase track counts open phase debts, darker where they actually kicked back for
this x.

"Copy snapshot JSON" copies the panel as one JSON object, and `python render.py snapshot ops.json --op N --x X`
gives the same object headlessly (schema in [RENDER.md](RENDER.md#snapshot)); a test runs the viewer's code under
Node and checks the two agree.

## Zoom, pan and highlighted qubits

The diagram (stage ribbon, gate tracks, qubit raster and occupancy, and the phase track, all on one op axis) zooms
and pans on its own, without zooming the page:

- **Zoom**: pinch on a touch screen or trackpad, <kbd>Ctrl</kbd>/<kbd>⌘</kbd> + scroll (zooms at the cursor), the
  − and + buttons, or the keys <kbd>+</kbd> and <kbd>−</kbd>; <kbd>0</kbd> or "Whole circuit" goes back to the whole
  circuit. Clicking a stage band (or a stage-table row) zooms to that stage.
- **Pan**: drag, scroll sideways, <kbd>Shift</kbd> + scroll, or a plain scroll while zoomed in (it hands back to the
  page at either end of the circuit). The overview strip above the ribbon shows the whole circuit with the visible
  window boxed: drag the box, click to centre it, or focus the strip and use the arrow keys, Page Up/Down, Home, End.
- One-finger vertical swipes over the diagram still scroll the page (`touch-action: pan-y`), so the diagram cannot
  trap the page on a tablet; horizontal drags and pinches go to the diagram.
- Every zoom level is redrawn from the trace, not scaled: the tracer runs once per x, seed and outcome mode and keeps
  the state after every op (bit-packed, about 0.4 MB for invsqrt), so zooming and panning only re-bin the ops in the
  window. Zoomed in to about 5 pixels per op or more, each gate gets a glyph across its wires: dots on controls (and
  on Z-type gates), a ring on an X target, crosses on swapped wires, a square for R/HMR, a diamond for a rotation;
  red for Toffoli-class, gold for measurement-based, grey when its condition skipped it. The deepest zoom is about
  24 pixels per op.
- Play runs over the whole circuit, or over a picked stage, at a speed set by the visible span (one window every
  32 ÷ speed seconds), so the trace moves at the same screen speed at every zoom. Where the window goes is the
  follow mode (below). Stepping or jumping out of a picked stage moves into the next stage. The scrubber covers the
  visible window.
- The address bar keeps the window: `&view=18000-18400`.

"Taller lanes" doubles the lane height, which makes lanes easier to tap and glyphs easier to read.

**Highlighting qubits.** Click or tap a qubit's lane to pin a highlight on it, and click again to clear it; or type
its number into "Highlight qubit". Up to four qubits can be pinned (a fifth drops the oldest), each with its own
outline colour and its name at the left edge of its lane, in both themes. Each pinned qubit has a chip that removes
it. The address bar keeps them (`&hl=14,51`), and the "At the playhead" panel lists each one's value after the op at
the playhead, its lifetime at that op (`render.py width` semantics), and its last and next touch.

**Why the gate outlines no longer flash.** While playing, the playhead moves through hundreds of ops per second,
so the current gate's wires changed on every frame and the outlines flickered without telling you anything. The
outlines are now drawn only when paused or stepping, where they are steady and mark one gate. To follow particular
wires while playing, highlight them: those outlines do not change from frame to frame.

## Following the playhead

Zoomed in, the playhead follows DAW conventions. The "Follow" buttons beside the repeat modes pick the mode, and the
address bar keeps it (`&follow=p` or `&follow=off`; continuous is the default and is left out):

- **Continuous** (default): the playhead stays 30% of the way across and the trace slides under it every frame.
  Near op 0 and the last op the window stops and the playhead moves instead, so the view never runs past either end.
  30% rather than the centre because ops after the playhead are drawn faded but still show their gate glyphs, so
  the wider right-hand side is look-ahead at what is about to run, as in Pro Tools' and Logic's continuous scroll;
  centring halves that look-ahead and puts the most recent history in the middle of the reading direction.
- **Page**: the window stays put until the playhead reaches the right edge, then turns a page, starting 5% of the
  span (at least one op) before the playhead so it does not sit on the edge. Playing backwards (Back and forth)
  turns pages the other way.
- **Off**: the window never moves; the playhead can leave it.

Panning or zooming by hand while playing (drag, scroll, pinch, the overview strip) suspends following: the Follow
button is no longer pressed, gets a gold outline and says "suspended". The Follow button or <kbd>F</kbd> turns
following back on (or off again) and the view catches up at once; pressing Play, or picking a mode, also re-engages
it. The − and + buttons and keys zoom about the playhead, so they do not suspend. While paused, a step, jump or scrub
in continuous mode re-places the window the same way, but only when the op is off-screen or within 10% of an edge,
so single steps do not jitter the view; page mode turns a page only when the op leaves the window. With the whole
circuit visible, or a stage picked, the follow modes do nothing. With no playhead placed yet, Play starts at the left
of the view.

The window's left edge moves in whole device pixels, so the sliding trace stays crisp. Continuous follow redraws the
visible range every frame from the stored trace; on the 47,248-op circuit in Chrome on an Apple-silicon Mac (734 px
diagram) it ran at 94–99 fps at the glyph zooms (5.8 and 24 px per op, 3–4 ms of script per frame), matching the
display rate, so no canvas blitting was needed. Zoomed out to about 12 ops per pixel it ran at about 54 fps, the same
as play on the previous version with a still window: the cost there is drawing, not following. The precision curve,
which does not change during play, is no longer redrawn on every frame.

The zoom maths, gestures, follow modes, highlight state and URL round-trips are in `view.js` and tested under Node
(`tests/viewer/view.test.js`), including a check that re-binning the stored trace gives exactly the columns that a
fresh tracer pass gave before. The pinch and drag tests feed simulated pointer positions to the gesture reducer;
real multi-touch was not tried on a tablet, and the follow modes were checked in desktop Chrome only (not Safari).

## Headless pictures and GIFs: `render.py`

For figures you can post or put in a notebook, `render.py` renders the same kind of views from `.kmb` files on
the command line, with no browser: live-qubit width profiles with stage-by-stage zoom GIFs, a stage-aligned diff
of two circuits, one-shot traces, a cost dashboard and a bookkeeping ledger. It prints a short JSON summary for agents.
See [RENDER.md](RENDER.md); examples are in [`examples/`](examples/).

```sh
python render.py width a.kmb b.kmb      # PNG + GIF in ./render-out
```

## What it is, and is not

- A viewer, not a verifier. The official verifiers decide correctness and cost.
- The tracer (`tracer.js`) follows one computational-basis trajectory with measurement outcomes from a
  seeded generator, and keeps the phase exactly in units of 2^-128 turn. On mrmeows' invsqrt circuit it
  matched kickmix exactly: all qubits, classical bits and the phase on 2,299 inputs, including
  outcome-matched replays.
- On busyaprime's 9a8627 circuit the same `tracer.js`, run under Node, matched kickmix exactly on 2,299
  inputs (x = 1..4, 161, 221, the maximum 3,133,452 and its neighbours, powers of two and their
  neighbours, a 1,000-point grid and random x): final qubits and phase on a free run with each side's own
  measurement outcomes, and all 63 qubits, all 8,288 classical bits and the phase on a replay with every
  HMR outcome copied from kickmix. 0 mismatches. A deliberately perturbed rotation angle and an altered
  outcome were both caught. The same check on 0766a111 also gave 0 mismatches. (`run()` now also returns the
  classical bits, for this comparison.)
- On the 46-qubit 321aff836362 circuit the browser tracer's final phase (top 64 bits) equals kickmix's, and every
  scratch qubit and x are restored, on 308 inputs (x = 1, 2, 161, the maximum and its neighbour, 2^21, the worst-error
  inputs and 300 random ones; `data_tools/crosscheck_phase.js`, 0 mismatches). The full all-qubit and classical-bit
  comparison with outcome-matched replays was not re-run for this circuit.
- On the 62-qubit 67482db6c538 circuit the same check, with the same 2,299 inputs, gave 0 mismatches: final
  qubits and phase on a free run, and all 62 qubits, all 30,001 classical bits and the phase on an outcome-matched
  replay. A perturbed rotation angle (1,145 phase mismatches) and one flipped HMR outcome (1 classical-bit
  mismatch) were both caught. `tracer.js` itself is unchanged; `ops.json` now states `n_qubits` and `n_bits`.
- `tracer.js` now keeps its machine state in an object (`start`, `exec`, `clone`) so `snapshot.js` can checkpoint
  and replay it; `run()` is built on the same step. On all three circuits it gives results identical to the
  previous `tracer.js` (qubits, classical bits, phase, Toffolis and per-op states) on 2,376 runs: 132 inputs
  including x = 1, 161 and the maximum, three seeds, free and outcome-overridden. That is how the kickmix match
  above carries over; the kickmix comparison itself was not re-run.
- `kmx.js` parses `.kmx` text exactly (Z_POW exponents as exact decimals); on the invsqrt circuit it
  reproduces the reference op list op for op.

## Data files

| File | What it is |
|---|---|
| `snapshot.js` | the playhead state machine, the static analysis (lifetimes, liabilities) and the snapshot object |
| `view.js` | the zoom window, pointer gestures (drag, pinch), follow modes, highlighted qubits, and the per-op trace the diagram is binned from |
| `ops.json` | the 46-qubit invsqrt circuit (kmb SHA-256 `321aff83…40935177`) as a compact op list, with `n_qubits` and `n_bits` |
| `stages.json` | the 24 stages of Syed Asad Ali's generator cut list (op ranges from its stage map; the four divider sub-stages are approximate and tagged `inferred`), with static and mean-executed Toffoli counts per stage, and two qubit groups (`x_reg`, `scratch`) |
| `errcurve.json` | error ÷ tolerance for all 3,133,452 inputs, computed with kickmix (two seeds, identical for every x), binned; worst 0.97358 of tolerance at x = 54,566 |
| `livepeak.json` | qubits holding 1, maximum over a 3,000-input stratified sample, and per-qubit lifetime envelopes: at most 23 of the 24 scratch qubits hold a 1 at any instant |
| `circuits/67482db6c538/` | the same four files for the 62-qubit 67482db6c538 circuit (the previous default; it was the top-level set before 12 Nov 2026) |
| `circuits/9a8627/` | the same four files for busyaprime's 9a8627 circuit |
| `circuits/0766a111/` | the same four files for mrmeows' 0766a111 circuit |
| `data_tools/` | the scripts that produced the 46-qubit data: `build_stages_in.py` (stage skeleton from a cuts file), `build_ops.js` (`.kmx` to `ops.json`), `build_errcurve.py` (kickmix, all x), `build_live.js` (`livepeak.json` and stage Toffoli counts, from `tracer.js`), `crosscheck_phase.js` (tracer versus kickmix phase). Order: `kmb_to_kmx.py`, `build_ops.js`, `build_stages_in.py`, `build_errcurve.py`, `build_live.js`, `crosscheck_phase.js` |

## Credits

Circuits: the 46-qubit `321aff836362` by Syed Asad Ali, working with a team of AI agents (Kaggle notebook
[*vqcc-own-circuit-portfolio-notebook*](https://www.kaggle.com/code/syed3000/vqcc-own-circuit-portfolio-notebook),
version 12, and dataset [*vqcc-own-circuit-portfolio*](https://www.kaggle.com/datasets/syed3000/vqcc-own-circuit-portfolio),
version 12, Apache-2.0); the 62-qubit `67482db6c538`, which combines yoyobar's own candidate with Ahmed Berat Özer's patch
(from `6dbb98b34c3b`); yoyobar published the first public 62-qubit invsqrt circuit, `a568bc793481`, in the
Kaggle notebook [*LB 22.99 | invsqrt 101 - 62 qubits*](https://www.kaggle.com/code/yoyobar/lb-22-99-invsqrt-101-62-qubits) (version 8). It is built on
busyaprime's 9a8627 build (Kaggle notebook
[LB 22.72431 | 22x Cheaper Than Google's Circuits](https://www.kaggle.com/code/busyaprime/lb-22-72431-22x-cheaper-than-google-s-circuits),
version 10, Apache-2.0), with the re-synthesised coefficient lookup and window S1 by busyaprime, on
mrmeows' hybrid invsqrt design (public Kaggle dataset `mrmeows/qcc-1375-open-circuits`, Apache-2.0),
which is itself on the public line of busyaprime, Phuc Thai, Dmitrii Gluzdov and marsyas. Simulator and
verifier: Google Quantum AI's kickmix (Qualtran, Apache-2.0). Viewer written with AI assistance (Claude)
under the repository owner's direction; the playhead and snapshot (`snapshot.js`, `render.py snapshot`) were
written the same way, from the owner's plan, as were the zoom, pan and qubit highlighting (`view.js`) and the follow modes, from the owner's feedback.
