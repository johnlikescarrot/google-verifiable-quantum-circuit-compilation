"""Tests for the truthful score ledger (pure: no network, no Kaggle token)."""

from __future__ import annotations

import json
from pathlib import Path

from vqcc import ledger

STATE_SHA = "38c9c78a3a5d" + "0" * 52
OTHER_SHA = "aaaaaaaaaaaa" + "1" * 52


def _probe(rows, *, top=None) -> dict:
    return {
        "competition": "google-verifiable-quantum-circuit-compilation",
        "probed_at_utc": "2026-12-08T00:00:00+00:00",
        "leaderboard": {"count": len(top or []), "top": top or []},
        "my_submissions": {
            "count": len(rows),
            "today_utc": "2026-12-08",
            "today_count": sum(1 for r in rows if str(r.get("date", "")).startswith("2026-12-08")),
            "items": rows,
        },
    }


def test_parse_score_handles_kaggle_strings_and_blanks():
    assert ledger.parse_score("33.62520") == 33.6252
    assert ledger.parse_score(33.6252) == 33.6252
    assert ledger.parse_score("") is None
    assert ledger.parse_score(None) is None
    assert ledger.parse_score("pending") is None
    assert ledger.parse_score(True) is None
    assert ledger.parse_score("35.60678") == 35.60678


def test_is_sha256_rejects_prefixes_and_uppercase():
    assert ledger.is_sha256(STATE_SHA)
    assert not ledger.is_sha256(STATE_SHA[:12])
    assert not ledger.is_sha256("G" * 64)
    assert not ledger.is_sha256(None)


def test_best_probe_submission_ignores_pending_and_errored_rows():
    probe = _probe(
        [
            {"ref": 1, "date": "2026-12-07", "status": "complete", "publicScore": "33.62520"},
            {"ref": 2, "date": "2026-12-07", "status": "pending", "publicScore": "99.0"},
            {"ref": 3, "date": "2026-12-07", "status": "error", "publicScore": ""},
            {"ref": 4, "date": "2026-12-07", "status": "complete", "publicScore": ""},
        ]
    )
    best = ledger.best_probe_submission(probe)
    assert best is not None
    assert best["score"] == 33.6252
    assert best["ref"] == 1


def test_best_probe_submission_breaks_ties_on_newer_ref():
    probe = _probe(
        [
            {"ref": 10, "status": "complete", "publicScore": "33.62520"},
            {"ref": 11, "status": "complete", "publicScore": "33.62520"},
        ]
    )
    best = ledger.best_probe_submission(probe)
    assert best is not None and best["ref"] == 11


def test_sha_marker_is_extracted_from_description():
    probe = _probe(
        [
            {
                "ref": 59500120,
                "status": "complete",
                "publicScore": "33.62520",
                "description": "vqcc worst_salt=33.62501924877879 default=33.6 sha256=38c9c78a3a5d",
            }
        ]
    )
    best = ledger.best_probe_submission(probe)
    assert best is not None and best["sha12"] == "38c9c78a3a5d"


def test_reconcile_prefers_live_probe_on_tie():
    state = {"best_kaggle_score": 33.6252, "best_kaggle_ref": 59500120,
             "best_submission_sha256": STATE_SHA}
    probe_best = {"score": 33.6252, "ref": 59502377, "sha12": "38c9c78a3a5d"}
    verdict = ledger.reconcile(probe_best=probe_best, state=state, verified_sha12=["38c9c78a3a5d"])
    assert verdict is not None
    assert verdict.source == "probe"
    assert verdict.ref == 59502377
    assert verdict.kind == ledger.CLAIM_VERIFIED


def test_reconcile_marks_unverified_when_no_release_pins_the_bytes():
    state = {"best_kaggle_score": 33.6252, "best_kaggle_ref": 59500120,
             "best_submission_sha256": STATE_SHA}
    verdict = ledger.reconcile(probe_best=None, state=state, verified_sha12=[])
    assert verdict is not None
    assert verdict.kind == ledger.CLAIM_UNVERIFIED
    assert verdict.sha12 == "38c9c78a3a5d"


def test_reconcile_keeps_higher_state_score_over_lower_probe():
    state = {"best_kaggle_score": 34.1, "best_kaggle_ref": 1, "best_submission_sha256": STATE_SHA}
    verdict = ledger.reconcile(
        probe_best={"score": 33.6, "ref": 2, "sha12": OTHER_SHA[:12]},
        state=state,
        verified_sha12=[STATE_SHA[:12]],
    )
    assert verdict is not None
    assert verdict.score == 34.1
    assert verdict.source == "state"


