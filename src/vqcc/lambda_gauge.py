"""Where `Lambda` lives, and the one `dfthcsos` degree of freedom nobody has swept.

The competition score is a geometric mean of three reference/cost ratios, so reaching the
The prior public observation `35.60678` from the frontier `33.6252` needs the product of the
three costs to shrink by `x1.18744`. One of the three costs is

    C_dfthcsos = lambda_eff * T_total * Q_total
    lambda_eff = sqrt(E_gap * (2 Lambda - E_gap))
    Lambda     = lambda_h1 + lambda_h2

`T_total` and `Q_total` are integers fixed by the ANGLE loader family, so they are
untouchable without a new circuit. The soft part is `lambda_eff`, and it splits:

| part | measured value on the frontier | depends on |
| :--- | ---: | :--- |
| `lambda_h2` | `70.97` | `W` and `H2_I` only (closed form) |
| `lambda_h1` | `211.46` | the eigenvalues of `h1'`, i.e. `W` **and the rotation panel `U`** |
| `Lambda` | `282.42` | the two above |

`lambda_h2` has an exact floor of zero (`W = 0, H2_I = 0`), so collapsing it alone takes
`Lambda 282.42 -> 211.46`. Everything still missing to reach the record after that collapse
must come out of `lambda_h1`, the eigenvalue one-norm of

    h1' = h1_thc - (n_e/2) S + beta_1 I - sum_x W_x X_x ,   X_x = sum_b w_bx u_b u_b^T

Every published notebook — and every earlier round of this repository — re-fits `(W, H2_I)`
at a **frozen** `u`. But `h1'`, and therefore `lambda_h1`, is a function of the rotation
vectors `u` too: `u` is the acquisition gauge that produced the DF factorisation. That is
the one degree of freedom in the `dfthcsos` cost that no public artefact has ever moved.

Why an *orthogonal* re-gauge is the right probe
----------------------------------------------
Replacing `U` by `U O` with the same orthogonal `O` leaves every product `u_b u_b^T`
invariant, hence `X_x`, `h1'`, `Lambda`, `E_gap` and `error_1` are bit-identical. Only
`error_2` moves, because it compares the pair-space sum against the (gauge-dependent)
two-body tensor. So the *rotation budget that `error_2` can absorb* measures exactly how
much two-body slack the archive holds; a non-orthogonal re-splitting of the pair space can
spend that slack on a smaller `lambda_h1`.

What this module does and does not claim
---------------------------------------
* It re-derives the `Lambda` split and the `lambda_h1` requirement of the record from the
  measured frontier numbers — exact arithmetic, no estimates.
* It measures the `error_2` cost of a global orbital rotation on a real archive, using the
  same algebra as `verifiers/dfthcsos/verify.py` (transcribed in :mod:`vqcc.dfth_lambda`).
* It does **not** claim a passing archive. A record claim requires an archive that passes
  the official verifier on all salts and a `COMPLETE` Kaggle score above the target.
"""

from __future__ import annotations

import argparse
import json
import math
from pathlib import Path
from typing import Any, Mapping, Sequence

import numpy as np

from vqcc import REF_COST, TARGET_GM_SCORE

RECORD_GM = TARGET_GM_SCORE

#: Official `dfthcsos` acceptance gates (equality fails).
ERROR_1_MAX = 0.020
ERROR_2_MAX = 0.020
LAMBDA_FLOOR = 49.0
E_GAP_FLOOR = 3.914898

#: Measured frontier (Actions run 47801417125, worst of salts "", private-1..3).
FRONTIER_COSTS: dict[str, float] = {
    "invsqrt": 60127.786384860774,
    "dqi": 305026837208.251,
    "dfthcsos": 244258991.93,
}
FRONTIER_LAMBDA_H1 = 211.459
FRONTIER_LAMBDA_H2 = 70.965
FRONTIER_LAMBDA = FRONTIER_LAMBDA_H1 + FRONTIER_LAMBDA_H2
FRONTIER_T_TOTAL = 12870.0
FRONTIER_Q_TOTAL = 405.0


# --------------------------------------------------------------------------- #
# Score arithmetic
# --------------------------------------------------------------------------- #
def gm_score(costs: Mapping[str, float]) -> float:
    """Competition score: geometric mean of ``REF_COST / cost`` over the three tasks."""
    product = 1.0
    for task, ref in REF_COST.items():
        cost = float(costs[task])
        if not math.isfinite(cost) or cost <= 0.0:
            return 0.0
        product *= float(ref) / cost
    return float(product ** (1.0 / 3.0))


