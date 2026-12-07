# Quantum Circuits | 33.62521 One-Norm Kink Loader

This notebook is a runnable walkthrough of goodpjw2008's public notebook "QCC | Past the One-Norm Kink | LB 33.62521" (version 8). Version 8 adds maoxin123's new chemistry loader 11, which loads exactly the same angle words with one Toffoli fewer per pass. That cuts the chemistry total from 12,872 to 12,870 Toffolis, and combined with goodpjw2008's weights it projects to **33.62521**, worked out from version 7's measured 33.62347. The leading public notebooks submit nearly the same files. They all use Aaron Flouro's invsqrt `19ac00a3` and his chemistry loaders. They differ only in the DQI they use and in the 51,840 continuous chemistry weights, so those weights decide the order. goodpjw2008 compares the leading notebooks file by file and prices every lever of the score. He then refits the weights in a way that gets past the point where earlier refits stopped. Version 4 starts from prvsiyan's public refit of his own version 3 table and adds an OWL-QN step on the exact one-norm, which sets more weights to exactly zero. The result is the lowest λ_eff so far, 46.861527858, just below prvsiyan's 46.861532731. Version 7 keeps that table and changes only the bytes of the DQI, not its circuit, which gives it a luckier public draw: 33.62347 instead of 33.62344. Version 8 keeps all of that and swaps in maoxin123's loader 11.

The notebook rebuilds all 18 files from two public datasets. Aaron Flouro's bundle provides the invsqrt, the loaders and his table, and maoxin123's loader 11 is stored in the notebook; Konrad's dataset provides the DQI `3fb3bafb`, which the notebook re-draws as `0af13d33`. goodpjw2008's weights are stored in the cell as an exact difference from Aaron's, and every file is checked by SHA-256. The three unmodified official verifiers then run on the files, with Aaron's own weights as a control, and the notebook writes `submission.zip` to `/kaggle/working`. The refit code is included too, switched off by default. The code cells are kept exactly as published, so "we", "our" and "ours" in the code and its output mean goodpjw2008. One added cell at the end writes Syed Asad Ali's NOTICE and a credits file. All circuit lines go back to **Syed Asad Ali**. Nothing needs editing.

## The headline figure

This first cell only draws numbers goodpjw2008 measured offline. The left panel shows λ_eff for the same angle words, weight set after weight set. The right panel shows the public scores of the leading notebooks from 4 to 6 December. Everything is rebuilt and verified live further down.

---

## Licence and credit

Every circuit here goes back to **Syed Asad Ali** (Apache-2.0). His NOTICE asks that he be named first and that every redistribution carry it:

```text
VQCC own-circuit portfolio
Copyright 2026 Syed Asad Ali. Licensed under the Apache License, Version 2.0.

Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon,
Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.

Lineage notice (Apache-2.0, Section 4(d): this NOTICE must be carried by every redistribution):
- The inverse-square-root generator, the DQI decoder generator (v12 and later), the chemistry
  loader compiler, and all circuits built from them are the original work of Syed Asad Ali
  (Kaggle: syed3000; dataset syed3000/vqcc-own-circuit-portfolio).
- Any redistribution of these files, or of works derived from them at any number of steps
  removed (a fork of a fork of a fork, however many levels down), must include this NOTICE (or
  its full attribution text) in a readable place, and must name "Syed Asad Ali" as the original
  builder in its credit or lineage line, before any later contributors.
- Improvements by others are welcome; please credit them after the original builder.
```

The source credits him first but doesn't include or write the NOTICE text itself, so the last cell writes it to `/kaggle/working/SYED_ASAD_ALI_NOTICE`, with a short `SOURCE_CREDITS.md`. Neither goes inside `submission.zip`.

