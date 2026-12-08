"""Tests for the `invsqrt` fresh-synthesis probe (no kickmix binary required)."""

from __future__ import annotations

from pathlib import Path

import pytest

from vqcc import compact_probe as cp


class _Stats:
    def __init__(self, toffoli_like: int) -> None:
        self.num_toffoli_like = toffoli_like


class _FakeCirc:
    def __init__(self, num_qubits: int, toffoli_like: int, margin_units: int = 0) -> None:
        self.num_qubits = num_qubits
        self._toff = toffoli_like
        self.rotation_margin_units = margin_units

    def operation_statistics(self) -> _Stats:
        return _Stats(self._toff)

    def to_file(self, path: str, format: str = "kmb") -> None:  # noqa: A002
        Path(path).write_bytes(b"FAKE_CIRCUIT")


def test_static_cost_matches_official_formula() -> None:
    # Q * (Toffoli + T/4); with no rotations the T term vanishes.
    assert cp.static_invsqrt_cost(num_qubits=24, toffoli_like=1000) == 24000.0
    # 33 rotations at a 2^-24-ish eps add a small T term.
    cost = cp.static_invsqrt_cost(
        num_qubits=36, toffoli_like=1433, rotation_count=33, rotation_eps=2.0**-24
    )
    from vqcc.score_model import rotation_t_count

    expected = 36 * (1433 + 33 * rotation_t_count(2.0**-24) / 4.0)
    assert cost == pytest.approx(expected, rel=1e-12)


def test_gm_scaling_is_inverse_cube_root() -> None:
    assert cp.gm_if_fraction_of_cost(1.0, frontier_gm=33.62502) == pytest.approx(33.62502)
    # A 36 -> 24 qubit cut is a 1/3 cost ratio, worth +14.5% GM.
    assert cp.gm_if_fraction_of_cost(2.0 / 3.0, frontier_gm=33.62502) == pytest.approx(
        33.62502 * (2.0 / 3.0) ** (-1.0 / 3.0), rel=1e-12
    )


def test_build_one_records_static_cost_and_writes_artifact(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    circ = _FakeCirc(num_qubits=24, toffoli_like=1200)

    monkeypatch.setattr(cp, "build_compact_invsqrt_circuit", lambda km, **kw: (circ, {"model_max_rel_err": 1e-9}))
    monkeypatch.setattr(cp, "circuit_to_kmx_lines", lambda km, c: ["ccx q[0] q[1] q[2]"])
    monkeypatch.setattr(cp, "find_rotation_sites", lambda lines: ([], False))

    cand = cp.build_one(object(), 33, out_dir=tmp_path, frontier_gm=33.62502)
    assert cand.status == "built"
    assert cand.num_qubits == 24 and cand.toffoli_like == 1200
    assert cand.static_cost == pytest.approx(24 * 1200.0)
    assert cand.static_ratio_to_frontier == pytest.approx(28800.0 / cp.FRONTIER_INVSQRT_COST)
    assert (tmp_path / "invsqrt_compact_kb33.kmb").is_file()
    assert "model_max_rel_err=1e-09" in " ".join(cand.notes)


def test_build_one_reports_infeasible_precision(monkeypatch: pytest.MonkeyPatch) -> None:
    def _boom(km, **kw):
        raise RuntimeError("chebyshev model failed tolerance")

    monkeypatch.setattr(cp, "build_compact_invsqrt_circuit", _boom)
    cand = cp.build_one(object(), 27)
    assert cand.status == "build_failed"
    assert cand.static_cost is None
    assert any("failed tolerance" in n for n in cand.notes)


class _Runner:
    def __init__(self, results: dict[str, dict]) -> None:
        self._results = results
        self.calls: list[str] = []

    def verify_invsqrt(self, path: Path, *, salt: str = "") -> dict:
        self.calls.append(salt)
        return self._results[salt]


def test_verify_candidate_requires_every_salt_to_pass(tmp_path: Path) -> None:
    cand = cp.CompactCandidate(keep_bits=33, status="built", static_ratio_to_frontier=0.5)
    path = tmp_path / "c.kmb"
    path.write_bytes(b"x")

    runner = _Runner({"": {"status": "PASS", "cost": 50000.0}, "private-1": {"status": "FAIL"}})
    out = cp.verify_candidate(cand, path, runner, salts=["", "private-1"])
    assert out.status == "verified_not_better"
    assert out.verified_cost is None
    assert runner.calls == ["", "private-1"]

    runner_ok = _Runner({"": {"status": "PASS", "cost": 50000.0}, "p1": {"status": "PASS", "cost": 51000.0}})
    cand2 = cp.CompactCandidate(keep_bits=33, status="built")
    out2 = cp.verify_candidate(cand2, path, runner_ok, salts=["", "p1"])
    assert out2.status == "verified_better"
    assert out2.verified_cost == pytest.approx(51000.0)


def test_probe_ranks_by_static_cost_and_flags_frontier_beat(monkeypatch: pytest.MonkeyPatch) -> None:
    def _fake_build_one(km, keep_bits, **kw):
        # cheaper synthesis at coarser precision
        toff = {33: 1600, 30: 1500, 28: 1400}[keep_bits]
        return cp.CompactCandidate(
            keep_bits=keep_bits,
            status="built",
            num_qubits=36,
            toffoli_like=toff,
            static_cost=36.0 * toff,
            static_ratio_to_frontier=36.0 * toff / cp.FRONTIER_INVSQRT_COST,
        )

    monkeypatch.setattr(cp, "import_kickmix", lambda d=None: object())
    monkeypatch.setattr(cp, "build_one", _fake_build_one)

    report = cp.probe(keep_bits=[33, 30, 28], frontier_cost=60000.0, frontier_gm=33.62502)
    assert [r["keep_bits"] for r in report["ranking"]] == [28, 30, 33]
    assert report["best_static"]["keep_bits"] == 28
    assert report["cheapest_static_beats_frontier"] is True
    assert report["verified_candidates"] == []
    assert report["any_verified_better"] is False
    md = cp.render_markdown(report)
    assert "keep_bits" in md and "Verdict" in md


def test_probe_respects_time_budget(monkeypatch: pytest.MonkeyPatch) -> None:
    ticks = iter([0.0, 0.0, 1.0, 2.0, 3.0, 4.0, 5.0, 6.0])

    monkeypatch.setattr(cp, "import_kickmix", lambda d=None: object())
    monkeypatch.setattr(cp, "build_one", lambda *a, **k: cp.CompactCandidate(keep_bits=a[1], status="built"))
    report = cp.probe(
        keep_bits=[33, 30, 28],
        max_seconds=0.5,
        clock=lambda: next(ticks, 99.0),
    )
    statuses = [c["status"] for c in report["candidates"]]
    assert "built" in statuses
    assert "skipped_time_budget" in statuses
