# Observations: DQI failure atlas

`dqi-failure-atlas.csv` is a diagnostic of known weak inputs in SomeJoint-line DQI decoders: one row per DQI input
that made at least one of four such circuits fail, with the failure mechanism and the outcome in each circuit. It is
the data behind ledger row NR-0122 (outcome `observation`) and comes from the work card
`2026-10-30-dqi-chain-grouping-failures` (local engine replay with S-word register dumps and reseed probes; evidence
tier "measured by us").

Circuits (SHA-256 prefix): `73e1b187b288` (yoyobar's public 889-qubit DQI), `5faba4591853` (our 888-qubit edit of it),
`2ed7ccf189f1` and `40fa4ebf25b2` (ours). All four decode with the SomeJoint decoder line.

## Columns

| Column | Meaning |
| --- | --- |
| `salt` | Salt string of the draw (`sweep-0` ... `sweep-47` were run) |
| `salt_anchor` | SHA-256 the salt is anchored on (40fa4ebf), so every circuit sees the same inputs |
| `draw_seed` | `int(sha256(salt_anchor + salt))`, the official verifier's seed formula; pass it as `--seed` |
| `batch`, `slot`, `shot_index` | Where the failing shot sits in that run (`shot_index = 256 * batch + slot`) |
| `k` | Error weight of the shot |
| `mechanism`, `mechanism_detail` | P(g) dropped chain pole in group g; A-jet(g) / A-v(g) chance 24-bit zero into an inverse at a jet / v-inverse of group g; B locator right, values wrong; C value error, other; S structural (k <= 16); M measurement-outcome dependent |
| `error_type` | `value`, `phase` or both (the kind can differ between circuits) |
| `c_<circuit>` | `fail:value`, `fail:phase` or `pass` at the anchored seed; a reseed fail rate where measured |
| `fails_in` | Number of the four circuits that fail the input |
| `group_choice_attributable` | Whether the failure follows a chain-grouping or pole choice |
| `notes` | Context; reseed determinism on 73e1b187 (1,280 reseeds) where probed |

Four inputs (sweep-7, sweep-23, sweep-30, sweep-46) fail in all four circuits; sweep-42 fails in about half of
reseeds on the yoyobar line; sweep-2 fails only where group 5's chain pole is dropped; sweep-20 and sweep-21 are the
yoyobar line's structural k <= 16 failures. Eight further inputs that fail only on the unchained reference
40fa4ebf (chance zeros at jets of groups 4-7, removed by chaining) are not listed.

## Reproducing a row

The official DQI verifier (`verifiers/dqi/verify_submission_dqi.py` of the competition's starter kit) derives its
seed as `int(sha256(circuit_hash + salt))`, with `circuit_hash` the SHA-256 of the circuit's own `.kmb`. A row's input
is therefore reproduced on any circuit by passing the anchored seed explicitly:

```sh
python dqi/verify_submission_dqi.py dqi.kmb --seed <draw_seed>
```

`--salt sweep-7` alone gives the atlas input only when the circuit's own hash is the anchor (40fa4ebf); on any other
circuit it gives a different draw. The failing shot is the one at `batch`, `slot` of that run (default 102,400 shots in
batches of 256). Our local wrapper `scripts/local_verify_reference.py --salt` likewise derives the seed from the
circuit's hash, so it does not reproduce anchored draws; our gate (`scripts/qhdl_surgery.py gate --salts sweep-7
--salt-anchor 40fa4ebf25b2b9c81b16cf47981ef0f5fa2efe0cb7be54f0da83e68fea7d340e`) uses the anchored seed.

## Caveat

Kaggle's hosted verification seeds each draw from the submitted file's SHA-256, so these salts are not what the
leaderboard draws. Each listed input is a 1-in-102,400 shot that a given hosted draw meets rarely; the atlas says
which kinds of input a decoder line is weak on, not what score a file will get. It is a diagnostic, not a score
predictor.

## Credits

The decoder line is SomeJoint's (Agniv Banerjee). Circuit `73e1b187b288` is yoyobar's public DQI notebook output
(Apache-2.0). The classification, traces and reseed probes are ours.