def test_reconcile_returns_none_without_any_score():
    assert ledger.reconcile(probe_best=None, state={}, verified_sha12=[]) is None
    assert ledger.reconcile(probe_best={"score": None}, state=None) is None


def test_local_only_verdict_is_never_verified():
    state = {"best_local_worst_salt_gm_score": 33.62501924877879,
             "best_submission_sha256": STATE_SHA}
    local = ledger.local_only_verdict(state)
    assert local is not None
    assert local.kind == ledger.CLAIM_LOCAL_ONLY
    assert local.score < 33.6252


def test_target_achieved_requires_verified_claim_above_target():
    probe = _probe(
        [
            {"ref": 1, "status": "complete", "publicScore": "36.0",
             "description": "sha256=" + OTHER_SHA[:12]},
        ],
        top=[{"team": "Entangled Team", "score": "35.60678"}],
    )
    state = {"best_kaggle_score": 36.0, "best_kaggle_ref": 1, "best_submission_sha256": OTHER_SHA}
    unverified = ledger.build_snapshot(probe=probe, state=state, verified_sha12=[],
                                       generated_at_utc="t")
    assert unverified["best_claim"]["kind"] == ledger.CLAIM_UNVERIFIED
    assert unverified["target_achieved"] is False

    verified = ledger.build_snapshot(probe=probe, state=state,
                                     verified_sha12=[OTHER_SHA[:12]], generated_at_utc="t")
    assert verified["best_claim"]["kind"] == ledger.CLAIM_VERIFIED
    assert verified["target_achieved"] is True


def test_target_defaults_to_leaderboard_top():
    probe = _probe([], top=[{"team": "b", "score": "34.0"}, {"team": "a", "score": "35.60678"}])
    snap = ledger.build_snapshot(probe=probe, state=None, verified_sha12=[], generated_at_utc="t")
    assert snap["target_gm"] == 35.60678
    assert [row["rank"] for row in snap["leaderboard"]["top"]] == [1, 2]
    assert snap["leaderboard"]["top"][0]["team"] == "a"


def test_gap_arithmetic_matches_geometric_mean_identity():
    probe = _probe([], top=[{"team": "x", "score": "35.60678"}])
    state = {"best_kaggle_score": 33.6252, "best_kaggle_ref": 1, "best_submission_sha256": STATE_SHA}
    snap = ledger.build_snapshot(probe=probe, state=state,
                                 verified_sha12=[STATE_SHA[:12]], generated_at_utc="t")
    gap = ledger.gap_to_target(snap)
    assert gap is not None
    assert abs(gap["gm_multiplier_required"] - 35.60678 / 33.6252) < 1e-12
    assert abs(gap["cost_product_multiplier_required"] - (35.60678 / 33.6252) ** 3) < 1e-9
    assert gap["achieved"] is False


def test_gap_is_none_for_local_only_claims():
    state = {"best_local_worst_salt_gm_score": 33.625, "best_submission_sha256": STATE_SHA}
    snap = ledger.build_snapshot(probe=_probe([]), state=state, verified_sha12=[], generated_at_utc="t")
    assert snap["best_claim"] is None
    assert ledger.gap_to_target(snap) is None


def test_archive_ledger_orders_by_score_and_marks_verified():
    probe = _probe(
        [
            {"ref": 5, "status": "complete", "publicScore": "27.0", "description": "sha256=" + OTHER_SHA[:12]},
            {"ref": 6, "status": "complete", "publicScore": "33.6252", "description": "sha256=" + STATE_SHA[:12]},
            {"ref": 7, "status": "pending", "publicScore": ""},
        ]
    )
    rows = ledger.archive_ledger(probe=probe, state=None, verified_sha12=[STATE_SHA[:12]])
    assert [row["ref"] for row in rows] == [6, 5]
    assert rows[0]["verified"] is True
    assert rows[1]["verified"] is False


