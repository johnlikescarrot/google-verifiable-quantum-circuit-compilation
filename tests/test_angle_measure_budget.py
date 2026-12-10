"""The ANGLE measurement must fail *bounded and reported*, never silently hang.

Run `48464222588` (Final Push, dispatched 2026-12-10T03:25Z) spent >3.5 h inside
`build_anf_angle_k_family` on step 12 despite `--budget-seconds 2400`, because the
budget was only consulted between candidate seeds. It hit the 350-minute job
timeout and emitted no measurement at all, which is the most expensive failure
mode available: the run pays for the competition bundle and the archive download
and returns nothing.
"""

from __future__ import annotations

import time

import pytest

from vqcc import angle_measure


def test_hard_deadline_aborts_uninterruptible_work() -> None:
    started = time.monotonic()
    with pytest.raises(angle_measure._BudgetExceeded):
        with angle_measure.hard_deadline(0.25):
            time.sleep(30)
    assert time.monotonic() - started < 5.0


def test_hard_deadline_is_inert_at_zero() -> None:
    with angle_measure.hard_deadline(0):
        time.sleep(0.05)


def test_hard_deadline_restores_the_alarm_after_success() -> None:
    import signal

    with angle_measure.hard_deadline(30):
        pass
    assert signal.getitimer(signal.ITIMER_REAL)[0] == 0.0