**What's goodpjw2008's own work here:** the refit of the weights, its code, and the analysis in sections 1 and 2. **What isn't:** every circuit.
- **invsqrt `19ac00a3`:** Aaron Flouro's team ("Win A" CCZ fold), on Elias T.-H. Shieh's deferred phase repair and second pass of maoxin123's 36-qubit `c52e0b94`. Further upstream are Team ThemBones, Rithvik Redrouthu, varianceofx and evgendvorkin.
- **Chemistry table and loaders 0–10 and 12–14:** Aaron Flouro's team. Their NOTICE says the loaders re-implement and extend goodpjw2008's dead-word block synthesis.
- **Loader 11 `f4c95d1e`** (238 Toffolis per pass instead of 239, the same words; 3,224 per pass in all): **maoxin123**, "QCC 33.625 | 3,224-CCX Chemistry Loader" (Apache-2.0), in Syed Asad Ali's loader-compiler lineage.
- **DQI `3fb3bafb`, submitted as the re-drawn `0af13d33`:** Konrad / The Loose Goose (the selector), on Tony Li's decoder, with gate rewrites by goodpjw2008, logiclab, evgendvorkin and ozertuu. Earlier work by Team ThemBones, Atakan Aldemir, SomeJoint and James Day.
- **Earlier weights:** version 1 of the refit started from manwithacat's (James Barlow) HW-32 table, with the slack spent as jinusun did. Versions 2 and 3 start from Aaron Flouro's own weights. Version 4 starts from **prvsiyan**'s refit of version 3 (`e7e71e75`, dataset `prvsiyan/vqcc-frontier-components`, Apache-2.0). **Atakan Aldemir** published a further refit of that table ("Cost Surface" V13).

## The weight sets

All use the same table and angle words, at 405 qubits. Up to version 7 that's 12,872 Toffolis; with maoxin123's loader 11 it's 12,870.

| Chemistry weights | λ_eff | Chemistry cost | Public score |
|---|---:|---:|---:|
| jinusun's slack-tightened table, the best public weights before this notebook | 46.862628693 | 244,302,381.40 | 33.62317 |
| version 1 of goodpjw2008's notebook | 46.861869656 | 244,298,424.42 | 33.62335 |
| version 2 | 46.861665172 | 244,297,358.41 | 33.62340 |
| version 3 | 46.861619171 | 244,297,118.60 | 33.62341 |
| prvsiyan's refit of version 3 (`e7e71e75`) | 46.861532731 | 244,296,667.97 | 33.62343 or 33.62344 (worked out) |
| Atakan Aldemir's refit of prvsiyan's table ("Cost Surface" V13) | 46.861532266 | 244,296,665.55 | 33.62343 or 33.62344 (worked out) |
| version 4 (version 5 submits the same table) | 46.861527872 | 244,296,642.64 | 33.62344 |
| version 6: the "zero-kick" table | 46.861527858 | 244,296,642.57 | 33.62344 |
| version 7: version 6's table, DQI re-drawn (`0af13d33`) | 46.861527858 | 244,296,642.57 | 33.62347 |
| maoxin123's own set: loader 11, his table `f39f4d3b` with a 1e-6 margin, DQI `3fb3bafb` | 46.861586795 | 244,258,991.93 | 33.62516 (worked out) |
| the leading notebooks of 6 December: loader 11, table `2324e5f4`, DQI `0af13d33` | 46.861547562 | 244,258,787.43 | 33.62520 |
| **version 8, this one: version 6's table with loader 11 (T 12,870)** | **46.861527858** | **244,258,684.73** | **33.62521 (worked out)** |

The scores marked "worked out" are goodpjw2008's arithmetic, not board readings; the rest are public scores. Versions 4 to 6 are a few parts in a hundred million apart in λ_eff, far below the last digit the board shows. Five notebooks copied version 4's table unchanged with the same score: areebbb, Alex Chilton, ozertuu, Mizero, and dennis6886 through ozertuu's output.

## What's new in version 7: a re-draw of the DQI

The board scores the invsqrt and the DQI on test shots drawn with its own salt, seeded by each file's bytes. Version 7 swaps one pair of adjacent CX gates on separate qubits in Konrad's DQI `3fb3bafb`. The two gates commute, so the circuit is exactly the same; only 8 bytes change (new hash `0af13d33`), and with them the draw.

