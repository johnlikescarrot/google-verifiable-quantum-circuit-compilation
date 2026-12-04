#!/usr/bin/env bash
set -euo pipefail

ACTION="${1:-collect}"
SUB_PATH="${2:-submission.zip}"
MSG="${3:-VQCC optimized submission}"

echo "Running ACTION=$ACTION"

if [ "$ACTION" = "collect" ]; then
  mkdir -p logs gha_sync
  python3 scripts/gha_kaggle_collect.py 2>&1 | tee logs/collect.log

  cp logs/collect.log gha_sync/collect.log || true
  cp kaggle_bundle/inventory.json gha_sync/inventory.json || true
  cp kaggle_bundle/top10_manifest.json gha_sync/top10_manifest.json || true
  cp kaggle_bundle/kaggle_cli_kernels_list.csv gha_sync/kaggle_cli_kernels_list.csv || true

  # Copy all top10 notebooks (.ipynb/.py), metadata, logs, receipts, small outputs (<20MB per file)
  rm -rf gha_sync/top10_submissions
  mkdir -p gha_sync/top10_submissions
  rsync -av --max-size=20m kaggle_bundle/top10_submissions/ gha_sync/top10_submissions/ || true

  python3 scripts/gha_pack_sync.py

  # Compress unique_top10_members with zstd -19 and split into 45MB chunks
  if [ -d "kaggle_bundle/unique_top10_members" ]; then
    rm -rf gha_sync/unique_members_chunks
    mkdir -p gha_sync/unique_members_chunks
    tar -cf - -C kaggle_bundle unique_top10_members | zstd -19 -T0 | split -b 45M - gha_sync/unique_members_chunks/part_
    ls -lh gha_sync/unique_members_chunks/
  fi

  # Sync competition verifiers, paper, starter_kit, leaderboard, and sample_submission
  if [ -d "kaggle_bundle/competition" ]; then
    rm -rf gha_sync/competition_chunks gha_sync/competition_files
    mkdir -p gha_sync/competition_chunks gha_sync/competition_files
    rsync -av --max-size=15m --exclude='*.kmb' --exclude='*.kmx' kaggle_bundle/competition/ gha_sync/competition_files/ || true
    tar -cf - -C kaggle_bundle/competition . | zstd -19 -T0 | split -b 45M - gha_sync/competition_chunks/part_
    COMP_CHUNK_KB=$(du -sk gha_sync/competition_chunks | awk '{print $1}')
    echo "Competition chunks total KB: $COMP_CHUNK_KB"
    if [ "$COMP_CHUNK_KB" -gt 250000 ]; then
      rm -rf gha_sync/competition_chunks/*
      tar -cf - -C kaggle_bundle/competition \
        extracted/verifiers \
        extracted/kickmix \
        extracted/verifiable_circuit_compilation.pdf \
        starter_kit \
        leaderboard \
        2>/dev/null | zstd -19 -T0 | split -b 45M - gha_sync/competition_chunks/part_
    fi
    ls -lh gha_sync/competition_chunks/
  fi

  # Copy code/scripts/notebooks/logs from referenced_inputs
  if [ -d "kaggle_bundle/referenced_inputs" ]; then
    rm -rf gha_sync/referenced_inputs_code
    mkdir -p gha_sync/referenced_inputs_code
    rsync -av --max-size=10m \
      --include='*/' \
      --include='*.py' \
      --include='*.ipynb' \
      --include='*.md' \
      --include='*.json' \
      --include='*.txt' \
      --include='*.log' \
      --exclude='*' \
      kaggle_bundle/referenced_inputs/ gha_sync/referenced_inputs_code/ || true
  fi

  du -sh gha_sync/* || true

  git config user.name "github-actions[bot]"
  git config user.email "41898282+github-actions[bot]@users.noreply.github.com"
  git pull --rebase origin arena/6657a519-google-verifiable-quantum-circ || true
  git add -f gha_sync/
  git commit -m "Sync full top-10 Kaggle submissions, logs, verifiers, and artifacts [skip ci]" || true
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
