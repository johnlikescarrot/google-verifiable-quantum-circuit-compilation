# Manifests

Small, human-readable records of every asset set / submission we use:

* `inventory_summary.json` - what `scripts/fetch_public_assets.py` found
  (written by the `inventory` job; the full listing with hashes lives in the
  git-ignored `data/assets/inventory.json`).
* `portfolio_*.json` - membership (file + sha256 + task ratio) of each
  `submission.zip` we build, produced by `scripts/build_submission.py`.