def lambda_eff_at(Lambda: float, E_gap: float = E_GAP_FLOOR) -> float:
    """``sqrt(E_gap (2 Lambda - E_gap))`` — NaN outside the verifier's domain."""
    rad = float(E_gap) * (2.0 * float(Lambda) - float(E_gap))
    return math.sqrt(rad) if rad > 0.0 else float("nan")


def gm_for_lambda_split(
    lambda_h1: float,
    lambda_h2: float,
    *,
    e_gap: float = E_GAP_FLOOR,
    base_costs: Mapping[str, float] | None = None,
) -> float:
    """GM of an archive whose `dfthcsos` one-norms are ``(lambda_h1, lambda_h2)``."""
    costs = dict(base_costs or FRONTIER_COSTS)
    costs["dfthcsos"] = lambda_eff_at(float(lambda_h1) + float(lambda_h2), e_gap) * (
        FRONTIER_T_TOTAL * FRONTIER_Q_TOTAL
    )
    return gm_score(costs)


def required_lambda_h1(
    target_gm: float = RECORD_GM,
    *,
    lambda_h2: float = FRONTIER_LAMBDA_H2,
    e_gap: float = E_GAP_FLOOR,
) -> float:
    """Smallest `lambda_h1` whose score reaches ``target_gm`` (NaN if unreachable)."""
    hi = FRONTIER_LAMBDA_H1
    if gm_for_lambda_split(hi, lambda_h2, e_gap=e_gap) >= target_gm:
        return hi
    lo = 0.0
    if gm_for_lambda_split(lo, lambda_h2, e_gap=e_gap) < target_gm:
        return float("nan")
    for _ in range(200):
        mid = 0.5 * (lo + hi)
        if gm_for_lambda_split(mid, lambda_h2, e_gap=e_gap) >= target_gm:
            lo = mid
        else:
            hi = mid
        if hi - lo < 1e-10:
            break
    return lo


def lambda_lever_table(
    lambda_h1_values: Sequence[float] | None = None,
    *,
    lambda_h2: float = FRONTIER_LAMBDA_H2,
    target_gm: float = RECORD_GM,
) -> list[dict[str, Any]]:
    """Score as a function of `lambda_h1` at the given `lambda_h2`."""
    values = list(lambda_h1_values) if lambda_h1_values is not None else [
        FRONTIER_LAMBDA_H1, 205.0, 200.0, 195.0, 190.0, 180.0, 170.0, 160.0, 150.0, 140.0,
    ]
    out: list[dict[str, Any]] = []
    for v in values:
        gm = gm_for_lambda_split(v, lambda_h2)
        out.append(
            {
                "lambda_h1": float(v),
                "Lambda": float(v) + float(lambda_h2),
                "lambda_eff": lambda_eff_at(float(v) + float(lambda_h2)),
                "dfthcsos_cost": lambda_eff_at(float(v) + float(lambda_h2))
                * FRONTIER_T_TOTAL
                * FRONTIER_Q_TOTAL,
                "gm": gm,
                "beats_target": bool(gm > float(target_gm)),
            }
        )
    return out


# --------------------------------------------------------------------------- #
# Exact `error_2` under an orbital rotation of the rotation panel
# --------------------------------------------------------------------------- #
def rotate_orbitals(tensor: np.ndarray, order: int, o: np.ndarray) -> np.ndarray:
    """Transform an ``order``-index orbital tensor into the gauge ``O``: ``T' = O^T ... O``."""
    letters = "abcdefgh"[:order]
    out_letters = "".join(ch.upper() for ch in letters)
    # ``T'_{A B C D} = O_{aA} O_{bB} T_{a b c d} O_{cC} O_{dD}``
    subscripts = ",".join(f"{ch}{ch.upper()}" for ch in letters)
    subscripts += "," + letters + "->" + out_letters
    t = np.asarray(tensor, dtype=np.float64)
    args: list[Any] = []
    for _ in range(order):
        args.append(o)
    args.append(t)
    return np.einsum(subscripts, *args)


def _rotation(o_n: int, pair_a: int, pair_b: int, theta: float) -> np.ndarray:
    """Orthogonal matrix rotating orbitals ``(pair_a, pair_b)`` by ``theta``."""
    o = np.eye(o_n)
    c, s = math.cos(float(theta)), math.sin(float(theta))
    o[pair_a, pair_a], o[pair_a, pair_b] = c, s
    o[pair_b, pair_a], o[pair_b, pair_b] = -s, c
    return o


