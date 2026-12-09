"""Unit tests for the fixed-word ANGLE loader sweep (no kickmix, no network)."""

from __future__ import annotations

import json
import math
import time
from pathlib import Path

import numpy as np
import pytest

from vqcc import angle_loader_sweep as als
from vqcc.dfth_cost import total_costs
from vqcc.optimizers.dfthcsos_opt import synthesize_anf_table


def _smooth_words(rows: int = 37, n_angles: int = 15, brot: int = 7, seed: int = 1) -> np.ndarray:
    """A small table that the ANF synthesiser can decompose exactly.

    Random words are *not* representative: they are incompressible, so wide
    batches fail exactness.  Real angle words vary smoothly with the address, so
    the test table is built the same way (a smooth function of the row index).
    """
    rng = np.random.default_rng(seed)
    a = np.arange(rows, dtype=float)
    table = np.zeros((rows, n_angles), dtype=np.int64)
    mod = 1 << brot
    for col in range(n_angles):
        freq = 1 + (col % 3)
        phase = rng.uniform(0.0, 2.0 * math.pi)
        wave = np.sin(2.0 * math.pi * freq * a / rows + phase)
        table[:, col] = np.round((wave + 1.0) * 0.5 * (mod - 1)).astype(np.int64) % mod
    return table


def test_total_costs_prices_persistent_words_by_batch_size() -> None:
    """``angles_persistent = batch_size * brot``, not ``ceil(75/brot) * brot``.

    The incumbent family is 15 five-column circuits; the official metric reports
    ``Q_total = 405`` for it.  Modelling the persistent registers as
    ``ceil(75/7)*7 = 77`` instead of ``5*7 = 35`` is the historical 10.4 %
    overstatement (447 vs 405).
    """
    incumbent = total_costs(
        R=9, B=127, C=45, brot=7, angle_toffoli_per_pass=3224, batch_size=5
    )
    assert incumbent["T_total"] == 12870
    assert incumbent["Q_total"] == 405
    assert incumbent["persistent_qubits"] == 118  # 83 heuristic + 35 words
    assert incumbent["angles_toffoli"] == 6448

    wide = total_costs(
        R=9, B=127, C=45, brot=7, angle_toffoli_per_pass=3224, batch_size=11
    )
    assert wide["Q_total"] == 447
    assert wide["T_total"] == 12870

    # Omitting batch_size keeps the old (worst-case) reading of the model.
    assert total_costs(
        R=9, B=127, C=45, brot=7, angle_toffoli_per_pass=3224
    )["Q_total"] == 447


def test_uniform_widths_covers_every_column_and_pads_the_tail() -> None:
    assert als.uniform_widths(75, 5) == (5,) * 15
    assert als.uniform_widths(75, 11) == (11,) * 7  # 77 slots, 2 padding
    assert als.uniform_widths(75, 75) == (75,)
    assert als.uniform_widths(4, 3) == (3, 3)  # 6 slots, 2 padding
    assert sum(als.uniform_widths(75, 11)) >= 75
    with pytest.raises(ValueError):
        als.uniform_widths(75, 0)


def test_deltas_chain_through_the_shared_word_registers() -> None:
    """Batch ``k`` must write ``batch[k] ^ batch[k-1]`` (the registers are shared)."""
    words = np.array([[1, 2, 3, 4], [5, 6, 7, 8]], dtype=np.int64)
    deltas = als._deltas(words, (2, 2))
    assert [d.shape for d in deltas] == [(2, 2), (2, 2)]
    np.testing.assert_array_equal(deltas[0], words[:, :2])
    np.testing.assert_array_equal(deltas[1], words[:, 2:] ^ words[:, :2])


def test_deltas_pad_a_short_tail_with_zeros() -> None:
    words = np.array([[3, 5]], dtype=np.int64)
    deltas = als._deltas(words, (2,))
    # the padded second column is a don't-care and must XOR to zero, not garbage
    np.testing.assert_array_equal(deltas[0], np.array([[3, 5]]))


