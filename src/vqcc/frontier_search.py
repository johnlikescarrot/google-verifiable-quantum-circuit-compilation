"""Offline search for the **achievable** `dfthcsos` `Lambda` frontier.

Why this exists
---------------
:mod:`vqcc.lambda_frontier` shows the score arithmetic: a feasible
The earlier ``Lambda <= 200.87`` calculation cleared the historical
``35.60678`` observation while leaving
every ANGLE circuit byte-identical.  That is worth chasing only if the *gates*
allow it, and the gates can be tested offline — which is what this module does:

* ``error_2`` never sees ``H2_I`` (``W_x + s_x = H2_I,x`` cancels), so the
  ``H2_I`` family is free in ``error_2``; it is cheap to sweep.
* ``E_gap`` depends on ``W`` only through ``sum_x W_x^2``, so for a *sequence* of
  ``H2_I`` candidates the ``E_gap`` term can be re-derived in closed form
  (``sum W^2 = sum H2_I^2 - sum s^2``) instead of rebuilding ``h1_prime``.
* ``Lambda`` depends on ``H2_I`` only through ``|H2_I|`` in ``lambda_h2``,
  so the ``H2_I`` sweep needs no eigen-decomposition at all.
* ``error_1`` (the expensive one) is only needed for the *short list* of
  ``H2_I`` candidates that already satisfy the ``E_gap`` floor — and for
  ``error_1`` we only need its **lower bound** from the Gram-sum
  ``sum_j (v_j^T diff v_j)^2`` if we also report the exact value.

So the offline question "how far can `Lambda` move while `error_1 < 0.020` and
`E_gap > 3.914898`?" is answerable on a laptop in minutes, and the answer
decides whether an Actions build is worth a 3-hour slot and a daily Kaggle
submission.

Usage (needs the competition bundle for the absolute metrics)::

    PYTHONPATH=src python -m vqcc.frontier_search \\
        --submission downloads/.../submission/dfthcsos \\
        --verifiers downloads/competition/verifiers \\
        --out analysis/FRONTIER_SEARCH.json
"""

from __future__ import annotations

import argparse
import json
import math
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Mapping, Sequence

import numpy as np

from vqcc.lambda_frontier import (
    E_GAP_FLOOR,
    ERROR_1_MAX,
    ERROR_2_MAX,
    LAMBDA_FLOOR,
    RECORD_GM,
    LambdaModel,
    dfthcsos_gain,
    evaluate_lambda,
    gate_margins,
    lambda_eff_at,
    lambda_total_for,
    record_breaking_lambda,
    tree_to_index,
)


# --------------------------------------------------------------------------- #
# I/O
# --------------------------------------------------------------------------- #
def load_submission_dir(
    submission_dir: Path | str, *, brot: int = 7
) -> dict[str, Any]:
    """Read ``submission.npz`` and the ANGLE family from a dfthcsos submission directory."""
    d = Path(submission_dir)
    npz = d / "submission.npz"
    if not npz.is_file():
        raise FileNotFoundError(f"missing {npz}")
    with np.load(npz, allow_pickle=False) as z:
        payload = {k: np.array(z[k]) for k in z.files}
    angles = sorted(d.glob("angle_k_*.km*"))
    payload["_angle_files"] = [str(p.name) for p in angles]
    payload["_brot"] = int(brot)
    return payload


def u_from_payload(payload: Mapping[str, Any]) -> np.ndarray:
    """Rebuild the verifier row matrix ``(N + R*B, N)`` from the archive.

    The verifier does not read the stored ``U`` panel; it *reconstructs* every
    row from the quantized ANGLE words so that the factorization it scores is
    byte-exactly the one the circuits prepare.  ``angle_words`` already holds all
    ``N + R*B`` rows (word row count, not ``U.shape[0]``), so the reconstruction
    length must come from ``angle_words`` -- indexing by ``U.shape[0]`` silently
    truncated it to the batch count and produced a 0-row reshape downstream
    (lambda-frontier runs 20261208T041034Z / 041709Z / 043947Z).
    """
    from vqcc.lambda_frontier import reconstruct_u

    U = np.asarray(payload["U"], dtype=np.float64)
    n_orbitals = int(U.shape[-1])
    if "angle_words" in payload and "tree_edges" in payload:
        brot = int(payload.get("_brot", 7))
        words = np.asarray(payload["angle_words"])
        try:
            rebuilt = reconstruct_u(int(words.shape[0]), words, payload["tree_edges"], brot)
            if rebuilt.shape[1] == n_orbitals and rebuilt.shape[0] > n_orbitals:
                return rebuilt
        except Exception:
            pass
    # Fallbacks: a stored (N + R*B, N) table, or an (R, B, N) slice that is only
    # valid for the *differential* algebra (no fixed panel -> no absolute error_1).
    return U.reshape(-1, n_orbitals) if U.ndim == 3 else U


