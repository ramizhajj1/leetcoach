"""Spaced-repetition scheduling.

Each problem sits on a "step" of a review ladder. Solving it alone climbs one
step; needing help drops it back to the first step:

    step:      1   2   3   4    5
    interval:  1d  3d  7d  14d  30d

Step 0 means "never completed". Once at the top, reviews repeat every 30 days.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, timedelta

INTERVALS: tuple[int, ...] = (1, 3, 7, 14, 30)
MAX_STEP = len(INTERVALS)


@dataclass(frozen=True)
class Schedule:
    step: int
    next_review: date

    @property
    def interval_days(self) -> int:
        return INTERVALS[self.step - 1]


def schedule_after(step: int, *, with_help: bool, today: date) -> Schedule:
    """Return the new step and review date after completing a problem today."""
    if not 0 <= step <= MAX_STEP:
        raise ValueError(f"step must be between 0 and {MAX_STEP}, got {step}")
    new_step = 1 if with_help else min(step + 1, MAX_STEP)
    return Schedule(step=new_step, next_review=today + timedelta(days=INTERVALS[new_step - 1]))


def is_due(next_review: date | None, today: date) -> bool:
    return next_review is not None and next_review <= today
