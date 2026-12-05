# Our DQI contribution: readout-window transplant `245527f68413`

**What.** Atakan Aldemir's DQI `bb4287e7` (*QCC: Shared Products and Controlled Refits*) sits on the `cd71c482` line of
the team *i want to run gemma 9b*. That line never received two decoder regions that the older `e9f54be3` line
(Atakan Aldemir, *QCC: Terminal Readout and Phase Folds*; kept in Heliosli's `9fcda0c1`) already had:
**controlled-swap readout windows**. A window is 12 `CSWAP c a b` whose two outputs are both X-measured right after;
each pair can be replaced by `CX a b; HMR a -> m1; CZ c b if m1; HMR b -> m2; BIT_INVERT m1 if m2` (same phase, same
classical record, no Toffoli). Four windows (two regions, each computed and uncomputed): **48 fewer Toffolis per shot**.

**Recipe.**
1. export bb4287e7, cd71c482 and 9fcda0c1 to kmx with kickmix
2. number the decoder regions by INFO_TAG order; map cd71c482 region i to bb4287e7 by difflib.SequenceMatcher over the INFO_TAG lines
3. for regions i = 673 and 16783 of cd71c482: assert the bb4287e7 region equals the cd71c482 region and that the 9fcda0c1 region introduces no new classical bits
4. write bb4287e7 with those two regions replaced by the 9fcda0c1 regions; kmx -> kmb with kickmix

The file is **metadata only** here (DQI circuits are hundreds of MB as text), like every DQI file of the atlas:
rebuild it with the recipe from the three public files, or take `dqi.kmb` from the output of version 1 of the
notebook below.

**Gain (official verifier, default salt, 102,400 shots).** mean Toffoli 394,116.88 against
394,165.16 for `bb4287e7`, same 892 qubits. The decoder line keeps its inherited
rare failures (about 6e-6 per shot): this run drew 1 value error, so its score
375,276,585,155.13 carries repetition factor 1.1967; at zero failed shots the cost is
about 0.012 % below `bb4287e7`.

**First public:** [LB 25.367 | Verified Portfolio + DQI Readout Fix](https://www.kaggle.com/code/asteriospanoras/lb-25-367-verified-portfolio-dqi-readout-fix) version 1 (output of 2026-11-11 UTC), leaderboard 25.36727. sha256 `245527f68413ab80119c7808704465b20dc662644901dd72d2c261d72ae0a040`.
Credits: Atakan Aldemir, the team *i want to run gemma 9b* (`b4dc000c`, `cd71c482`), Heliosli (`9fcda0c1`), and the decoder
line they credit (Syed Asad Ali, SomeJoint, jday96314, Kirill Tymchishin and others).