def test_price_batch_matches_the_underlying_plan() -> None:
    delta = np.array([[0, 1], [2, 3], [7, 7], [7, 7]], dtype=np.int64)
    plan = als.price_batch(delta, 7, temp_qubits=64, seeds=(0, 1, 2))
    reference = min(
        (
            synthesize_anf_table(delta, 7, max_temp_qubits=64, seed=seed)
            for seed in (0, 1, 2)
        ),
        key=lambda p: (p["total_toffoli_per_pass"], p["num_qubits"]),
    )
    assert plan.toffoli == reference["total_toffoli_per_pass"]
    assert plan.qubits == reference["num_qubits"]
    assert plan.width == 2
    assert plan.basis_monomials == reference["W_init"]


def test_price_batch_rejects_a_workspace_without_scratch() -> None:
    with pytest.raises(ValueError):
        als.price_batch(np.zeros((4, 2), dtype=np.int64), 7, temp_qubits=3)


def test_price_loader_prices_a_real_family_end_to_end() -> None:
    words = _smooth_words()
    widths = als.uniform_widths(words.shape[1], 5)
    plan = als.price_loader(words, 7, widths, temp_qubits=64, seeds=(0,))
    assert plan.widths == widths
    assert plan.toffoli_per_pass == sum(batch.toffoli for batch in plan.batches)
    assert plan.max_qubits == max(batch.qubits for batch in plan.batches)
    assert plan.exact
    payload = plan.as_dict()
    assert json.loads(json.dumps(payload))["toffoli_per_pass"] == plan.toffoli_per_pass


def test_predict_costs_uses_the_family_batch_size_for_q() -> None:
    words = _smooth_words()
    plan = als.price_loader(words, 7, als.uniform_widths(words.shape[1], 5), temp_qubits=64)
    narrow = als.predict_costs(plan, brot=7, shape=(9, 127, 45), lambda_eff=46.861527858019585)
    assert narrow["batch_size"] == 5
    assert narrow["Q_total"] == 405
    assert narrow["T_total"] == 2 * plan.toffoli_per_pass + 6422
    # reference ratio and the leaderboard GM both come from the official model
    assert narrow["dfthcsos_ratio"] == pytest.approx(
        3355599588.3155365 / narrow["dfthcsos_cost"]
    )
    # A cheaper dfthcsos cost must raise the leaderboard GM, never lower it.
    from vqcc.score_model import baseline_costs

    baseline_dfthcsos = baseline_costs()["dfthcsos"]
    if narrow["dfthcsos_cost"] < baseline_dfthcsos:
        assert narrow["gm_delta"] > 0
    else:
        assert narrow["gm_delta"] < 0
    assert narrow["gm_score"] == pytest.approx(
        narrow["baseline_gm_score"] + narrow["gm_delta"]
    )


def test_sweep_reports_the_incumbent_width_and_ranks_by_toffoli() -> None:
    words = _smooth_words(rows=37, n_angles=15, brot=7)
    report = als.sweep(words, 7, widths=(5, 3), temp_qubits=64, seeds=(0,), refine=False)
    feasible = [row for row in report["scan"] if row["toffoli_per_pass"] is not None]
    assert feasible, "at least one width must be feasible"
    assert all(
        feasible[i]["toffoli_per_pass"] <= feasible[i + 1]["toffoli_per_pass"]
        for i in range(len(feasible) - 1)
    )
    assert report["best"]["toffoli_per_pass"] == feasible[0]["toffoli_per_pass"]
    # the incumbent is the *officially measured* shipped family, always present
    assert report["incumbent_width"] == 5
    assert report["incumbent"]["toffoli_per_pass"] == als.INCUMBENT_TOFFOLI_PER_PASS
    # ... while the same-width plan on *this* table is repriced separately
    assert report["incumbent_repriced"]["toffoli_per_pass"] == feasible[0]["toffoli_per_pass"]
    assert als.render_markdown(report).startswith("# ANGLE loader sweep")


