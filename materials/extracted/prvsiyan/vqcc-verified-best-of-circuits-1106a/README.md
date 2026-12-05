## Eighteenth version: the cutoff-18 retained DQI and a further chemistry refit

`alt_v24/dqi821bf8d157c0_areebbb/dqi.kmb` is the DQI file of version 8 of Areeb Ali's notebook `qai-fewer-toffolis-same-qubits-lb-27-11042`: Syed Asad Ali's v12 decoder at extractor cutoff 18 with 241 retained products. Their official verifier run gives 0 value and 0 phase errors in 102,400 shots and mean Toffoli 382,600.38 on 889 qubits, so with no failed shot the cost is 360,209,905,486.

`alt_v24/chem94bef71195a0_prvsiyan/dfthcsos/` holds maoxin123's 15 loaders (byte-identical, CC0) and `submission.npz` (`94bef71195a0`): his coded-word table with weights from our refit, continued from Heliosli's update `842b2638` of his weights. Official chemistry verifier, empty salt, local Docker run (linux/amd64): 296,009,560.78 (Heliosli's npz 296,010,292.91, ours of the seventeenth version 296,010,654.33); lambda_eff 46.91600037; error_1 19.9999800 mHa, error_2 19.9999970 mHa, E_gap 3.9148980030 Ha.

The invsqrt file `alt_v21/inv321aff836362_syed3000/invsqrt.kmb` is unchanged. Expected score 27.11060 (geometric mean of the no-failure costs, 27.1105958), against the public top of 27.11057.

## Seventeenth version: maoxin123's coded-word chemistry with our refit

`alt_v23/chemf90d6c660bce_prvsiyan/dfthcsos/` holds maoxin123's 15 loaders (4,057 Toffolis per pass, byte-identical to his dataset `maoxin123/qcc-chemistry-4057-toffoli-loaders`, CC0) and `submission.npz` (`f90d6c660bce`): his coded-word table `6b52ae43` with `W` and `H2_I` replaced by our refit (`code/refit_grg.py`). Official chemistry verifier, empty salt, local Docker run (linux/amd64): 296,010,654.33 against 296,015,250.20 for his npz with the same loaders; lambda_eff 46.91617369 against 46.91690212; error_1 19.999980 mHa, error_2 19.999980 mHa, E_gap 3.9148980200 Ha. T is 14,776 and Q is 427.

The invsqrt (`alt_v21/inv321aff836362_syed3000/`) and DQI (`alt_v22/dqic60beda89448_areebbb/`) files are unchanged. Expected score 27.10809 (geometric mean of the no-failure costs), 0.00014 above the badge 27.10795 of maoxin123's notebook `qcc-v25-coded-word-chemistry`, which ships the same invsqrt and DQI bytes.

## Sixteenth version: the cutoff-17 retained DQI and a longer chemistry refit

`alt_v22/dqic60beda89448_areebbb/dqi.kmb` is the DQI file of version 7 of Areeb Ali's notebook `qai-fewer-toffolis-same-qubits-lb-27-08903`: Syed Asad Ali's v12 decoder rebuilt from his source with Ertugrul Ozer's extractor cutoff 17 (byte-identical to Ozer's `cc0d7d25`), then 241 products per shot kept in idle scratch qubits. Their official verifier run gives 0 value and 0 phase errors in 102,400 shots and mean Toffoli 382,705.22 on 889 qubits, so with no failed shot the cost is 360,308,609,486.

`alt_v22/chem478617095819_prvsiyan/dfthcsos/` holds Syed Asad Ali's 15 loaders (byte-identical, as in the fifteenth version) and `submission.npz` (`478617095819`): our refit, 3,000 steps further than `935e14393b23`. Official chemistry verifier, empty salt, local Docker run (linux/amd64): 296,598,542.94 (fifteenth version 296,599,922.32; Syed Asad Ali's npz 296,635,967.59); lambda_eff 46.90142949; error_1 19.999980 mHa, error_2 19.999980 mHa, E_gap 3.9148980200 Ha.