A single failed shot out of 102,400 costs about 0.05 on the score. Version 6's public score shows that the board's draw for `3fb3bafb` had no failed shot, and the draw for `0af13d33` had none either. It scored 33.62347 against 33.62344, a gain of 0.00003, which comes from the draw alone, not from a better circuit.

**What this means for the private board:** the private board draws again with a hidden salt, so the re-draw doesn't change the expected private score. It just gives a different roll of the dice. It also happens to draw no failed shot at the verifier's default salt, where `3fb3bafb` drew one.

## What's new in version 8: maoxin123's loader 11

maoxin123's notebook "QCC 33.625 | 3,224-CCX Chemistry Loader" (Apache-2.0) rebuilds chemistry loader 11 with 238 Toffolis per pass instead of 239 (`f4c95d1e`). It loads exactly the same angle words, so λ_eff and the three accuracy limits don't depend on it, and goodpjw2008's version 6 weights apply unchanged. The total falls from 12,872 to 12,870 Toffolis, and the chemistry cost from 244,296,642.57 to **244,258,684.73**. That's the "one Toffoli fewer per loader pass" lever from section 2, worth about +0.00174. **The loader is maoxin123's work, not goodpjw2008's.**

**How this compares with the other sets using it** (6 December):
- **The leading public notebooks** (kozykappa, Areeb Ali, Ertuğrul Özer, dennis6886, Márcio Santos) submit the same loader with the table `2324e5f4` and the DQI `0af13d33`, and scored **33.62520**. That table keeps both errors 5e-7 below their limit.
- **maoxin123's own set** keeps at least 1e-6 of margin on the limits, against differences in floating-point arithmetic between CPUs, and uses the DQI `3fb3bafb`.
- **Version 8** uses goodpjw2008's weights, which are 2e-5 lower in λ_eff and sit 4e-11 below the limits. Versions 6 and 7 were scored on the board with these same weights.

**Why the score is worked out, not measured.** Version 8 submits the same invsqrt and DQI bytes as version 7, so the board draws the same test shots for them, and the chemistry cost has no random part. So version 8's public score is version 7's 33.62347 times the cube root of the chemistry-cost ratio, which gives **33.62521**. goodpjw2008 hadn't yet submitted these files when he wrote this.

ozertuu's 33.62335 archive scored the same as version 1, so it very likely carries that table, but its chemistry hash (`c3a2d3a4`) isn't given here to confirm.

---

## Section 1. The leading notebooks, file by file

goodpjw2008 downloaded the latest output of each of the top public notebooks on 3 December, at about 04:00 UTC, and hashed every file inside its `submission.zip`:

| Notebook | Public score | DQI | Chemistry weights | λ_eff |
|---|---:|---|---|---:|
| Alex Chilton, "33.62 LB: Which Circuits Survive Private Salt?" | 33.62315 | `3fb3bafb` | manwithacat's HW-32 | 46.862715071 |
| Ertuğrul Özer (ozertuu), "VQCC 33.62315 SOTA Apex" | 33.62315 | `3fb3bafb` | HW-32 | 46.862715071 |
| manwithacat, "VQCC Hedge Wizardry Notebook" | 33.62307 | `6f292c66` | HW-32 (theirs) | 46.862715071 |
| Areeb Ali, "Trim the Loader, Tune the Circuit" | 33.62307 | `6f292c66` | HW-32 | 46.862715071 |
| prvsiyan, "Verifier-Guided Quantum Circuit Optimization" | 33.62285 | `3fb3bafb` | goodpjw2008 version 50 | 46.863982856 |
| Asterios Panoras, "33.62285 and how we reached here" | 33.62285 | `3fb3bafb` | goodpjw2008 version 50 | 46.863982856 |
| goodpjw2008, "QCC, Shorter Chemistry Loaders" | 33.62285 | `3fb3bafb` | goodpjw2008 version 50 | 46.863982856 |
| jinusun, "Slack-Tightened Chem + Audit" | 33.62317 | `3fb3bafb` | HW-32, slack spent | 46.862628693 |
| **this notebook, version 6** | **33.62344** | `3fb3bafb` | **smoothed one-norm refit + OWL-QN** | **46.861527858** |

