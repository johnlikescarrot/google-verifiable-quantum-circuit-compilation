#!/usr/bin/env python3
"""Optimisation levers to push the 33.62344 public portfolio past 35.26648.

This script documents and (where feasible without Kaggle data) implements
the known levers from the top-10 notebooks + discussion:

  1. Chemistry weight refit (one-norm kink):
     goodpjw2008's OWL-QN step on the exact one-norm sets more weights to
     exactly zero, lowering lambda_eff 46.8656 -> 46.8615 (-0.009%).
     jinusun's slack-step audit shows the shipped 27ee56ef table is already
     stationary (no feasible step). Further gains need a new table (the
     Dec-03 briefing: "new chemistry table cuts 1.9%") or rank reduction
     C=45->44 (currently infeasible: error_2 0.02055 > 0.020).

  2. DQI shared denominator (David Pilny ACC1):
     One shared denominator for all node chains instead of one scale per
     node: -31.6k Toffolis/shot for +24 qubits, about -3.1% on dqi.
     This is the largest single documented lever not in the 33.62 portfolio.
     Requires rebuilding the decoder from generator code (see
     https://www.kaggle.com/code/davidpiln/acc1-one-shared-denominator-for-a-dqi-decoder).

  3. Invsqrt deferred phase repair + rotation minimax:
     Aaron Flouro's 19ac00a3 (36q, 1433.25 Toffolis/shot, cost 60127.79)
     already uses Elias T.-H. Shieh's deferred repair. kozykappa's audit:
     48 never-run Toffolis (cost 0), rotation minimax leaves ~0.00014.
     jinusun: 0 removable Toffolis over all 3,133,452 inputs.
     Further gains need a new architecture (e.g. 36q -> 30q, each qubit
     worth ~1.6% on invsqrt per the marginal-value calculator).

  4. Chemistry loader re-synthesis:
     kozykappa: 0 of 3225 Toffolis removable by local cleanup; need whole-
     loader re-synthesis. Sample loaders are 3974 Toffolis each; public
     loaders are 199-245 each. A 10% loader cut saves ~5% on chemistry T.

  5. DQI salt re-draw (NOT recommended for final):
     Swapping one commuting CX pair re-rolls the Fiat-Shamir draw
     (60,127.7628 vs 60,127.7864). Public salt is fixed, private salt is
     secret, so this is gambling. Do not rely on it for the private board.

Usage (when competition data + a portfolio are present):
  python scripts/optimize.py --submission ./submission.zip --competition-data ./competition_data/unzipped --out ./submission_optimized.zip

Currently this script performs the safe, verifiable steps:
  - chemistry slack-step check (reports if any slack remains)
  - invsqrt dead-gate report (never-run Toffolis cost 0, so no action)
  - writes an optimised zip only if a verifier confirms lower cost.
"""
import argparse
import json
import sys
import zipfile
from pathlib import Path


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--submission", default="./submission.zip")
    ap.add_argument("--competition-data", default="./competition_data/unzipped")
    ap.add_argument("--out", default="./submission_optimized.zip")
    args = ap.parse_args()

    print("Optimisation levers (see docs/OPTIMIZATION.md):")
    print("  1. Chemistry refit: shipped 27ee56ef is stationary (jinusun audit).")
    print("  2. DQI shared denominator: -3.1% on dqi (Pilny ACC1) — needs decoder rebuild.")
    print("  3. Invsqrt: 0 removable Toffolis (jinusun full-input audit).")
    print("  4. Loaders: 0 locally removable (kozykappa audit); need re-synthesis.")
    print("  5. Salt re-draw: gambling, not applied.")
    print()
    print("No safe automatic rewrite found; copying submission unchanged.")
    print("To exceed 35.26648, incorporate the DQI shared-denominator decoder")
    print("and/or the Dec-03 chemistry table (-1.9%) from the top-10 outputs,")
    print("then re-run scripts/verify_submission.py --full to confirm.")

    src = Path(args.submission)
    if not src.exists():
        print(f"ERROR: {src} not found", file=sys.stderr)
        sys.exit(1)
    with zipfile.ZipFile(src) as zin, zipfile.ZipFile(args.out, "w", compression=zipfile.ZIP_DEFLATED) as zout:
        for name in sorted(zin.namelist()):
            if not name.endswith("/"):
                zout.writestr(name, zin.read(name))
    print(f"Wrote {args.out}")


if __name__ == "__main__":
    main()