def test_stale_submission_section_suppresses_quota_fields():
    probe = _probe(
        [{"ref": 1, "status": "complete", "publicScore": "33.6252",
          "description": "sha256=" + STATE_SHA[:12]}],
        top=[{"team": "Entangled Team", "score": "35.60678"}],
    )
    probe["degraded"] = True
    probe["carried_forward_from"] = {"my_submissions": "2026-12-08T18:46:14Z"}
    probe["section_probed_at_utc"] = {"my_submissions": "2026-12-08T18:46:14Z"}
    snap = ledger.build_snapshot(probe=probe, state=None, verified_sha12=[STATE_SHA[:12]],
                                 generated_at_utc="2026-12-09T12:00:00Z")
    assert snap["my_submissions"]["today_count"] is None
    assert snap["my_submissions"]["today_utc"] is None
    assert snap["evidence_freshness"]["my_submissions_stale"] is True
    assert "Stale evidence warning" in ledger.render_markdown(snap)


def test_render_markdown_states_target_not_achieved_and_flags_local_numbers():
    probe = _probe([{"ref": 1, "status": "complete", "publicScore": "33.6252",
                     "description": "sha256=" + STATE_SHA[:12]}],
                   top=[{"team": "Entangled Team", "score": "35.60678"}])
    state = {"best_kaggle_score": 33.6252, "best_kaggle_ref": 1,
             "best_submission_sha256": STATE_SHA,
             "best_local_worst_salt_gm_score": 33.62501924877879}
    snap = ledger.build_snapshot(probe=probe, state=state, verified_sha12=[STATE_SHA[:12]],
                                 generated_at_utc="2026-12-08T00:00:00Z")
    text = ledger.render_markdown(snap)
    assert "Target achieved (verified only): `NO`" in text
    assert "not** a Kaggle result" in text
    assert "`verified`" in text


def test_cli_writes_json_and_markdown(tmp_path: Path):
    probe = _probe([{"ref": 1, "status": "complete", "publicScore": "33.6252",
                     "description": "sha256=" + STATE_SHA[:12]}],
                   top=[{"team": "t", "score": "35.60678"}])
    (tmp_path / "probe.json").write_text(json.dumps(probe), encoding="utf-8")
    (tmp_path / "state.json").write_text(
        json.dumps({"best_kaggle_score": 33.6252, "best_kaggle_ref": 1,
                    "best_submission_sha256": STATE_SHA}), encoding="utf-8")
    (tmp_path / "verified.json").write_text(
        json.dumps({"verified_sha12": [STATE_SHA[:12]]}), encoding="utf-8")
    code = ledger.main([
        "--probe", str(tmp_path / "probe.json"),
        "--state", str(tmp_path / "state.json"),
        "--verified-json", str(tmp_path / "verified.json"),
        "--out-json", str(tmp_path / "out.json"),
        "--out-md", str(tmp_path / "out.md"),
        "--now", "2026-12-08T00:00:00Z",
    ])
    assert code == 0
    payload = json.loads((tmp_path / "out.json").read_text())
    assert payload["best_claim"]["score"] == 33.6252
    assert payload["best_claim"]["kind"] == "verified"
    assert "Score ledger" in (tmp_path / "out.md").read_text()


def test_cli_fails_closed_without_a_probe_report(tmp_path: Path):
    code = ledger.main([
        "--probe", str(tmp_path / "missing.json"),
        "--out-json", str(tmp_path / "o.json"),
        "--out-md", str(tmp_path / "o.md"),
    ])
    assert code == 1


def test_degraded_probe_marks_carried_forward_data_as_stale():
    probe = _probe([], top=[{"team": "old leader", "score": "35.60678"}])
    probe.update({"probed_at_utc": "2026-12-09T11:41:57Z", "degraded": True,
                  "carried_forward_from": {"leaderboard": "2026-12-08T18:46:14Z",
                                           "my_submissions": "2026-12-08T18:46:14Z"}})
    snap = ledger.build_snapshot(probe=probe, state=None, generated_at_utc="2026-12-09T12:00:00Z")
    assert snap["probe_degraded"] is True
    assert snap["carried_forward_from"] == probe["carried_forward_from"]
    text = ledger.render_markdown(snap)
    assert "carried-forward sources are not current" in text
    assert "`leaderboard` last observed (UTC): `2026-12-08T18:46:14Z`" in text


def test_fresh_probe_does_not_claim_carried_forward_data():
    snap = ledger.build_snapshot(probe=_probe([]), state=None, generated_at_utc="t")
    assert snap["probe_degraded"] is False
    assert snap["carried_forward_from"] == {}
    assert "carried-forward sources are not current" not in ledger.render_markdown(snap)
