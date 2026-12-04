"""Exact code-bound screen for rank <=13 decompositions of GF(8)[eps]/eps^2."""
import json
import time
from pathlib import Path

import z3

ROOT = Path(__file__).resolve().parent


def gf8_mul(a: int, b: int) -> int:
    p = 0
    for i in range(3):
        if (b >> i) & 1:
            p ^= a << i
    for i in range(4, 2, -1):
        if (p >> i) & 1:
            p ^= 0b1011 << (i - 3)
    return p


def dual_mul(x: int, y: int) -> int:
    a0, a1 = x & 7, (x >> 3) & 7
    b0, b1 = y & 7, (y >> 3) & 7
    return gf8_mul(a0, b0) | ((gf8_mul(a0, b1) ^ gf8_mul(a1, b0)) << 3)


def matrix_rank(rows: list[int]) -> int:
    pivots = {}
    for row in rows:
        while row:
            p = row.bit_length() - 1
            if p in pivots:
                row ^= pivots[p]
            else:
                pivots[p] = row
                break
    return len(pivots)


def slice_rank(lam: int) -> int:
    rows = []
    for i in range(6):
        row = 0
        for j in range(6):
            if (dual_mul(1 << i, 1 << j) & lam).bit_count() & 1:
                row |= 1 << j
        rows.append(row)
    return matrix_rank(rows)


def main() -> None:
    # Every tensor decomposition of length <=13 induces a binary [r,6] output
    # code: its t-th coordinate is lambda -> lambda(c_t). For every lambda,
    # wt(lambda(c_t)) >= rank of the corresponding matrix slice, since the
    # slice is a sum of that many rank-one matrices.
    ranks = {lam: slice_rank(lam) for lam in range(1, 64)}
    low = [lam for lam, r in ranks.items() if r == 3]
    high = [lam for lam, r in ranks.items() if r == 6]
    assert len(low) == 7 and len(high) == 56
    assert all(slice_rank(lam) in (3, 6) for lam in range(1, 64))
    assert set(low) == set(range(1, 8)), "rank-3 forms must be the canonical 3D subspace"
    assert all((x ^ y) in set(low) | {0} for x in low for y in low)

    # The rank-3 forms are a 3-dimensional subspace. By changing the basis of
    # the six message coordinates, any such subspace can be called {1,...,7};
    # the feasibility of the induced code depends only on this split.
    counts = {c: z3.Int(f"n_{c}") for c in range(1, 64)}
    solver = z3.SolverFor("QF_LIA")
    solver.add(*[n >= 0 for n in counts.values()])
    solver.add(z3.Sum(list(counts.values())) <= 13)
    for lam in range(1, 8):
        solver.add(z3.Sum([n for c, n in counts.items() if (lam & c).bit_count() & 1]) >= 3)
    for lam in range(8, 64):
        solver.add(z3.Sum([n for c, n in counts.items() if (lam & c).bit_count() & 1]) >= 6)

    start = time.time()
    answer = solver.check()
    elapsed = time.time() - start
    result = {
        "result": str(answer).upper(),
        "maximum_length": 13,
        "output_code_dimension": 6,
        "rank3_slice_forms": len(low),
        "rank6_slice_forms": len(high),
        "rank3_form_labels": low,
        "constraints": 63,
        "elapsed_seconds": round(elapsed, 3),
        "scope": "Exact necessary-condition search over all binary output-code column multisets of length at most 13. An UNSAT result rules out every rank<=13 tensor decomposition; SAT only shows the code bound is inconclusive and does not give a tensor decomposition.",
    }
    if answer == z3.sat:
        model = solver.model()
        columns = []
        for c, n in counts.items():
            columns.extend([c] * model.eval(n).as_long())
        result["columns"] = columns
        result["column_count"] = len(columns)
        result["codeword_weights"] = {
            str(lam): sum((lam & c).bit_count() & 1 for c in columns)
            for lam in range(1, 64)
        }
        result["all_slice_weight_bounds_pass"] = all(
            result["codeword_weights"][str(lam)] >= ranks[lam] for lam in range(1, 64)
        )
        assert result["all_slice_weight_bounds_pass"]
    else:
        result["interpretation"] = "No [r,6] binary code of length r<=13 can meet the output-slice rank weight constraints, so the local algebra tensor rank is at least 14."
    out = ROOT / "dual_field_output_code_rank13_bound.json"
    out.write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