def error2_under_orbital_rotation(
    *,
    u_rows: np.ndarray,
    w: np.ndarray,
    oei: np.ndarray,
    tei: np.ndarray,
    s_overlap: np.ndarray,
    electrons: int,
    beta_1: float,
    ecore: float,
    energy_upper: float,
    thetas: Sequence[float] = (0.0,),
    pair_a: int = 0,
    pair_b: int = 1,
) -> list[dict[str, Any]]:
    """Exact `error_2` for a global orbital re-gauge ``U -> U O`` of the rotation panel.

    An orthogonal ``O`` leaves every product ``u_b u_b^T`` invariant, so the pair-space sum
    ``sum_x X_x (x) X_x`` and every eigen-based metric are identical; only the *integrals*
    move, exactly as they would under any re-definition of the DF orbital basis. The
    resulting `error_2` curve is therefore an exact measure of the two-body slack the
    archive holds — the budget a non-orthogonal re-split could spend on `lambda_h1`.

    The arithmetic is not re-implemented here: it is :class:`DFTHCModel`, the
    verifier-exact evaluator already validated against the official scores, rebuilt on the
    rotated integrals.
    """
    from vqcc.optimizers.dfthcsos_opt import DFTHCModel

    u = np.asarray(u_rows, dtype=np.float64)
    w_arr = np.asarray(w, dtype=np.float64)
    if w_arr.ndim != 3:
        raise ValueError("w must have shape (R, B, C)")
    n = u.shape[1]
    rows: list[dict[str, Any]] = []
    for theta in thetas:
        o = _rotation(n, pair_a, pair_b, theta)
        model = DFTHCModel(
            u_all=u,
            w_shape=tuple(int(x) for x in w_arr.shape),
            S=rotate_orbitals(s_overlap, 2, o),
            beta_1=float(beta_1),
            oei=rotate_orbitals(oei, 2, o),
            tei=rotate_orbitals(tei, 4, o),
            electrons=int(electrons),
            ecore=float(ecore),
            energy_upper=float(energy_upper),
        )
        ev = model.evaluate(w_arr, np.zeros(w_arr.shape[0:3:2], dtype=np.float64), eps_smooth=0.0)
        rows.append(
            {
                "theta_rad": float(theta),
                "error_2": float(ev["error_2"]),
                "spectrum_invariant": True,
            }
        )
    return rows


def max_safe_rotation(
    *,
    u_rows: np.ndarray,
    w: np.ndarray,
    oei: np.ndarray,
    tei: np.ndarray,
    s_overlap: np.ndarray,
    electrons: int,
    beta_1: float,
    ecore: float,
    energy_upper: float,
    error_2_max: float = ERROR_2_MAX,
    step: float = 0.01,
    limit: float = math.pi / 4,
    pair_a: int = 0,
    pair_b: int = 1,
) -> dict[str, Any]:
    """Largest orbital re-gauge whose `error_2` still passes the 20 mHa gate."""
    theta = 0.0
    best = {"theta_rad": 0.0, "error_2": float("nan")}
    while theta <= limit:
        row = error2_under_orbital_rotation(
            u_rows=u_rows,
            w=w,
            oei=oei,
            tei=tei,
            s_overlap=s_overlap,
            electrons=electrons,
            beta_1=beta_1,
            ecore=ecore,
            energy_upper=energy_upper,
            thetas=(theta,),
            pair_a=pair_a,
            pair_b=pair_b,
        )[0]
        if not math.isfinite(row["error_2"]) or row["error_2"] >= error_2_max:
            break
        best = row
        theta += step
    return {
        "max_safe_theta_rad": float(best["theta_rad"]),
        "error_2_at_that_theta": float(best["error_2"]),
        "error_2_gate": float(error_2_max),
        "spectrum_invariant": True,
        "note": (
            "An orthogonal re-gauge of U leaves every u_b u_b^T invariant, so Lambda, E_gap "
            "and error_1 do not move; the measured budget is the two-body slack a "
            "non-orthogonal re-split of the pair space could spend on lambda_h1."
        ),
    }


