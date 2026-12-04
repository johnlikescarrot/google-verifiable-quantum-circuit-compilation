# Google Verifiable Quantum Circuit Compilation — Top-10 download & best submission

Download **all 10 highest-scoring public notebooks** for
[Google Quantum AI – Verifiable Quantum Circuit Compilation](https://www.kaggle.com/competitions/google-verifiable-quantum-circuit-compilation)
(`sortBy=scoreDescending`), analyse them in depth, and build a
`submission.zip` that beats the current leaderboard best **35.26648**
(Entangled Team). Public-notebook frontier is **33.62344**; see
`docs/ANALYSIS.md` and `docs/OPTIMIZATION.md` for how to close the gap.

## Quick start (GitHub Actions)

1. **Kaggle credentials** (one-time):
   - Go to https://www.kaggle.com/settings/api → *Generate New Token* → save `kaggle.json`.
   - Accept the competition rules: https://www.kaggle.com/competitions/google-verifiable-quantum-circuit-compilation → *Join Competition*.
2. **Add secrets** in this repo: *Settings → Secrets and variables → Actions*:
   - `KAGGLE_USERNAME` = username from `kaggle.json`
   - `KAGGLE_KEY` = key from `kaggle.json`
3. **Run the workflow**: *Actions → Download Top-10 & Build Submission → Run workflow*.
   - `submit_to_kaggle=true` (optional) submits the built zip via the API.
   - `verify_full=true` runs all three verifiers (~45 min); default is fast (chemistry only).
4. **Download artifacts**: `top10-downloaded`, `submission` (`submission.zip`), `analysis-report`.

The workflow (`.github/workflows/download-top10.yml`) does:
- `scripts/download_top10.py` — lists kernels with
  `kernels_list(competition=..., sort_by="scoreDescending", page_size=10)`,
  then `kernels_pull` (code+metadata), `kernels_output` (submission.zip + logs),
  `kernels_list_files`, plus competition data and the starter-kit + referenced datasets.
- `scripts/analyze.py` — inventories/hashes every component, picks the
  best-per-task portfolio (invsqrt `19ac00a3`, dqi `3fb3bafb`, chemistry
  `27ee56ef` + 15 loaders), writes `submission.zip` + `analysis_report.json`.
- `scripts/verify_submission.py` — structure check + official verifiers.

## Local run

```bash
pip install -r requirements.txt
export KAGGLE_USERNAME=... KAGGLE_KEY=...
python scripts/download_top10.py --competition google-verifiable-quantum-circuit-compilation --top-n 10 --out-dir ./downloaded
python scripts/analyze.py --downloaded ./downloaded --competition-data ./competition_data/unzipped --out ./submission.zip --report ./analysis_report.json
python scripts/verify_submission.py --submission ./submission.zip --competition-data ./competition_data/unzipped --fast
```

Without Kaggle credentials the pipeline falls back to the competition
`sample_submission` (score 1.0) so it always produces a valid archive.
The 33.62+ portfolio requires the API download (run in Actions).

## Submission format

`submission.zip` must contain exactly:
- `invsqrt.kmb` (or `.kmx`)
- `dqi.kmb` (or `.kmx`)
- `dfthcsos/angle_k_0.kmb … angle_k_<n-1>.kmb` (no gaps)
- `dfthcsos/submission.npz` (`U, W, H2_I, H1_I, Hsym_lower, tree_edges`)

Scoring takes ~45 min on Kaggle. See `verifiers/dfthcsos/SCORING_README.md`
in the competition data.

## Beating 35.26648

From 33.62344 you need **+15.4% product** (e.g. DQI shared-denominator
−3.1% + new chemistry table −1.9% + invsqrt qubit reduction). The levers,
audits and what-not-to-do are documented in `docs/OPTIMIZATION.md`.
`scripts/optimize.py` records the safe steps; the DQI rebuild and new
chemistry table must be incorporated from the downloaded outputs and
re-verified with `--full`.

## Layout

```
.github/workflows/download-top10.yml  # Actions: download → build → verify → (submit)
scripts/download_top10.py             # Kaggle API: top-10 + data + datasets
scripts/analyze.py                    # inventory, best-per-task, build submission.zip
scripts/verify_submission.py          # official verifiers (fast/full)
scripts/optimize.py                   # documented levers to exceed 35.26648
docs/ANALYSIS.md                      # in-depth analysis of the top-10
docs/OPTIMIZATION.md                  # how to exceed 35.26648
requirements.txt                      # kickmix, numpy, scipy, kaggle
```

## License

Apache-2.0 (competition data, verifiers, kickmix). Reused public circuits
keep their authors' licenses; see the notebooks' credits in `docs/ANALYSIS.md`.
