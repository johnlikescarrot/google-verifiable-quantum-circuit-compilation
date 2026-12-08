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


def test_u_from_payload_accepts_rbn_layout(tmp_path: Path) -> None:
    """`U` is stored as `(R, B, N)` in the real archive, not the flat verifier shape."""
    from vqcc.frontier_search import u_from_payload

    rng = np.random.default_rng(1)
    u = rng.standard_normal((2, 3, 4))
    payload = {"U": u}
    out = u_from_payload(payload)
    assert out.shape == (6, 4)
    np.testing.assert_allclose(out, u.reshape(6, 4))


def test_rbn_archive_builds_panel_from_angle_words(tmp_path: Path) -> None:
    """The real archive stores `(R, B, N)` plus `N + R*B` angle words; the panel is recoverable."""
    from vqcc.lambda_frontier import LambdaModel
    from vqcc.optimizers.dfthcsos_opt import build_balanced_tree_edges
    from vqcc.frontier_search import load_submission_dir, u_from_payload

    rng = np.random.default_rng(3)
    R, B, N = 2, 3, 5
    edges = build_balanced_tree_edges(N)
    panel = np.linalg.qr(rng.standard_normal((N, N)))[0].T  # orthonormal rows
    rotated = rng.standard_normal((R * B, N))
    rotated /= np.linalg.norm(rotated, axis=1, keepdims=True)
    u_all = np.concatenate([panel, rotated], axis=0)
    from vqcc.optimizers.dfthcsos_opt import encode_u_to_angle_words

    words = encode_u_to_angle_words(u_all, edges, 7)
    sub = tmp_path / "sub"
    sub.mkdir()
    np.savez(
        sub / "submission.npz",
        U=rotated.reshape(R, B, N),
        W=rng.standard_normal((R, B, 4)),
        H2_I=rng.standard_normal((R, 4)),
        angle_words=words,
        tree_edges=edges,
    )
    payload = load_submission_dir(sub, brot=7)
    model = LambdaModel(
        u=u_from_payload(payload),
        w_shape=tuple(payload["W"].shape),
        w=payload["W"],
        h2_i=payload["H2_I"],
        angle_words=payload["angle_words"],
        tree_edges=payload["tree_edges"],
        brot=7,
    )
    assert model.N == N
    assert model.vrows.shape == (N, N)
    assert model.u_rb.shape == (R, B, N)
    np.testing.assert_allclose(
        np.linalg.norm(model.u_rb, axis=2), 1.0, atol=1e-9
    )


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