The invsqrt file `alt_v21/inv321aff836362_syed3000/invsqrt.kmb` is unchanged. Expected score 27.09016 (geometric mean of the no-failure costs), 0.00114 above the badge 27.08903 of Areeb Ali's notebook, which ships the same invsqrt and DQI bytes.

Licences: all members are Apache-2.0 by their sources (Syed Asad Ali's dataset, and the notebook pages of Ertugrul Ozer and Areeb Ali). The DQI file `0958baa6e532` of the fifteenth version is not in this version; it remains in the fifteenth.

## Fifteenth version: Syed Asad Ali's v12 circuits, Areeb Ali's retained DQI, and our chemistry refit

`alt_v21/inv321aff836362_syed3000/invsqrt.kmb` is the 46-qubit invsqrt file of Syed Asad Ali's dataset `syed3000/vqcc-own-circuit-portfolio` (v12). Official verifier (Areeb Ali's run of the same bytes): 80,162.73, 1,511.57 Toffoli, 33 rotations, PASS.

`alt_v21/dqi0958baa6e532_areebbb/dqi.kmb` is the DQI file of Areeb Ali's notebook `qai-fewer-toffolis-same-qubits-lb-27-08407`: Syed Asad Ali's v12 decoder with 241 products per shot kept in idle scratch qubits between their two uses. Their official verifier run gives 0 value and 0 phase errors in 102,400 shots and mean Toffoli 382,915.19 on 889 qubits, so with no failed shot the cost is 360,506,288,135.

`alt_v21/chem935e14393b23_prvsiyan/dfthcsos/` holds Syed Asad Ali's 15 loaders (4,074 Toffolis per pass, byte-identical) and `submission.npz` (`935e14393b23`): his v12 npz with `W` and `H2_I` replaced by our refit (`code/refit_grg.py`). Official chemistry verifier, empty salt, local Docker run (linux/amd64): 296,599,922.32 against 296,635,967.59 for his npz with the same loaders; lambda_eff 46.90164762 against 46.90734749; error_1 19.999980 mHa, error_2 19.999980 mHa, E_gap 3.9148980200 Ha. The npz and its loaders are one unit.

Expected score 27.08517 (geometric mean of the no-failure costs), 0.00110 above the badge 27.08407 of Areeb Ali's notebook, which ships the same invsqrt and DQI bytes.

Licences: all members of this version are Apache-2.0 by their sources (Syed Asad Ali's dataset and Areeb Ali's notebook page). Syed Asad Ali's NOTICE is reproduced in `alt_v21/NOTICE_syed3000.txt`. Credits and licences are per file in `MANIFEST.json`.

The credit-only DQI file `alt_v20/dqieae396baf0fa_atakanaldemir/dqi.kmb` is not in this version; it remains in the fourteenth. `alt_v18/` and `alt_v20/inv9c708f7b9abc_asteriospanoras/` stay as study files. `code/` adds `inv_sim2.py` (the invsqrt simulator with controlled swaps) and `lp_extra.py` (the angle programme with candidate extra rotations).

## Fourteenth version: invsqrt 9c708f7b9abc (asteriospanoras splice) and DQI eae396baf0fa (Atakan Aldemir)

`alt_v20/inv9c708f7b9abc_asteriospanoras/invsqrt.kmb` is the 62-qubit invsqrt file of asteriospanoras's notebook `lb-25-367-verified-portfolio-dqi-readout-fix`: a splice of WCao24's and Thomas Gamet's public circuits and manwithacat's join, 3 Toffolis fewer than `6c6a734d`. Official verifier (their run): 93,555.26, 1,213.87 Toffoli, PASS.

`alt_v20/dqieae396baf0fa_atakanaldemir/dqi.kmb` is the DQI file of Atakan Aldemir's notebook `quantum-circuits-iso-gap-dqi-h5`, with the readout-window transplant of asteriospanoras. Their official verifier run gives 0 value and 0 phase errors in 102,400 shots and mean Toffoli 394,089.44, so with no failed shot the cost is 373,534,939,341. Credit only for the circuit file.