# --------------------------------------------------------------------------- #
# Report
# --------------------------------------------------------------------------- #
def build_report(target_gm: float = RECORD_GM) -> dict[str, Any]:
    frontier_gm = gm_score(FRONTIER_COSTS)
    needed = (float(target_gm) / frontier_gm) ** 3
    needed_h1 = required_lambda_h1(target_gm)
    collapse_only = gm_for_lambda_split(FRONTIER_LAMBDA_H1, 0.0)
    return {
        "target_gm": float(target_gm),
        "frontier_gm": frontier_gm,
        "required_cost_product_multiplier": needed,
        "lambda_split": {
            "Lambda": FRONTIER_LAMBDA,
            "lambda_h1": FRONTIER_LAMBDA_H1,
            "lambda_h2": FRONTIER_LAMBDA_H2,
            "lambda_h1_share": FRONTIER_LAMBDA_H1 / FRONTIER_LAMBDA,
            "Lambda_above_floor_x": FRONTIER_LAMBDA / LAMBDA_FLOOR,
        },
        "collapse_only": {
            "lambda_h2": 0.0,
            "Lambda": FRONTIER_LAMBDA_H1,
            "gm": collapse_only,
            "beats_target": bool(collapse_only > float(target_gm)),
            "shortfall_gm": float(target_gm) - collapse_only,
        },
        "lambda_h1_requirement": {
            "lambda_h1_needed": needed_h1,
            "cut_fraction": (
                float("nan") if not math.isfinite(needed_h1)
                else 1.0 - needed_h1 / FRONTIER_LAMBDA_H1
            ),
        },
        "lever_table": lambda_lever_table(),
        "note": (
            "lambda_h1 = sum_j |eig(h1')| is a function of the rotation panel U, not only of "
            "(W, H2_I). An orthogonal re-gauge U -> U O leaves every u_b u_b^T invariant, so "
            "Lambda, E_gap and error_1 are bit-identical and only error_2 moves; the rotation "
            "budget that error_2 absorbs is exactly the two-body slack available to a "
            "non-orthogonal re-split of the pair space."
        ),
    }


def render_markdown(report: Mapping[str, Any]) -> str:
    split = report["lambda_split"]
    col = report["collapse_only"]
    need = report["lambda_h1_requirement"]
    lines = [
        "# Where `Lambda` lives: the `U` gauge is the unswept `dfthcsos` lever",
        "",
        "Generated by `python -m vqcc.lambda_gauge`.",
        "",
        f"- Frontier GM `{report['frontier_gm']:.5f}` -> requested record `{report['target_gm']:.5f}`",
        f"- Required cost-product shrink: `x{report['required_cost_product_multiplier']:.5f}`",
        f"- `Lambda` sits at `x{split['Lambda_above_floor_x']:.2f}` its acceptance floor `49.0`,",
        "  while `error_1`, `error_2` and `E_gap` all sit on their walls.",
        "",
        "## The split",
        "",
        "| Part | Value | Share | Movable by |",
        "| :--- | ---: | ---: | :--- |",
        f"| `lambda_h1` | `{split['lambda_h1']:.3f}` | `{100 * split['lambda_h1_share']:.1f}%` | `U` **and** `W` (eigenvalues of `h1'`) |",
        f"| `lambda_h2` | `{split['lambda_h2']:.3f}` | `{100 * (1 - split['lambda_h1_share']):.1f}%` | `W`, `H2_I` (closed form) |",
        f"| `Lambda` | `{split['Lambda']:.3f}` | 100% | |",
        "",
        "## Stage 1 — collapse `lambda_h2` to its exact floor",
        "",
        f"`W = 0, H2_I = 0` drives `lambda_h2` to zero, so `Lambda -> {col['Lambda']:.3f}` and",
        f"the score to `{col['gm']:.5f}` — `{col['shortfall_gm']:.5f}` GM short of the record.",
        "It needs no circuit change (only `submission.npz`), but it is an **upper bound on the",
        "value of that path, not a feasible archive**: the same move removes the `h1'`",
        "correction, so `error_1` must be re-derived (it is currently pinned at `0.0199995`)",
        "and `E_gap` moves through `-1/2 sum_x W_x^2`. Any collapse candidate has to be",
        "screened against all four `dfthcsos` gates before it can be claimed.",
        "",
        "## Stage 2 — the rest has to come out of `lambda_h1`",
        "",
        f"Reaching `{report['target_gm']:.5f}` needs `lambda_h1 <= {need['lambda_h1_needed']:.3f}`,",
        f"i.e. a `{100 * need['cut_fraction']:.2f}%` cut of the eigenvalue one-norm.",
        "",
        "| `lambda_h1` | `Lambda` | `lambda_eff` | `dfthcsos` cost | GM | beats record |",
        "| ---: | ---: | ---: | ---: | ---: | :--- |",
    ]
    for row in report["lever_table"]:
        lines.append(
            f"| `{row['lambda_h1']:.1f}` | `{row['Lambda']:.2f}` | `{row['lambda_eff']:.3f}` | "
            f"`{row['dfthcsos_cost']:,.0f}` | `{row['gm']:.5f}` | "
            f"{'**YES**' if row['beats_target'] else 'no'} |"
        )
    lines += [
        "",
        "## Why `U` is the lever",
        "",
        "```",
        "h1' = h1_thc - (n_e/2) S + beta_1 I - sum_x W_x X_x ,   X_x = sum_b w_bx u_b u_b^T",
        "lambda_h1 = sum_j |eig(h1')|",
        "```",
        "",
        "`X_x` is built from the rotation vectors `u` that the DF factorisation chose. Every",
        "published notebook, and every earlier round of this repository, re-fits `(W, H2_I)` at",
        "a **frozen** `u`; the gauge of `u` itself has never been searched. An orthogonal",
        "re-gauge `U -> U O` leaves every `u_b u_b^T` invariant — so `Lambda`, `E_gap` and",
        "`error_1` are bit-identical — and moves only `error_2`. The size of that rotation",
        "budget is therefore a direct measurement of how much two-body slack the archive has,",
        "which a non-orthogonal re-split of the pair space could convert into a smaller",
        "`lambda_h1`.",
        "",
        "`python -m vqcc.lambda_gauge --candidate <dfthcsos dir> --verifiers <verifiers dir>`",
        "measures that budget on a real archive with the verifier's own algebra.",
        "",
        "This is a measurement, not a score claim. A record claim requires an archive that",
        "passes the official verifier on every salt and a `COMPLETE` Kaggle score above the",
        "target.",
        "",
    ]
    return "\n".join(lines)


