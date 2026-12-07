## Short loader · reconstruction margin 7.5e-12 Ha

Parent: [areebbb/qai-trim-the-loader-tune-the-circuit-33-62521 V60](https://www.kaggle.com/code/areebbb/qai-trim-the-loader-tune-the-circuit-33-62521?scriptVersionId=379019360). The linked version earned 33.62521 on Kaggle. Its authors and credited upstream contributors provided the starting point. This version receives its own score from Kaggle.

The full upstream notebook documents the individual circuit authors, archive composition and Apache 2.0 notices.

---

The fixed short-loader releases moved from 33.62520 to 33.62521 with a tighter weight fit. Use the scored Areeb Ali V60 archive (goodpjw2008 V8 coefficients, maoxin123 short loader) and change the chemistry reconstruction margin to 7.5e-12 Ha. The loader words, DQI and inverse-square-root circuits remain byte-identical. Two native verifier seeds check feasibility before packaging. The official submission measures the resulting portfolio. V77 and V78 both scored 33.62521, and the native chemistry cost fell from 244258684.73149854 at 2e-11 Ha to 244258684.73090565 at 1e-11 Ha. Test 7.5e-12 Ha with a tighter projection tolerance, keeping both native seed checks.