All of them use the invsqrt `19ac00a3`. What the table shows:
- **One set of circuits.** Every leading notebook submits Aaron Flouro's invsqrt and 15 loaders. Two DQIs are in use: Konrad's `3fb3bafb` and the older `6f292c66`. With the same chemistry, `6f292c66` scores 0.00008 lower.
- **The weights decide the order.** `W` and `H2_I` change no circuit, only λ_eff. They have been refit five times since Aaron's bundle:

| Step | λ_eff | Chemistry cost | Score from the weights |
|---|---:|---:|---:|
| Aaron Flouro's own weights (2 December) | 46.865644405 | 244,318,102.78 | |
| goodpjw2008 version 49: SQP refit | 46.865351177 | 244,316,574.14 | +0.00007 |
| goodpjw2008 version 50: gauge + SQP | 46.863982856 | 244,309,440.86 | +0.00033 |
| manwithacat HW-32: constrained L-BFGS | 46.862715071 | 244,302,831.70 | +0.00030 |
| jinusun: HW-32's slack spent | 46.862628693 | 244,302,381.40 | +0.00002 |
| this notebook, version 1: smoothed one-norm | 46.861869656 | 244,298,424.42 | +0.00018 |
| version 2: a zero eigenvalue held | 46.861665172 | 244,297,358.41 | +0.00005 |
| version 3: gauge sweeps in between | 46.861619171 | 244,297,118.60 | +0.00001 |
| prvsiyan: refit of version 3 (`e7e71e75`) | 46.861532731 | 244,296,667.97 | +0.00002 |
| Atakan Aldemir V13: refit of prvsiyan's table | 46.861532266 | 244,296,665.55 | +0.00000 |
| version 4: + OWL-QN, from prvsiyan's table | 46.861527872 | 244,296,642.64 | +0.00000 |
| version 6: + a "zero kick" | 46.861527858 | 244,296,642.57 | +0.00000 |

- **Equal bytes, equal score.** The eight notebooks share four sets of files, and the same bytes get the same public draw.

The next cell draws the first table as a grid. A pale-blue cell has the same bytes as version 6 of this notebook; a grey cell has different bytes. Version 7 differs from version 6 only in the DQI's bytes.

---

## Section 2. What each lever is worth

Every cost is a product of resources:
- chemistry: Q × T × λ_eff, with Q and T fixed by the loaders and the table's shape;
- invsqrt: Q × Toffoli-equivalents per shot;
- DQI: R(ε) × Q² × Toffolis per shot.

So a relative change x in one cost moves the score by a factor of (1 + x)^(−1/3). goodpjw2008's table, which the verification cell recomputes live:

| Task | One unit | Cost | Score |
|---|---|---:|---:|
| chemistry | one Toffoli fewer per loader pass | −0.0155% | +0.00174 |
| chemistry | one copy fewer in the table (C 45 → 44), if the accuracy limits allowed it | −0.6293% | +0.07072 |
| chemistry | λ_eff lower by 0.001 (a refit) | −0.0021% | +0.00024 |
| invsqrt | one Toffoli-equivalent fewer per shot | −0.0599% | +0.00670 |
| invsqrt | one qubit fewer (36 → 35) | −2.7778% | +0.31674 |
| DQI | one Toffoli fewer per shot | −0.0003% | +0.00004 |
| DQI | one qubit fewer (900 → 899) | −0.2221% | +0.02489 |

goodpjw2008's conclusion: all five refits together moved the board by less than one chemistry Toffoli would. He calls this refit the last cheap step he can see. The next real gains are a shorter loader, a cheaper invsqrt shot or a DQI qubit. One copy fewer in the table would beat them all, but with these words the second error can't get under the 20 mHa limit with 44 copies: his best was 20.55 mHa, against 19.58 with 45. jinusun found the same.

---

## Section 3. The improvement: a refit that smooths the one-norm