def test_sweep_records_an_infeasible_width_instead_of_raising() -> None:
    words = np.zeros((8, 6), dtype=np.int64)
    words[:, 0] = np.arange(8)
    report = als.sweep(words, 3, widths=(6, 3), temp_qubits=8, seeds=(0,), refine=False)
    statuses = {(row["width"], row["dead_aligned"]): row.get("status") for row in report["scan"]}
    assert statuses[(6, False)] in (None, "infeasible")
    assert any(row["toffoli_per_pass"] is not None for row in report["scan"])


def test_load_angle_words_reads_a_bare_npz_and_a_zip(tmp_path: Path) -> None:
    words = _smooth_words(rows=8, n_angles=4, brot=3)
    npz = tmp_path / "dfthcsos" / "submission.npz"
    npz.parent.mkdir(parents=True)
    np.savez(npz, angle_words=words, tree_edges=np.zeros((4, 2), dtype=np.int64))
    loaded, meta = als.load_angle_words(npz)
    np.testing.assert_array_equal(loaded, words)
    assert meta["shape"] == [8, 4]

    import zipfile

    zpath = tmp_path / "submission.zip"
    with zipfile.ZipFile(zpath, "w") as zf:
        zf.write(npz, "dfthcsos/submission.npz")
    loaded_zip, meta_zip = als.load_angle_words(zpath)
    np.testing.assert_array_equal(loaded_zip, words)
    assert meta_zip["member"] == "dfthcsos/submission.npz"

    with pytest.raises(FileNotFoundError):
        als.load_angle_words(tmp_path / "missing.npz")


def test_dead_alignment_is_clamped_and_keeps_the_table_shape() -> None:
    words = _smooth_words(rows=33, n_angles=15, brot=7)
    aligned, changed = als.align_dead_angle_words(
        words, als._tree_edges(15), 7, amp_tol=1e-13
    )
    assert aligned.shape == words.shape
    assert changed >= 0


class _FakeCircuit:
    """Stands in for a kickmix circuit: only ``to_file`` is needed for a rebuild."""

    def __init__(self, payload: bytes) -> None:
        self.payload = payload

    def to_file(self, path: str, format: str = "kmb") -> None:
        assert format == "kmb"
        Path(path).write_bytes(self.payload)


def _archive(tmp_path: Path, words: np.ndarray) -> Path:
    import io
    import zipfile

    npz = io.BytesIO()
    np.savez(
        npz,
        U=np.zeros((2, 2, 2)),
        W=np.zeros((2, 2, 2)),
        angle_words=words,
        tree_edges=np.zeros((words.shape[1], 2), dtype=np.int64),
    )
    path = tmp_path / "submission.zip"
    with zipfile.ZipFile(path, "w") as zf:
        zf.writestr("invsqrt.kmb", b"invsqrt-bytes")
        zf.writestr("dqi.kmb", b"dqi-bytes")
        zf.writestr("dfthcsos/submission.npz", npz.getvalue())
        zf.writestr("dfthcsos/angle_k_0.kmb", b"old-family-0")
        zf.writestr("dfthcsos/angle_k_1.kmb", b"old-family-1")
    return path


def test_rebuild_submission_replaces_only_the_dfthcsos_family(tmp_path: Path) -> None:
    words = _smooth_words(rows=16, n_angles=4, brot=3)
    src = _archive(tmp_path, words)
    plan = als.price_loader(words, 3, als.uniform_widths(4, 2), temp_qubits=32)
    out = tmp_path / "out" / "submission.zip"

    result = als.rebuild_submission(
        src,
        plan,
        words,
        3,
        out_zip=out,
        circuits=tuple(_FakeCircuit(b"new-family-%d" % i) for i in range(len(plan.batches))),
    )

    assert result["angle_circuits"] == len(plan.batches)
    assert result["replaced_members"] == len(plan.batches) + 1  # circuits + npz

    import zipfile

    with zipfile.ZipFile(out) as zf:
        names = sorted(zf.namelist())
        assert "invsqrt.kmb" in names and "dqi.kmb" in names
        assert zf.read("invsqrt.kmb") == b"invsqrt-bytes"
        assert zf.read("dqi.kmb") == b"dqi-bytes"
        assert not any(n == "dfthcsos/angle_k_1.kmb" for n in names) or len(plan.batches) > 1
        assert zf.read("dfthcsos/angle_k_0.kmb") == b"new-family-0"
        # the non-angle arrays survive the rewrite
        with __import__("io").BytesIO(zf.read("dfthcsos/submission.npz")) as blob:
            with np.load(blob, allow_pickle=False) as npz:
                assert set(npz.files) >= {"U", "W", "angle_words", "tree_edges"}
                np.testing.assert_array_equal(npz["angle_words"], words)


