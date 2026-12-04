#!/usr/bin/env python3
"""Compute the competition geometric mean from three official task costs."""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path


def positive(value: float, name: str) -> float:
    if not math.isfinite(value) or value <= 0:
        raise ValueError(f"{name} must be finite and positive")
    return value


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--invsqrt", type=float, required=True, help="official invsqrt cost")
    parser.add_argument("--dqi", type=float, required=True, help="official DQI cost")
    parser.add_argument("--dfthcsos", type=float, required=True, help="official chemistry cost")
    parser.add_argument("--target", type=float, default=35.26648)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    costs = {
        "invsqrt": positive(args.invsqrt, "invsqrt"),
        "dqi": positive(args.dqi, "dqi"),
        "dfthcsos": positive(args.dfthcsos, "dfthcsos"),
    }
    # Reference costs published in the competition material and reproduced by
    # the official baseline verifiers. They are recorded explicitly so a score
    # can never be inferred from an unlabeled notebook claim.
    # Exact values, as read from the verifier receipts by a public notebook
    # (prvsiyan v76) and confirmed by reproducing the published 33.62342.
    references = {
        "invsqrt": 2076774.233715282,
        "dqi": 24439463583672.93,
        "dfthcsos": 3355599588.3155365,
    }
    ratios = {name: references[name] / costs[name] for name in costs}
    score = math.exp(sum(math.log(value) for value in ratios.values()) / 3)
    result = {
        "costs": costs,
        "reference_costs": references,
        "task_improvements": ratios,
        "score": score,
        "target": args.target,
        "meets_target": score > args.target,
        "required_product_improvement_over_33_62344": args.target / 33.62344,
    }
    text = json.dumps(result, indent=2, sort_keys=True)
    print(text)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(text + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
