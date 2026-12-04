# Competition research checkpoint — 2026-12-04

**Status: incomplete.** No source archives, input data, outputs or logs have been
collected using GitHub Actions; no circuits have been locally verified, no
submission archive has been produced, and no Kaggle submission has been made.
This document records a preliminary review of public web pages, not an
independent reproduction or an in-depth audit of the ten complete notebooks.

The requested [score-sorted Code listing](https://www.kaggle.com/competitions/google-verifiable-quantum-circuit-compilation/code?competitionId=161954&sortBy=scoreDescending&excludeNonAccessedDatasources=true)
returned the following first ten entries in order when inspected. It can change,
and the listing and individual pages may disagree when updated or cached.
The individual version IDs below were visible at review time; they are not a
claim that all inputs or the best-scoring version have been downloaded.

| Rank | Notebook | Listing score | Individual page version and score |
|---:|---|---:|---|
| 1 | [kozykappa](https://www.kaggle.com/code/kozykappa/vqcc-33-62344-where-the-frontier-is-tight) | 33.62344 | V16, 33.62344 |
| 2 | [dennis6886](https://www.kaggle.com/code/dennis6886/quantum-circuits-21-37712-fused-dqi-reproduction) | 33.62344 | V63, 33.62344 |
| 3 | [areebbb](https://www.kaggle.com/code/areebbb/qai-trim-the-loader-tune-the-circuit-33-62344) | 33.62344 | V56, 33.62344 |
| 4 | [alexchilton](https://www.kaggle.com/code/alexchilton/33-62-lb-which-circuits-survive-private-salt) | 33.62344 | V85, 33.62344 |
| 5 | [ozertuu](https://www.kaggle.com/code/ozertuu/google-quantum-ai-vqcc-33-62344-sota-apex) | 33.62344 | V106, 33.62344 |
| 6 | [mizeroluckygall](https://www.kaggle.com/code/mizeroluckygall/quantum-circuits-33-62344-one-norm-kink-refit) | 33.62344 | V36, 33.62344 |
| 7 | [jinusun](https://www.kaggle.com/code/jinusun/vqcc-lb-33-62344-slack-step-kink-audit) | 33.62344 | V10, 33.62344 |
| 8 | [goodpjw2008](https://www.kaggle.com/code/goodpjw2008/qcc-past-the-one-norm-kink-lb-33-62344) | 33.62344 | V6, 33.62344 |
| 9 | [prvsiyan](https://www.kaggle.com/code/prvsiyan/verifier-guided-quantum-circuit-optimization) | 33.62343 | V76, 33.62343 |
| 10 | [ghazarosbarseghyan91](https://www.kaggle.com/code/ghazarosbarseghyan91/vqcc-eda-errors-ablation-explainability-etc) | 33.62343 | V30, 33.62344 |

## Preliminary observations and hypotheses

The [overall leaderboard](https://www.kaggle.com/competitions/google-verifiable-quantum-circuit-compilation/leaderboard)
and the public Code listing are not the same ranking: the former reported
35.26648 for the leader while the latter's first visible notebook reported
33.62344. There is no evidence here that the leader's source is among the ten.
Ties and listing staleness mean a future acquisition must record the raw list,
timestamp, ordering and version IDs rather than silently updating the set.

The published metric is the geometric mean of three reference/candidate cost
ratios. Relative to 33.62344, exceeding 35.26648 requires reducing the product
of the three costs by **more than 13.34%**, all else equal; cutting just one cost
by that amount is sufficient in the deterministic-cost model. Salt-dependent
DQI error rates complicate comparing scores and must not be treated as
structural improvements without repeated independent checks.

Several first-page descriptions trace to the same public portfolio. For
example, [kozykappa](https://www.kaggle.com/code/kozykappa/vqcc-33-62344-where-the-frontier-is-tight)
identifies inverse-sqrt `19ac00a3`, DQI `3fb3bafb`, and fifteen chemistry loaders
plus weights `27ee56ef`. [dennis6886](https://www.kaggle.com/code/dennis6886/quantum-circuits-21-37712-fused-dqi-reproduction)
reports a 151,341,059-byte zip with 18 members and publishes full SHA-256
hashes. These are third-party claims, not verified in this checkout. The DQI
member is about 1 GB uncompressed, so do not commit it to Git.

- Invsqrt: kozykappa reports 36 qubits, and notes 48 dead Toffolis already cost
  nothing because executed operations are counted. jinusun reports tests over
  all 3,133,452 inputs and no simple removals. These are reported audits, not
  independently verified here.
- DQI: prvsiyan reports the same DQI can have failures on some salts, affecting
  its cost. alexchilton emphasizes independent salts; retain reproducible
  per-salt verifier outputs and uncertainty, rather than picking a lucky draw.
- Chemistry: goodpjw2008 reports an exact-one-norm OWL-QN refit; jinusun reports
  the 20 mHa bound makes reducing rank C from 45 to 44 infeasible in their
  tested approach, and describes near-zero remaining constraint slack. A new
  loader synthesis or better constrained factorization is a hypothesis to
  investigate, not a demonstrated improvement.

[ozertuu](https://www.kaggle.com/code/ozertuu/google-quantum-ai-vqcc-33-62344-sota-apex)
reports a chemistry verifier cost of 244,296,642.64, 12,872 Toffolis and 405
qubits in its printed result. Its headline table contains a different Toffoli
count (13,108); use actual official verifier output, not headline summaries,
when comparing. Preserve sources, versions, licenses and notices; inspect
code rather than executing downloaded third-party notebooks with secrets.

## Access and safety blockers

- Sandbox outbound networking does not permit Kaggle; a direct API connection
  failed. GitHub authentication works, but listing repository Actions secrets
  returned HTTP 403, so their presence is unknown. There are no Kaggle
  credential environment variables in this sandbox.
- The repository is public. The competition rules, section B.4.b, restrict
  redistribution of competition data to nonparticipants. Do **not** put raw
  competition data, input datasets, notebook outputs or logs in this public
  repository or publicly accessible Actions artifacts without checking their
  permissions, licenses and the rules. Public source code itself may have
  different terms; record each license and provenance.
- Kaggle entry requires the participant to accept its rules; submission is
  limited to five per day. Access, eligibility, permitted storage, and a
  verified archive all need to be resolved before any submission attempt.
- GitHub Actions cannot eliminate per-turn tool limits or guarantee continuous
  synchronization. Keep checkpoints on this branch and in its single open PR;
  never merge it.

## Next steps

1. Establish authorized Kaggle access and participant-approved, non-public
   storage for the material; verify GitHub Actions permissions. Re-read the
   competition and notebook/dataset licenses. Do not send secrets via chat.
2. Capture a fresh score-sorted top-ten snapshot and acquire each accessible
   notebook's source, exact version, inputs, outputs and logs. Inventory each
   item with sizes, hashes, source URLs and license; record missing items and
   retrieval failures. Notebook references can be shared; restricted files
   cannot be assumed safe in a public PR or artifact.
3. Compare actual content hashes and provenance, review source safely, and run
   unmodified official verifiers across independent salts for each candidate.
   Analyze each full notebook and its inputs, outputs and logs.
4. Build and check the best reproducible portfolio, independently verify the
   complete exact archive, keep logs securely, then submit if authorized and
   inspect Kaggle's returned result. A score above 35.26648 is a research target,
   not a guaranteed outcome.

## GitHub Actions connectivity preflight

A credential-free GET of the competition overview from GitHub-hosted Actions
[succeeded](https://github.com/johnlikescarrot/google-verifiable-quantum-circuit-compilation/actions/runs/47363246056).
This only establishes HTTPS connectivity to that page; it does not prove API
authentication, competition access, download, upload or submission works. An
initial HEAD preflight failed; its logs were inaccessible from this sandbox,
so its reason is unknown. No competition data was stored by either test.
