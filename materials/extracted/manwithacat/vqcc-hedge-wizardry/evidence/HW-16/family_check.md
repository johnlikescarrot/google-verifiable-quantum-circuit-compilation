# Chemistry family check

Probes: `chemistry-parts-probes`; parts: `vqcc-public-circuits-dataset-2026-10-28/stage/parts`; reference for each family: the whole ledger. Status: OK = no flags; NOTE = a change that limits how parts can be mixed; BREAK = the family (or a part in it) cannot work as shipped.

```
dfthcsos                                        loader-only      on T00  lambda 47.184697 (+0.000092)  T 15427 (-32)  cost 3.108211e+08 (-0.207% vs 9c5a7fe7f702)  OK    flags: -
```

## Details

### dfthcsos (, ): loader-only on T00, OK
- slots: new [0, 1, 2, 3]; reused from 0ed964465654 [4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14]
- weights: npz seen before; lambda_eff of this npz on T00: 47.184697

## Flags

- **VERIFY_FAIL** (BREAK): the official verifier rejects the family as shipped
- **CHAIN_BREAK** (BREAK): a loader was built to start from a different word block than the previous slot leaves; it would load garbage or fail the clean-up checks
- **UNKNOWN_PART** (NOTE): an angle file is not in the ledger and was not simulated, so its words are unknown
- **NEW_WORD_TABLE** (NOTE): at least one word block differs from every earlier table: the angles themselves changed, not just a loader or the weights
- **MIXED_TABLES** (NOTE): word blocks come from two or more earlier tables and no single table matches
- **LAYOUT_MISMATCH** (BREAK|NOTE): BREAK: slots use different selection/word qubit numbering (the verifier binds all to circuit 0); NOTE: a numbering not seen before with this table, so its loaders cannot be mixed with the table's earlier loaders
- **TREE_MISMATCH** (NOTE): the npz's Givens tree differs from the tree(s) earlier families used with this word table; the same integers then mean different rotations
- **WEIGHTS_FAIL_ON_TABLE** (BREAK|NOTE): the npz fails the accuracy gates on the table it builds on: BREAK if that is the family's own table, NOTE if the weights only fit new words
- **NPZ_WORDS_DIFFER** (NOTE): the npz's stored angle_words are not the words the circuits load (the verifier uses the loaded words; the npz copy is stale or from another table)