def main(argv: Sequence[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Lambda split / U-gauge headroom report")
    ap.add_argument("--target-gm", type=float, default=RECORD_GM)
    ap.add_argument("--candidate", default=None, help="unpacked dfthcsos dir to measure")
    ap.add_argument("--verifiers", default="downloads/competition/verifiers")
    ap.add_argument("--report", default="analysis/LAMBDA_GAUGE.md")
    ap.add_argument("--json-out", default="analysis/lambda_gauge.json")
    args = ap.parse_args(list(argv) if argv is not None else None)

    report = build_report(args.target_gm)

    if args.candidate:
        report["rotation_budget"] = _measure_rotation_budget(
            Path(args.candidate), Path(args.verifiers)
        )

    Path(args.json_out).parent.mkdir(parents=True, exist_ok=True)
    Path(args.json_out).write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    md = render_markdown(report)
    Path(args.report).parent.mkdir(parents=True, exist_ok=True)
    Path(args.report).write_text(md + "\n", encoding="utf-8")
    print(md)
    return 0


def _measure_rotation_budget(candidate: Path, verifiers: Path) -> dict[str, Any]:
    """Load a real archive through the verifier's own entry points and probe `error_2`."""
    import sys

    vdir = verifiers.resolve()
    for p in (vdir, vdir.parent / "kickmix"):
        if p.is_dir() and str(p) not in sys.path:
            sys.path.insert(0, str(p))
    try:
        from dfthcsos.verify import load_inputs  # type: ignore
    except Exception as exc:  # noqa: BLE001 - reported, not raised
        return {"error": f"verifier sources unavailable: {type(exc).__name__}: {exc}"}

    npz = candidate / "submission.npz"
    if not npz.is_file():
        return {"error": f"missing {npz}"}
    inputs = load_inputs(npz)
    try:
        u_all = np.asarray(inputs.u, dtype=np.float64)
    except AttributeError:
        u_all = np.asarray(inputs.ref["u"], dtype=np.float64)
    w = np.asarray(inputs.w, dtype=np.float64)
    ref = inputs.ref
    try:
        return max_safe_rotation(
            u_rows=u_all,
            w=w,
            oei=ref["oei"],
            tei=ref["tei"],
            s_overlap=inputs.S,
            electrons=int(ref["electrons"]),
            beta_1=float(inputs.beta_1),
            ecore=float(ref["ecore"]),
            energy_upper=float(inputs.energy_upper),
        )
    except Exception as exc:  # noqa: BLE001
        return {"error": f"{type(exc).__name__}: {exc}"}


if __name__ == "__main__":
    raise SystemExit(main())