Expected score 25.39570 (geometric mean of the no-failure costs), the same as the badge of asteriospanoras's notebook: a tie on the same bytes.

The chemistry unit is the same bytes as in the thirteenth version.

## Thirteenth version: DQI 245527f6 (asteriospanoras readout fix on bb4287e7)

`alt_v19/dqi245527f6_asteriospanoras/dqi.kmb` is the DQI file of asteriospanoras's notebook `lb-25-367-verified-portfolio-dqi-readout-fix`: Atakan Aldemir's `bb4287e77eb6` with two readout regions replaced by their versions in Heliosli's `9fcda0c1aeb3`, which removes 48 controlled swaps, so 48 Toffolis per shot. We rebuilt the bytes from the three public source files with that notebook's code and the SHA-256 equals the one in its receipt. Official verifier at an empty salt (their Kaggle run): 1 value error in 102,400 shots, cost 375,276,585,155; with no failed shot the cost is 373,560,952,958. The public split draws its own shots, and that notebook's badge 25.36727 equals its no-failure geometric mean, so the public draw of these bytes is clean.

`alt_v19/study_dqib72b87a7_prvsiyan/dqi.kmb` is a study file that the notebook archive does not use: our own rewrite of the same 48 swaps (`code/cswap_rw.c`), found independently on the same day. A paired run of `bb4287e7` and this file on the same 4,096 verifier-sampled shots gives no error in either and exactly 48.0 fewer mean Toffolis (`code/dqi_pair.py`); the official verifier at an empty salt gives 373,561,182,829 with no failed shot. Its public draw is unknown.

The invsqrt file and the chemistry unit are the same bytes as in the twelfth version.

## Twelfth version: public frontier members of 2026-11-11 with our chemistry refit f21b8a87

This version holds the three members of the v18 notebook. `alt_v18/inv6c6a_manwithacat/invsqrt.kmb` is manwithacat's HW-25 join `6c6a734dbcb6` (93,863.36). `alt_v18/dqibb42_atakanaldemir/dqi.kmb` is Atakan Aldemir's `bb4287e77eb6` (373,606,711,684 at an empty salt, no failed shot). `alt_v18/chem_f21b8a87_prvsiyan/dfthcsos/` holds the 15 ANGLE loaders of maoxin123 (4,097 Toffolis per pass, byte-identical to his output) and our `submission.npz` (`f21b8a8725c3`). The npz and its loaders are one unit. The npz is our refit of `W` and `H2_I` on the same factor, tree and angle words as the public table `8afd4c679f8c`.

Official chemistry verifier, empty salt, local Docker run (linux/amd64) on 2026-11-11: 297,557,548.71, against 297,558,526.59 for `8afd4c679f8c` with the same loaders. Metrics: error_1 19.999980 mHa, error_2 19.999980 mHa, E_gap 3.9148980200 Ha, lambda_eff 46.90738328. The three gates are held 2e-8 Ha inside their bounds, the same margins as `8afd4c679f8c`.

Credits and licences are per file in `MANIFEST.json`. The DQI circuit file is credit only.

## Eleventh version: our chemistry refit ff5e05ee

The eleventh version adds `alt_v17/chem_ff5e05ee_prvsiyan/dfthcsos/`: `submission.npz` (`ff5e05ee6b68`) with the 15 angle loaders, which are byte-identical to those in `alt_v16/`. The npz is our refit of the weights `W` and the offsets `H2_I`, started from Atakan Aldemir's version 5 npz `c615d7c79325`; the factor `U`, the tree, the angle words and the loaders are unchanged. The npz and its loaders are one unit. The invsqrt and DQI files are the same bytes as before.

Official chemistry verifier, empty salt, local Docker run (linux/amd64) on 2026-11-11: `ff5e05ee6b68` with these loaders 298,961,236.04, against 298,998,656.77 for `c615d7c79325`. Its metrics: error_1 19.999980 mHa, error_2 19.999997 mHa, E_gap 3.9148980030 Ha, Lambda 282.977099, lambda_eff 46.90763834. All three accuracy gates are active and the margins are thin.

