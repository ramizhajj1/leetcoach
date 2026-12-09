from __future__ import annotations

from datetime import date, timedelta

import pytest

from leetcoach.scheduling import INTERVALS, MAX_STEP, is_due, schedule_after

TODAY = date(2026, 1, 5)


def test_intervals_are_the_documented_ladder() -> None:
    assert INTERVALS == (1, 3, 7, 14, 30)


def test_solving_alone_climbs_the_ladder_then_stays_at_30_days() -> None:
    step, gaps = 0, []
    for _ in range(7):
        schedule = schedule_after(step, with_help=False, today=TODAY)
        gaps.append((schedule.next_review - TODAY).days)
        step = schedule.step
    assert gaps == [1, 3, 7, 14, 30, 30, 30]


@pytest.mark.parametrize("step", range(MAX_STEP + 1))
def test_solving_with_help_resets_to_one_day(step: int) -> None:
    schedule = schedule_after(step, with_help=True, today=TODAY)
    assert schedule.step == 1
    assert schedule.next_review == TODAY + timedelta(days=1)
    assert schedule.interval_days == 1


def test_after_a_reset_the_ladder_restarts() -> None:
    reset = schedule_after(4, with_help=True, today=TODAY)
    again = schedule_after(reset.step, with_help=False, today=TODAY)
    assert again.interval_days == 3


@pytest.mark.parametrize("step", [-1, MAX_STEP + 1])
def test_invalid_step_is_rejected(step: int) -> None:
    with pytest.raises(ValueError):
        schedule_after(step, with_help=False, today=TODAY)


def test_is_due() -> None:
    assert is_due(TODAY, TODAY)
    assert is_due(TODAY - timedelta(days=3), TODAY)
    assert not is_due(TODAY + timedelta(days=1), TODAY)
    assert not is_due(None, TODAY)
