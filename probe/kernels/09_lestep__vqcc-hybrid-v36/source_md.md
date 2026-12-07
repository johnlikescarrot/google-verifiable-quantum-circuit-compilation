Block-by-block description of the script

Block 0. Imports and environment discovery
Detects whether the code runs on Kaggle (/kaggle/input exists). Locates the root folder of the google-verifiable-quantum-circuit-compilation competition and its kickmix and verifiers subfolders. Adds kickmix to sys.path and imports the kickmix module. Sets the working directory: /kaggle/working on Kaggle, ../out locally.

Block 1. Portfolio selection + version and hash checks
PORTFOLIO_WHITELIST — list of (substring in ZIP path, portfolio label) pairs. Currently two portfolios are active: alex_33_32 and maoxin_33_314 (the rest are commented out).
PUB_ZIPS — all submission.zip and .qzip files found under /kaggle/input.
get_notebook_version() — reads kernel-metadata.json and receipt.json next to the ZIP, extracts version, update date, and receipt.
sha256_file() — streaming SHA-256 of a file.
For each ZIP whose path contains a whitelist substring:
the portfolio label is determined;
version and receipt.json are read; if receipt contains submission_sha256 (at top level or under root), it is stored in EXPECTED_ZIP_HASHES;
the actual SHA-256 of the ZIP is computed and compared to the reference (on mismatch — a possible-tampering warning, but execution continues);
the ZIP is extracted to WORK/portfolios/<label> (the old folder is removed);
the portfolio is accepted only if invsqrt.kmb, dqi.kmb, and the dfthcsos/ folder are present after extraction.
Output: PORTFOLIOS (label → path), VERSION_INFO, EXPECTED_ZIP_HASHES.

Block 2. Results cache
CACHE_PATH = WORK/verified_cache.json. If the file exists it is loaded, otherwise CACHE = {}.
cache_key(portfolio, task, salt) → string "portfolio||task||salt".
cache_get() — reads a record (no special SKIP handling).
cache_set() — atomic write via .tmp + replace (written on every result).

Block 3. Running verifiers via subprocess
ENV — environment with PYTHONPATH=VER:KICKMIX_DIR, OMP_NUM_THREADS=1, OPENBLAS_NUM_THREADS=1.
WORKER — generated worker.py that:
accepts task, portfolio_dir, salt, out_path;
for invsqrt calls verify_submission_invsqrt with ProblemSpecInvSqrt.for_n_p(10) and max_workers=4;
for dqi calls verify_submission_dqi with ProblemSpecDQI.benchmark_instance() and max_workers=2;
for dfthcsos calls verify on the dfthcsos folder;
serializes the result (status, score, qubits, Toffoli, errors, lambda_eff, error_1/2, time) to JSON.
call_worker() — launches the worker via subprocess.run with an 8-hour timeout, reads the JSON result, handles TIMEOUT and non-zero returncode.

Block 4. Run over all portfolios
SALTS = ['', 'private_alpha', 'private_beta', 'private_gamma'], TASKS = ['invsqrt', 'dfthcsos', 'dqi'].
Builds jobs — all (portfolio, task, salt) combinations for which cache_get returned None (i.e., not cached). Special-case filter for alt_dqi (currently inactive since that portfolio is disabled).
ThreadPoolExecutor(max_workers=1) — tasks run sequentially; each result is written to the cache immediately. Output: OK/FAIL with score or status.

Block 5. Tables and GM ranking
df is assembled from CACHE with all records → verification_table.csv.
survival — aggregation by (portfolio, task): survives_all_salts (all PASS and no ERROR/TIMEOUT), n_salts, statuses, score_min, score_max, num_qubits, worst_error_over_tolerance → survival_table.csv + display.
pivot_score — for surviving portfolios (survives_all_salts=True), score_min values per task. If all three tasks are present, computes GM = (invsqrt × dfthcsos × dqi)^(1/3), sorts ascending → portfolio_ranking.csv.

Block 6. Automatic hybridization
best_per_task — for each task, the portfolio with the minimum score_min across all salts among PASS results is selected; SHA-256 of all files for that task is stored.
TARGETS — union of the winning files across all tasks.
FOUND — locates these files by SHA-256 inside all submission.zip files under /kaggle/input (streaming read of ZIP members).
If all files are found — builds WORK/submission_hybrid.zip with fixed date_time=(1980,1,1,0,0,0), compress_type=DEFLATED, external_attr=0o100644; prints size and SHA-256 of the archive.

Block 7. Hybrid verification
Extracts submission_hybrid.zip to WORK/hybrid and registers it as the hybrid portfolio.
For every (task, salt) not yet cached, calls call_worker and stores results in CACHE.
Rebuilds verification_table.csv including the hybrid.

Block 8. Rename the result
Copies submission_hybrid.zip → submission.zip in /kaggle/working (for submission), prints size and SHA-256.

---

License: Other (specified in description)

Description / Credits:

This dataset is a compilation of publicly available quantum circuits and related artifacts from the Google Quantum AI – Verifiable Quantum Circuit Compilation competition. It does not contain original work by the uploader. All components retain their original licenses and authorship.

Source Notebooks:

[33.31 LB | Which Circuits Survive Private Salt?](https://www.kaggle.com/code/alexchilton/33-31-lb-which-circuits-survive-private-salt) by [alex chilton](https://www.kaggle.com/alexchilton). This notebook is the primary source of the submission.zip and receipt.json included in this dataset. The notebook does not state an explicit license on its page; it is included here as publicly shared competition output. All circuits within are credited to alex chilton and the upstream authors referenced in that notebook.

[QCC 33.314 | 37-qubit invsqrt at 60,639](URL) by [maoxin123](https://www.kaggle.com/maoxin123). This notebook is an alternative source for the invsqrt.kmb component. It is released under the Apache 2.0 license. The invsqrt.kmb is credited to maoxin123 and the upstream authors listed in the notebook's credits.

[QCC 33.2905 | 3-Task SOTA Portfolio & Visual Guide](URL) by [rishabhbafnaiiitd](https://www.kaggle.com/rishabhbafnaiiitd). This notebook is an alternative source for the dfthcsos/ component. The notebook does not state an explicit license on its page; it is included here as publicly shared competition output. All circuits within are credited to rishabhbafnaiiitd and the upstream authors referenced in that notebook.

[VQCC Verified 3357 Loader Portfolio](https://www.kaggle.com/code/varianceofx/vqcc-verified-3357-loader-portfolio) by [varianceofx](https://www.kaggle.com/varianceofx). This notebook is an alternative source for the dfthcsos/ component (3357-Toffoli loaders). The notebook does not state an explicit license on its page; it is included here as publicly shared competition output.

[VQCC 33.102 LB | DAG Splicing & Visual Guide](https://www.kaggle.com/code/boristown/vqcc-33-102-lb-dag-splicing-visual-guide) by [boristown](https://www.kaggle.com/boristown) (team 暗黑AGI). This notebook is the source of the dqi.kmb component. It is released under the Apache 2.0 license. The dqi.kmb is credited to tonylica / Entangled Team and the upstream authors listed in the notebook's NOTICE file.

License Summary:

Upstream credits: Each source notebook references and builds upon public work from other competition participants. Please refer to each notebook's own credits section (and receipt.json, if present) for the full list of upstream authors and their licenses.

receipt.json: This file contains verification metadata (status, score, hashes) for the included submission.zip. It is provided for transparency and does not alter the upstream licenses of the circuits themselves.