def test_rebuild_submission_builds_the_family_when_no_circuits_are_given(tmp_path: Path) -> None:
    """Without injected circuits the rebuild needs kickmix, which these tests lack."""
    words = _smooth_words(rows=16, n_angles=4, brot=3)
    src = _archive(tmp_path, words)
    plan = als.price_loader(words, 3, als.uniform_widths(4, 2), temp_qubits=32)
    with pytest.raises(Exception):  # noqa: B017 - kickmix import must fail loudly
        als.rebuild_submission(
            src,
            plan,
            words,
            3,
            out_zip=tmp_path / "out.zip",
            kickmix_dir=tmp_path / "no-kickmix",
        )


def test_rebuild_submission_requires_the_dfthcsos_npz(tmp_path: Path) -> None:
    import zipfile

    words = _smooth_words(rows=8, n_angles=4, brot=3)
    empty = tmp_path / "empty.zip"
    with zipfile.ZipFile(empty, "w") as zf:
        zf.writestr("invsqrt.kmb", b"x")
    plan = als.price_loader(words, 3, als.uniform_widths(4, 2), temp_qubits=32)
    with pytest.raises(ValueError):
        als.rebuild_submission(
            empty,
            plan,
            words,
            3,
            out_zip=tmp_path / "out.zip",
            circuits=(_FakeCircuit(b"x"),),
        )


def test_price_loader_stops_at_the_deadline_instead_of_overrunning() -> None:
    words = _smooth_words(rows=37, n_angles=15, brot=7)
    widths = als.uniform_widths(15, 3)
    with pytest.raises(TimeoutError):
        als.price_loader(words, 7, widths, temp_qubits=64, deadline=time.monotonic() - 1.0)


def test_sweep_compares_against_the_official_incumbent_cost() -> None:
    """The shipped family lives in the bundle, so compare against its measurement.

    Without this the report says `incumbent: None` exactly when the sweep is
    most needed -- which is what the first real run printed.
    """
    words = _smooth_words(rows=37, n_angles=15, brot=7)
    report = als.sweep(words, 7, widths=(5,), temp_qubits=64, seeds=(0,), refine=False)
    incumbent = report["incumbent"]
    assert incumbent["toffoli_per_pass"] == als.INCUMBENT_TOFFOLI_PER_PASS == 3224
    assert incumbent["batch_size"] == 5
    assert incumbent["T_total"] == 12870
    assert incumbent["Q_total"] == 405
    assert incumbent["gm_score"] == pytest.approx(33.62501924877879, rel=1e-6)
    assert report["incumbent_width"] == 5
    assert "Official incumbent" in als.render_markdown(report)


def test_price_batch_reports_the_seed_that_won() -> None:
    """The plan must carry the winning seed, or the rebuild prices a different circuit."""
    words = _smooth_words(rows=37, n_angles=15, brot=7)
    plan = als.price_loader(words, 7, als.uniform_widths(15, 5), temp_qubits=96, seeds=(0, 1, 2, 3))
    for batch in plan.batches:
        assert batch.seed in (0, 1, 2, 3)
    # a single-seed sweep must report exactly that seed
    single = als.price_loader(words, 7, als.uniform_widths(15, 5), temp_qubits=96, seeds=(2,))
    assert all(batch.seed == 2 for batch in single.batches)
