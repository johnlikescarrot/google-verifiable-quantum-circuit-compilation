# Trim the loader, tune the circuit

**Current submission credit.** Our V59 scored **33.62520** on Kaggle. This run reproduces [goodpjw2008 V8](https://www.kaggle.com/code/goodpjw2008/qcc-past-the-one-norm-kink-lb-33-62521?scriptVersionId=378993603), which scored **33.62521** on the source account. Credit goes to goodpjw2008 for the coefficient refit and portfolio, maoxin123 for the shorter loader, Aaron Flouro for the original bundle, and The Loose Goose for the DQI circuit. The notes below document V59 and the chemistry crossover.

**Reproduction of dennis6886’s *Quantum Circuits 21.37712 | Fused DQI Reproduction*, V74.** Dennis refit the chemistry coefficients starting from **Ozertuu’s *SOTA Apex*** portfolio, which includes **maoxin123’s 3,224-CCX chemistry loader**. I matched Dennis’s published archive SHA-256 and independently reran the official chemistry verifier.

| Our previous confirmed best | dennis6886’s V74 public score | Chemistry verifier cost |
|---|---|---|
| **33.62347** · V58 | **33.62520** | **244,258,787.43** |

The new loader uses one fewer CCX per pass. The full chemistry block goes from **12,872 to 12,870 Toffolis** and stays at **405 qubits**. The loader and coefficient refit together reduce chemistry cost by **37,855.14** versus V58.

---

## Audit the archive first

I compare the exported file against the SHA-256 that dennis6886 published for V74, then hash all 18 members. The chart shows which members differ from the V58 archive. The independently verified ZIP is exported byte-for-byte.

---

## Validate the chemistry on the exact archive

The chemistry verifier recovers the angle words from the loader circuits, checks that each address yields consistent words across repeated shots, and tests that reversing the loader sequence restores the registers. It then checks reconstruction accuracy and computes the official cost. I use the verifier shipped with the competition data and record the measured pass and runtime below.

The cost is **λ_eff × T × Q**. For the selected archive, both reconstruction errors must remain at or below **0.020 Ha** and the energy gap must exceed **3.914898 Ha**. The chart shows the headroom from the rerun in picohartree. It puts the numerical margin on the page where the reader can see it.

---

## Error analysis and portfolio selection

The left panel shows six earlier coefficient perturbations that failed the strict gap floor. A chemistry candidate must clear that floor and both reconstruction limits at the same time.

The right panel shows this notebook’s confirmed scores as filled markers. The outlined marker is the official Public Score of **dennis6886’s V74**, the reproduced source.

---

## Conclusions and fresh-run instructions

The lower chemistry cost comes from a shorter loader and Dennis’s coefficient refit. My rerun verifies that cost on the exact scored archive.

1. Run all cells on CPU with the competition data, **dennis6886’s Fused DQI Reproduction V74** output, and the attribution dataset attached.
2. Read **chemistry-verification.json** for the stock verifier result, member hashes, and timing.
3. Use **submission.zip** from the notebook output. **NOTICE** preserves the upstream attribution text.

---

## Credits and references

| Author or team | Source used | What I carried forward or independently checked |
|---|---|---|
| Syed Asad Ali | [VQCC original generator portfolio and Apache-2.0 NOTICE](https://www.kaggle.com/datasets/syed3000/vqcc-own-circuit-portfolio) | Original inverse-square-root, DQI, and chemistry-loader generator lineage. I carry the original NOTICE in the notebook output. |
| Google Quantum AI | [Competition, verifier, and reference inputs](https://www.kaggle.com/competitions/google-verifiable-quantum-circuit-compilation/overview) | I use the official competition data and unmodified chemistry verifier to repeat the check. |
| Aaron Flouro | [Pushing the Limits bundle](https://www.kaggle.com/code/aaronflouro/pushing-the-limits-bundle-apache-2-0?scriptVersionId=377279236) | The inverse-square-root circuit and the 15 shorter chemistry loaders. I verify their packaged fingerprints and rerun chemistry with the selected weights. |
| Elias T.-H. Shieh and maoxin123 | [Upstream inverse-square-root lineage in the source release](https://www.kaggle.com/code/goodpjw2008/qcc-past-the-one-norm-kink-lb-33-62341?scriptVersionId=377707937) | Maoxin123’s inverse-square-root circuit and Shieh’s deferred phase repair underlie the bundle. I use the resulting circuit bytes and show the source verifier cost. |
| Konrad and The Loose Goose, building on Tony Li and Team ThemBones | [Best-per-task merge and DQI provenance](https://www.kaggle.com/code/konradbhopenottaken/qcc-best-per-task-merge-lb-33-31051?scriptVersionId=376122203) | Six-anchor DQI selector and upstream decoder. I compare the selected fingerprint and label the DQI statistics as source receipts. |
| goodpjw2008 | [Past the One-Norm Kink V3](https://www.kaggle.com/code/goodpjw2008/qcc-past-the-one-norm-kink-lb-33-62341?scriptVersionId=377707937) | Scored archive and alternating Givens rotations with eigenvalue-held smoothed one-norm refits. I reproduce the archive, verify all 18 files, and rerun the official chemistry check. |
| manwithacat, anazemcev, and jinusun | [Hedge Wizardry HW-32](https://www.kaggle.com/code/manwithacat/vqcc-hedge-wizardry-notebook?scriptVersionId=377402964) · [Slack-tightening audit](https://www.kaggle.com/code/jinusun/vqcc-lb-33-62317-slack-tightened-chem-audit) | HW-32’s constrained refit, the constraint-restoration lineage credited there, and jinusun’s slack-tightening approach informed the scored refit chain. The notebook compares their reported measurements. |
| Ozertuu | [Scored V97 portfolio](https://www.kaggle.com/code/ozertuu/google-quantum-ai-vqcc-33-62172-sota-apex?scriptVersionId=377282912) | Early scored merge using the shorter loaders. I include its measured chemistry cost and the official V45 replay score in the historical comparison. |
| Atakan Aldemir and Prvsiyan | [Cost Surface and Phase Checks V13](https://www.kaggle.com/code/atakanaldemir/qcc-cost-surface-and-phase-checks?scriptVersionId=377843911) · [VQCC frontier components](https://www.kaggle.com/datasets/prvsiyan/vqcc-frontier-components) | I use Atakan’s scored accuracy-margin refit, built on Prvsiyan’s frontier chemistry. I verify all source hashes, apply seven rotations to the last coefficient block, and run Google’s chemistry verifier again. |
| goodpjw2008, building on Prvsiyan’s refit | [Past the One-Norm Kink V4](https://www.kaggle.com/code/goodpjw2008/qcc-past-the-one-norm-kink-lb-33-62343?scriptVersionId=377882005) | I reproduce the scored V4 archive and the exact one-norm OWL-QN refit it contains. I check every member and independently rerun the chemistry verifier. |
| goodpjw2008 | [Past the One-Norm Kink V7](https://www.kaggle.com/code/goodpjw2008/qcc-past-the-one-norm-kink-lb-33-62347?scriptVersionId=378707456) | Reproduced in V58, including the zero-kick chemistry refit and equivalent gate reordering of Konrad’s DQI. |
| dennis6886 | [Quantum Circuits 21.37712 / Fused DQI Reproduction V74](https://www.kaggle.com/code/dennis6886/quantum-circuits-21-37712-fused-dqi-reproduction?scriptVersionId=378888373) | Scored archive and tighter chemistry coefficient refit reproduced here. I independently verify the archive hash and chemistry cost. |
| Ozertuu and maoxin123 | [SOTA Apex starting portfolio](https://www.kaggle.com/code/ozertuu/google-quantum-ai-vqcc-33-62520-sota-apex?scriptVersionId=378868050) · [3,224-CCX Chemistry Loader](https://www.kaggle.com/code/maoxin123/qcc-33-625-3-224-ccx-chemistry-loader) | Ozertuu assembled the starting portfolio, with maoxin123’s shorter loader. |
