"""Unit tests for vqcc.portfolio_search (component dedupe, staging, ranking)."""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from vqcc import REF_COST
from vqcc.harvest import KMB_MAGIC
from vqcc.portfolio_search import (
    Component,
    _group_dfthcsos,
    collect_components,
    stage_components,
)
from vqcc.verifier_runner import compute_gm_score


def _kmb(path: Path, payload: bytes) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(KMB_MAGIC + payload)
    return path


def _dfth(directory: Path, angles: int = 12, tag: bytes = b"a") -> Path:
    directory.mkdir(parents=True, exist_ok=True)
    np.savez(directory / "submission.npz", U=np.zeros((1, 1, 1)) + tag[0])
    for i in range(angles):
        (directory / f"angle_k_{i}.kmb").write_bytes(KMB_MAGIC + tag + bytes([i]))
    return directory


def test_group_dfthcsos_requires_npz_and_angles(tmp_path: Path) -> None:
    assert _group_dfthcsos(tmp_path) is None
    d = _dfth(tmp_path / "one", angles=3)
    grouped = _group_dfthcsos(d)
    assert grouped is not None
    fingerprint, angles = grouped
    assert len(angles) == 3
    assert [a.name for a in angles] == ["angle_k_0.kmb", "angle_k_1.kmb", "angle_k_2.kmb"]
    assert len(fingerprint) > 64  # npz hash + per-angle hashes


def test_group_dfthcsos_no_angle_files(tmp_path: Path) -> None:
    d = tmp_path / "empty"
    d.mkdir()
    np.savez(d / "submission.npz", U=np.zeros((1,)))
    assert _group_dfthcsos(d) is None


def test_collect_components_dedupes_identical_artifacts(tmp_path: Path) -> None:
    inv = _kmb(tmp_path / "k1" / "invsqrt.kmb", b"shared")
    dqi = _kmb(tmp_path / "k1" / "dqi.kmb", b"shared-dqi")
    dft = _dfth(tmp_path / "k1" / "dfthcsos")

    report = {
        "assets": [
            {"path": str(inv), "sha256": "INV", "kind": "invsqrt", "ref": "a/one", "score": 33.6},
            {"path": str(inv), "sha256": "INV", "kind": "invsqrt", "ref": "b/two", "score": 33.5},
            {"path": str(dqi), "sha256": "DQI", "kind": "dqi", "ref": "a/one", "score": 33.6},
            {"path": str(dft / "submission.npz"), "sha256": "NPZ", "kind": "dfthcsos_npz", "ref": "a/one", "score": 33.6},
        ]
    }
    pools = collect_components(tmp_path, report, include_sample_submission=False, include_download_dirs=False)
    assert len(pools["invsqrt"]) == 1
    only = next(iter(pools["invsqrt"].values()))
    assert only.kernels == {"a/one", "b/two"}
    assert only.score_hint == 33.6
    assert len(pools["dqi"]) == 1
    assert len(pools["dfthcsos"]) == 1
    assert len(next(iter(pools["dfthcsos"].values())).files) == 12


def test_collect_components_scans_unpacked_zip_tree(tmp_path: Path) -> None:
    outer = tmp_path / "downloads" / "harvest" / "01_x__y"
    _kmb(outer / "invsqrt.kmb", b"inv")
    _kmb(outer / "dqi.kmb", b"dqi")
    _dfth(outer / "dfthcsos", angles=12)
    zip_path = outer / "submission.zip"
    zip_path.write_bytes(b"PK-not-really")
    unpacked = outer / "_unpacked" / "submission"
    _kmb(unpacked / "invsqrt.kmb", b"inv2")
    _kmb(unpacked / "dqi.kmb", b"dqi2")

    report = {"assets": [{"path": str(zip_path), "sha256": "ZIP", "kind": "submission_zip", "ref": "x/y"}]}
    pools = collect_components(tmp_path, report, include_sample_submission=False, include_download_dirs=False)
    assert len(pools["invsqrt"]) == 1
    assert len(pools["dqi"]) == 1
    assert Path(next(iter(pools["invsqrt"].values())).path).parent == unpacked


def test_stage_components_layout(tmp_path: Path) -> None:
    inv = Component("invsqrt", "i", _kmb(tmp_path / "c" / "invsqrt.kmb", b"i"), "src")
    dqi = Component("dqi", "d", _kmb(tmp_path / "c" / "dqi.kmb", b"d"), "src")
    dft_dir = _dfth(tmp_path / "c" / "dfthcsos", angles=11)
    dft = Component("dfthcsos", "f", dft_dir, "src", files=sorted(dft_dir.glob("angle_k_*.kmb")))

    stage = stage_components(inv, dqi, dft, tmp_path / "stage")
    assert (stage / "invsqrt.kmb").read_bytes().startswith(KMB_MAGIC)
    assert (stage / "dqi.kmb").is_file()
    assert (stage / "dfthcsos" / "submission.npz").is_file()
    assert len(list((stage / "dfthcsos").glob("angle_k_*.kmb"))) == 11


