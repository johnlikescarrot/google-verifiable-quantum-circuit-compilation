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


def test_ensure_bundle_paths_adds_kickmix_sibling(tmp_path: Path) -> None:
    """`dfthcsos.verify` imports kickmix, which ships as a sibling of verifiers/."""
    from vqcc.lambda_frontier import _ensure_bundle_paths

    vdir = tmp_path / "verifiers"
    (vdir / "dfthcsos").mkdir(parents=True)
    (tmp_path / "kickmix").mkdir()
    before = list(sys.path)
    try:
        _ensure_bundle_paths(vdir)
        assert str(vdir) in sys.path
        assert str(tmp_path / "kickmix") in sys.path
    finally:
        sys.path[:] = before


def test_ensure_bundle_paths_is_idempotent(tmp_path: Path) -> None:
    from vqcc.lambda_frontier import _ensure_bundle_paths

    vdir = tmp_path / "verifiers"
    vdir.mkdir()
    before = list(sys.path)
    try:
        _ensure_bundle_paths(vdir)
        _ensure_bundle_paths(vdir)
        assert sys.path.count(str(vdir)) == 1
    finally:
        sys.path[:] = before


def test_call_with_fcidump_adapts_to_signature(tmp_path: Path) -> None:
    from vqcc.lambda_frontier import _call_with_fcidump

    f = tmp_path / "x.fcidump"
    seen = {}

    def needs_path(p):
        seen["arg"] = p
        return "ok"

    assert _call_with_fcidump(needs_path, f) == "ok"
    assert seen["arg"] == str(f)

    def no_args():
        return "zero"

    assert _call_with_fcidump(no_args, f) == "zero"

    def optional(p=None):
        return p

    assert _call_with_fcidump(optional, f) == str(f)


def test_fake_bundle_load_reference_takes_fcidump(tmp_path: Path) -> None:
    """The shipped bundle's signature is load_reference(fcidump)."""
    vdir = _fake_bundle(tmp_path)
    (vdir / "dfthcsos" / "verify.py").write_text('''\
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


def load_reference(fcidump):
    assert str(fcidump).endswith("FeMoCo76o113e.fcidump")
    return Ref()
''', encoding="utf-8")
    ref = load_reference_integrals(vdir)
    assert ref["electrons"] == 2
    assert ref["beta_1"] == pytest.approx(0.125)
