"""CLI: exact ``dfthcsos`` ``lambda_eff`` sensitivity for a real submission directory.

Loads the competition's own verifier inputs (FCIDUMP, fixed shifts) and the
submission's ``submission.npz``, reconstructs ``h1_prime`` exactly the way
``dfthcsos/verify.py`` does, and then reports

* ``lambda_eff`` and its exact partial derivatives with respect to ``E_gap``,
  ``Lambda``, ``lambda_h1``, ``lambda_h2`` and ``sum(W^2)``;
* the whole ``H2_I = alpha*s`` line plus the off-line ``H2_I = 0`` floor;
* the ``beta_1`` identity-shift scan;

so the write-up can state a *measured* derivative instead of "the constraints
are tight". Nothing here changes a circuit, and nothing here is an estimate: the
only fixed-spectrum step (``beta_1``) is labelled as a bound.

Usage::

    PYTHONPATH=src python -m vqcc.metric_sensitivity_cli \
        --submission downloads/analyse/unpacked/dfthcsos \
        --verifiers downloads/competition/verifiers \
        --out-json analysis/LAMBDA_SENSITIVITY.json \
        --out-md analysis/LAMBDA_SENSITIVITY.md
"""

from __future__ import annotations

import argparse
import json
import math
import sys
import traceback
from pathlib import Path
from typing import Any, Sequence

import numpy as np

from vqcc import metric_sensitivity as ms


def _import_verifier(verifiers_dir: Path) -> Any:
    """Import the official ``dfthcsos.verify`` module.

    ``scoreinfra.circuits`` does ``import kickmix as km`` at module import time, so
    the competition's compiled extension (``downloads/competition/kickmix``, which
    ships ``kickmix.so``) has to be on ``sys.path`` *before* the verifier is
    imported — even though this analysis never simulates a circuit.
    """
    verifiers_dir = Path(verifiers_dir).resolve()
    for candidate in (
        verifiers_dir.parent / "kickmix",   # downloads/competition/kickmix
        verifiers_dir / "kickmix",
        Path("downloads/competition/kickmix").resolve(),
    ):
        if (candidate / "kickmix.so").is_file() or (candidate / "kickmix.py").is_file():
            sys.path.insert(0, str(candidate))
            break
    else:
        raise RuntimeError(
            "kickmix extension not found; expected downloads/competition/kickmix/kickmix.so"
        )
    sys.path.insert(0, str(verifiers_dir))
    import importlib

    return importlib.import_module("dfthcsos.verify")


def load_inputs(verifiers_dir: Path, submission_dir: Path) -> dict[str, Any]:
    """Reuse the official loader so the numbers are the verifier's own.

    ``dfthcsos.verify.load_inputs(npz_path)`` takes **one** argument (the
    submission's ``submission.npz``) and reads the reference integrals, the fixed
    shifts and ``UPPER_ENERGY`` from the bundle next to it. Older dumps exposed a
    ``(verifiers_dir, submission_dir)`` pair, so both shapes are tried.
    """
    verify = _import_verifier(verifiers_dir)
    dfdir = verifiers_dir / "dfthcsos"
    npz_path = submission_dir / "submission.npz"
    try:
        inputs = verify.load_inputs(str(npz_path))
    except TypeError:
        inputs = verify.load_inputs(str(dfdir), str(submission_dir))
    ref = inputs.ref
    w = np.asarray(inputs.w, dtype=np.float64)
    # `SubmissionInputs` carries U/W/S/beta_1/UPPER_ENERGY but *not* H2_I: the
    # verifier reads that straight from the archive (it is never re-derived).
    h2 = _read_h2(npz_path if npz_path.is_file() else submission_dir / "submission.npz")
    return {
        "verify": verify,
        "inputs": inputs,
        "w": w,
        "h2_i": h2,
        "S": np.asarray(inputs.S, dtype=np.float64),
        "beta_1": float(inputs.beta_1),
        "energy_upper": float(inputs.energy_upper),
        "oei": np.asarray(ref["oei"], dtype=np.float64),
        "tei": np.asarray(ref["tei"], dtype=np.float64),
        "electrons": int(ref["electrons"]),
        "ecore": float(ref["ecore"]),
    }