`code/` holds the tools that made it (Apache-2.0): `refit_grg.py` minimises lambda_eff over `W` and `H2_I` on the surface error_2 = bound, E_gap = floor, error_1 = bound, with the weights split in non-negative parts so the L1 terms are linear, an L-BFGS direction projected on the tangent space of the active constraints, and a Newton step back to the surface for every trial point. `inv_sim.py` and `inv_lp.py` check the rotation angles of the invsqrt circuit: the 41 angles of `a15b0d73f720` are already optimal for the smallest margin (3.1766e-12 against 3.1765e-12 turns), so the invsqrt file is unchanged. Credits and licences are per file in `MANIFEST.json`.

## Tenth version: chemistry c615d7c7 from Atakan Aldemir version 5

The tenth version adds `alt_v16/chem_c615d7c7_atakanaldemir/dfthcsos/`: `submission.npz` (`c615d7c79325`, Atakan Aldemir's version 5 refit of the weights and two-body offsets) with the 15 angle loaders, which are byte-identical to those in `alt_v15/`. The npz and its loaders are one unit. The invsqrt and DQI files are the same bytes as in the earlier versions and are copied here because the notebook PLAN names them. Earlier chemistry units and study files are not in this version; they remain in the earlier versions.

Official chemistry verifier, empty salt, Atakan Aldemir's run of 2026-11-10: `c615d7c79325` with these loaders 298,998,656.77, against 299,000,291.48 for `711da0147936`. Credits and licences are per file in `MANIFEST.json`.

## Ninth version: chemistry 711da014 with the same loaders

The ninth version adds `alt_v15/chem711d_atakanaldemir/dfthcsos/`: `submission.npz` (`711da0147936`, Atakan Aldemir's V4 fixed-weight refit of `H2_I` on ozertuu's V98 seed) with the 15 angle loaders that are byte-identical to those in `alt_v14/chem10d0_ozertuu/dfthcsos/`. The npz and its loaders are one unit.

Official chemistry verifier, empty salt, measured earlier on this dataset's local run: `711da0147936` with these loaders 299,000,291.48, against 299,008,823.77 for `10d0ab8efa0a`. Top-level `invsqrt.kmb` and `dqi.kmb` and the `dfthcsos/` folder and `alt_p*` study files are not in this version because the notebook PLAN does not name them; they remain in the earlier versions. Credits and licences are per file in `MANIFEST.json`.

## Seventh version: chemistry loaders beside the npz

The seventh version adds `alt_v13/chem91d0_maoxin123/dfthcsos/`: the 15 angle loaders and `submission.npz` (`91d0ad2554e0`) exactly as they sit in maoxin123's submission of `maoxin123/lb-25-283-combined-invsqrt-refit-chem`. The npz and its loaders are one unit. The earlier `dfthcsos/` folder holds 15 loaders that differ from these at angle circuits 0 to 3; with `91d0ad2554e0` they measure 299,654,467 at an empty salt, which is worse. Every earlier file stays where it was.

Official chemistry verifier, empty salt, local Docker run on 2026-11-10: `91d0ad2554e0` with these loaders 299,454,243.65; with the earlier `dfthcsos/` loaders 299,654,467.13, which is the value version 33 of the notebook measured on Kaggle. Credits and licences are per file in `MANIFEST.json`.

# VQCC Verified Best-of Circuits 1106a

Loose circuit files for the three benchmarks of the Google Quantum AI verifiable quantum circuit compilation competition, one file per benchmark (chemistry is 15 loaders plus one npz, which are a single unit). `MANIFEST.json` lists the SHA-256, size, source, licence and credits of every file. None of the circuits is ours: they are other authors' public work, selected and re-verified with the official verifiers by the notebook `prvsiyan/verifier-guided-quantum-circuit-optimization` (versions 30 and 31).

## Sixth version: members of the sixth-version notebook

The sixth version adds the files in `alt_v12/`. Each file is the public bytes of the notebook named in its row, with its SHA-256 in `MANIFEST.json`. The earlier files stay where they were.

| Benchmark | File | Source notebook | Official-verifier cost, empty salt | Role |
|---|---|---|---:|---|
| invsqrt, 62 qubits | `alt_v12/inv26eb_heliosli/invsqrt.kmb` (`26ebf39df3b1`) | gengsr, `gengsr/lb-25-2268-shifter-46-own-chemistry-loaders` | 94,537.59 | primary |
| invsqrt, 62 qubits | `alt_v12/inva15b_maoxin123/invsqrt.kmb` (`a15b0d73f720`) | maoxin123, `maoxin123/lb-25-283-combined-invsqrt-refit-chem` | 93,925.35 | study file |
| DQI, 892 qubits | `alt_v12/dqi368d_heliosli/dqi.kmb` (`368d2d1cd0c5`) | Heliosli, `heliosli/the-dataset-is-public-now-enjoy` | about 374,687 million (ratio 65.2265 in its run) | primary |
| DQI, 892 qubits | `alt_v12/dqie9f5_maoxin123/dqi.kmb` (`e9f54be304cb`) | maoxin123, `maoxin123/lb-25-283-combined-invsqrt-refit-chem` | 374,686,873,086.94 | study file |
| chemistry, 427 qubits | `alt_v12/chem91d0_maoxin123/dfthcsos/submission.npz` (`91d0ad2554e0`) | maoxin123 | 299,454,243.65 | primary |
| chemistry, 427 qubits | `alt_v12/chem4c5c_heliosli/dfthcsos/submission.npz` (`4c5cdb5c0289`) | Heliosli | 299,494,288.12 | fallback |

The 15 chemistry loaders in `dfthcsos/` are unchanged and go with either npz. The DQI costs of Heliosli and maoxin123 are the values printed by those authors' runs, not re-run here.

Credits and licence scopes for each row are in `MANIFEST.json`. Code in the notebooks is Apache-2.0 on their pages (gengsr, maoxin123 and Heliosli, read 2026-11-10). The DQI circuits are credit only, as in the sections below.

## Members (default plan)

| Benchmark | File | Source | Official-verifier cost, empty salt |
|---|---|---|---:|
| invsqrt, 62 qubits | `invsqrt.kmb` (`c17971aff984`) | yoyobar, `yoyobar/lb-22-99-invsqrt-101-62-qubits`, version 33 | 97,746.8955 |
| DQI, 892 qubits, study file, scored 24.87098 on the board | `dqi.kmb` (`7b6cbb92a797`) | Atakan Aldemir, `atakanaldemir/qcc-17-product-dqi-reuse-at-892-qubits`, on Syed Asad Ali's `1ab3ac53` | 374,755,600,650.83 (0 value and 0 phase errors in 102,400 shots) |
| chemistry, 427 qubits | `dfthcsos/angle_k_0..14.kmb`, `dfthcsos/submission.npz` (`a71c16647eee`) | Syed Asad Ali's version-9 loaders with Heliosli's version-14 weights | 299,671,051.2157 |

Geometric mean of the three improvements over the competition reference, measured on Kaggle CPU with an empty salt: 24.94126. This is a local number, not a leaderboard score. The DQI cost depends on the salt; one failed shot adds about 0.46 percent.

`alt_p1/dqi.kmb` (`b4bbf86d504e`) is an alternate DQI file (daifanhao, four exact chains on `1ab3ac53`). It is not used by the default plan and can be removed without affecting it.

## Credits and licence scopes

* **invsqrt.** yoyobar's 62-qubit conditional phase fusion on Syed Asad Ali's version-5 file; lineage mrmeows (team selenium), busyaprime (Akmal Xodarev), yoyobar, with SomeJoint (Agniv Banerjee), Kirill Tymchishin, Ehan Mallick, Leo Tang and others named in those notebooks. Notebook code is Apache-2.0 as stated by yoyobar and Syed Asad Ali. The circuit bytes keep their upstream terms and are not relicensed here.
* **DQI decoder. Credit only. Not Apache-2.0.** The decoder design comes from jday96314's QuantumAI repository, which states no licence according to the notices of Heliosli and daifanhao (we could not check the repository ourselves), and no author in the chain has relicensed it. The compiled circuit is re-hosted here with credit, as already published in public Kaggle notebook outputs. Please contact the author of the design before reusing its code. Credits: Atakan Aldemir (17-route retained-product rewrite; his scanner and emitter are Apache-2.0 as stated by their author), Syed Asad Ali (decoder `1ab3ac53`), SomeJoint (narrow return), Ali Haydar Ozdag (flag-carry idea), Khattar and Gidney (2024), busyaprime and yoyobar (product caching), Alex Chilton, Leo Tang, mrmeows, manwithacat (James Barlow), daifanhao (four-chain integration, alternate file).
* **Chemistry.** Syed Asad Ali's 8 x 143 x 44 table and version-9 loader compiler (14,966 Toffolis) on Lera (marculera)'s DF-THC pipeline, Ahmed Berat Ozer's progressive rounding and the pi-gauge and helper lineage of Atakan Aldemir. Weights: Isabe11aM00re, then maoxin123 (chained refits with manwithacat's `dfthc_refit` 1.7.0), then Heliosli (version 14); the first public refit at fixed words was Heliosli's. Apache-2.0 as stated in the source notebooks of Syed Asad Ali, maoxin123 and Heliosli, and in the pipeline notice of Lera. The 15 loaders and the npz are one unit.
* **Organisers.** Google Quantum AI and Qualtran for the task, the verifiers and kickmix, which keep their own terms.

