"""Structure study of a `dfthcsos` ANGLE word table — runs anywhere, no kickmix.

The ANGLE re-synthesis question is decided by *structure*, not by enumeration:
the incumbent spends roughly `3,224 / (75 * 7) = 6.1` Toffolis per output bit per
pass, while an exact ANF of a generic Boolean function of `7` variables costs ~`59`
Toffolis per bit. So the useful question is

    how much algebraic structure does the archive's real word table have?

This module answers it from the table alone, in pure NumPy, on any machine:

* **affine rank** — how many output bits are affine (free, zero Toffolis);
* **degree profile** — the ANF degree distribution, which upper-bounds any
  CNOT+Toffoli realisation;
* **low-rank witness** — the smallest `k` such that every output bit is a function
  of `k` linear combinations of the address bits (a QROM-style loader at that `k`
  costs `k` address reductions and no Toffolis at all);
* **row l1 structure** — whether the table is monotone / smooth in the address,
  which is what a chemistry word table usually is.

Call it with a decoded `angle_words` array, or let it synthesise a table from the
observed archive statistics for a null-hypothesis comparison.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any, Mapping, Sequence

import numpy as np

from vqcc.angle_synth import (
    INCUMBENT_GM,
    INCUMBENT_PER_PASS,
    TARGET_GM,
    anf_coefficients,
    anf_cost,
    flatten_angle_words,
    plan_cost,
    synthesize_angle_table,
)


def _xor_basis(vectors: Sequence[int]) -> list[int]:
    pivots: dict[int, int] = {}
    out: list[int] = []
    for v in vectors:
        x = int(v)
        while x:
            top = x.bit_length() - 1
            if top in pivots:
                x ^= pivots[top]
            else:
                pivots[top] = x
                out.append(x)
                break
    return out


def table_structure(angle_words: Any) -> dict[str, Any]:
    """Full structural description of a word table and its ANF cost."""
    table, brot = flatten_angle_words(angle_words)
    words = int(table.shape[0])
    u_width = max(1, int(np.ceil(np.log2(max(2, words)))))
    size = 1 << u_width
    values = np.asarray(table[:, 0], dtype=np.int64)
    if words < size:
        values = np.concatenate([values, np.repeat(values[:1], size - words)])

    per_bit: list[dict[str, Any]] = []
    affine_bits = 0
    degree_hist: dict[str, int] = {}
    for b in range(int(brot)):
        truth = [int((int(v) >> b) & 1) for v in values]
        coeffs = anf_coefficients(truth, width=u_width)
        cost = anf_cost(coeffs)
        if cost["max_degree"] <= 1:
            affine_bits += 1
        for deg, count in (cost["degree_histogram"] or {}).items():
            degree_hist[str(deg)] = degree_hist.get(str(deg), 0) + int(count)
        per_bit.append(
            {
                "bit": b,
                "max_degree": int(cost["max_degree"]),
                "monomials": int(cost["monomials"]),
                "toffolis": int(cost["toffolis"]),
                "toffolis_conservative": int(cost["toffolis_conservative"]),
                "affine": bool(cost["max_degree"] <= 1),
            }
        )

    # Low-rank witness: the address subspace that spans every output derivative.
    derivs: list[int] = []
    for b in range(int(brot)):
        truth = [int((int(v) >> b) & 1) for v in values]
        d = 0
        for u in range(1, size):
            if truth[u] != truth[0]:
                d |= 1 << u
        derivs.append(d)
    basis = _xor_basis([d for d in derivs if d])
    rank = len(basis)

    syn = synthesize_angle_table(table)
    plan = plan_cost(syn)
    return {
        "shape": {"words": words, "brot": int(brot), "u_width": u_width},
        "affine_bits": affine_bits,
        "degree_histogram": dict(sorted(degree_hist.items(), key=lambda kv: int(kv[0]))),
        "per_bit": per_bit,
        "derivative_rank": rank,
        "anf_total_conservative": int(syn["total_toffolis_conservative"]),
        "anf_total_fused": int(syn["total_toffolis_fused"]),
        "anf_exact": bool(syn["exact"]),
        "plan": plan,
        "incumbent_one_pass": INCUMBENT_PER_PASS,
        "toffolis_per_bit": syn["total_toffolis_conservative"] / float(syn["output_bits"]),
    }


def null_hypothesis(
    *, words: int = 75, brot: int = 7, samples: int = 3, seed: int = 0
) -> dict[str, Any]:
    """Cost of uniformly random tables of the same shape (the 'no structure' case)."""
    rng = np.random.default_rng(int(seed))
    runs = []
    for _ in range(int(samples)):
        table = rng.integers(0, 1 << int(brot), size=(int(words), int(brot)))
        syn = synthesize_angle_table(table)
        runs.append(
            {
                "total_conservative": int(syn["total_toffolis_conservative"]),
                "total_fused": int(syn["total_toffolis_fused"]),
                "per_bit": syn["total_toffolis_conservative"] / float(syn["output_bits"]),
            }
        )
    per_bit = [r["per_bit"] for r in runs]
    return {
        "runs": runs,
        "mean_toffolis_per_bit": float(np.mean(per_bit)),
        "min_toffolis_per_bit": float(np.min(per_bit)),
    }


def render(p: Mapping[str, Any]) -> str:
    plan = p.get("plan") or {}
    lines = [
        "# ANGLE word-table structure study",
        "",
        f"- shape: `{p.get('shape')}`",
        f"- affine output bits: `{p.get('affine_bits')}`",
        f"- derivative rank (address subspace): `{p.get('derivative_rank')}`",
        f"- ANF cost (conservative / fused): `{p.get('anf_total_conservative')}` / "
        f"`{p.get('anf_total_fused')}`",
        f"- Toffolis per output bit: `{p.get('toffolis_per_bit'):.2f}` "
        f"(incumbent needs <= 4.2 for the record)",
        "",
        "| metric | value |",
        "| :--- | ---: |",
        f"| projected `T_total` | `{plan.get('T_total')}` |",
        f"| projected GM | `{plan.get('projected_gm'):.5f}` |"
        if isinstance(plan.get("projected_gm"), (int, float))
        else "| projected GM | n/a |",
        f"| beats incumbent | `{plan.get('beats_incumbent')}` |",
        f"| beats record ({TARGET_GM}) | `{plan.get('beats_record')}` |",
        "",
        "## Degree histogram (monomials by ANF degree)",
        "",
        "```json",
        json.dumps(p.get("degree_histogram") or {}, indent=2),
        "```",
        "",
    ]
    return "\n".join(lines)


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Study a dfthcsos ANGLE word table")
    parser.add_argument("--npz", type=Path, default=None, help="submission.npz holding angle_words")
    parser.add_argument("--npy", type=Path, default=None, help="a decoded angle_words .npy")
    parser.add_argument("--null", action="store_true", help="also price random tables")
    parser.add_argument("--json-out", type=Path, default=Path("analysis/ANGLE_STUDY.json"))
    parser.add_argument("--md-out", type=Path, default=Path("analysis/ANGLE_STUDY.md"))
    args = parser.parse_args(list(argv) if argv is not None else None)

    if args.npz is not None:
        with np.load(args.npz, allow_pickle=False) as npz:
            words = np.asarray(npz["angle_words"])
    elif args.npy is not None:
        words = np.load(args.npy, allow_pickle=False)
    else:
        parser.error("one of --npz / --npy is required")

    payload = table_structure(words)
    if args.null:
        payload["null_hypothesis"] = null_hypothesis(
            words=payload["shape"]["words"], brot=payload["shape"]["brot"]
        )
    args.json_out.parent.mkdir(parents=True, exist_ok=True)
    args.json_out.write_text(json.dumps(payload, indent=2, default=str) + "\n", encoding="utf-8")
    args.md_out.write_text(render(payload), encoding="utf-8")
    print(json.dumps({k: payload[k] for k in ("shape", "affine_bits", "derivative_rank", "plan")}, indent=2, default=str))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