_H2_KEYS = ("H2_I", "H2I", "H2", "h2_i")


def _read_h2(npz_path: Path) -> np.ndarray:
    with np.load(npz_path, allow_pickle=False) as z:
        for key in _H2_KEYS:
            if key in z.files:
                return np.asarray(z[key], dtype=np.float64)
        raise KeyError(f"{npz_path} has no H2_I-like array; keys are {sorted(z.files)}")


def build_model(data: dict[str, Any], submission_dir: Path) -> tuple[Any, np.ndarray]:
    """``DFTHCModel`` + the archive's one-body vectors ``u``.

    Follows the exact sequence ``vqcc.optimizers.dfthcsos_opt.optimize_dfthcsos``
    uses: ``load_tree_edges(None, dir)`` -> archived ``angle_words`` (present in
    every frontier npz) -> ``reconstruct_u_vectors(words / 2**(brot-1), edges)``.
    ``angle_words`` is part of the submission, so this is a decode, not a guess;
    if it is missing the verifier's seeded recovery is used instead.
    """
    from vqcc.optimizers.dfthcsos_opt import DFTHCModel

    verify = data["verify"]
    inputs = data["inputs"]
    npz_path = submission_dir / "submission.npz"
    edges = verify.load_tree_edges(None, submission_dir)

    with np.load(npz_path, allow_pickle=False) as z:
        arrays = {k: np.array(z[k]) for k in z.files}

    brot = 7
    words = arrays.get("angle_words")
    if words is None:
        import importlib

        circuits = importlib.import_module("dfthcsos.scoreinfra.circuits")
        math_mod = importlib.import_module("dfthcsos.scoreinfra.dfthc_math")
        family = circuits.load_circuits(submission_dir)
        layout = circuits.register_layout(family)
        brot = int(layout.brot)
        digest = circuits.submission_sha256(family, npz_path, edges)
        words, _, _ = circuits.recover_words_from_circuits(
            family,
            num_vectors=inputs.num_vectors,
            num_angles=inputs.num_orbitals - 1,
            seed=circuits.initial_seed(digest, ""),
        )
        vals = np.asarray(words, dtype=np.float64) / float(1 << (brot - 1))
        u = np.asarray(math_mod.reconstruct_u_vectors(vals, edges), dtype=np.float64)
    else:
        import importlib

        math_mod = importlib.import_module("dfthcsos.scoreinfra.dfthc_math")
        words = np.asarray(words, dtype=np.int64)
        # `brot` is the word width; the frontier archive stores it explicitly.
        brot = int(arrays.get("brot", 7))
        vals = words.astype(np.float64) / float(1 << (brot - 1))
        u = np.asarray(math_mod.reconstruct_u_vectors(vals, edges), dtype=np.float64)

    model = DFTHCModel.from_verifier_inputs(inputs, u)
    return model, u