The dataset licence is "Other" because the scopes differ per file, as above. SHA-256 values are in `MANIFEST.json`.


## What the notebook uses

The notebook uses `alt_p4/dqi.kmb` with `alt_p3/invsqrt.kmb`, `alt_p3/dfthcsos/submission.npz` and the 15 loaders in `dfthcsos/`.

* `alt_p4/dqi.kmb` (`4e9b50b1ee34`): our rewrite of Isabe11aM00re's `4432ec5fd63d` (in `alt_p3/`). In four blocks of twelve, a controlled swap CSWAP(s, x, y) is followed by X-measurements of x and y with nothing reading them in between. Each such gate becomes CX(y to x), the measurement of y, CZ(s, x) when that outcome is 1, the measurement of x, and a flip of the y bit when the x outcome is 1. The state and the recorded bits agree for every outcome, and the file has 48 Toffoli-like gates fewer on every shot. Official verifier, empty salt: 374,690,051,360.25, 0 value and 0 phase errors in 102,400 shots, mean 395,308.1 Toffoli-like gates per shot. `alt_p4/cswap_rw.c` (with `alt_p4/kmb.h`) writes it from `alt_p3/dqi.kmb`, and `alt_p4/kraus_check.py` checks the identity as exact Kraus operators for all four outcome pairs.
* `alt_p3/invsqrt.kmb` (`bbfa9675880e`, Atakan Aldemir version 2: one redundant controlled swap deleted from maoxin123's `95621d7ee3e1`) and `alt_p3/dfthcsos/submission.npz` (`5bd3575736fd`, Isabe11aM00re version 12: refinement of maoxin123's version-3 weights).