# --------------------------------------------------------------------------- #
# Candidates
# --------------------------------------------------------------------------- #
@dataclass(frozen=True)
class H2Candidate:
    """One ``H2_I`` proposal plus the closed-form quantities that do not need `h1'`."""

    label: str
    h2: np.ndarray
    lambda_h2: float
    sum_w2: float  # sum_x (H2_I,x - s_x)^2 -- the only W-dependent E_gap term


def h2_candidates(
    w: np.ndarray,
    h2: np.ndarray,
    *,
    scales: Sequence[float] = (1.0, 0.9, 0.8, 0.7, 0.6, 0.5, 0.4, 0.3, 0.2, 0.1, 0.0),
    alphas: Sequence[float] = (0.0, 0.25, 0.5, 0.75, 1.0, 1.25, 1.5),
    zero_columns: Sequence[int] = (1, 2, 4, 8, 16, 32),
) -> list[H2Candidate]:
    """The `H2_I` family: scaling, ``alpha * s``, and top-column zeroing.

    All three families leave ``error_2`` exactly invariant and cost one
    ``(R, C)`` evaluation each, so the whole sweep is O(1) work.
    """
    w = np.asarray(w, dtype=np.float64)
    h2 = np.asarray(h2, dtype=np.float64)
    s = w.sum(axis=1)
    out: list[H2Candidate] = []

    def _add(label: str, cand: np.ndarray) -> None:
        cand = np.asarray(cand, dtype=np.float64)
        l1 = np.abs(w).sum(axis=1)
        lam_h2 = float(0.25 * np.sum((l1 + np.abs(cand)) ** 2))
        sum_w2 = float(np.sum((cand - s) ** 2))
        out.append(H2Candidate(label=label, h2=cand, lambda_h2=lam_h2, sum_w2=sum_w2))

    for k in scales:
        _add(f"scale{k:g}", h2 * float(k))
    for a in alphas:
        _add(f"alpha{a:g}", float(a) * s)
    l1 = np.abs(w).sum(axis=1)
    contrib = (l1 + np.abs(h2)) ** 2
    order = np.argsort(contrib.ravel())[::-1]
    r_i, c_i = np.unravel_index(order, contrib.shape)
    for k in zero_columns:
        if k < 1 or k > contrib.size:
            continue
        mask = np.zeros_like(h2)
        mask[r_i[:k], c_i[:k]] = 1.0
        _add(f"zero{k}", h2 * (1.0 - mask))
    return out


# --------------------------------------------------------------------------- #
# Screening
# --------------------------------------------------------------------------- #
def screen_h2(
    model: LambdaModel,
    *,
    base_e_gap: float,
    lambda_h1: float,
    base_sum_w2: float,
    min_e_gap: float = E_GAP_FLOOR,
    candidates: Sequence[H2Candidate] | None = None,
) -> list[dict[str, Any]]:
    """Rank `H2_I` candidates by ``lambda_eff`` using only closed-form terms.

    ``E_SOS = ecore - eta*beta_1 - (lambda_h1 - sum_j lambda_j) - 0.5 sum_x W_x^2``
    with ``W_x = H2_I,x - s_x``, so ``sum_x W_x^2 = ||H2_I||^2 - 2 <H2_I, s> + ||s||^2``
    is exact without rebuilding ``h1'``.  ``lambda_h1`` and
    ``sum_j lambda_j`` (the eigenvalue eigenvalues of ``h1'``) *do* drift slightly
    with ``H2_I``; that drift is what :func:`exact_check` measures on the short
    list, so this stage is a tight screen, not a substitute for it.
    """
    w = model.w
    s = w.sum(axis=1)
    s2 = float(np.sum(s * s))
    rows: list[dict[str, Any]] = []
    for cand in (candidates if candidates is not None else h2_candidates(w, model.h2_i)):
        # Exact for Lambda.  E_gap uses the exact sum_x W_x^2 expansion.
        lambda_total = float(lambda_h1) + cand.lambda_h2
        # Exact: E_gap only moves by the change in sum_x W_x^2.
        e_gap = base_e_gap - 0.5 * (cand.sum_w2 - float(base_sum_w2))
        rad = e_gap * (2.0 * lambda_total - e_gap)
        lam_eff = math.sqrt(rad) if (e_gap > 0.0 and rad > 0.0) else float("nan")
        rows.append(
            {
                "label": cand.label,
                "Lambda": lambda_total,
                "E_gap": e_gap,
                "lambda_eff": lam_eff,
                "e_gap_ok": bool(e_gap > min_e_gap),
                "lambda_ok": bool(lambda_total > LAMBDA_FLOOR),
                "sum_w2": cand.sum_w2,
            }
        )
    rows.sort(key=lambda r: (not math.isfinite(r["lambda_eff"]), r["lambda_eff"]))
    return rows


