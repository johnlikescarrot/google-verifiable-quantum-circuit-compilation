# VQCC dqi 61c8348d: two public patch sets merged, the cheaper closing at all 49 sites

One file, `dqi.kmb`, for the `dqi` task of Google Quantum AI's Verifiable Quantum Circuit Compilation competition,
with the tools that built it, and a later file four Toffoli-likes lower.

| | |
|---|---|
| sha256 | `61c8348d6e85bb0259c4b89f14be9a2834c77bf8a680cf79959bf5e1089cf5de` |
| qubits | 890 |
| Toffoli-likes, static | 367,993 |
| cost, draws with no failed shot | 346,413,287,873 to 346,413,466,696 (x0.99794 of the public `66b4f18b`, 347,128,304,011) |
| cost, draws that lose one shot | about 348,004,400,000 |
| public leaderboard, entered 2026-11-16 | 28.14703, with the public invsqrt `0af21cb8` and dfthcsos `703843d3` (the same set with the public dqi `66b4f18b` computes to 28.12770 by the score's formula) |
| a later file, not entered | `dqi_575b043f.kmb.xz`: 367,989 static Toffoli-likes; 346,409,762,293 and 346,409,819,618 on two draws, both clean |

Costs are from the competition's own verifier, unchanged, 102,400 shots a draw.

## Files

| file | what it is |
|---|---|
| `dqi.kmb` | the entered file |
| `dqi_575b043f.kmb.xz` | the later file: `dqi.kmb` with four more products held on idle wires, each proven before it was taken (xz-compressed) |
| `dqi_d54d3387.kmb.xz`, `dqi_66b4f18b.kmb.xz` | the two public inputs, unchanged, xz-compressed, so the rebuild needs nothing else. Each is its author's file (boristown; Balram Srinivasan), from the notebooks named below |
| `dqi_ccc2ab84.kmb.xz` | boristown's public file before his 37 product-cache chains were applied, unchanged, xz-compressed: the chains are proven on it |
| `vqcc_ir.py` | reads and writes `.kmb` as numpy arrays (no simulator needed) |
| `vqcc_stream_diff.py` | aligns two circuits of one lineage instruction by instruction; splices the regions that differ; carries a patch to sites of the same type |
| `vqcc_measure_out.py` | finds products computed twice by a symbol on every wire, and holds one on an idle wire (a measured uncomputation) |
| `vqcc_pair_window.py` | for a given pair of gates: whether they compute one product, by value from random contents and exactly (a window prover), whether the helper wire is clean, and the rewrite of the proven ones |
| `vqcc_bitsim.py` | a bit-parallel basis-state simulator of `.kmb` circuits (used by the prover's by-value read and its planted cases) |
| `chains_37_on_ccc2ab84.json`, `pairs_4_on_61c8348d.json` | the pairs the prover is run on: `[i, j, a, b, t, w]`, the two gates' positions, the first gate's controls and target, the helper wire |
| `chains_37_proofs.jsonl` | the prover's result for each of the 37 chains |
| `LICENSE`, `NOTICE` | Apache-2.0, and the original builder's notice |

The notebook `grantprater/vqcc-dqi-merged-patches-closings-at-all-49` rebuilds `dqi.kmb` from the two inputs with these
tools, checks the hash, runs the competition's verifier, shows how a lost shot is traced to the decoder line, builds
the later file, and proves the 37 inherited chains.
Questions and follow-ups: the discussion thread
https://www.kaggle.com/competitions/google-verifiable-quantum-circuit-compilation/discussion/759760

## Using the tools on your own files

They need only numpy and read any `.kmb`. Lay them out as the package they were written in (the notebook does
this): `tools/qc/__init__.py` and `tools/qc/passes/__init__.py` empty, `vqcc_ir.py` as `tools/qc/ir.py`,
`vqcc_bitsim.py` as `tools/qc/bitsim.py`, `vqcc_measure_out.py` as `tools/qc/passes/measure_out.py`,
`vqcc_stream_diff.py` as `tools/analysis/ir/stream_diff.py`, `vqcc_pair_window.py` as
`tools/analysis/dqi/pair_window.py`. Then:

```
# what differs between two files of one lineage, region by region (Toffoli-likes on each side)
python tools/analysis/ir/stream_diff.py A.kmb B.kmb --list 20
# A with B's patches of one signature taken in (TA Toffoli-likes in A against TB in B)
python tools/analysis/ir/stream_diff.py A.kmb B.kmb --splice OUT.kmb --from-b TA,TB
# the patch A -> B carried to every site of C with the old stretch's op types, on that site's own wires
python tools/analysis/ir/stream_diff.py A.kmb B.kmb --transplant C.kmb OUT.kmb --from-b TA,TB
# products computed twice with a wire free between them: count, then rewrite
python tools/qc/passes/measure_out.py count IN.kmb --retain
python tools/qc/passes/measure_out.py IN.kmb OUT.kmb --retain
# CCX gates that need no Toffoli at all (the target already holds the product, or a copy does)
python tools/qc/passes/measure_out.py free IN.kmb OUT.kmb
# is a given pair of gates one product? by value from random contents; exactly; the helper wires; the rewrite
python tools/analysis/dqi/pair_window.py IN.kmb --assign PAIRS.json
python tools/analysis/dqi/pair_window.py IN.kmb --assign PAIRS.json --prove
python tools/analysis/dqi/pair_window.py IN.kmb --assign PAIRS.json --wires
python tools/analysis/dqi/pair_window.py IN.kmb --assign PAIRS.json --prove --apply OUT.kmb
```

A splice or a transplant is a candidate, never a result: its check is the verifier, on several salts, and a replay
of any lost shot. The other subcommands named in `vqcc_measure_out.py` (`plant`, `products`, `bisect`) call modules
that are not in this dataset.

## The window prover

`vqcc_measure_out.py` pairs unconditioned gates only. The 37 inherited chains and the pairs of the later file sit
inside condition blocks, so `vqcc_pair_window.py` reads a given pair directly. It executes the span between the two
gates on forms: a wire holds an XOR of atoms (the wires as they stand at the first gate, the constant, one atom per
product), each with a coefficient that is a Boolean function of the span's classical bits, kept as a decision
diagram. A CX, X or SWAP under a condition `k` writes `k` times what it would write; a measured wire is reset and its
outcome is a fresh variable. Only the instructions that can reach the two controls are executed, and the diagrams
are compacted to their live nodes. A pair is proven when both controls at the second gate hold exactly the forms
they held at the first, for every value of every classical bit. The helper wire is clean when its last touch is a
measurement that runs whenever the first gate does, or one inside another block with the wire clean before it.
The prover's planted cases run with `--plant`.

## What is open

1. 14 more Toffoli-likes in each closing (686 in all) wait for a second helper wire that is idle between the two
   computations of the closing's 15-AND product, or for an order that brings the two computations together.
2. The line's lost shots have a register word at zero when a step of the forward extractor begins; a step that
   already holds a subfield norm could test it there.
3. A finder for pairs inside a condition block: the prover checks a pair it is given, and nothing here searches for
   them. The public files found 37 and 6.
4. A proof, or a counterexample, for the measured flag uncomputations.
5. The same diff works on any two public files with one parent, on any of the three tasks: a new patch set can be
   merged into the best file instead of replacing it.

## It is a derived work

Lineage, the original builder first:

1. **Syed Asad Ali** (Kaggle `syed3000`): the original builder of the 889/890-qubit DQI decoder line. This file
   descends from his v13 circuit (`46446af1`, dataset `syed3000/vqcc-own-circuit-portfolio`, Apache-2.0). His NOTICE
   is carried in `NOTICE`, as it requires.
2. **Hayato Hikawa** (`hayatohikawa`, `qcc-c8-milestone-portfolio`) and **Akmal Xodarev** (`busyaprime`, the
   product-chain caching idea), as credited in the public packages this file is built from.
3. **boristown** (notebook `boristown/qcc-gap-3-residue-repair-and-c43-native-compiler`): control merging, cached
   controlled swaps, measured flag uncomputations and 37 product-cache chains, as in his public file `d54d3387`
   (and `ccc2ab84` before the chains).
4. **Balram Srinivasan** (`balramsrinivasan`, notebook `vqcc-28-10-gf24-closings-in-syed-v13-dqi`, Apache-2.0): the
   cheaper GF(2^24) closing gadget, which keeps the 12-bit norm and inverts it through GF(2^6); public file
   `66b4f18b`.
5. **leotang09** (notebook `leotang09/vqcc-t7421-submission`): an earlier version's public file `f425ea20` held the
   two double sites that the later file takes.

## What this file changes (grantprater, working with Claude; 2026-11-16)

- **The two public patch sets merged.** `d54d3387` and `66b4f18b` are both patches of one parent. Aligned instruction
  by instruction, the 41 closings are 41 separate stretches, apart from every other difference, so they were taken
  from `66b4f18b` into `d54d3387` with their new classical bits renumbered.
- **The cheaper closing carried to the 8 closings an exact matcher does not match.** Those 8 are the same gadget with
  one block of 67 instructions inserted after the norm is built (a phase on a zero test of the norm under a classical
  bit), and with their helper wires placed differently, so no single wire map covers the whole old gadget. One map
  does hold over the stretches the old and new gadgets share (the two operand words and the norm). The patch was
  written at each site on that map, with the 24 wires measured at the gadget's start taken in their own order and the
  remaining helpers placed on the idle ones among them. 152 Toffoli-likes fewer.
- **49 measured uncomputations.** Each closing computes one 15-AND product twice, 1,659 instructions apart, with one
  clean wire idle between. One of the 15 is held on that wire: `CCX(a,b,w) CX(w,t) ... CX(w,t') HMR(w) CZ(a,b) if m`.
  49 Toffoli-likes fewer.

The later file (2026-11-17) adds four products at two sites: two products each made twice 19,903 instructions apart,
held on wires 880 and 889. Each pair is proven by the window prover, and each wire is clean at the first gate and
untouched over the span.

## Checks

- The competition's verifier passes on `dqi.kmb` at the default salt and at eight fresh salts. Six of those nine
  draws lose one shot each. The leaderboard's own draw (a secret salt) scored 28.14703, which is the score of a draw
  with no lost shot.
- Each of those six inputs also fails, on every one of 512 replays, on the file as it stood before the closing was
  carried to the 8 sites. The one checked on `66b4f18b` fails there too; the two checked on the organizers' reference
  decoder decode there. We read them as the 890 line's own input classes.
- Over 39 draws of files of this line that evening we counted 13 lost shots: about 0.33 a draw, +0.15% of cost in
  expectation.
- On errors of one exact weight, 256 each: every error of weight 1 and of weights 3 to 16 is lost; none of 256 is
  lost at any weight from 17 to 35. The verifier's own law puts 1.6e-7 of its shots at weight 16 or below.
- The later file passes at the default salt and at one fresh salt, with no lost shot on either.

## What is proven, and what is not

- **The 37 inherited product-cache chains are proven** by the window prover on `ccc2ab84` (`chains_37_proofs.jsonl`):
  for every value of every classical bit, the controls at a chain's second gate hold the forms they held at its
  first, and each helper wire is clean and untouched over the span. The first version of this dataset called them
  equal on samples only.
- **The 49 pairs added in `dqi.kmb` are exact** by a symbolic check (each wire carries a symbol of the function it
  holds; the two gates of a pair have equal symbols on both controls), and the 4 of the later file by the window
  prover.
- **The measured flag uncomputations inherited from the public files are equal on samples only.** They rest on an
  identity of the field's arithmetic that the prover's forms do not see.
- The prover shows the product and the wire. That the rewrite itself is right inside a condition block is the
  measure-out identity under that block's condition, checked by the verifier's draws.

## License

Apache-2.0 (`LICENSE`). Keep `NOTICE` with any redistribution, and name Syed Asad Ali as the original builder before
later contributors.