Local geometric mean with the official verifiers and an empty salt: 25.097009. This is a local number, not a leaderboard score. The new DQI bytes meet a new draw on each leaderboard split, so their public score is not known from any other notebook.

With `alt_p3/dqi.kmb` in place of `alt_p4/dqi.kmb`, every member is a file whose public draw is known to be clean (Atakan Aldemir's version 2 for invsqrt, Isabe11aM00re's version 12 for DQI and weights). `alt_p2/` holds yoyobar's `df65bd5bcf3e` and Heliosli's version-15 weights `388b6a7ee7d8` (version 30). `alt_p1/dqi.kmb` (`b4bbf86d504e`) with the `a71c16647eee` weights scored 24.94099. Every earlier file stays here so older versions still run. The DQI files are credit only; the rewrite program is Apache-2.0.


## Eighth version

Adds `alt_v14/dqi9fcd_heliosli/dqi.kmb` (Heliosli 9fcda0c1aeb3, an update of Atakan Aldemir's e9f54be304cb) and `alt_v14/chem10d0_ozertuu/dfthcsos/` (ozertuu npz 10d0ab8efa0a with its 15 angle loaders). Credits: Heliosli, Atakan Aldemir, ozertuu, and the authors named in the source notebooks. Earlier files are kept.


## alt_v30 (2026-11-20)

Team ThemBones published a three-task set under Apache-2.0 (dataset `danishlynxthembones/vqcc-thembones-milestone-set`). `alt_v30/thembones_r46zd20Aa/` holds their invsqrt, their DQI ticket `r46zd20Aa` (file A plus one INFO_TAG, rebuilt and hash-checked by us) and their 15 loaders, with our refit of the chemistry weights `W` and offsets `H2_I` (all other arrays of their table unchanged). `alt_v30/thembones_reference_table/` keeps their original table for comparison and `alt_v30/thembones_notices/` keeps their LICENSE, NOTICE, README, upstream third-party notices and verifier receipts.


## alt_v31 (2026-11-20 evening)

`alt_v31/mix_r46zd20Aa/` = the alt_v30 set with loaders k5, k6 and k7 taken from Asterios Panoras V36 (Apache-2.0; 56 word rows re-encoded to the same vectors, one Toffoli fewer per pass) and our continued refit of `W` and `H2_I`. `alt_v31/asterios_v36_reference_table/` keeps his table for comparison.


## alt_v31 (2026-11-20 evening)

`alt_v32/mix_r46zd20Aa/` = the alt_v30 set with loaders k5, k6 and k7 taken from Asterios Panoras V36 (Apache-2.0; 56 word rows re-encoded to the same vectors, one Toffoli fewer per pass) and our continued refit of `W` and `H2_I`. `alt_v32/asterios_v36_reference_table/` keeps his table for comparison.

## alt_almond

Almond Labs output (Apache-2.0) with our chemistry W and H2_I refit; original table included for comparison. Source: https://www.kaggle.com/code/almondlabs/almond-labs-qcc-31-69054-demonstrable-advantage

The dataset extractor places these files under `alt_almond/alt_almond/`; the manifest records that exact path.

## alt_areeb
Chemistry weights by Areeb Ali (Apache-2.0): https://www.kaggle.com/code/areebbb/qai-same-gates-better-chemistry-31-69052

## alt_almond_2339
Inverse and chemistry loaders from Almond Labs, Apache-2.0: https://www.kaggle.com/code/almondlabs/almond-labs-qcc-31-69692-demonstrable-advantage. Original table included for comparison.

## alt_tony_0023
Tonylica notebook inverse and DQI; Jeff Emerson chemistry loaders and words with our refitted weights. Tonylica notebook page Apache-2.0; its companion dataset quantum-ai-32-85306-ready-input says Other without further terms. The source is the notebook output; the dataset is not attached. Jeff original table and notices retained.

## alt_leotang_1631
Rithvik inverse, Tonylica DQI, Maoxin loaders and Leotang chemistry weights with our margin refit. Notebook outputs licensed Apache-2.0; original attribution and notices retained. The reference Leotang table has a lower cost and tighter margins.

## alt_maoxin_v55_2024
Variance of X inverse, Tony Li DQI, Maoxin V3 chemistry loaders, and our V55 chemistry refit. Independently verified at empty salt; credit and notices remain in the notebook and preceding records.

## alt_qc1_v57b
Variance of X inverse, Tony Li DQI, Maoxin V3 chemistry loaders, and an additional prvsiyan W/H2_I reduced-gradient refit on the same loaders. Local empty-salt official verification PASS x3; notebook credits and source notices are retained.

## alt_v58b
V58b combines the Variance of X inverse with QI1's exact reorder of one adjacent disjoint gate pair, Dvorkin V68's Apache-2.0 DQI output, Maoxin V3 Apache-2.0 chemistry loaders and our reduced-gradient chemistry refit. The exact components have official PASS receipts for all three tasks. The local empty-salt GM is a projection, not a leaderboard score.