def exact_check(
    model: LambdaModel,
    h2: np.ndarray,
    *,
    w: np.ndarray | None = None,
    need_error_1: bool = True,
) -> dict[str, Any]:
    """Exact `dfthcsos` metrics for one ``(W, H2_I)`` pair, in the official algebra."""
    ww = model.w if w is None else w
    out: dict[str, Any] = {"lambda_h2": model.lambda_h2(ww, h2)}
    if model.oei is None:
        return out
    ev = model.evaluate(ww, h2)
    out.update(
        {
            "Lambda": ev.get("Lambda"),
            "E_gap": ev.get("E_gap"),
            "lambda_eff": ev.get("lambda_eff"),
            "error_1": ev.get("error_1") if need_error_1 else None,
            "error_2": ev.get("error_2"),
        }
    )
    if out.get("Lambda") is not None:
        out.update(gate_margins(out))
    return out


def search(
    model: LambdaModel,
    *,
    record: float = RECORD_GM,
    top_k: int = 8,
    max_seconds: float | None = None,
) -> dict[str, Any]:
    """Screen the `H2_I` family, then exactly check the strongest survivors."""
    t0 = time.monotonic()
    base = model.evaluate()
    if base.get("E_gap") is None:
        # Without the reference integrals only the *relative* algebra is available:
        # lambda_h2 and error_2 are still exact, so report the ladder and say why
        # the absolute gates could not be evaluated instead of failing the run.
        return _relative_only_report(model, base, record=record, t0=t0)
    lam_h1 = float(base["lambda_h1"])
    cands = h2_candidates(model.w, model.h2_i)
    rows = screen_h2(
        model,
        base_e_gap=float(base["E_gap"]),
        lambda_h1=lam_h1,
        base_sum_w2=float(base["sum_w2"]),
        candidates=cands,
    )

    by_label = {c.label: c for c in cands}
    checked: list[dict[str, Any]] = []
    for row in rows:
        if not row["e_gap_ok"] or not row["lambda_ok"]:
            continue
        if max_seconds is not None and time.monotonic() - t0 > float(max_seconds):
            break
        exact = exact_check(model, by_label[row["label"]].h2)
        exact["label"] = row["label"]
        exact["screened_lambda_eff"] = row["lambda_eff"]
        checked.append(exact)
        if len(checked) >= top_k:
            break

    feasible = [c for c in checked if _passes(c)]
    feasible.sort(key=lambda c: c.get("lambda_eff") or float("inf"))
    base_costs_gm = _gm_if(lambda_eff=base.get("lambda_eff"))
    report: dict[str, Any] = {
        "record": record,
        "base": {
            "Lambda": base.get("Lambda"),
            "E_gap": base.get("E_gap"),
            "lambda_eff": base.get("lambda_eff"),
            "error_1": base.get("error_1"),
            "error_2": base.get("error_2"),
            "lambda_h1": lam_h1,
            "lambda_h2": base.get("lambda_h2"),
            "gm": base_costs_gm,
        },
        "base_gates": gate_margins(base),
        "screened": rows[:40],
        "exact_checked": checked,
        "feasible": feasible,
        "best": feasible[0] if feasible else None,
        "elapsed_s": time.monotonic() - t0,
    }
    if feasible:
        best = feasible[0]
        report["best_gain"] = _gm_if(lambda_eff=best.get("lambda_eff")) / base_costs_gm
        report["best_beats_record"] = bool(
            _gm_if(lambda_eff=best.get("lambda_eff")) > float(record)
        )
        try:
            need, margin = record_breaking_lambda(record=record)
            report["record_needs"] = {"Lambda": need, "margin": margin}
            report["best_vs_record_need"] = (
                None if not best.get("Lambda") else float(need) / float(best["Lambda"])
            )
        except ValueError as exc:
            report["record_needs_error"] = str(exc)
    return report


