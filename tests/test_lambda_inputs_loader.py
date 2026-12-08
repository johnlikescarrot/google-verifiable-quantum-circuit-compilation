"""The reference loader must use the bundle's own entry points, not invented ones.

A first Actions run failed with ``No module named 'dfthcsos.scoreinfra'`` because
the loader guessed a module path instead of calling ``load_reference`` /
``load_inputs``. These tests pin the real contract with a fake bundle.
"""
from __future__ import annotations

import sys
import types
from pathlib import Path

import numpy as np
import pytest

from vqcc.lambda_frontier import load_inputs_object, load_reference_integrals


def _fake_bundle(root: Path, *, with_fcidump: bool = True, with_verify: bool = True):
    vdir = root / "verifiers"
    pkg = vdir / "dfthcsos"
    pkg.mkdir(parents=True)
    if with_fcidump:
        (pkg / "FeMoCo76o113e.fcidump").write_text("fake\n", encoding="utf-8")
    if not with_verify:
        return vdir
    (pkg / "__init__.py").write_text("", encoding="utf-8")
    (pkg / "verify.py").write_text('''\
import numpy as np


class Ref:
    def __init__(self):
        self.oei = np.eye(3)
        self.tei = np.zeros((3, 3, 3, 3))
        self.S = np.eye(3)
        self.ecore = 0.5
        self.electrons = 2
        self.beta_1 = 0.125
        self.energy_upper = -1.0


def load_reference():
    return Ref()


class Inputs:
    def __init__(self):
        self.U = np.ones((5, 3))
        self.W = np.ones((1, 2, 2))
        self.H2_I = np.zeros((1, 2))
        self.S = 2.0 * np.eye(3)
        self.energy_upper = -1.0
        self.beta_1 = 0.125
        self.num_vectors = 5
        self.num_orbitals = 3


def load_inputs(path):
    return Inputs()


def load_tree_edges(_arg, _dir):
    return np.array([[0, 1], [1, 2]])
''', encoding="utf-8")
    return vdir


@pytest.fixture(autouse=True)
def _clean_sys_path():
    before = list(sys.path)
    for name in [m for m in sys.modules if m == "dfthcsos" or m.startswith("dfthcsos.")]:
        del sys.modules[name]
    yield
    sys.path[:] = before
    for name in [m for m in sys.modules if m == "dfthcsos" or m.startswith("dfthcsos.")]:
        del sys.modules[name]


def test_load_reference_uses_bundle_entry_point(tmp_path: Path) -> None:
    vdir = _fake_bundle(tmp_path)
    ref = load_reference_integrals(vdir)
    assert ref["oei"].shape == (3, 3)
    assert ref["tei"].shape == (3, 3, 3, 3)
    assert ref["S"].shape == (3, 3)
    assert ref["ecore"] == pytest.approx(0.5)
    assert ref["electrons"] == 2
    assert ref["beta_1"] == pytest.approx(0.125)
    assert ref["energy_upper"] == pytest.approx(-1.0)


def test_load_reference_reports_missing_bundle(tmp_path: Path) -> None:
    with pytest.raises(FileNotFoundError, match="verifier sources"):
        load_reference_integrals(tmp_path / "nope")


def test_load_reference_reports_missing_fcidump(tmp_path: Path) -> None:
    vdir = _fake_bundle(tmp_path, with_fcidump=False)
    with pytest.raises(FileNotFoundError, match="reference integrals"):
        load_reference_integrals(vdir)


def test_load_inputs_object_uses_bundle_entry_point(tmp_path: Path) -> None:
    vdir = _fake_bundle(tmp_path)
    sub = tmp_path / "sub"
    sub.mkdir()
    np.savez(sub / "submission.npz", U=np.zeros((5, 3)), W=np.zeros((1, 2, 2)),
             H2_I=np.zeros((1, 2)))
    out = load_inputs_object(sub, vdir)
    assert out["W"].shape == (1, 2, 2)
    assert out["H2_I"].shape == (1, 2)
    assert out["num_orbitals"] == 3
    assert out["tree_edges"].shape == (2, 2)


def test_load_inputs_object_requires_npz(tmp_path: Path) -> None:
    vdir = _fake_bundle(tmp_path)
    with pytest.raises(FileNotFoundError, match="submission.npz"):
        load_inputs_object(tmp_path / "empty", vdir)


