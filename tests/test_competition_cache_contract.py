"""Contract test: a partial competition bundle must never be cached.

Failure mode this pins down (observed 2026-12-09, run 48322958997 step 9 and
every earlier `Arena Solve` run):

1. ``download_competition_essentials`` needs 18 files from
   ``competitions.CompetitionApiService/DownloadDataFile``.
2. The shared ``KAGGLE_API_TOKEN`` is rate-limited by ~5 concurrent sessions, so
   one of the 18 downloads returns HTTP 429 and the call raises.
3. The workflow's cache-save step ran with ``if: always()``, so it stored the
   *partial* ``downloads/competition`` tree under the static key
   ``competition-binaries-v1`` (61 MB — kickmix.so and the fcuidump but none of
   the 15 verifier modules).
4. ``actions/cache/restore`` with a static key is immutable, so every later run
   restored that poisoned snapshot, found ``verifiers/.../verify.py`` missing,
   and re-entered the download path — where a fresh 429 skipped the harvest,
   the portfolio search and the submission.

The invariant: the cache-save step of a solver workflow must be gated on the
bundle being *complete*, not on ``always()``.
"""

from __future__ import annotations

from pathlib import Path

import pytest

WORKFLOWS = Path(__file__).resolve().parents[1] / ".github" / "workflows"

SOLVER_WORKFLOWS = (
    "arena_solve.yml",
    "wide_harvest.yml",
)


@pytest.mark.parametrize("name", SOLVER_WORKFLOWS)
def test_solver_workflow_exists(name: str) -> None:
    assert (WORKFLOWS / name).is_file(), f"{name} is missing"


@pytest.mark.parametrize("name", SOLVER_WORKFLOWS)
def test_bundle_is_inventory_checked_before_caching(name: str) -> None:
    text = (WORKFLOWS / name).read_text(encoding="utf-8")
    assert "COMPETITION_BUNDLE_COMPLETE" in text, (
        f"{name} does not gate its cache save on a complete bundle"
    )
    # The completeness check must be driven by the single source of truth for
    # what the build + verifiers need.
    assert "COMPETITION_ESSENTIAL_FILES" in text, (
        f"{name} must validate against COMPETITION_ESSENTIAL_FILES"
    )


@pytest.mark.parametrize("name", SOLVER_WORKFLOWS)
def test_cache_save_is_not_unconditional(name: str) -> None:
    text = (WORKFLOWS / name).read_text(encoding="utf-8")
    start = text.index("- name: Save competition binaries cache")
    # the whole step, up to the next top-level step marker
    end = text.index("- name:", start + 10)
    step = text[start:end]
    header = step.split("uses:", 1)[0]
    assert "COMPETITION_BUNDLE_COMPLETE" in header, (
        f"{name}: the cache-save `if:` must require COMPETITION_BUNDLE_COMPLETE"
    )
    assert "if: always()\n" not in header, (
        f"{name}: an unconditional `if: always()` cache save re-introduces the "
        "partial-bundle poisoning bug"
    )
