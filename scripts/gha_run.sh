#!/usr/bin/env bash
set -euo pipefail

ACTION="${1:-collect}"
SUB_PATH="${2:-submission.zip}"
MSG="${3:-VQCC Givens+OWL-QN Chemistry + LP InvSqrt + Multi-Salt Hardened DQI}"

echo "Running ACTION=$ACTION"

# Free ~25 GB of preinstalled runner toolchains if running on GitHub Actions
if [ "${GITHUB_ACTIONS:-}" = "true" ]; then
  echo "Freeing unused runner disk space..."
  sudo rm -rf /usr/local/lib/android /usr/share/dotnet /opt/ghc /usr/local/share/boost || true
  df -h
fi

if [ "$ACTION" = "collect" ]; then
  mkdir -p logs gha_sync
  python3 scripts/gha_kaggle_collect.py 2>&1 | tee logs/collect.log

  # Install kickmix wheel from competition archive or PyPI
  pip install --quiet kickmix scipy numpy sympy || true
  for whl in kaggle_bundle/competition/extracted/**/*.whl kaggle_bundle/competition/extracted/*.whl; do
    if [ -f "$whl" ]; then
      pip install --quiet "$whl" || true
    fi
  done

  # Run our frontier optimizer, verifier, and dual-bundle packager
  python3 scripts/build_and_verify_frontier.py 2>&1 | tee logs/frontier_opt.log
  cp logs/frontier_opt.log gha_sync/frontier_opt.log || true

  cp logs/collect.log gha_sync/collect.log || true
  cp kaggle_bundle/inventory.json gha_sync/inventory.json || true
  cp kaggle_bundle/top10_manifest.json gha_sync/top10_manifest.json || true
  cp kaggle_bundle/kaggle_cli_kernels_list.csv gha_sync/kaggle_cli_kernels_list.csv || true

  # Copy top10 notebooks (.ipynb/.py), metadata, logs, receipts (<15MB per file)
  rm -rf gha_sync/top10_submissions
  mkdir -p gha_sync/top10_submissions
  rsync -av --max-size=15m --exclude='*.zip' --exclude='*.bin' kaggle_bundle/top10_submissions/ gha_sync/top10_submissions/ || true

  python3 scripts/gha_pack_sync.py || true

  # Submit our two verified bundles (V1 Frontier+ and V2 Multi-Salt Zero-Fail) to Kaggle if credentials are set
  if [ -f "work_frontier/submission_v1_frontier_plus.zip" ]; then
    echo "Submitting V1 (Frontier+ Givens+OWL-QN + LP InvSqrt + 6-anchor DQI)..."
    kaggle competitions submit -c google-verifiable-quantum-circuit-compilation \
      -f work_frontier/submission_v1_frontier_plus.zip \
      -m "V1 Frontier+: O(45) Givens+OWL-QN chemistry refit + 33-angle LP invsqrt + 6-anchor DQI" \
      2>&1 | tee gha_sync/submit_v1.log || true
    sleep 5
  fi

  if [ -f "work_frontier/submission_v2_multisalt_zero_fail.zip" ]; then
    echo "Submitting V2 (Multi-Salt Zero-Fail Hardened DQI + Optimized Chemistry/InvSqrt)..."
    kaggle competitions submit -c google-verifiable-quantum-circuit-compilation \
      -f work_frontier/submission_v2_multisalt_zero_fail.zip \
      -m "V2 MultiSalt Hardened: 0-fail multi-salt DQI + O(45) Givens+OWL-QN chemistry + LP invsqrt" \
      2>&1 | tee gha_sync/submit_v2.log || true
    sleep 5
  fi

  kaggle competitions submissions -c google-verifiable-quantum-circuit-compilation -v > gha_sync/submissions_status.csv 2>&1 || true
  cat gha_sync/submissions_status.csv || true

  du -sh gha_sync/* || true

  git config user.name "github-actions[bot]"
  git config user.email "41898282+github-actions[bot]@users.noreply.github.com"
  git pull --rebase origin arena/6657a519-google-verifiable-quantum-circ || true
  git add -f gha_sync/
  git commit -m "Sync optimized frontier bundles, verification receipts, and Kaggle submissions [skip ci]" || true
  git push origin arena/6657a519-google-verifiable-quantum-circ

elif [ "$ACTION" = "submit" ]; then
  python3 -c "import scripts.gha_kaggle_collect as m; m.setup_kaggle_auth()"
  if [ ! -f "$SUB_PATH" ] && [ -d "submission_chunks" ]; then
    cat submission_chunks/part_* > /tmp/submission.zip
    SUB_PATH="/tmp/submission.zip"
  fi
  ls -lh "$SUB_PATH"
  mkdir -p gha_sync
  kaggle competitions submit -c google-verifiable-quantum-circuit-compilation -f "$SUB_PATH" -m "$MSG" 2>&1 | tee gha_sync/last_submit.log
  sleep 5
  kaggle competitions submissions -c google-verifiable-quantum-circuit-compilation -v > gha_sync/submissions_status.csv 2>&1 || true
  cat gha_sync/submissions_status.csv || true
  git config user.name "github-actions[bot]"
  git config user.email "41898282+github-actions[bot]@users.noreply.github.com"
  git pull --rebase origin arena/6657a519-google-verifiable-quantum-circ || true
  git add -f gha_sync/last_submit.log gha_sync/submissions_status.csv
  git commit -m "Record Kaggle submission status [skip ci]" || true
  git push origin arena/6657a519-google-verifiable-quantum-circ

elif [ "$ACTION" = "check_submissions" ]; then
  python3 -c "import scripts.gha_kaggle_collect as m; m.setup_kaggle_auth()"
  mkdir -p gha_sync
  kaggle competitions submissions -c google-verifiable-quantum-circuit-compilation -v > gha_sync/submissions_status.csv 2>&1
  cat gha_sync/submissions_status.csv
  git config user.name "github-actions[bot]"
  git config user.email "41898282+github-actions[bot]@users.noreply.github.com"
  git pull --rebase origin arena/6657a519-google-verifiable-quantum-circ || true
  git add -f gha_sync/submissions_status.csv
  git commit -m "Update Kaggle submissions status [skip ci]" || true
  git push origin arena/6657a519-google-verifiable-quantum-circ
fi