def _relative_only_report(
    model: LambdaModel, base: Mapping[str, Any], *, record: float, t0: float
) -> dict[str, Any]:
    """`lambda_h2`-only ladder, for runs without the FCIDUMP.

    ``lambda_h2`` and ``error_2`` are exact without the reference integrals;
    ``lambda_h1``, ``E_gap`` and ``error_1`` are not, so this report is explicitly
    marked ``absolute_gates: false`` and must never be read as a feasible answer.
    """
    rows: list[dict[str, Any]] = []
    for cand in h2_candidates(model.w, model.h2_i):
        rows.append(
            {
                "label": cand.label,
                "lambda_h2": cand.lambda_h2,
                "delta_lambda_h2": float(cand.lambda_h2 - model.lambda_h2()),
                "sum_w2": cand.sum_w2,
            }
        )
    rows.sort(key=lambda r: r["lambda_h2"])
    return {
        "record": record,
        "absolute_gates": False,
        "reason": "no reference integrals (oei/tei/S/energy_upper) available",
        "base": {"lambda_h2": base.get("lambda_h2"), "error_2": base.get("error_2")},
        "lambda_h2_ladder": rows[:40],
        "best_lambda_h2": rows[0]["lambda_h2"] if rows else None,
        "elapsed_s": time.monotonic() - t0,
    }


def _gm_if(*, lambda_eff: float | None) -> float:
    """Frontier-relative GM when only `lambda_eff` changes (T, Q fixed)."""
    from vqcc.lambda_frontier import FRONTIER_COSTS, FRONTIER_LAMBDA_EFF, gm_score

    if not lambda_eff or not math.isfinite(float(lambda_eff)):
        return 0.0
    costs = dict(FRONTIER_COSTS)
    costs["dfthcsos"] = float(lambda_eff) * 12870.0 * 405.0
    return gm_score(costs)


def _passes(row: Mapping[str, Any]) -> bool:
    e1 = row.get("error_1")
    e2 = row.get("error_2")
    eg = row.get("E_gap")
    lam = row.get("Lambda")
    if e1 is None or e2 is None or eg is None or lam is None:
        return False
    return (
        float(e1) < ERROR_1_MAX
        and float(e2) < ERROR_2_MAX
        and float(eg) > E_GAP_FLOOR
        and float(lam) > LAMBDA_FLOOR
        and math.isfinite(float(row.get("lambda_eff") or float("nan")))
    )