def test_stage_components_is_idempotent(tmp_path: Path) -> None:
    inv = Component("invsqrt", "i", _kmb(tmp_path / "c" / "invsqrt.kmb", b"i"), "src")
    dqi = Component("dqi", "d", _kmb(tmp_path / "c" / "dqi.kmb", b"d"), "src")
    dft_dir = _dfth(tmp_path / "c" / "dfthcsos", angles=10)
    dft = Component("dfthcsos", "f", dft_dir, "src", files=sorted(dft_dir.glob("angle_k_*.kmb")))

    stage_components(inv, dqi, dft, tmp_path / "stage")
    stage = stage_components(inv, dqi, dft, tmp_path / "stage")
    assert len(list((stage / "dfthcsos").glob("angle_k_*.kmb"))) == 10


def test_gm_ranking_matches_reference_costs() -> None:
    # the known frontier portfolio: 34.54 x 80.12 x 13.74 -> 33.625
    frontier = {
        "invsqrt": REF_COST["invsqrt"] / 34.539342932441315,
        "dqi": REF_COST["dqi"] / 80.12233876649803,
        "dfthcsos": REF_COST["dfthcsos"] / 13.73787536664029,
    }
    assert abs(compute_gm_score(frontier) - 33.62501) < 1e-4
    better = dict(frontier, invsqrt=frontier["invsqrt"] * 0.9)
    assert compute_gm_score(better) > compute_gm_score(frontier)


def test_collect_components_includes_sample_submission(tmp_path: Path) -> None:
    sample = tmp_path / "downloads" / "competition" / "sample_submission"
    _kmb(sample / "invsqrt.kmb", b"sample-inv")
    _kmb(sample / "dqi.kmb", b"sample-dqi")
    _dfth(sample / "dfthcsos", angles=10)
    pools = collect_components(
        tmp_path, {}, include_sample_submission=True, include_download_dirs=False
    )
    assert len(pools["invsqrt"]) == 1
    assert next(iter(pools["invsqrt"].values())).source == "sample_submission"
    assert len(pools["dfthcsos"]) == 1


def test_extract_zip_subset_keeps_only_portfolio_members(tmp_path: Path) -> None:
    import zipfile

    from vqcc.portfolio_search import _extract_zip_subset

    zpath = tmp_path / "submission.zip"
    with zipfile.ZipFile(zpath, "w") as zf:
        zf.writestr("invsqrt.kmb", KMB_MAGIC + b"i")
        zf.writestr("dqi.kmb", KMB_MAGIC + b"d")
        zf.writestr("dfthcsos/submission.npz", b"npzbytes")
        zf.writestr("dfthcsos/angle_k_0.kmb", KMB_MAGIC + b"a0")
        zf.writestr("dfthcsos/angle_k_1.kmb", KMB_MAGIC + b"a1")
        zf.writestr("other/big.kmb", KMB_MAGIC + b"x")
        zf.writestr("notes.txt", b"hello")
    dest = tmp_path / "out"
    dest.mkdir()
    n = _extract_zip_subset(zpath, dest)
    assert n == 5
    assert (dest / "invsqrt.kmb").is_file()
    assert (dest / "dqi.kmb").is_file()
    assert len(list((dest / "dfthcsos").glob("angle_k_*.kmb"))) == 2
    assert not (dest / "notes.txt").exists()
    assert not (dest / "other").exists()


def test_official_basis_cost_rescales_reduced_shot_dqi() -> None:
    """A reduced-shot DQI cost is not on the leaderboard's scale.

    Regression: the solve loop verified dqi at 8 192 shots, where a zero-failure
    draw gives eps_plus=1.077e-2 and R=2.0038 instead of the official R=1.1913.
    Every reported GM was therefore ~28 % too low and looked like a regression.
    """
    from vqcc.portfolio_search import OFFICIAL_DQI_SHOTS, official_basis_cost

    reduced = 513088418705.3836  # measured at 8 192 shots, zero failures
    rescaled = official_basis_cost("dqi", reduced, shots=8192)
    assert rescaled is not None
    assert abs(rescaled - 305025567974.378) < 1e3
    assert rescaled < reduced * 0.6

    # already official: untouched
    assert official_basis_cost("dqi", reduced, shots=OFFICIAL_DQI_SHOTS) == reduced
    # a draw with failures cannot be rescaled
    assert official_basis_cost("dqi", reduced, shots=8192, failed_shots=1) == reduced
    # other tasks are passed through
    assert official_basis_cost("invsqrt", 60127.75, shots=8192) == 60127.75
    assert official_basis_cost("dqi", None, shots=8192) is None