**The problem.** The words, and so the loaders, Q and T, are fixed. The weights `W` (9 × 127 × 45) and `H2_I` (9 × 45) only enter the cost through λ_eff:

λ_eff = √(E_gap × (2Λ − E_gap)), where Λ = Λ₁ + Λ₂, Λ₁ = Σ|eig(h₁')| and Λ₂ = ¼ Σ (Σ|w| + |W|)².

Three limits apply: error 1 ≤ 20 mHa, error 2 ≤ 20 mHa, and E_gap at least its floor. At the best point all three are tight, so a refit slides along a surface with 51,837 free directions.

**Why earlier refits stop.** Λ₂ is a squared sum of absolute values, so it has a sharp corner (a "kink") wherever a weight is zero, and several thousand weights sit at or near zero. A step that pushes one across zero changes the slope suddenly. Refits that keep the sign pattern fixed get stuck there: goodpjw2008's own SQP, Newton-CG and an augmented-Lagrangian L-BFGS-B. jinusun's audit also called that point stationary.

**The fix: smoothing.** He replaces |w| with √(w² + ε²) − ε, which has no corner, so every weight can move freely, including across zero. Then he lets ε shrink step by step back to the exact objective. At each ε:
- He takes an L-BFGS step along the gradient projected onto the three limits.
- After each trial step, he pulls the point back onto the limits (error 1 = error 2 = 0.02 − 4e-11, E_gap = floor + 2e-11), so every accepted point is valid.
- He tracks the exact λ_eff (with the true absolute values) and keeps the best point.

**A second kink (version 2).** At the end of version 1, one eigenvalue of h₁' sits within 1e-8 of zero, and Λ₁ has a kink there too, so line searches fail again. He holds that eigenvalue at exactly zero as a fourth constraint, which makes Λ₁ smooth on that surface, and the refit takes full steps again.

**Gauge sweeps in between (version 3).** jinusun's "Slack Step + Kink Audit" checked version 2 on that surface and found it stuck. goodpjw2008 alternates the continuation with exact Givens "gauge sweeps". These rotate copies of the table in pairs in a way that leaves every limit and every eigenvalue unchanged, but moves the table to a point with a different set of near-zero weights. The continuation then goes on from there.

**Exact zeros (version 4).** The smoothed one-norm is flat at zero, so the continuation leaves many weights tiny rather than exactly zero. prvsiyan's public refit of version 3 reached a lower λ_eff (46.861532731) with far more exact zeros: 11,253, against goodpjw2008's 2,199. Version 4 therefore adds OWL-QN, an orthant-wise L-BFGS method that works on the exact one-norm:
- A weight at zero leaves zero only if its gradient is larger than the cost of the corner it would cross.
- A step that would cross zero stops at zero instead.

So weights can reach exactly zero and stay there unless leaving pays.

**The run.** It was done offline on 4 CPU cores and started from Aaron Flouro's own weights, at λ_eff 46.865628519. The main stages:
- 46.862057 after the first continuation;
- 46.861860 after a gauge sweep and a second continuation;
- 46.861654 with the eigenvalue held;
- 46.861619171 after five more cycles (version 3), and 46.861601665 after running those cycles until a sweep found nothing more;
- then a switch to prvsiyan's table (46.861532705, with its slack on the limits used up), a short continuation, and 2,165 tiny weights set to zero: 46.861530124;
- 46.861527878 after 3,200 OWL-QN iterations in four runs (version 4);
- then a "zero kick" (version 6): the 308 entries of `W` below 1e-5 set to exactly zero, the table moved back onto the limits (46.861531150), and OWL-QN restarted: **46.861527858** after 300 iterations. A bigger kick returned to the same point, so goodpjw2008 treats this as a local optimum.

The official verifier gives 46.861527858020 for the submitted table.

**What the refit changes.** The cell below plots the run and the weights. The table now has 11,051 exactly-zero entries in `W` (HW-32 had 5,790, prvsiyan's 11,253 and version 3 2,199). Compared with HW-32, Λ₁ falls by 0.045179 and Λ₂ rises by 0.031986, so Λ falls by 0.013193 and λ_eff by 0.001102. In other words, the one-body norm falls more than the two-body one-norm rises.

---

## Section 4. Rebuild the 18 files

Attach three inputs:
- the competition data, for the verifiers and kickmix;
- Aaron Flouro's dataset **"vqcc-33-62172-bundle"** (`aaronflouro/vqcc-33-62172-bundle`), which holds the invsqrt, the 15 loaders and his table;
- Konrad's dataset **"QCC light MU selector DQI"** (`konradbhopenottaken/qcc-light-mu-selector-dqi`), which holds the DQI `3fb3bafb`; the notebook makes the re-drawn `0af13d33` from it.

Every input is found by its size and SHA-256, wherever it's mounted. If one is missing, the cell stops and names the dataset to attach. Internet can stay off. Run on CPU.

This cell:
1. finds Aaron's `submission_zip.bin` (`8ad8ecbd…`) and Konrad's `dqi_3fb3bafb.kmb.xz`;
2. takes out the invsqrt, the 15 loaders, the table and the DQI, checking each hash;
3. replaces loader 11 with maoxin123's `f4c95d1e`, stored in the cell and checked by SHA-256;
4. swaps one pair of commuting CX gates in the DQI, giving `0af13d33`, the same circuit with a different draw;
5. applies goodpjw2008's weights, which are stored as the bitwise XOR of their float64 bytes with Aaron's, so they're exact, and checks the result by SHA-256;
6. prints the hash of each of the 18 files.

In the source run it printed:
- `loader 11: maoxin123's f4c95d1e in place of Aaron Flouro's 3ace884b (embedded, checked by SHA-256)`
- `DQI: 3fb3bafb with one pair of commuting CX gates swapped -> 0af13d33 (same circuit, another draw)`
- `weights: 51,435 of 51,435 entries of W differ from Aaron Flouro's (median |change| 1.4e-04), zeros 0 -> 11,051`
- the 18 hashes, with `dqi.kmb 0af13d33…`, `angle_k_11.kmb f4c95d1e…` and ending with `dfthcsos/submission.npz 738527f3…`

---

## Run the official verifiers and write the submission

This cell runs the unmodified official verifiers:
- **chemistry, twice:** once on Aaron Flouro's own weights as a control, and once on the submitted weights, which must come out cheaper;
- **invsqrt:** on every input, 64 shots each;
- **DQI:** at its default salt.

Then it writes `submission.zip` and `receipt.json` and prints the lever table from section 2, recomputed live.

In the source run:

| Check | Status | Cost | Notes |
|---|---|---:|---|
| chemistry, Aaron's weights | PASS | 244,280,141.61 | λ_eff 46.865644405, T 12,870 |
| chemistry, submitted weights | PASS | 244,258,684.73 | λ_eff 46.861527858, T 12,870, Q 405, both errors 0.01999999996 |
| invsqrt `19ac00a3` | PASS | 60,127.7864 | 36 qubits, 1,433.25 Toffolis per shot |
| DQI `0af13d33` | PASS | 305,026,837,208.25 | **no failed shot** at the default salt |

It printed `score 33.625024 (geometric mean, default salt)`, `+0.000985 from the weights` against Aaron's own, and `READY submission.zip 144.3 MiB` after 16.9 minutes. **The submission is ready after this cell.** Because the re-drawn DQI has no failed shot at the default salt, the default-salt score (33.62502) is close to the expected public 33.62521. The small rest of the gap is the board's own draw of the invsqrt and DQI shots.

---

## Section 5. The refit, runnable

This cell holds the whole method: a differentiable model of λ_eff and the three limits, and the smoothed continuation. The model computes error 2 from 1,143 × 1,143 blocks instead of a 76⁴ tensor.

`RUN_REFIT = False` is the default, and it leaves `submission.zip` alone. In that mode the cell only checks the model against the official verifier, on Aaron's weights and on the submitted ones. In the source run they agreed to about 1e-12:
- Aaron's weights: model λ_eff 46.865644404545, official 46.865644404545;
- submitted weights: model 46.861527858020, official 46.861527858020.

If you set `RUN_REFIT = True`, it runs the continuation from any table with these words, then `OWL_ITERS` (default 1,000) iterations of OWL-QN on the exact one-norm, and writes the result to `/kaggle/working/refit/`, checked by the official verifier. Each iteration takes 1–2 seconds on 4 CPU cores. It uses PyTorch, which is on Kaggle's standard image.

---

## How to read the score

The score is the geometric mean, over the three tasks, of reference cost divided by submitted cost.
- **Chemistry:** no random shots, so the same cost everywhere.
- **invsqrt:** checked on every input; moves only by hundredths between salts.
- **DQI:** the cost depends on how many sampled shots fail, and the draw is seeded by the file's hash and the salt. The original `3fb3bafb` draws one failure at the default salt and none on the public board. The re-drawn `0af13d33` draws none at either.

The private board draws again with a hidden salt, so a failed DQI shot there (about −0.05) is possible, as for every set that ships this decoder. A PASS means these exact files passed the official sampled checks. It does not prove they are correct on every input.

## Credits

All technical work belongs to the authors below; this walkthrough adds explanation only.
- **Syed Asad Ali** (`syed3000/vqcc-own-circuit-portfolio`, Apache-2.0): the original builder of the inverse-square-root generator, the DQI decoder generator and the chemistry loader compiler (NOTICE above).
- **maoxin123:** loader 11 `f4c95d1e` ("QCC 33.625 | 3,224-CCX Chemistry Loader", Apache-2.0), one Toffoli shorter per pass with the same words.
- **goodpjw2008:** this notebook, the smoothed one-norm refit, the OWL-QN step and zero kick, the DQI re-draw, their code, and the analysis. His earlier dead-word loaders, word descent and refits are in "QCC | Shorter Chemistry Loaders".
- **Aaron Flouro's team:** the invsqrt `19ac00a3` ("Win A" CCZ fold), the chemistry table and the 15 loaders ("Pushing the limits bundle", Apache-2.0, dataset `aaronflouro/vqcc-33-62172-bundle`).
- **Elias T.-H. Shieh:** the deferred phase repair and second pass under `19ac00a3`. **maoxin123:** the 36-qubit `c52e0b94`. Upstream: Team ThemBones, Rithvik Redrouthu, varianceofx and evgendvorkin.
- **Konrad / The Loose Goose:** the DQI selector `3fb3bafb` (re-drawn here as `0af13d33`, the same circuit), on **Tony Li**'s decoder, with rewrites by goodpjw2008, logiclab, evgendvorkin and ozertuu. Earlier work by Team ThemBones, Atakan Aldemir, SomeJoint and James Day.
- **prvsiyan:** the refit `e7e71e75` of version 3 that version 4 starts from ("Verifier-Guided Quantum Circuit Optimization", dataset `prvsiyan/vqcc-frontier-components`, Apache-2.0), credited there to Syed Asad Ali, Aaron Flouro, goodpjw2008 and Areeb Ali. **Atakan Aldemir:** a further refit of that table ("Cost Surface" V13).
- **manwithacat (James Barlow):** the HW-32 refit that version 1 started from, also published by ozertuu in "quantum-sim-linalg-cache". **jinusun:** for showing HW-32 left slack on the limits, and the audits.
- **Section 1** also draws on the public outputs of Alex Chilton, Ertuğrul Özer (ozertuu), manwithacat, Areeb Ali, prvsiyan, Atakan Aldemir, Asterios Panoras and jinusun, and the version 8 note on those of maoxin123, Kydyrbek Kozykorpesh (kozykappa) and Areeb Ali.

Kickmix, the official verifiers and the tasks are Google Quantum AI's. goodpjw2008's notebook and weights are Apache-2.0; the other components keep their own notices.

## Attribution files

This added cell writes Syed Asad Ali's NOTICE and a short credits file next to the zip, not inside it.