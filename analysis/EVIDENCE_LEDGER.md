# Measured evidence ledger

- Generated: `2026-12-08T04:10:31Z`
- Sources: `release:arena-dec6310efcbc`, `release:candidate-638e1a28eec2`, `release:candidate-73b2fb191fd2`, `release:candidate-8744fbde8247`, `release:arena-40861bdd6de0`, `release:candidate-dec6310efcbc`, `release:arena-38c9c78a3a5d`, `release:candidate-38c9c78a3a5d`, `release:candidate-40861bdd6de0`
- Target GM: `35.49916`
- Observations parsed: `27`

Every number below comes from a `verification_summary.json`; anything the
summary did not measure is reported as `null`, never estimated.

## Per-task best measured cost

| task | cost | ratio (ref/cost) | Q | Toffoli | failed shots | source |
| :--- | ---: | ---: | ---: | ---: | ---: | :--- |
| `invsqrt` | `60127.7` | `34.539371` | `36` | `1433.249215422001` | `null` | `release:candidate-638e1a28eec2` |
| `dqi` | `3.05027e+11` | `80.122339` | `900` | `316115.873359375` | `0` | `release:arena-dec6310efcbc` |
| `dfthcsos` | `2.44259e+08` | `13.737887` | `405` | `12870` | `null` | `release:arena-dec6310efcbc` |

## Gap arithmetic from the measured costs

- Measured GM: `33.62502832`
- Target GM: `35.499160`
- Required product-of-ratios gain: `1.176701`
- Per-task cost multiplier if the cut is shared: `0.947206` (5.279% each)
- Share of the cut a single task would have to carry alone: `15.017%`

| task | measured cost | single-task target | measured? |
| :--- | ---: | ---: | :--- |
| `invsqrt` | `60127.7` | `51098.6` | True |
| `dqi` | `3.05027e+11` | `2.59222e+11` | True |
| `dfthcsos` | `2.44259e+08` | `2.07579e+08` | True |

## Draw spread across salts (why a single lucky draw is not a score)

| task | n | min cost | max cost | distinct values |
| :--- | ---: | ---: | ---: | ---: |
| `invsqrt` | 9 | `60127.7` | `60127.8` | 2 |
| `dqi` | 9 | `3.05027e+11` | `3.05027e+11` | 1 |
| `dfthcsos` | 9 | `2.44259e+08` | `3.30661e+09` | 3 |

## Top-10 harvest provenance (what the download can and cannot claim)

- manifest: `analysis/top10_manifest.json` (fetched `2026-12-07T17:41:48.269040+00:00`)
- entries: `10`
- declared query: {"sortBy": "scoreDescending", "excludeNonAccessedDatasources": true, "limit": 10}
- claimed scores monotone descending: `False`
- entries whose only data source is the competition: `0` / `10`
- entries using other sources: ['kozykappa/vqcc-33-62521-sota-apex-tightness-audit', 'dennis6886/quantum-circuits-21-37712-fused-dqi-reproduction', 'areebbb/qai-trim-the-loader-tune-the-circuit-33-62521', 'alexchilton/33-63-lb-which-circuits-survive-private-salt', 'ozertuu/google-quantum-ai-vqcc-33-62521-sota-apex', 'mzishran/google-quantum-ai-short-loader-and-exact-refit', 'mizeroluckygall/quantum-circuits-33-62521-one-norm-kink-loader', 'ghazarosbarseghyan91/vqcc-eda-errors-ablation-explainability-etc', 'lestep/vqcc-hybrid-v36', 'goodpjw2008/qcc-past-the-one-norm-kink-lb-33-62521']
- The Kaggle kernels-list API rejects excludeNonAccessedDatasources, so the requested website filter is not applied by this client; per-entry claimed scores are parsed from notebook titles/logs, not leaderboard values.

## Measured regressions across published archives

| task | best cost | worst cost | worst/best | worst source | salt |
| :--- | ---: | ---: | ---: | :--- | :--- |
| `dfthcsos` | `2.44259e+08` | `3.30661e+09` | `13.537x` | `release:candidate-638e1a28eec2` | `''` |

A published archive more than 5% worse on a task is a regression, not draw noise; it must never be submitted in place of the best measured archive.

## What is not measured (blocking for any record claim)

- Nothing: all three tasks have a measured cost and qubit count.

A record claim requires `public_score >` the leaderboard record from a
polled `COMPLETE` Kaggle submission of *this* archive — a measured local
GM is a forecast, not a score.