def test_official_basis_cost_reproduces_the_known_frontier_gm() -> None:
    """Rescaling must recover the score Kaggle actually returned for this archive."""
    from vqcc.portfolio_search import official_basis_cost
    from vqcc.verifier_runner import compute_gm_score

    measured = {
        "invsqrt": 60127.75116088894,
        "dqi": 513088418705.3836,   # at 8 192 shots
        "dfthcsos": 244258787.43249878,
    }
    raw = compute_gm_score(measured)
    fixed = dict(measured, dqi=official_basis_cost("dqi", measured["dqi"], shots=8192))
    assert abs(raw - 28.2734) < 0.01          # what the buggy run reported
    assert abs(compute_gm_score(fixed) - 33.6251) < 0.01   # what Kaggle scored


def test_dfthcsos_model_prices_brot(): 
    """brot cuts T_total at a fixed loader width; the model must rank coarser first.

    `scoreinfra/costs_prepare.py` charges `2(N-1)(2*brot-1)` Givens Toffolis,
    `J*brot` persistent word qubits and an inner-prep QROM whose `k2_opt` branch
    changes with brot, so coarser words are cheaper in the model even though
    U/W/H2_I (hence every accuracy metric) are unchanged.

    `J` is the **loader width**, not `ceil(75/brot)`: the persistence term is
    `J*brot`, so the two are priced separately.  With the shipped `J = 5` every
    `brot` in 3..7 monotonically reduces `T_total * Q_total`.
    """
    import numpy as np

    from vqcc.portfolio_search import _dfthcsos_official_cost

    d = Path(__import__("tempfile").mkdtemp())
    np.savez(d / "submission.npz", U=np.zeros((9, 127, 7)), W=np.zeros((9, 45, 45)))
    (d / "angle_k_0.kmb").write_bytes(b"x")
    costs = {
        b: _dfthcsos_official_cost(d, lambda_eff=46.86, brot=b, batch_size=5)[0]
        for b in (7, 6, 5, 4, 3)
    }
    assert all(v is not None for v in costs.values())
    assert costs[6] < costs[7]
    assert costs[5] < costs[6]
    assert costs[4] < costs[5]
    assert costs[3] < costs[4]


def test_dfthcsos_cost_calibrates_on_the_measured_frontier() -> None:
    """The official price of the shipped layout is exactly `12870 * 405`.

    `J=5`, `brot=7`, `angle_qubits=128`: the ANGLE workspace is then
    `128 - 10 - 35 = 83` and the inner temporary (287) dominates, so `Q_total`
    is 405.  Deriving `J` from `brot` (11) gives 447 and a spurious +10.4 %.
    """
    from vqcc import dfth_cost

    info = dfth_cost.frontier_layout_from_measurement()
    assert (info["T_total"], info["Q_total"]) == (12870, 405)


def test_brot_sweep_regenerates_the_family_it_purges() -> None:
    """A re-quantised word table needs new circuits; purging alone is a no-op.

    Regression: `_brot_sweep` used to `purge_angle_files(dest)` and never write a
    replacement, so every candidate failed with "re-quantised family produced no
    angle files" and the sweep silently measured nothing.
    """
    import inspect

    from vqcc import portfolio_search

    src = inspect.getsource(portfolio_search._brot_sweep)
    assert "_synthesize_angle_family(" in src
    synth = inspect.getsource(portfolio_search._synthesize_angle_family)
    assert "purge_angle_files" in synth
    assert "angle_k_" in synth and "k_idx" in synth
    # the loader width must come from the family layout, not be derived from brot
    assert "loader_j, angle_qubits, layout_source = _loader_layout(" in src
    assert "import_kickmix" in inspect.getsource(portfolio_search._loader_layout)
    # angles_toffoli_per_pass is already per-pass from verifier_runner; never halve it again
    assert "float(per_pass) / 2.0" not in src
    assert "U\"]).shape[2]" not in src


def test_dfthcsos_official_cost_uses_real_u_shape_without_treating_n_as_brot() -> None:
    """Real FeMoCo ``U`` has shape ``(9, 127, 76)`` (N=76), never ``brot=76``."""
    import tempfile

    import numpy as np

    from vqcc.portfolio_search import _dfthcsos_official_cost, _infer_dfth_brot

    with tempfile.TemporaryDirectory() as td:
        d = Path(td)
        words = np.array([[0, 64, 127], [1, 15, 100]], dtype=np.int64)
        np.savez(
            d / "submission.npz",
            U=np.zeros((9, 127, 76)),
            W=np.zeros((9, 127, 45)),
            angle_words=words,
        )
        (d / "angle_k_0.kmb").write_bytes(b"x")
        assert _infer_dfth_brot([], words) == 7
        cost, info = _dfthcsos_official_cost(d, lambda_eff=46.86, brot=6, batch_size=5)
        assert cost is not None
        assert info["source_brot"] == 7
        assert info["R"] == 9 and info["B"] == 127 and info["C"] == 45