def test_relative_only_search_never_claims_absolute_gates(tmp_path: Path) -> None:
    """Without a reference the search must degrade to a marked relative report."""
    from vqcc.lambda_frontier import LambdaModel
    from vqcc.frontier_search import search

    rng = np.random.default_rng(0)
    model = LambdaModel(
        u=rng.standard_normal((3 + 1 * 2, 3)),
        w_shape=(1, 2, 2),
        w=rng.standard_normal((1, 2, 2)) * 0.3,
        h2_i=rng.standard_normal((1, 2)) * 0.2,
    )
    report = search(model, record=35.60678)
    assert report["absolute_gates"] is False
    assert "no reference integrals" in report["reason"]
    assert report["lambda_h2_ladder"]
    assert report["best_lambda_h2"] <= report["base"]["lambda_h2"]
    assert "best" not in report or report.get("best") is None


def test_load_reference_passes_the_fcidump_when_the_bundle_requires_it(tmp_path: Path) -> None:
    """The competition bundle's ``load_reference(fcidump)`` takes the path.

    Regression for the shipped run-47986750078 failure
    ``TypeError: load_reference() missing 1 required positional argument: 'fcidump'``:
    the loader must call the entry point with the discovered FCIDUMP rather than
    guessing a zero-argument signature.
    """
    vdir = _fake_bundle(tmp_path)
    verify_py = vdir / "dfthcsos" / "verify.py"
    verify_py.write_text(
        verify_py.read_text(encoding="utf-8").replace(
            "def load_reference():",
            "def load_reference(fcidump):\n"
            "    import pathlib\n"
            "    assert pathlib.Path(fcidump).is_file(), fcidump",
        ),
        encoding="utf-8",
    )
    ref = load_reference_integrals(vdir)
    assert ref["electrons"] == 2
    assert ref["oei"].shape == (3, 3)


def test_load_reference_puts_the_bundle_kickmix_on_sys_path(tmp_path: Path) -> None:
    """`dfthcsos.verify` does `import kickmix` at module scope.

    Regression for run 47988793584: the FCIDUMP was found but the verifier
    package still failed with ``No module named 'kickmix'`` because the sibling
    ``kickmix/`` directory had not been added to ``sys.path``.
    """
    vdir = _fake_bundle(tmp_path)
    kdir = tmp_path / "kickmix"
    kdir.mkdir()
    (kdir / "kickmix.py").write_text("MARKER = 1\n", encoding="utf-8")
    before = list(sys.path)
    try:
        ref = load_reference_integrals(vdir)
    finally:
        sys.path[:] = before
        for name in [m for m in sys.modules if m == "kickmix"]:
            del sys.modules[name]
    assert ref["electrons"] == 2


def test_model_from_archive_takes_S_from_the_submission(tmp_path: Path) -> None:
    """`S`, `beta_1` and `energy_upper` are archive quantities, not reference ones.

    Regression for run 47992810356: the model was wired with
    ``s_overlap=ref.get("S")``, which is absent from the bundle's
    ``ReferenceIntegrals``, so ``LambdaModel`` fell through to a length-75
    vector and numpy raised
    ``einstein sum subscripts string contains too many subscripts for operand 0``.
    """
    import numpy as np

    from vqcc.lambda_frontier import model_from_archive

    vdir = _fake_bundle(tmp_path)
    sub = tmp_path / "sub"
    sub.mkdir()
    n_orb, r, b = 3, 1, 2
    np.savez(
        sub / "submission.npz",
        U=np.ones((5, n_orb)),
        W=np.full((r, b, n_orb), 0.01),
        H2_I=np.full((r, n_orb), 0.01),
    )
    rng = np.random.default_rng(3)
    u = rng.standard_normal((n_orb + r * b, n_orb))
    model = model_from_archive(
        sub, vdir, u=u, w=np.full((r, b, n_orb), 0.01), h2_i=np.full((r, n_orb), 0.01)
    )
    assert model.N == n_orb
    assert model.S is not None and model.S.shape == (n_orb, n_orb)
    # the fake `SubmissionInputs` exposes 2*I, i.e. S came from `load_inputs`
    assert np.allclose(model.S, 2.0 * np.eye(n_orb))
    metrics = model.evaluate(model.w, model.h2_i)
    # Lambda/error_1 must be computable at all; `lambda_eff` needs a positive
    # E_gap, which the 3-orbital fake bundle does not have to provide.
    assert np.isfinite(metrics["Lambda"])
    assert np.isfinite(metrics["error_1"])
    assert np.isfinite(metrics["error_2"])


def test_load_inputs_object_exposes_the_overlap(tmp_path: Path) -> None:
    """`SubmissionInputs.S` is the overlap the model needs; the old key list omitted it."""
    vdir = _fake_bundle(tmp_path)
    sub = tmp_path / "sub"
    sub.mkdir()
    np.savez(sub / "submission.npz", U=np.zeros((5, 3)), W=np.zeros((1, 2, 2)),
             H2_I=np.zeros((1, 2)))
    out = load_inputs_object(sub, vdir)
    assert "S" in out
    assert np.asarray(out["S"]).shape == (3, 3)
