# Top-10 Highest-Scoring Public Notebooks (scoreDescending, 2026-12-04)

Captured via the Arena fetch_page renderer (Kaggle captcha-blocks anonymous GitHub Actions HTTP).
All ten tie at the public plateau **33.62344 / 33.62343** and are credited forks/repacks of ONE canonical
archive (ozertuu SOTA Apex V106, submission.zip SHA `9654da5b…`, 151,341,059 bytes, 18 members).
Binary .ipynb + output zips require Kaggle API credentials (captcha blocks anonymous download).

| # | User / slug | Score | Kernel ID | Nature |
|---|---|---|---|---|
| 1 | kozykappa/vqcc-33-62344-where-the-frontier-is-tight | 33.62344 | 140548211 | Fork + frontier-tightness audit (unique analysis) |
| 2 | dennis6886/quantum-circuits-21-37712-fused-dqi-reproduction | 33.62344 | 141177641 | Repack + SHA-256 verify + chem replay |
| 3 | areebbb/qai-trim-the-loader-tune-the-circuit-33-62344 | 33.62344 | 144563339 | Repack + chemistry one-norm L-BFGS refit analysis |
| 4 | alexchilton/33-62-lb-which-circuits-survive-private-salt | 33.62344 | 145133746 | Private-split salt robustness (8 salts); 85-chunk deep analysis |
| 5 | ozertuu/google-quantum-ai-vqcc-33-62344-sota-apex | 33.62344 | 145200081 | **Canonical source** portfolio + verifier costs |
| 6 | mizeroluckygall/quantum-circuits-33-62344-one-norm-kink-refit | 33.62344 | (pending) | Repack + one-norm kink refit |
| 7 | jinusun/vqcc-lb-33-62344-slack-step-kink-audit | 33.62344 | (pending) | Repack + slack-step kink audit |
| 8 | goodpjw2008/qcc-past-the-one-norm-kink-lb-33-62344 | 33.62344 | (pending) | Repack (upstream loader/weight work) |
| 9 | prvsiyan/verifier-guided-quantum-circuit-optimization | 33.62343 | (pending) | Verifier-guided optimization |
| 10 | ghazarosbarseghyan91/vqcc-eda-errors-ablation-explainability-etc | 33.62343 | (pending) | EDA / ablation / explainability |

## Canonical archive per-benchmark costs (ozertuu SOTA Apex)
- invsqrt `19ac00a3`: Q=37 (kozykappa says 36), Teq=1639.42 → cost **60,127.79**
- dqi `3fb3bafb`: Q=900, T=316,113.35/shot → cost **305,022,958,244.03**
- dfthcsos `27ee56ef`: Q=405, T=12,872, λ_eff=46.8615278719, 15 loaders → cost **244,296,642.64**

## kozykappa frontier-tightness audit (why local cleanup can't beat 33.62344)
1. Chemistry loaders: **0 of 3,225 Toffolis removable** (all 15 simulated on all 1,219 addresses fwd+rev).
   Per-loader Toffolis: 245,240,205,200,205,240,205,240,205,199,199,239,205,199,199.
2. Weights at the limit: quantization-aware refit found no improvement; C=44/43 breaks 20 mHa limit.
3. invsqrt 19ac00a3: 1,762 Toffoli gates, 1,433.25 run/shot; 48 dead gates (free); rotation minimax leaves ~0.00014.
4. Re-draw: commuting-CX swap = draw noise (60,127.7628 vs 60,127.7864), not a better circuit.
=> Further gains require RE-SYNTHESIS / different circuit families (syed3000 v12, tonylica), not local cleanup.

Rendered sources saved alongside this index where captured (notebook_rendered.md).