def analyse_dir(submission_dir: Path, verifiers_dir: Path) -> dict[str, Any]:
    data = load_inputs(verifiers_dir, submission_dir)
    model, _u = build_model(data, submission_dir)
    base = model.evaluate(data["w"], data["h2_i"])
    evals = np.asarray(base["_evals"], dtype=np.float64)
    rep = ms.analyse(
        w=data["w"],
        h2_i=data["h2_i"],
        eigenvalues=evals,
        energy_upper=data["energy_upper"],
        ecore=data["ecore"],
        electrons=data["electrons"],
        beta_1=data["beta_1"],
    )
    rep["measured"] = {
        "error_1": float(base["error_1"]),
        "error_2": float(base["error_2"]),
        "Lambda": float(base["Lambda"]),
        "E_gap": float(base["E_gap"]),
        "lambda_eff": float(base["lambda_eff"]),
        "E_SOS": float(base["E_SOS"]),
        "gap_in_domain": bool(base["gap_in_domain"]),
        "gates": {
            "error_ok": float(base["error_1"]) <= ms.ERROR_MAX
            and float(base["error_2"]) <= ms.ERROR_MAX,
            "lambda_ok": float(base["Lambda"]) > ms.LAMBDA_FLOOR,
            "gap_ok": float(base["E_gap"]) > ms.E_GAP_FLOOR,
        },
    }
    # Cross-check the transcription against the verifier's own evaluate().
    rep["cross_check"] = {
        "lambda_eff_rel_error": abs(
            float(rep["sensitivity"]["lambda_eff"]) - float(base["lambda_eff"])
        )
        / max(abs(float(base["lambda_eff"])), 1e-30),
        "Lambda_rel_error": abs(
            float(rep["sensitivity"]["Lambda"]) - float(base["Lambda"])
        )
        / max(abs(float(base["Lambda"])), 1e-30),
        "E_gap_abs_error": abs(
            float(rep["sensitivity"]["E_gap"]) - float(base["E_gap"])
        ),
    }
    return rep


def main(argv: Sequence[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--submission", type=Path, required=True, help="unpacked dfthcsos/ directory")
    p.add_argument("--verifiers", type=Path, default=Path("downloads/competition/verifiers"))
    p.add_argument("--out-json", type=Path, default=Path("analysis/LAMBDA_SENSITIVITY.json"))
    p.add_argument("--out-md", type=Path, default=Path("analysis/LAMBDA_SENSITIVITY.md"))
    args = p.parse_args(list(argv) if argv is not None else None)

    sub = args.submission
    if sub.is_dir() and not (sub / "submission.npz").is_file() and (sub / "dfthcsos").is_dir():
        sub = sub / "dfthcsos"
    try:
        rep = analyse_dir(sub, args.verifiers)
    except Exception as exc:  # noqa: BLE001 - the report must explain any failure
        payload = {
            "status": "failed",
            "submission": str(sub),
            "error": f"{type(exc).__name__}: {exc}",
            "traceback": traceback.format_exc()[-4000:],
        }
        args.out_json.parent.mkdir(parents=True, exist_ok=True)
        args.out_json.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
        args.out_md.parent.mkdir(parents=True, exist_ok=True)
        args.out_md.write_text(
            "# dfthcsos lambda_eff sensitivity (failed)\n\n"
            f"`{type(exc).__name__}: {exc}`\n\n```\n{payload['traceback']}\n```\n",
            encoding="utf-8",
        )
        print(f"::error::sensitivity analysis failed: {type(exc).__name__}: {exc}")
        return 1

    args.out_json.parent.mkdir(parents=True, exist_ok=True)
    args.out_json.write_text(json.dumps(rep, indent=2) + "\n", encoding="utf-8")
    args.out_md.parent.mkdir(parents=True, exist_ok=True)
    args.out_md.write_text(ms.render_markdown(rep), encoding="utf-8")
    sens = rep["sensitivity"]
    print(
        json.dumps(
            {
                "lambda_eff": sens["lambda_eff"],
                "d_lambda_eff_d_E_gap": sens["d_lambda_eff_d_E_gap"],
                "d_lambda_eff_d_Lambda": sens["d_lambda_eff_d_Lambda"],
                "past_vertex": sens["past_vertex"],
                "h2_gain": (rep.get("h2_scan") or {}).get("gain_vs_now"),
                "beta_gain": (rep.get("beta_scan") or {}).get("gain_vs_now"),
                "cross_check": rep.get("cross_check"),
            },
            indent=2,
        )
    )
    _ = math  # keeps the import meaningful for downstream readers
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