# --------------------------------------------------------------------------- #
# CLI
# --------------------------------------------------------------------------- #
def main(argv: Sequence[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Offline dfthcsos Lambda-frontier search")
    ap.add_argument("--submission", required=True, help="dfthcsos submission directory")
    ap.add_argument("--verifiers", default=None, help="competition verifiers directory")
    ap.add_argument("--brot", type=int, default=7)
    ap.add_argument("--record", type=float, default=RECORD_GM)
    ap.add_argument("--top-k", type=int, default=8)
    ap.add_argument("--out", default=None)
    args = ap.parse_args(list(argv) if argv is not None else None)

    payload = load_submission_dir(args.submission, brot=args.brot)
    ref: dict[str, Any] = {}
    if args.verifiers:
        from vqcc.lambda_frontier import load_reference_integrals

        ref = load_reference_integrals(args.verifiers)
    u = u_from_payload(payload)
    model = LambdaModel(
        u=u,
        w_shape=tuple(payload["W"].shape),  # type: ignore[arg-type]
        w=payload["W"],
        h2_i=payload["H2_I"],
        oei=ref.get("oei"),
        tei=ref.get("tei"),
        s_overlap=ref.get("S"),
        beta_1=float(ref.get("beta_1", 0.0) or 0.0),
        electrons=int(ref.get("electrons", 0) or 0),
        ecore=float(ref.get("ecore", 0.0) or 0.0),
        energy_upper=ref.get("energy_upper"),
    )
    report = search(model, record=args.record, top_k=args.top_k)
    report["model_source"] = {
        "u": "reconstructed from angle_words" if "angle_words" in payload else "stored U",
        "has_reference": bool(ref),
        "w_shape": list(model.w.shape),
    }
    text = json.dumps(report, indent=2, sort_keys=True, default=_json_default)
    if args.out:
        Path(args.out).parent.mkdir(parents=True, exist_ok=True)
        Path(args.out).write_text(text + "\n", encoding="utf-8")
    print(text)
    return 0


def _json_default(obj: Any) -> Any:
    if isinstance(obj, (np.floating, np.integer)):
        return obj.item()
    if isinstance(obj, np.ndarray):
        return obj.tolist()
    raise TypeError(f"not JSON serialisable: {type(obj)!r}")


def load_bundle_reference(verifiers_dir: Path | str) -> dict[str, Any]:
    """Best-effort extraction of the verifier's reference integrals.

    The official bundle exposes ``load_inputs`` through ``dfthcsos.verify``; the
    exact key names are bundle-internal, so this function probes a few known
    shapes instead of guessing one.  Returns ``{}`` when nothing usable is found
    so callers can fall back to stored `U` only.
    """
    vdir = Path(verifiers_dir)
    if not (vdir / "dfthcsos" / "verify.py").is_file():
        return {}
    import sys

    if str(vdir) not in sys.path:
        sys.path.insert(0, str(vdir))
    try:
        from dfthcsos import verify as _verify  # type: ignore
    except Exception:
        return {}
    for attr in ("load_reference", "load_inputs", "reference_integrals"):
        fn = getattr(_verify, attr, None)
        if callable(fn):
            try:
                return dict(fn())
            except Exception:
                continue
    return {}


if __name__ == "__main__":
    raise SystemExit(main())
# --------------------------------------------------------------------------- #
# Proxy reference: the frontier's reported metrics, used as the offset anchor
# --------------------------------------------------------------------------- #
#: The frontier archive's own reported metrics (Actions run 47801417125 and the
#: four-salt verification summary). Reproducing them is the test of the proxy.
FRONTIER_METRICS: dict[str, float] = {
    "error_1": 0.0199999999,
    "error_2": 0.0199999999,
    "Lambda": 282.42488304144194,
    # E_gap sits at its acceptance floor on the frontier: the reported pair
    # (Lambda 282.4248, lambda_eff 46.86153) is exactly the floor-E_gap solution
    # of lambda_eff^2 = E_gap (2 Lambda - E_gap): 3.914898 -> 46.86153.
    "E_gap": 3.914898,
    "lambda_eff": 46.861527858019585,
    "T_total": 12870.0,
    "Q_total": 405.0,
}


def apply_proxy_shift(model: "LambdaModel", w: np.ndarray, h2: np.ndarray) -> dict[str, Any]:
    """Evaluate the *exact* metric shifts a candidate induces, relative to the frontier.

    Without the reference integrals the absolute ``h1'`` cannot be built, but every
    quantity this campaign needs is a **difference**:

    * ``lambda_h2`` is closed form in ``(W, H2_I)`` — exact;
    * ``E_gap`` moves only through ``-1/2 sum_x W_x^2`` with
      ``W_x = H2_I,x - sum_b w_bx`` — exact;
    * ``sum_j lambda_j`` (the eigenvalue sum of ``h1'``) moves only through the
      ``h1'`` shift, which the model's own Gram blocks give.

    Adding those differences to :data:`FRONTIER_METRICS` puts a candidate on the
    verifier's absolute scale.  ``lambda_h1`` itself needs the full spectrum, so
    callers must treat the proxy's ``lambda_h1`` (and ``error_1``) as estimates and
    confirm with the official verifier before any submission.
    """
    w = np.asarray(w, dtype=np.float64)
    h2 = np.asarray(h2, dtype=np.float64)
    w0 = model.w
    h2_0 = model.h2_i
    s0 = w0.sum(axis=1)
    s1 = w.sum(axis=1)
    w20 = float(np.sum((h2_0 - s0) ** 2))
    w21 = float(np.sum((h2 - s1) ** 2))
    lam_h2 = model.lambda_h2(w, h2)
    delta_lambda_h2 = lam_h2 - model.lambda_h2()
    delta_e_gap = -0.5 * (w21 - w20)
    base = FRONTIER_METRICS
    return {
        "lambda_h2_exact": lam_h2,
        "delta_lambda_h2_exact": delta_lambda_h2,
        "delta_e_gap_exact": delta_e_gap,
        "E_gap": base["E_gap"] + delta_e_gap,
        "Lambda_estimate": base["Lambda"] + delta_lambda_h2,
        "lambda_eff_estimate": lambda_eff_at(
            base["Lambda"] + delta_lambda_h2, base["E_gap"] + delta_e_gap
        ),
        "proxy_scale": True,
    }
